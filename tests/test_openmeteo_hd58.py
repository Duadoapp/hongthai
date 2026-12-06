"""HD58：Open-Meteo 回 429 時的診斷、依 `reason` 決定重試、預報與系集各自成功、失敗的那一半
沿用上一報。

等待一律換成假的（`Throttle(sleep=…)`、`_Clock`），不真的睡。"""

from __future__ import annotations

import json

import pytest
from conftest import load_json
from test_build import (  # noqa: F401
    NOW,
    _airport,
    _entry,
    _fail_all_but,
    _prev,
    _timing_lines,
    _write_hist,
    _write_prev,
    sample_inputs,
    sample_openmeteo,
    workspace,
)
from test_http_get import URL, response
from test_sources_openmeteo import ICAOS, _airports, _Clock, _Resp

from hongthai import budget, build
from hongthai.sources import http_get, openmeteo

DAILY = '{"reason":"Daily API request limit exceeded. Please try again tomorrow.","error":true}'
MINUTELY = (
    '{"reason":"Minutely API request limit exceeded. Please try again in one minute.","error":true}'
)


def _429(url: str, body: str = DAILY, headers: dict | None = None) -> openmeteo.OpenMeteoError:
    e = openmeteo.OpenMeteoError(f"{url}: HTTP 429", "http_429")
    e.status, e.body, e.headers = 429, body, headers or {"Content-Type": "application/json"}
    return e


def _docs():
    return {
        openmeteo.FORECAST_URL: load_json("openmeteo_forecast_3.json"),
        openmeteo.ENSEMBLE_URL: load_json("openmeteo_ensemble_3x8.json"),
    }


def _fake_get(fails: dict[str, list[Exception]], asked: list[str]):
    """`fails[url]` 依序丟完才回正常的資料；metadata 一律回同一個起報時間。"""
    docs = _docs()

    def get(url, **kw):
        asked.append(url)
        if url in docs:
            if fails.get(url):
                raise fails[url].pop(0)
            return _Resp(docs[url], 1000)
        return _Resp({"last_run_initialisation_time": 1792476000})

    return get


@pytest.fixture
def ws(workspace):  # noqa: F811
    return workspace


# ---- 1. 診斷 ----


@pytest.mark.parametrize(
    ("reason", "code"),
    [
        ("Daily API request limit exceeded. Please try again tomorrow.", "daily"),
        ("Hourly API request limit exceeded. Please try again in the next hour.", "hourly"),
        ("Minutely API request limit exceeded. Please try again in one minute.", "minutely"),
        ("Monthly API request limit exceeded. Please try again next month.", "monthly"),
        ("Too many concurrent requests", "concurrent"),
        ("Something else", "unknown"),
        (None, "unknown"),
    ],
)
def test_limit_code(reason, code):
    assert openmeteo.limit_code(reason) == code


def test_http_get_keeps_error_body_and_headers(monkeypatch):
    """HTTP 錯誤時例外帶狀態碼、回應內容（前 `ERROR_BODY_BYTES` bytes）與標頭。"""
    r = response(DAILY.encode(), status=429)
    r.headers["X-RateLimit-Remaining"] = "0"
    monkeypatch.setattr("hongthai.sources.requests.get", lambda url, **kw: r)
    with pytest.raises(openmeteo.OpenMeteoError) as e:
        http_get(URL, retries=1, error=openmeteo.OpenMeteoError)
    assert (e.value.code, e.value.status, e.value.body) == ("http_429", 429, DAILY)
    assert e.value.headers["X-RateLimit-Remaining"] == "0"
    big = response(b"x" * 2000, status=500)
    monkeypatch.setattr("hongthai.sources.requests.get", lambda url, **kw: big)
    with pytest.raises(openmeteo.OpenMeteoError) as e:
        http_get(URL, retries=1, error=openmeteo.OpenMeteoError)
    assert len(e.value.body) == 500


