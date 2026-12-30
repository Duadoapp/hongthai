"""HD64：不靠 Open-Meteo——`OPENMETEO_MODE` 開關、直接從 DWD 下載的 ICON、投票的分母。

GRIB 是 eccodes 做的小網格（同 DWD 的寫法：三角形網格、CCSDS、16 bit），網址與清單照 2026-12-26
開到的 v1 清單頁寫；沒有連真的伺服器。"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest
import requests
import yaml
from conftest import utc
from test_build import (  # noqa: F401
    NOW,
    _airport,
    _entry,
    _fail_all_but,
    _prev,
    _timing_lines,
    _write_hist,
    _write_prev,
    workspace,
)

from hongthai import assess, build, config, events, longrange
from hongthai.sources import icon_dwd, openmeteo

SLOT0 = utc(2026, 12, 25, 12)
NOW_DWD = utc(2026, 12, 25, 13, 5)
RUN06, RUN00 = utc(2026, 12, 25, 6), utc(2026, 12, 25, 0)
GRID = "a27b8de618c411e4820ab5b098c6a5c0"
ROOT = Path(__file__).parent.parent
MS = 3600 / 1852


# ---- 開關 ----


def test_mode_default_and_unknown(caplog):
    assert config.openmeteo_mode({}) == "openmeteo"
    assert config.openmeteo_mode({"OPENMETEO_MODE": ""}) == "openmeteo"  # Variable 沒設
    assert config.openmeteo_mode({"OPENMETEO_MODE": " direct "}) == "direct"
    assert config.openmeteo_mode({"OPENMETEO_MODE": "Direct"}) == "openmeteo"
    assert "不認得" in caplog.text


def test_models_for_each_mode():
    ids = {m: [x.id for x in config.models_for(m)] for m in config.OPENMETEO_MODES}
    assert ids["openmeteo"] == [m.id for m in config.ALL_MODELS]  # 預設和 HD64 以前一樣
    core = ["ifs", "gfs", "ifs-ens", "aifs", "aigfs"]
    assert ids["direct"] == [*core, "icon", "wn3"]
    assert ids["off"] == [*core, "wn3"]


# ---- 假的 DWD ----


def _grib(values, run=None, lead=0, accum_from=None, grid=GRID) -> bytes:
    import eccodes

    h = eccodes.codes_grib_new_from_samples("GRIB2")
    eccodes.codes_set(h, "gridType", "unstructured_grid")
    eccodes.codes_set(h, "numberOfDataPoints", len(values))
    eccodes.codes_set(h, "numberOfValues", len(values))
    eccodes.codes_set(h, "uuidOfHGrid", grid)
    if run is not None:
        eccodes.codes_set(h, "dataDate", int(f"{run:%Y%m%d}"))
        eccodes.codes_set(h, "dataTime", run.hour * 100)
        if accum_from is None:
            eccodes.codes_set(h, "forecastTime", lead)
        else:
            eccodes.codes_set(h, "stepType", "accum")
            eccodes.codes_set(h, "stepRange", f"{accum_from}-{lead}")
    eccodes.codes_set(h, "packingType", "grid_ccsds")
    eccodes.codes_set(h, "bitsPerValue", 16)
    eccodes.codes_set_values(h, [float(v) for v in values])
    out = eccodes.codes_get_message(h)
    eccodes.codes_release(h)
    return out


class _R:
    def __init__(self, status=200, content=b"", text=""):
        self.status_code, self.content, self.text = status, content, text


class FakeDwd:
    """`steps[起報]` 是清單上最後一個時效；`value(參數, 起報, 時效)` 是每個機場的值。格子的順序是
    「遠處的一格、機場（倒過來）」，所以不是照機場順序。"""

    def __init__(self, airports, steps, value, broken=()):
        self.airports, self.steps, self.value = airports, steps, value
        self.broken = set(broken)  # （參數, 時效）→ 404
        self.asked: list[str] = []

    def __call__(self, url, **kw):
        self.asked.append(url)
        assert url.startswith("https://opendata.dwd.de/weather/nwp/v1/m/icon/p/")
        m = re.fullmatch(
            r".*/p/(\w+)/r/(\d{4})-(\d\d)-(\d\d)T(\d\d)%3A00/s/(?:PT(\d{3})H00M\.grib2)?", url
        )
        param, run = m[1], utc(*(int(m[i]) for i in range(2, 6)))
        if run not in self.steps:
            return _R(404)
        if m[6] is None:
            rows = (f'<a href="PT{h:03d}H00M.grib2">' for h in range(1, self.steps[run] + 1))
            return _R(text="\n".join(rows))
        lead = int(m[6])
        if (param, lead) in self.broken:
            return _R(404)
        if param == "CLAT":
            return _R(content=_grib([-80.0, *(a.lat for a in reversed(self.airports))]))
        if param == "CLON":
            return _R(content=_grib([0.0, *(a.lon for a in reversed(self.airports))]))
        vals = [self.value(param, run, lead)] * len(self.airports)
        accum = 0 if param in icon_dwd.RAIN_PARAMS else lead - 1 if param == "VMAX_10M" else None
        return _R(content=_grib([99.0, *vals], run, lead, accum))


def _value(param, run, lead):
    """陣風＝時效 ÷ 10 m/s；風從正西轉正南；每 6 小時 12 mm 雨、其中一半多是雪。"""
    return {
        "VMAX_10M": lead / 10,
        "U_10M": 10.0 if lead % 12 else 0.0,
        "V_10M": 0.0 if lead % 12 else 10.0,
        "TOT_PREC": lead * 2.0,
        "SNOW_GSP": lead * 1.0,
        "SNOW_CON": lead * 0.25,
        "WW": 66.0,
    }[param]


@pytest.fixture
def three(airports):
    by = {a.icao: a for a in airports}
    return [by["RCTP"], by["PTRO"], by["RJCC"]]


def _install(monkeypatch, fake):
    monkeypatch.setattr(icon_dwd, "http_get", fake)
    return fake


def test_fetch_uses_previous_run_for_the_tail(three, monkeypatch):
    """06Z 那報只到 120 小時：前 19 格用它、最後一格（到 +126）接 00Z。"""
    fake = _install(monkeypatch, FakeDwd(three, {RUN06: 120, RUN00: 180}, _value))
    d = icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert (d.run, d.tail_run, d.missing) == (RUN06, RUN00, {})
    hours = d.points["RCTP"]
    assert [h.valid for h in hours] == [SLOT0 + timedelta(hours=i) for i in range(1, 121)]
    assert hours[0].gust_kt == pytest.approx(0.7 * MS, abs=0.01)  # 06Z +7
    assert hours[113].gust_kt == pytest.approx(12.0 * MS, abs=0.01)  # 06Z +120
    assert hours[114].gust_kt == pytest.approx(12.7 * MS, abs=0.01)  # 00Z +127
    # 第一格 +6（u=10）→ +12（v=10）：第 3 小時是兩個向量的平均，風從西南來
    assert hours[2].wdir == pytest.approx(225, abs=0.1)
    assert hours[2].wind_kt == pytest.approx(50**0.5 * MS, abs=0.01)
    assert hours[5].wdir == pytest.approx(180, abs=0.1)
    assert hours[4].precip_mm is None and hours[5].precip_mm == pytest.approx(12, abs=0.05)
    assert hours[5].snow_mm == pytest.approx(7.5, abs=0.05)
    # 以雪為主 → 不抓天氣碼
    assert not [u for u in fake.asked if "/WW/" in u]
    # 檔數：陣風 120、風 (20＋2)×2、雨雪 (20＋2)×3、座標 2
    assert d.files == 120 + 44 + 66 + 2


def test_slot_numbers_and_3h(three, monkeypatch):
    """交給 `assess.hourly_for_slot`：陣風取大的那個、雨量與型態從格尾那個小時來；3 小時格
    也有陣風。"""
    _install(monkeypatch, FakeDwd(three, {RUN06: 120, RUN00: 180}, _value))
    hours = icon_dwd.fetch(three, NOW_DWD, SLOT0).points["RCTP"]
    s = assess.hourly_for_slot(hours, SLOT0, SLOT0 + timedelta(hours=6))
    assert s["gustKt"] == round(1.2 * MS, 1) and s["windKt"] == round(10 * MS, 1)
    assert s["rain6hMm"] == 12.0 and s["ptype"] == "snow" and s["visibilityM"] is None
    a = assess.hourly_for_slot(hours, SLOT0, SLOT0 + timedelta(hours=3))
    assert a["gustKt"] == round(0.9 * MS, 1)


def _rainy(param, run, lead):
    return 0.0 if param.startswith("SNOW") else _value(param, run, lead)


def test_weather_code_only_for_northern_winter_rain(three, monkeypatch):
    runs = {RUN06: 120, RUN00: 180}
    fake = _install(monkeypatch, FakeDwd(three, runs, _rainy))
    hours = icon_dwd.fetch(three, NOW_DWD, SLOT0).points["RJCC"]
    assert len([u for u in fake.asked if "/WW/" in u]) == 20
    s = assess.hourly_for_slot(hours, SLOT0, SLOT0 + timedelta(hours=6))
    assert s["ptype"] == "freezing_rain"
    south = three[:2]  # 桃園、帛琉
    fake = _install(monkeypatch, FakeDwd(south, runs, _rainy))
    icon_dwd.fetch(south, NOW_DWD, SLOT0)
    assert not [u for u in fake.asked if "/WW/" in u]


def test_summer_never_asks_weather_code(three, monkeypatch):
    slot0 = utc(2026, 7, 1, 6)
    fake = _install(monkeypatch, FakeDwd(three, {utc(2026, 7, 1, 0): 180}, _rainy))
    d = icon_dwd.fetch(three, slot0 + timedelta(hours=2), slot0)
    assert d.tail_run is None and not [u for u in fake.asked if "/WW/" in u]


def test_missing_snow_drops_rain_too(three, monkeypatch):
    """只缺雪的檔：那兩格的雨也當沒有（不然雪會被當成雨），其他照用。"""
    _install(monkeypatch, FakeDwd(three, {RUN06: 120, RUN00: 180}, _value, [("SNOW_CON", 12)]))
    d = icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert d.missing == {"http_404": 1}
    h = d.points["RCTP"]
    assert [h[i].precip_mm is None for i in (5, 11, 17)] == [True, True, False]
    s = assess.hourly_for_slot(h, SLOT0, SLOT0 + timedelta(hours=6))
    assert s["ptype"] is None and s["gustKt"] is not None


def test_run_selection(three, monkeypatch):
    """最新一報還沒出齊就用前一報；都沒有丟 `no_run`。"""
    _install(monkeypatch, FakeDwd(three, {utc(2026, 12, 25, 12): 3, RUN06: 60, RUN00: 180}, _value))
    with requests.Session() as s:
        assert icon_dwd.usable_runs(NOW_DWD, SLOT0, s) == [RUN00]
        _install(monkeypatch, FakeDwd(three, {}, _value))
        with pytest.raises(icon_dwd.IconError) as e:
            icon_dwd.usable_runs(NOW_DWD, SLOT0, s)
    assert e.value.code == "no_run"


def test_too_few_gust_files_fails(three, monkeypatch):
    broken = [("VMAX_10M", h) for h in range(100)]
    _install(monkeypatch, FakeDwd(three, {RUN06: 120, RUN00: 180}, _value, broken))
    with pytest.raises(icon_dwd.IconError) as e:
        icon_dwd.fetch(three, NOW_DWD, SLOT0)
    assert e.value.code == "incomplete"


def test_deadline_stops_new_requests(three, monkeypatch):
    fake = _install(monkeypatch, FakeDwd(three, {RUN06: 120, RUN00: 180}, _value))
    with pytest.raises(icon_dwd.IconError):
        icon_dwd.fetch(three, NOW_DWD, SLOT0, budget_s=0)
    assert not [u for u in fake.asked if "/U_10M/" in u or "PT009" in u]


def test_decode_checks_time_and_grid(three, monkeypatch):
    body = _grib([1.0, 2.0], RUN06, 9)
    assert list(icon_dwd.decode(body, None, RUN06, 9).values) == pytest.approx([1, 2], abs=1e-3)
    for run, lead in ((RUN00, 9), (RUN06, 12)):
        with pytest.raises(icon_dwd.IconError) as e:
            icon_dwd.decode(body, None, run, lead)
        assert e.value.code == "bad_time"
    with pytest.raises(icon_dwd.IconError) as e:
        icon_dwd.decode(b"<html>")
    assert e.value.code == "not_grib"
    with pytest.raises(icon_dwd.IconError) as e:  # 最近的格心太遠
        icon_dwd.nearest_cells(*(icon_dwd.np.array([v]) for v in (0.0, 0.0)), [(25.0, 121.0)])
    assert e.value.code == "bad_grid"


def test_url_keeps_the_encoded_colon():
    url = icon_dwd.file_url("U_10M", RUN06, 9)
    assert requests.Request("GET", url).prepare().url == url
    assert url.endswith("/U_10M/r/2026-12-25T06%3A00/s/PT009H00M.grib2")


# ---- build：契約、投票、沿用 ----


def _use(monkeypatch, mode):
    """換成 `mode` 的模式清單與環境變數（`MODELS` 是載入時決定的）。"""
    monkeypatch.setenv("OPENMETEO_MODE", mode)
    models = config.models_for(mode)
    monkeypatch.setattr(assess, "MODELS", models)
    monkeypatch.setattr(build, "MODELS", models)


def _icon(airports, gust=60.0):
    t0 = utc(2026, 10, 18, 0)
    hours = [
        openmeteo.OmHour(t0 + timedelta(hours=3 * i), 20.0, 90.0, gust, 1.0, 0.0, None, None)
        for i in range(1, 50)
    ]
    return icon_dwd.IconData(t0, {a.icao: hours for a in airports}, None, 1000, 152)


def _never(*a, **k):
    raise AssertionError("不可以連 Open-Meteo")


def _latest(ws):
    return json.loads((ws / "public" / "latest.json").read_text("utf-8"))


def _shape(v):
    return "null" if v is None else type(v).__name__


def test_direct_build(workspace, monkeypatch, airports):  # noqa: F811
    _use(monkeypatch, "direct")
    _fail_all_but(monkeypatch, openmeteo=_never)
    monkeypatch.setattr(build.icon_dwd, "fetch", lambda *a, **k: _icon(airports))
    assert build.main([]) == 0
    out = _latest(workspace)
    assert out["sources"]["openmeteo"] == {"ok": False, "error": "disabled", "seconds": 0.0}
    src = out["sources"]["icon"]
    assert src["ok"] and (src["bytes"], src["files"]) == (1000, 152)
    assert src["attribution"] == icon_dwd.ATTRIBUTION
    # `runs` 的鍵不少：拿掉的模式是 null
    assert out["runs"]["icon"] == "2026-10-18T00:00:00Z"
    assert all(out["runs"][m] is None for m in ("jma", "wn2-ens", "gem", "arpege", "cma"))
    assert [m["id"] for m in out["models"]] == [m.id for m in config.models_for("direct")]
    model = _airport(out, "VHHH")["slots"][0]["model"]
    e = next(x for x in model["models"] if x["id"] == "icon")
    assert e["gustKt"] == 60.0 and e["level"] == "high" and e["run"] == out["runs"]["icon"]
    assert model["vote"]["total"] == 1 and model["level"] == "high"
    line = next(x for x in _timing_lines(workspace) if x["source"] == "icon")
    assert line["ok"] and line["files"] == 152
    # 3 小時格照原生算
    page = json.loads((workspace / "public" / "airports" / "hkg.json").read_text("utf-8"))
    e3 = next(x for x in page["slots3h"][0]["model"]["models"] if x["id"] == "icon")
    assert e3["sixHourly"] is False


def test_off_build_has_no_open_meteo_models(workspace, monkeypatch):  # noqa: F811
    _use(monkeypatch, "off")
    _fail_all_but(monkeypatch, openmeteo=_never)
    monkeypatch.setattr(build.icon_dwd, "fetch", _never)
    assert build.main([]) == 0
    out = _latest(workspace)
    assert "icon" not in out["sources"] and "icon" in out["runs"]
    assert not {m["id"] for m in out["models"]} & set(config.OPENMETEO_MODELS)
    assert "reusedFrom" not in out["sources"]["openmeteo"]


def test_default_build_has_no_icon_source(workspace, monkeypatch):  # noqa: F811
    _fail_all_but(monkeypatch)
    monkeypatch.setattr(build.icon_dwd, "fetch", _never)
    assert build.main([]) == 0
    out = _latest(workspace)
    assert "icon" not in out["sources"]
    assert out["sources"]["openmeteo"]["error"] == "timeout"


def _with_icon(at="2026-10-18T02:10:00Z"):
    doc = _prev(at, {"icon": "2026-10-18T00:00:00Z"})
    doc["airports"][0]["slots"][0]["model"]["models"] = [_entry("icon", gustKt=55.0, windKt=30.0)]
    return doc


def _boom_icon(*a, **k):
    raise icon_dwd.IconError("down", "no_run")


def test_direct_failure_reuses_dwd_run(workspace, monkeypatch):  # noqa: F811
    _use(monkeypatch, "direct")
    _write_hist(workspace, _with_icon(), {"icon": True})
    _fail_all_but(monkeypatch, openmeteo=_never)
    monkeypatch.setattr(build.icon_dwd, "fetch", _boom_icon)
    assert build.main([]) == 0
    out = _latest(workspace)
    src = out["sources"]["icon"]
    assert (src["ok"], src["error"]) == (False, "no_run")
    assert src["reusedFrom"] == "2026-10-18T02:10:00Z"
    e = next(x for x in _airport(out, "VHHH")["slots"][0]["model"]["models"] if x["id"] == "icon")
    assert e["gustKt"] == 55.0 and e["level"] == "high"


def test_direct_failure_never_reuses_open_meteo_icon(workspace, monkeypatch):  # noqa: F811
    """剛切換、上一份的 ICON 還是經 Open-Meteo 的：不沿用。"""
    _use(monkeypatch, "direct")
    prev = _with_icon()
    prev["sources"] = {"openmeteo": {"ok": True}}
    _write_prev(workspace, prev)
    _fail_all_but(monkeypatch, openmeteo=_never)
    monkeypatch.setattr(build.icon_dwd, "fetch", _boom_icon)
    assert build.main([]) == 0
    out = _latest(workspace)
    assert "reusedFrom" not in out["sources"]["icon"] and out["runs"]["icon"] is None


@pytest.mark.parametrize(
    ("mode", "total", "medium_total"), [("openmeteo", 9, 7), ("direct", 7, 6), ("off", 6, 5)]
)
def test_vote_denominators(monkeypatch, mode, total, medium_total):
    """`docs/surveys/2026-12-26-openmeteo-exit.md` 的分母表（有 WN3 的機場；日韓各少 1）。"""
    _use(monkeypatch, mode)
    rows = [
        {"id": m.id, "levels": {**dict.fromkeys(("rain", "snow", "fog")), "wind": "low"}}
        for m in config.models_for(mode)
    ]
    _, v = assess.model_vote(rows)
    assert (v["total"], v["mediumTotal"]) == (total, medium_total)


# ---- 遠期關注、事件回補 ----


def test_longrange_skips_wn2(monkeypatch, tmp_path, airports):
    monkeypatch.setenv("OPENMETEO_MODE", "direct")
    monkeypatch.setattr(longrange.openmeteo, "fetch_longrange", _never)
    called = []

    def fake_call(name, fn, extra, sources):
        called.append(name)
        sources[name] = {"ok": name == "gefs"}
        return object() if name == "gefs" else None

    monkeypatch.setattr(longrange, "_call", fake_call)
    doc = longrange.run(NOW, tmp_path, airports[:1], tmp_path)
    assert called == ["ifsEns", "gefs"]
    assert doc["sources"]["wn2Ens"]["error"] == "disabled"
    assert all(w["wn2Ens"] is None for w in doc["airports"][airports[0].icao])


def test_backfill_openmeteo_refuses(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("OPENMETEO_MODE", "off")
    monkeypatch.setattr(events, "backfill_openmeteo", _never)
    args = ["backfill-openmeteo", "--archive", str(tmp_path)]
    args += ["--events", str(ROOT / "events.json"), "--airports", str(ROOT / "airports.json")]
    assert events.main(args) == 1
    assert "不連 Open-Meteo" in capsys.readouterr().err


def test_probe_cli_compares(monkeypatch, tmp_path, airports, capsys):
    """切換前的試抓：印下載量與秒數，和一份經 Open-Meteo 的 `latest.json` 比。"""
    slot0 = utc(2026, 10, 18, 0)
    asked = []
    data = _icon(airports, 40.0)
    monkeypatch.setattr(icon_dwd, "fetch", lambda a, at, s, **k: asked.append((at, s)) or data)
    entry = {"id": "icon", "gustKt": 42.0, "rain6hMm": 2.0}
    slot = {"from": "2026-10-18T00:00:00Z", "model": {"models": [entry]}}
    runs = {"icon": icon_dwd.iso(data.run)}
    doc = {"runs": runs, "airports": [{"icao": "RCTP", "slots": [slot]}]}
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(doc), "utf-8")
    argv = ["--airports", str(ROOT / "airports.json"), "--latest", str(path)]
    assert icon_dwd.main(argv, clock=lambda: slot0) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["files"] == 152 and out["compare"]["slots"] == 1
    assert out["compare"]["gustDiffMedianKt"] == -2.0
    # HD68：抓那份 latest.json 用的同一報，時段照現在
    assert asked == [(data.run, slot0)] and out["compare"]["sameRun"] is True


TRIAL = ROOT / ".github" / "workflows" / "dwd-trial.yml"


def test_trial_workflow_is_read_only():
    """HD68：只讀、沒有 secrets／environment／變數，不寫回、不上傳。HD69：每天一次與手動。"""
    text = TRIAL.read_text("utf-8")
    body = "\n".join(x for x in text.splitlines() if not x.lstrip().startswith("#"))
    doc = yaml.safe_load(text)
    assert set(doc[True]) == {"schedule", "workflow_dispatch"}
    assert doc["permissions"] == {"contents": "read"}
    assert "environment" not in doc["jobs"]["trial"] and "permissions" not in doc["jobs"]["trial"]
    for word in ("secrets.", "vars.", "OPENMETEO_MODE", "artifact", "git push", "write"):
        assert word not in body


def test_trial_schedule_avoids_builds():
    """一天一次，不和 build 的四個時間同一個小時。"""
    (cron,) = (x["cron"] for x in yaml.safe_load(TRIAL.read_text("utf-8"))[True]["schedule"])
    build_yml = yaml.safe_load((TRIAL.parent / "build.yml").read_text("utf-8"))
    minute, hour, *rest = cron.split()
    assert rest == ["*"] * 3
    at = int(hour) * 60 + int(minute)
    for x in build_yml[True]["schedule"]:
        m, h = map(int, x["cron"].split()[:2])
        assert min((at - h * 60 - m) % 1440, (h * 60 + m - at) % 1440) >= 30


@pytest.mark.parametrize(
    ("event", "today", "run"),
    [
        ("schedule", "2027-01-13", "yes"),
        ("schedule", "2027-01-14", "no"),
        ("schedule", "2027-11-01", "no"),
        ("workflow_dispatch", "2027-01-14", "yes"),
    ],
)
def test_trial_stops_itself(tmp_path, event, today, run):
    """排程的跑到 2027-01-13 為止，手動的不受限；後面每一步都看這個結果。"""
    doc = yaml.safe_load(TRIAL.read_text("utf-8"))
    gate, *steps = doc["jobs"]["trial"]["steps"]
    assert all(s["if"] == "steps.gate.outputs.run == 'yes'" for s in steps)
    out = tmp_path / "out"
    env = {"GITHUB_EVENT_NAME": event, "GITHUB_OUTPUT": str(out), "PATH": "/usr/bin:/bin"}
    script = f"date() {{ echo {today}; }}\n{gate['run']}"
    subprocess.run(["bash", "-e", "-c", script], env=env | doc["env"], check=True)
    assert out.read_text() == f"run={run}\n"
