"""CX40：只用假的 HTTP 回應，檢查所有端點與公開紀錄。"""

import json
import logging
import traceback

import pytest
import requests
from conftest import load_json, utc
from test_http_get import response

from hongthai.sources import http_get
from hongthai.sources import openmeteo as om
from hongthai.sources import openmeteo_backfill as backfill


@pytest.mark.parametrize(
    ("url", "setting"),
    [
        (om.FORECAST_URL, "FORECAST"),
        (om.META_URLS["gem"], "FORECAST"),
        (om.ENSEMBLE_URL, "ENSEMBLE"),
        (om.META_URLS["wn2-ens"], "ENSEMBLE"),
        (backfill.PREVIOUS_RUNS_URL, "PREVIOUS_RUNS"),
    ],
)
def test_base_url(monkeypatch, url, setting):
    name = f"OPENMETEO_{setting}_BASE_URL"
    params: dict[str, object] = {"models": "test"}
    monkeypatch.setenv(name, " ")
    monkeypatch.setenv("OPENMETEO_API_KEY", " ")
    assert om.configured_request(url, params) == (url, params)
    monkeypatch.setenv(name, " https://example.test/ ")
    target, query = om.configured_request(url, params)
    assert target == "https://example.test/" + url.split("/", 3)[3]
    assert query == params
    monkeypatch.setenv("OPENMETEO_API_KEY", "test-value")
    with pytest.raises(om.OpenMeteoError, match=name):
        om.configured_request(url, params)
    monkeypatch.setenv(name, "https://customer-" + url.split("/")[2])
    target, query = om.configured_request(url, params)
    assert target == url.replace("https://", "https://customer-")
    assert query == {"models": "test", "apikey": "test-value"}
    assert "apikey" not in params


@pytest.mark.parametrize(
    "base", ["http://example.test", "https://customer-api.open-meteo.com", "https://a?b=c"]
)
def test_invalid_settings(monkeypatch, base):
    monkeypatch.setenv("OPENMETEO_FORECAST_BASE_URL", base)
    with pytest.raises(om.OpenMeteoError) as exc:
        om.configured_request(om.FORECAST_URL)
    assert exc.value.code == "configuration"


def test_customer_requests(monkeypatch, airports, caplog):
    caplog.set_level(logging.INFO, logger="hongthai")
    value = "test-only-marker"
    monkeypatch.setenv("OPENMETEO_API_KEY", value)
    asked = []
    docs = {
        om.FORECAST_URL: load_json("openmeteo_forecast_3.json"),
        om.ENSEMBLE_URL: load_json("openmeteo_ensemble_3x8.json"),
        backfill.PREVIOUS_RUNS_URL: load_json("openmeteo_previous_runs_2.json"),
    }

    def get(self, url, *, params, allow_redirects, **kwargs):
        assert not allow_redirects and params["apikey"] == value
        assert url.startswith("https://customer-")
        original = url.replace("https://customer-", "https://")
        asked.append(original)
        doc = docs.get(original, {"last_run_initialisation_time": 1792476000})
        r = response(json.dumps(doc).encode())
        r.url = f"{url}?apikey={value}"
        r.headers["X-RateLimit-Echo"] = value
        return r

    monkeypatch.setattr(requests.Session, "get", get)
    points = [a for a in airports if a.icao in ("RCTP", "ROIG", "RJCC")]
    start, end = utc(2026, 10, 21), utc(2026, 10, 21, 12)
    data = om.fetch(points)
    assert data.ok and all(data.runs.values())
    assert om.fetch_longrange(points, start.date(), end.date()).run
    with requests.Session() as session:
        result = backfill.fetch_model("gem", points[:2], start, end, end, session)
    assert result.rows and not result.error
    assert asked == [
        om.FORECAST_URL,
        om.ENSEMBLE_URL,
        *om.META_URLS.values(),
        om.ENSEMBLE_URL,
        om.META_URLS["wn2-ens"],
        backfill.PREVIOUS_RUNS_URL,
    ]
    assert value not in caplog.text + json.dumps([data.raw, data.attempts])


@pytest.mark.parametrize("status", [302, 403, 429, 200])
def test_no_key_in_errors(monkeypatch, caplog, status):
    value = "test-only-marker"
    monkeypatch.setenv("OPENMETEO_API_KEY", value)
    url, params = om.configured_request(om.FORECAST_URL)
    r = response(json.dumps({"reason": f"Daily limit {value}"}).encode(), status)
    r.url = f"{url}?apikey={value}"
    r.headers["Retry-After"] = "45"
    monkeypatch.setattr(requests, "get", lambda *a, **kw: r)
    with pytest.raises(om.OpenMeteoError) as exc:
        http_get(
            url,
            params=params,
            error=om.OpenMeteoError,
            retries=1,
            max_bytes=1 if status == 200 else 1024,
        )
    err = exc.value
    assert err.code == ("too_large" if status == 200 else f"http_{status}")
    if status == 429:
        rec = om._attempt("forecast", 1, 1, status, err.headers, err.body, err.code)
        assert rec["reason"] == "daily" and rec["retryAfter"] == 45
        assert value not in str(rec)
    assert value not in caplog.text + "".join(traceback.format_exception(err)) + backfill._reason(
        err
    )


def test_echo_cannot_enter_archive(monkeypatch):
    monkeypatch.setenv("OPENMETEO_API_KEY", "test/marker")
    url, params = om.configured_request(om.ENSEMBLE_URL)
    monkeypatch.setattr(requests, "get", lambda *a, **kw: response(b'{"echo":"test%2Fmarker"}'))
    with pytest.raises(om.OpenMeteoError) as exc:
        http_get(url, params=params, error=om.OpenMeteoError, retries=1)
    assert exc.value.code == "sensitive_response"