def test_attempts_record_codes_not_raw_text(monkeypatch, airports, caplog):
    """每次嘗試一筆：公開的紀錄只有代碼與額度標頭，原文只在 log。"""
    caplog.set_level("INFO", logger="hongthai")
    headers = {
        "Content-Type": "application/json",
        "X-RateLimit-Limit": "10000",
        "X-RateLimit-Remaining": "0",
        "Retry-After": "3600",
    }
    asked: list[str] = []
    fails = {openmeteo.FORECAST_URL: [_429(openmeteo.FORECAST_URL, DAILY, headers)]}
    monkeypatch.setattr(openmeteo, "http_get", _fake_get(fails, asked))
    data = openmeteo.fetch(_airports(airports), openmeteo.Throttle(sleep=lambda s: None))
    assert data.attempts[0] == {
        "endpoint": "forecast",
        "try": 1,
        "weight": openmeteo.forecast_calls(3),
        "status": 429,
        "error": "http_429",
        "reason": "daily",
        "retryAfter": 3600.0,
        "rateLimit": {
            "X-RateLimit-Limit": "10000",
            "X-RateLimit-Remaining": "0",
            "Retry-After": "3600",
        },
    }
    assert data.attempts[1] == {
        "endpoint": "ensemble",
        "try": 1,
        "weight": openmeteo.ensemble_calls(3),
        "status": 200,
        "error": None,
        "reason": None,
        "retryAfter": None,
    }
    assert data.limit == "daily"
    assert "Daily API request limit exceeded" not in json.dumps(data.attempts)
    assert "Daily API request limit exceeded" in caplog.text  # 原文在 Actions 日誌
    assert "Open-Meteo 預報 第 1 次：加權 10.5、HTTP 429" in caplog.text


def test_attempts_noted_in_budget_context(monkeypatch, airports):
    """`attempts`、`limit` 也記進 `budget` 的 notes（`build.Timing` 從那裡拿，逾時也有）。"""
    fails = {u: [_429(u)] for u in (openmeteo.FORECAST_URL, openmeteo.ENSEMBLE_URL)}
    monkeypatch.setattr(openmeteo, "http_get", _fake_get(fails, []))
    out = budget.run("openmeteo", lambda: openmeteo.fetch(_airports(airports)), 5)
    assert isinstance(out.error, openmeteo.OpenMeteoError) and out.error.code == "http_429"
    assert out.error.fields == {"parts": {"forecast": False, "ensemble": False}}
    assert [a["endpoint"] for a in out.context.notes["attempts"]] == ["forecast", "ensemble"]
    assert out.context.notes["limit"] == "daily"


# ---- 2. 依診斷決定重試 ----


def test_daily_429_not_retried(monkeypatch, airports):
    """每日額度：不等、不重試，系集照送（各自成功）。"""
    asked: list[str] = []
    slept: list[float] = []
    fails = {openmeteo.FORECAST_URL: [_429(openmeteo.FORECAST_URL)]}
    monkeypatch.setattr(openmeteo, "http_get", _fake_get(fails, asked))
    data = openmeteo.fetch(_airports(airports), openmeteo.Throttle(sleep=slept.append))
    assert asked[:2] == [openmeteo.FORECAST_URL, openmeteo.ENSEMBLE_URL]
    assert slept == [] and data.waited_s == 0
    assert (data.forecast_error, data.ensemble_error) == ("http_429", None)
    assert data.parts == {"forecast": False, "ensemble": True} and not data.ok


@pytest.mark.parametrize("body", [MINUTELY, '{"reason":"Too many concurrent requests"}', "<html>"])
def test_minutely_429_waits_and_retries(monkeypatch, airports, body):
    """每分鐘、同時連線過多、讀不出 `reason`：等 `RETRY_429_WAIT_S` 再試一次、成功。"""
    asked: list[str] = []
    slept: list[float] = []
    fails = {openmeteo.FORECAST_URL: [_429(openmeteo.FORECAST_URL, body)]}
    monkeypatch.setattr(openmeteo, "http_get", _fake_get(fails, asked))
    data = openmeteo.fetch(_airports(airports), openmeteo.Throttle(sleep=slept.append))
    assert asked[:3] == [openmeteo.FORECAST_URL] * 2 + [openmeteo.ENSEMBLE_URL]
    assert slept == [openmeteo.RETRY_429_WAIT_S] and data.ok
    assert [(a["try"], a["status"]) for a in data.attempts[:2]] == [(1, 429), (2, 200)]
    assert list(data.hourly["icon"]) == ICAOS


