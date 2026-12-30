"""HD69：切換到 `direct` 之前——DWD 慢、卡住、缺檔、只到一半時的樣子，與比對工具。

假的 DWD、GRIB 借 `test_icon_dwd_hd64.py`；不連網。"""

from __future__ import annotations

import json
import subprocess
import threading
import time
from datetime import timedelta

import pytest
import requests
from test_build import _airport, _fail_all_but, _timing_lines, _write_hist, workspace  # noqa: F401
from test_http_get import URL, FakeGet, response
from test_icon_dwd_hd64 import (  # noqa: F401
    NOW_DWD,
    ROOT,
    RUN00,
    RUN06,
    SLOT0,
    FakeDwd,
    _install,
    _latest,
    _never,
    _use,
    _value,
    _with_icon,
    three,
)

from hongthai import assess, build, sources
from hongthai.sources import SourceError, http_get, icon_dwd
from hongthai.sources.openmeteo import OmHour
from hongthai.timeutil import iso
from tools import direct_compare as dc

RUNS = {RUN06: 120, RUN00: 180}
H = timedelta(hours=1)


# ---- 慢、卡住 ----


def test_http_get_deadline_stops_slow_body_and_retries(monkeypatch):
    """一直有資料但很慢的回應：到期限就停、不再重試；沒給期限照舊讀完。"""
    clock = [0.0]
    monkeypatch.setattr(sources.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(sources.time, "sleep", lambda s: None)

    def slow():
        r = response(b"x" * (3 * sources.CHUNK_BYTES))
        read = r.raw.read

        def tick(*a, **k):
            clock[0] += 10
            return read(*a, **k)

        r.raw.read = tick
        return r

    get = FakeGet(slow(), slow())
    monkeypatch.setattr(sources.requests, "get", get)
    with pytest.raises(SourceError) as e:
        http_get(URL, deadline=15.0)
    assert e.value.code == "timeout" and len(get.calls) == 1
    assert len(http_get(URL).content) == 3 * sources.CHUNK_BYTES


def test_stuck_files_do_not_lose_the_rest(three, monkeypatch):  # noqa: F811
    """幾個檔的連線卡住：等到期限就放棄那幾個，其他照用，整個來源不超過預算。"""
    fake = FakeDwd(three, RUNS, _value)
    release = threading.Event()

    def get(url, **kw):
        if "/V_10M/" in url and ("PT018" in url or "PT024" in url):
            release.wait(20)
        return fake(url, **kw)

    monkeypatch.setattr(icon_dwd, "http_get", get)
    monkeypatch.setattr(icon_dwd, "RESERVE_S", 1.5)
    monkeypatch.setattr(icon_dwd, "GRACE_S", 0.5)
    t0 = time.monotonic()
    try:
        d = icon_dwd.fetch(three, NOW_DWD, SLOT0, budget_s=6)
    finally:
        release.set()
    assert time.monotonic() - t0 < 6
    assert d.missing == {"late": 2} and len(d.missing_files) == 2
    h = d.points["RCTP"]
    assert h[0].gust_kt is not None and h[39].wind_kt is not None
    assert h[3].wind_kt is None and h[3].gust_kt is not None  # +18 沒有風向，陣風照用


def test_build_timeout_reuses_last_dwd_run(workspace, monkeypatch):  # noqa: F811
    """整個來源超過預算：記 `timeout`、沿用上一份 DWD 的 ICON，後面的來源照跑、照樣發布。"""
    _use(monkeypatch, "direct")
    _write_hist(workspace, _with_icon(), {"icon": True})
    _fail_all_but(monkeypatch, openmeteo=_never)
    release = threading.Event()
    monkeypatch.setattr(build.icon_dwd, "fetch", lambda *a, **k: release.wait(20))
    monkeypatch.setitem(build.BUDGET_S, "icon", 0.2)
    try:
        assert build.main([]) == 0
    finally:
        release.set()
    out = _latest(workspace)
    src = out["sources"]["icon"]
    assert (src["ok"], src["error"]) == (False, "timeout")
    assert src["reusedFrom"] == "2026-10-18T02:10:00Z"
    models = _airport(out, "VHHH")["slots"][0]["model"]["models"]
    assert next(x for x in models if x["id"] == "icon")["gustKt"] == 55.0
    assert next(x for x in _timing_lines(workspace) if x["source"] == "icon")["ok"] is False


def test_build_drops_icon_after_24_hours(workspace, monkeypatch):  # noqa: F811
    """連續失敗、最後一份成功的超過 24 小時：不沿用、那一票不算，也不會偷偷連 Open-Meteo。"""
    _use(monkeypatch, "direct")
    old = _with_icon("2026-10-17T02:10:00Z")
    old["runs"] = {"icon": "2026-10-17T00:00:00Z"}
    _write_hist(workspace, old, {"icon": True})
    _fail_all_but(monkeypatch, openmeteo=_never)

    def down(*a, **k):
        raise icon_dwd.IconError("503", "http_503")

    monkeypatch.setattr(build.icon_dwd, "fetch", down)
    assert build.main([]) == 0
    out = _latest(workspace)
    assert out["sources"]["icon"]["error"] == "http_503"
    assert "reusedFrom" not in out["sources"]["icon"] and out["runs"]["icon"] is None


# ---- 清單讀不到、缺檔、壞檔 ----


def _broken_list(fake, runs):
    def get(url, **kw):
        if url.endswith("/s/") and any(f"{r:%Y-%m-%dT%H}" in url for r in runs):
            raise icon_dwd.IconError("503", "http_503")
        return fake(url, **kw)

    return get


def test_tail_listing_error_only_loses_the_tail(three, monkeypatch):  # noqa: F811
    """接尾巴那一報的清單壞掉：只少最後一格，前面 19 格照用。"""
    fake = FakeDwd(three, RUNS, _value)
    older = [RUN00, RUN00 - 6 * H, RUN00 - 12 * H]
    monkeypatch.setattr(icon_dwd, "http_get", _broken_list(fake, older))
    d = icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert (d.run, d.tail_run) == (RUN06, None)
    assert len(d.points["RCTP"]) == 38
    last = SLOT0 + 114 * H
    assert assess.hourly_for_slot(d.points["RCTP"], last, last + 6 * H)["gustKt"] is None


def test_newest_listing_error_uses_older_run(three, monkeypatch):  # noqa: F811
    fake = FakeDwd(three, RUNS, _value)
    monkeypatch.setattr(icon_dwd, "http_get", _broken_list(fake, [RUN06]))
    assert icon_dwd.fetch(three, NOW_DWD, SLOT0).run == RUN00
    monkeypatch.setattr(icon_dwd, "http_get", _broken_list(fake, [RUN06 + 6 * H, RUN06, RUN00]))
    with requests.Session() as s, pytest.raises(icon_dwd.IconError) as e:
        icon_dwd.usable_runs(NOW_DWD, SLOT0, s)
    assert e.value.code == "http_503"  # 不說成「還沒出齊」


def test_half_a_gust_pair_does_not_vote(three, monkeypatch):  # noqa: F811
    """一格兩個陣風檔缺一個：那格不投風，不拿剩下的那個當最大陣風；雨照投，其他格不變。"""
    _install(monkeypatch, FakeDwd(three, RUNS, _value, [("VMAX_10M", 12)]))
    d = icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert d.missing == {"http_404": 1}
    first, second = (
        assess.hourly_for_slot(d.points["RCTP"], SLOT0 + i * H, SLOT0 + (i + 6) * H) for i in (0, 6)
    )
    assert first["gustKt"] is None and first["rain6hMm"] == 12.0
    assert second["gustKt"] is not None


def test_every_slot_half_missing_is_a_failure(three, monkeypatch):  # noqa: F811
    """一半的檔都在、但沒有一格是齊的：算失敗（才會沿用上一報），不是「成功但沒有 ICON」。"""
    broken = [("VMAX_10M", h) for h in range(0, 200, 6)]
    _install(monkeypatch, FakeDwd(three, RUNS, _value, broken))
    with pytest.raises(icon_dwd.IconError) as e:
        icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert e.value.code == "incomplete"


@pytest.mark.parametrize("bad", ["cut", "other_run"])
def test_damaged_files_count_as_missing(three, monkeypatch, bad):  # noqa: F811
    """傳到一半斷掉、或內容是別的時效的檔：只當那個檔沒抓到。"""
    fake = FakeDwd(three, RUNS, _value)

    def get(url, **kw):
        if "/U_10M/" not in url or "PT012" not in url:
            return fake(url, **kw)
        r = fake(url.replace("PT012", "PT018") if bad == "other_run" else url, **kw)
        if bad == "cut":
            r.content = r.content[: len(r.content) // 2]
        return r

    monkeypatch.setattr(icon_dwd, "http_get", get)
    d = icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert d.missing == {"not_grib" if bad == "cut" else "bad_time": 1}
    assert all(h.gust_kt is not None for h in d.points["RCTP"])


def test_coordinates_missing_fails(three, monkeypatch):  # noqa: F811
    _install(monkeypatch, FakeDwd(three, RUNS, _value, [("CLAT", 0)]))
    with pytest.raises(icon_dwd.IconError) as e:
        icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert e.value.code == "http_404"


# ---- 試抓的逐機場輸出 ----


def test_hourly_trial_rows(three, monkeypatch, tmp_path, capsys):  # noqa: F811
    """`--hourly-gust --rows`：每個機場一行，正式的取法與逐時的都有；正式的預設檔數不變。"""

    def spike(param, run, lead):
        return 30.0 if param == "VMAX_10M" and lead == 10 else _value(param, run, lead)

    fake = _install(monkeypatch, FakeDwd(three, RUNS, spike))
    entry = {"id": "icon", "gustKt": 58.3}
    slot = {"from": iso(SLOT0), "model": {"models": [entry]}}
    doc = {"runs": {"icon": iso(RUN06)}, "airports": [{"icao": "RCTP", "slots": [slot]}]}
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(doc), "utf-8")
    monkeypatch.setattr(icon_dwd, "load_airports", lambda p: three)
    # `latest` 的起報是 06Z：`fetch` 的 now 就是 06Z，時段照 13:05Z
    argv = ["--latest", str(path), "--hourly-gust", "--rows"]
    assert icon_dwd.main(argv, clock=lambda: NOW_DWD) == 0
    text = capsys.readouterr().out
    head, *rows = text.split("ROW ")
    out, rows = json.loads(head), [json.loads(r) for r in rows]
    assert len([u for u in fake.asked if "/VMAX_10M/" in u and "PT" in u]) == 120
    assert [r["icao"] for r in rows] == [a.icao for a in three]
    r = rows[0]
    assert r["cellKm"] < 0.5 and len(r["direct"]) == 20 and r["openMeteo"][1] is None
    assert (r["openMeteo"][0], r["hourly"][0], r["direct"][0]) == (58.3, 58.3, 2.3)
    assert out["compare"]["gustDiffMaxAbsKt"] == 56.0  # 和 HD68 一樣是正式的取法
    assert out["gustByAirport"]["direct"]["worst"]["RCTP"]["maxAbsKt"] == 56.0
    assert out["gustByAirport"]["hourly"]["maxAbsKt"] == 0.0


# ---- 比對工具 ----


def _hours(gusts, wdir=360.0, wind=10.0, rain=1.0):
    return [OmHour(SLOT0 + i * H, wind, wdir, g, rain, 0.0, None, 61) for i, g in enumerate(gusts)]


def test_like_direct_matches_the_real_fetch(three, monkeypatch):  # noqa: F811
    """同一份假資料：`icon_dwd.fetch` 的結果和「先攤成逐時再模擬」的一樣（起報 06Z 的那幾格）。"""
    _install(monkeypatch, FakeDwd(three, RUNS, _value))
    real = icon_dwd.fetch(three, NOW_DWD, SLOT0).points["RCTP"][:8]
    ms = 3600 / 1852
    flat = [
        OmHour(
            SLOT0 + i * H,
            10 * ms,
            270.0 if (6 + i) % 12 else 180.0,  # `_value` 的風：每 12 小時轉一次
            (6 + i) / 10 * ms,
            2.0,
            1.25,
            None,
            None,
        )
        for i in range(25)
    ]
    starts = [SLOT0 + 6 * i * H for i in range(4)]
    for a, b in zip(real, dc.like_direct(flat, starts), strict=True):
        assert a.valid == b.valid
        assert a.gust_kt == pytest.approx(b.gust_kt, abs=0.01)
        assert a.wind_kt == pytest.approx(b.wind_kt, abs=0.01)
        assert a.wdir == pytest.approx(b.wdir, abs=0.1)
        assert (a.precip_mm is None) == (b.precip_mm is None)
        if a.precip_mm is not None:
            assert a.precip_mm == pytest.approx(b.precip_mm, abs=0.05)
            assert a.snow_mm == pytest.approx(b.snow_mm, abs=0.05)


def test_like_direct_misses_the_peak_between():
    few = dc.like_direct(_hours([10, 10, 50, 20, 10, 10, 30]), [SLOT0])
    assert [h.gust_kt for h in few] == [20, 30]
    assert few[0].precip_mm is None and few[1].precip_mm == 6.0
    six = dc.like_direct(_hours([10, 10, 50, 20, 10, 10, 30]), [SLOT0], 1)
    assert max(h.gust_kt for h in six) == 50


def _model(mid, gust=20.0, wind="low", **kw):
    lv = {"wind": wind, "rain": "low", "snow": "low", "fog": None}
    return {"id": mid, "gustKt": gust, "windKt": gust / 2, "crosswindKt": 0.0, "levels": lv} | kw


def _doc(run, slots):
    return {
        "generatedAt": iso(run),
        "runs": {"icon": iso(RUN06)},
        "airports": [{"icao": "RJCC", "slots": slots}],
    }


def _raw(gusts, lat=42.7748, lon=141.6904):
    n = len(gusts)
    s = "_icon_global"
    hourly = {
        "time": [f"{SLOT0 + i * H:%Y-%m-%dT%H:%M}" for i in range(n)],
        f"wind_speed_10m{s}": [10.0] * n,
        f"wind_direction_10m{s}": [360] * n,
        f"wind_gusts_10m{s}": gusts,
        f"precipitation{s}": [0.0] * n,
        f"snowfall{s}": [0.0] * n,
        f"weather_code{s}": [0] * n,
    }
    units = {f"wind_speed_10m{s}": "kn"}
    return {
        "forecast": [{"latitude": lat, "longitude": lon, "hourly": hourly, "hourly_units": units}]
    }


GUSTS = [10.0, 10.0, 50.0, 20.0, 10.0, 10.0, 30.0]


def _slot(level, models, total, basis="model", official=None):
    return {
        "from": iso(SLOT0),
        "to": iso(SLOT0 + 6 * H),
        "level": level,
        "basis": basis,
        "official": official,
        "model": {"level": level, "vote": {"total": total}, "models": models},
    }


def test_rows_votes_and_sampling(airports):
    """ICON、JMA 說高、IFS、GFS 說低：現在 2／4 是高；拿掉 JMA 只剩 1／3；陣風少看幾個小時 ICON
    自己也變低。官方層的格網頁燈號不變。"""
    by = {a.icao: a for a in airports}
    models = [
        _model("ifs"),
        _model("gfs"),
        _model("icon", 50.0, "high"),
        _model("jma", 60.0, "high", gustEstimated=True),
    ]
    doc = _doc(NOW_DWD, [_slot("high", models, 4), _slot("low", models, 4, "official")])
    doc["airports"][0]["slots"][1]["model"]["level"] = "high"
    a, b = dc.rows_of(doc, _raw(GUSTS), by)
    assert (a.gust, a.diff, a.diff_hourly, a.icon_down, a.near) == (50.0, -20.0, 0.0, True, True)
    assert a.model == a.site == ("high", "low", "low", "low") and a.sector == 0
    assert b.model == a.model and b.site == ("low",) * 4
    s = dc.light_stats([a, b])
    assert (s["slots"], s["lit"], s["direct"]["down"], s["direct"]["up"]) == (2, 1, 1, 0)
    g = dc.gust_stats([a, b])
    assert (g["slots"], g["overHigh"], g["fellHigh"]) == (2, 2, 2)


def test_rows_skip_what_cannot_be_checked(airports):
    """重投和當時不一樣、WeatherNext 3 沒公開等級：不比燈號；陣風對不上（沿用舊資料）：整格不要。"""
    by = {a.icao: a for a in airports}
    models = [_model("ifs"), _model("icon", 50.0, "high")]
    (r,) = dc.rows_of(_doc(NOW_DWD, [_slot("low", models, 2)]), _raw(GUSTS), by)
    assert r.model is None and r.gust == 50.0  # 重投是高、當時寫低
    hidden = [*models, {"id": "wn3", "valuesHidden": True}]
    (r,) = dc.rows_of(_doc(NOW_DWD, [_slot("high", hidden, 2)]), _raw(GUSTS), by)
    assert r.model is None
    stale = [_model("ifs"), _model("icon", 33.0)]
    assert not list(dc.rows_of(_doc(NOW_DWD, [_slot("low", stale, 2)]), _raw(GUSTS), by))


def test_reads_git_and_writes_tables(airports, tmp_path):
    """從一個小的 git repo 讀 `data`、對實測、只換掉報告裡 `MARK` 以後的內容。"""
    jma = _model("jma", 60.0, "high")
    models = [_model("ifs"), _model("gfs"), _model("icon", 50.0, "high"), jma]
    doc = _doc(NOW_DWD - 2 * H, [_slot("high", models, 4)])
    stamp = NOW_DWD - 2 * H
    hist = tmp_path / "history"
    raw = hist / "raw" / f"{stamp:%Y-%m-%d}"
    obs = hist / "observations" / "metar"
    for d in (raw, obs, hist / "events"):
        d.mkdir(parents=True)
    (hist / f"{stamp:%Y%m%dT%H%M}Z.json").write_text(json.dumps(doc), "utf-8")
    (raw / f"{stamp:%H%M}Z-openmeteo.json").write_text(json.dumps(_raw(GUSTS)), "utf-8")
    lines = [
        json.dumps(
            {
                "icao": "RJCC",
                "observedAt": iso(SLOT0 + i * H),
                "windDirDeg": 360,
                "windKt": 20,
                "gustKt": 45 if i == 2 else None,
                "visibilityM": 9999,
                "wx": [],
                "raw": "",
                "source": "aviationweather",
            }
        )
        for i in range(6)
    ]
    (obs / f"{SLOT0:%Y-%m-%d}.jsonl").write_text("\n".join(lines), "utf-8")

    def git(*args):
        who = ["-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(tmp_path), *who, *args], check=True, capture_output=True)

    git("init", "-q", "-b", "data")
    git("add", ".")
    git("commit", "-q", "-m", "x")
    out, js = tmp_path / "r.md", tmp_path / "r.json"
    out.write_text(f"# 人寫的結論\n\n{dc.MARK}\n舊的\n", "utf-8")
    argv = ["--repo", str(tmp_path), "--ref", "data", "--airports", str(ROOT / "airports.json")]
    argv += ["--from", "2026-12-25", "--to", "2026-12-25", "--out", str(out), "--json", str(js)]
    assert dc.main(argv) == 0
    text, d = out.read_text("utf-8"), json.loads(js.read_text("utf-8"))
    assert text.startswith("# 人寫的結論") and "舊的" not in text and "CTS 新千歲" in text
    assert (d["reports"], d["lightReports"], d["perReport"]["direct"]["max"]) == (1, 1, 1)
    t = d["truth"]["北方機場（11/26 起）"]
    assert (t["windy"]["biasNow"], t["windy"]["biasDirect"]) == (5.0, -15.0)
    assert (t["direct"]["changedSlots"], t["direct"]["slotsBetterNow"]) == (1, 1)