def test_retry_after_used_when_it_fits(monkeypatch, airports):
    asked: list[str] = []
    slept: list[float] = []
    err = _429(openmeteo.FORECAST_URL, MINUTELY, {"Retry-After": "20"})
    monkeypatch.setattr(openmeteo, "http_get", _fake_get({openmeteo.FORECAST_URL: [err]}, asked))
    data = openmeteo.fetch(
        _airports(airports), openmeteo.Throttle(sleep=slept.append), budget_s=150
    )
    assert slept == [20.0] and data.ok and data.attempts[0]["retryAfter"] == 20.0


def test_retry_after_over_budget_gives_up(monkeypatch, airports):
    """`Retry-After` 超過來源剩下的預算：放棄（不重試、不改等 62 秒），系集照送。"""
    asked: list[str] = []
    slept: list[float] = []
    err = _429(openmeteo.FORECAST_URL, MINUTELY, {"Retry-After": "200"})
    monkeypatch.setattr(openmeteo, "http_get", _fake_get({openmeteo.FORECAST_URL: [err]}, asked))
    data = openmeteo.fetch(
        _airports(airports), openmeteo.Throttle(sleep=slept.append), budget_s=150
    )
    assert slept == [] and asked[:2] == [openmeteo.FORECAST_URL, openmeteo.ENSEMBLE_URL]
    assert (data.forecast_error, data.ensemble_error) == ("http_429", None)
    # 沒有 `Retry-After`、但 62 秒等完也超過預算：一樣不重試
    asked.clear()
    err = _429(openmeteo.FORECAST_URL, MINUTELY)
    monkeypatch.setattr(openmeteo, "http_get", _fake_get({openmeteo.FORECAST_URL: [err]}, asked))
    data = openmeteo.fetch(_airports(airports), openmeteo.Throttle(sleep=slept.append), budget_s=60)
    assert slept == [] and data.forecast_error == "http_429"


def test_retry_registered_in_throttle(monkeypatch, airports):
    """重試送出的時間登記進 `Throttle`：重試的預報＋系集超過每分鐘上限時，系集等到重試滿一分鐘。
    （#202 沒登記時，系集會在重試後馬上送。）"""
    clock = _Clock()
    throttle = openmeteo.Throttle(limit=25, clock=clock, sleep=clock.sleep)  # 10.5＋19.2 > 25
    fails = {openmeteo.FORECAST_URL: [_429(openmeteo.FORECAST_URL, MINUTELY)]}
    monkeypatch.setattr(openmeteo, "http_get", _fake_get(fails, []))
    data = openmeteo.fetch(_airports(airports), throttle)
    assert data.ok
    # 第一次 1000、等 62 秒重試（1062，登記）、系集等到 1062＋62 才送
    assert clock.slept == [openmeteo.RETRY_429_WAIT_S, openmeteo.MINUTE_WINDOW_S]
    # 系集等完時重試那筆剛滿一分鐘、清掉了，只剩系集自己（1124 送出）
    assert throttle.sent == [(1124.0, openmeteo.ensemble_calls(3))]
    assert data.waited_s == 124.0


def test_only_one_retry_per_fetch(monkeypatch, airports):
    """預報用掉重試之後，系集再 429（每分鐘）就不重試，系集那一半失敗、預報照用。"""
    asked: list[str] = []
    slept: list[float] = []
    fails = {
        openmeteo.FORECAST_URL: [_429(openmeteo.FORECAST_URL, MINUTELY)],
        openmeteo.ENSEMBLE_URL: [_429(openmeteo.ENSEMBLE_URL, MINUTELY)],
    }
    monkeypatch.setattr(openmeteo, "http_get", _fake_get(fails, asked))
    data = openmeteo.fetch(_airports(airports), openmeteo.Throttle(sleep=slept.append))
    assert slept == [openmeteo.RETRY_429_WAIT_S]
    assert (data.forecast_error, data.ensemble_error) == (None, "http_429")
    assert data.runs["wn2-ens"] is None and data.runs["icon"] is not None
    assert openmeteo.META_URLS["wn2-ens"] not in asked  # 失敗的那一半不問 metadata
    assert data.calls == openmeteo.forecast_calls(3)  # 只算成功的那一半


def test_ensemble_skipped_when_throttle_wait_exceeds_budget(monkeypatch, airports):
    """系集要等每分鐘上限、等完會超過預算：不送（`budget`），預報照用，不被預算整個砍掉。"""
    asked: list[str] = []
    monkeypatch.setattr(openmeteo, "http_get", _fake_get({}, asked))
    throttle = openmeteo.Throttle(limit=20, sleep=lambda s: None)  # 10.5＋19.2 > 20，要等 62 秒
    data = openmeteo.fetch(_airports(airports), throttle, budget_s=30)
    assert openmeteo.ENSEMBLE_URL not in asked
    assert (data.forecast_error, data.ensemble_error) == (None, "budget")


def test_throttle_pause_matches_wait():
    clock = _Clock()
    th = openmeteo.Throttle(clock=clock, sleep=clock.sleep)
    th.wait(220.5)
    clock.t += 3
    assert th.pause(100) == 0 and th.pause(403.2) == 59.0
    th.wait(403.2)
    assert clock.slept == [59.0]


# ---- 3、4. build：各自成功、失敗的那一半沿用上一報 ----

PREV_AT = "2026-10-18T02:10:00Z"
ICON_RUN, JMA_RUN, WN2_RUN = "2026-10-18T00:00:00Z", "2026-10-17T18:00:00Z", "2026-10-17T12:00:00Z"


def _om_prev(runs: dict, parts: dict | None = None) -> dict:
    """上一報：VHHH 第一格有 ICON 陣風 60 節（高）、JMA 平均風 30 節、WN2 成員比例 0.9（投高）；
    其他機場沒有（新機場、沒有上一報的時段）。"""
    prev = _prev(PREV_AT, {"ecmwf": None, "ecmwfEns": None, "gfs": None, **runs})
    prev["airports"] = prev["airports"][:1]
    prev["airports"][0]["slots"][0]["model"]["models"] = [
        _entry("icon", ICON_RUN, gustKt=60.0, windKt=45.0, crosswindKt=20.0, rain6hMm=1.0),
        {**_entry("jma", JMA_RUN, gustKt=42.0, gustEstimated=True), "windKt": 30.0},
        {**_entry("wn2-ens", WN2_RUN, gustKt=54.6), "windKt": 39.0, "p49Kt": 0.9},
    ]
    prev["sources"] = {"openmeteo": {"ok": parts is None, **({"parts": parts} if parts else {})}}
    return prev


def _write_om_hist(ws, prev):
    stamp = prev["generatedAt"].replace("-", "").replace(":", "")[:13] + "Z"
    path = ws / "data" / "history" / f"{stamp}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prev), "utf-8")


def _partial(airports, failed: str):
    om = sample_openmeteo(airports)
    if failed == "ensemble":
        om.ensemble, om.ensemble_error, om.runs["wn2-ens"] = {}, "http_429", None
        om.raw["ensemble"] = None
    else:
        om.hourly = {mid: {} for mid in openmeteo.FORECAST_MODELS}
        om.forecast_error, om.runs["icon"], om.runs["jma"] = "http_429", None, None
        om.raw["forecast"] = None
    return om


def _run(ws, monkeypatch, airports, om):
    _, gf, *_ = sample_inputs(airports)
    _fail_all_but(monkeypatch, gfs=lambda *a, **k: gf, openmeteo=lambda *a, **k: om)
    assert build.main([]) == 0
    return json.loads((ws / "public" / "latest.json").read_text("utf-8"))


def _models(out, icao="VHHH", i=0):
    s = _airport(out, icao)["slots"][i]["model"]
    return {e["id"]: e for e in s["models"]}, s["vote"]


def test_ensemble_429_reuses_wn2_only(ws, monkeypatch, airports):
    """預報成功＋系集 429：ICON、JMA（和旁觀）照這一報的票，只有 WN2 沿用上一報（`p49Kt` 0.9 →
    投高、`run` 是上一報的）；`ok` 照實是 false。"""
    prev = _om_prev({"icon": ICON_RUN, "jma": JMA_RUN, "wn2-ens": WN2_RUN})
    _write_om_hist(ws, prev)
    _write_prev(ws, prev)
    out = _run(ws, monkeypatch, airports, _partial(airports, "ensemble"))
    src = out["sources"]["openmeteo"]
    assert (src["ok"], src["error"]) == (False, "http_429")
    assert src["parts"] == {"forecast": True, "ensemble": False}
    assert src["reusedFrom"] == PREV_AT and src["reusedParts"] == {"ensemble": PREV_AT}
    assert src["calls"] == 397.8  # 假的 fetch 給的
    assert (out["runs"]["icon"], out["runs"]["wn2-ens"]) == ("2026-10-18T00:00:00Z", WN2_RUN)
    by, vote = _models(out)
    assert by["icon"]["gustKt"] == 20.0 and by["icon"]["levels"]["wind"] == "low"  # 這一報的
    assert by["jma"]["windKt"] == 15.0
    wn2 = by["wn2-ens"]
    assert (wn2["p49Kt"], wn2["windKt"], wn2["run"]) == (0.9, 39.0, WN2_RUN)
    assert wn2["levels"]["wind"] == "high" and wn2["gustEstimated"] is True
    assert vote["high"] >= 1
    # 對照：系集沒資料時 WN2 不算分母（新機場、上一報沒有的時段照沒資料處理）
    by2, vote2 = _models(out, "RJCC")
    assert by2["wn2-ens"]["level"] is None and by2["wn2-ens"]["p49Kt"] is None
    assert vote["total"] == vote2["total"] + 1
    by3, _ = _models(out, "VHHH", 1)
    assert by3["wn2-ens"]["level"] is None


def test_forecast_429_reuses_forecast_models(ws, monkeypatch, airports):
    """預報 429＋系集成功：ICON、JMA 沿用上一報（陣風 60 → 投高；JMA 平均風 30 × 這一報的 G），
    WN2 是這一報自己的。"""
    prev = _om_prev({"icon": ICON_RUN, "jma": JMA_RUN, "wn2-ens": WN2_RUN})
    _write_om_hist(ws, prev)
    out = _run(ws, monkeypatch, airports, _partial(airports, "forecast"))
    src = out["sources"]["openmeteo"]
    assert (src["ok"], src["error"]) == (False, "http_429")
    assert src["parts"] == {"forecast": False, "ensemble": True}
    assert src["reusedParts"] == {"forecast": PREV_AT}
    assert (out["runs"]["icon"], out["runs"]["jma"]) == (ICON_RUN, JMA_RUN)
    assert out["runs"]["gem"] is None  # 上一報沒有 → 不沿用
    by, vote = _models(out)
    assert (by["icon"]["gustKt"], by["icon"]["run"]) == (60.0, ICON_RUN)
    assert by["icon"]["levels"]["wind"] == "high" and by["icon"]["rain6hMm"] == 1.0
    g = by["jma"]["gustFactor"]
    assert by["jma"]["windKt"] == 30.0 and by["jma"]["gustKt"] == round(30.0 * g, 1)
    assert by["wn2-ens"]["p49Kt"] == 0.5  # 這一報的
    assert by["gem"]["gustKt"] is None
    by2, vote2 = _models(out, "RJCC")  # 上一報沒有這個機場
    assert by2["icon"]["gustKt"] is None and by2["jma"]["gustKt"] is None
    assert vote["total"] == vote2["total"] + 2


def test_partial_previous_counts_for_its_good_half(ws, monkeypatch, airports):
    """上一報自己只有預報成功（`ok` false、`parts.forecast` true）：預報那一半可以從它沿用，系集
    那一半不行（它的 WN2 也是沿用來的）。"""
    prev = _om_prev(
        {"icon": ICON_RUN, "jma": JMA_RUN, "wn2-ens": WN2_RUN},
        parts={"forecast": True, "ensemble": False},
    )
    _write_om_hist(ws, prev)
    assert build.find_reuse_source(ws / "data", "openmeteo.forecast", NOW) == prev
    assert build.find_reuse_source(ws / "data", "openmeteo.ensemble", NOW) is None


def test_expired_previous_not_reused(ws, monkeypatch, airports):
    """上一報的 WN2 起報超過 24 小時：不沿用，照沒資料處理。"""
    prev = _om_prev({"icon": ICON_RUN, "jma": JMA_RUN, "wn2-ens": "2026-10-17T06:00:00Z"})
    _write_om_hist(ws, prev)
    _write_prev(ws, prev)
    out = _run(ws, monkeypatch, airports, _partial(airports, "ensemble"))
    src = out["sources"]["openmeteo"]
    assert "reusedFrom" not in src and "reusedParts" not in src
    assert out["runs"]["wn2-ens"] is None
    by, _ = _models(out)
    assert by["wn2-ens"]["p49Kt"] is None and by["wn2-ens"]["level"] is None


def test_both_failed_reuses_both(ws, monkeypatch, airports):
    """整個逾時（沒有 `parts` 的結果）：兩半都沿用，`parts` 補成兩個 false。"""
    prev = _om_prev({"icon": ICON_RUN, "jma": JMA_RUN, "wn2-ens": WN2_RUN})
    _write_om_hist(ws, prev)
    _, gf, *_ = sample_inputs(airports)
    _fail_all_but(monkeypatch, gfs=lambda *a, **k: gf)
    assert build.main([]) == 0
    out = json.loads((ws / "public" / "latest.json").read_text("utf-8"))
    src = out["sources"]["openmeteo"]
    assert (src["ok"], src["error"]) == (False, "timeout")
    assert src["parts"] == {"forecast": False, "ensemble": False}
    assert src["reusedParts"] == {"forecast": PREV_AT, "ensemble": PREV_AT}
    by, _ = _models(out)
    assert (by["icon"]["gustKt"], by["wn2-ens"]["p49Kt"]) == (60.0, 0.9)


def test_timing_line_has_attempts(ws, monkeypatch, airports):
    """`timing` 的 openmeteo 那行：`parts`、`attempts`、`limit`（只有代碼）。"""
    om = _partial(airports, "ensemble")
    rec = {
        "endpoint": "ensemble",
        "try": 1,
        "weight": 403.2,
        "status": 429,
        "error": "http_429",
        "reason": "daily",
        "retryAfter": None,
    }

    def fetch(*a, **k):
        openmeteo.budget.note(attempts=[rec], limit="daily")
        assert k["budget_s"] == build.BUDGET_S["openmeteo"]
        return om

    _, gf, *_ = sample_inputs(airports)
    _fail_all_but(monkeypatch, gfs=lambda *a, **k: gf, openmeteo=fetch)
    assert build.main([]) == 0
    line = next(r for r in _timing_lines(ws) if r["source"] == "openmeteo")
    assert (line["ok"], line["error"]) == (False, "http_429")
    assert line["parts"] == {"forecast": True, "ensemble": False}
    assert line["attempts"] == [rec] and line["limit"] == "daily"


def test_native_3h_follows_forecast_part():
    """機場頁 3 小時格：預報那一半成功時 ICON 等照 3 小時算（`sources.openmeteo.ok` 是 false
    也一樣）。"""
    status = {"openmeteo": {"ok": False, "parts": {"forecast": True, "ensemble": False}}}
    assert {"icon", "gem", "arpege", "cma"} <= build.native_3h(status)
    status = {"openmeteo": {"ok": False, "parts": {"forecast": False, "ensemble": True}}}
    assert not {"icon", "gem"} & build.native_3h(status)
    assert build.openmeteo_failed({"openmeteo": {"ok": False, "error": "timeout"}}) == [
        "openmeteo.forecast",
        "openmeteo.ensemble",
    ]
    assert build.openmeteo_failed({"openmeteo": {"ok": True}}) == []


def test_runs_untouched_without_previous(ws, monkeypatch, airports):
    """沒有上一報：失敗的那一半照沒資料，不造值。"""
    out = _run(ws, monkeypatch, airports, _partial(airports, "ensemble"))
    assert "reusedFrom" not in out["sources"]["openmeteo"]
    by, _ = _models(out)
    assert by["wn2-ens"]["p49Kt"] is None and out["runs"]["wn2-ens"] is None


@pytest.mark.parametrize("value", ["inf", "1e999", "nan", "-inf"])
def test_retry_after_not_finite_is_ignored(value):
    assert openmeteo._retry_after({"Retry-After": value}) is None


def test_retry_after_seconds():
    assert openmeteo._retry_after({"retry-after": "7"}) == 7.0
    assert openmeteo._retry_after({"Retry-After": "-3"}) == 0.0
