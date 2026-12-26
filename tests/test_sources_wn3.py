"""WeatherNext 3（HD15）：來源（BigQuery 假物件、本機 Zarr）、開關、每格的數字、旁觀不投票、
通用的找中心函式、事件檔與補報。全部不連網。"""

from __future__ import annotations

import json
import logging
from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pytest
import xarray as xr
from conftest import mslp_grib, utc
from google.api_core import exceptions as gexc

from hongthai import assess, config, tracks, wn3report
from hongthai.assess import DEFAULT_GUST_FACTOR, GustFactor
from hongthai.config import Event, Thresholds
from hongthai.sources import wn3
from hongthai.units import KT_PER_MS

RUN = utc(2026, 10, 20, 0)
EV = Event("29W", "CHAMPI（薔琵）", date(2026, 10, 19), date(2026, 10, 28), ("RCTP",))


def _airports(airports, *icaos):
    return [a for a in airports if a.icao in icaos]


# ---- 開關 ----


def test_switches_default_and_env():
    assert config.wn3_mode({}) == "vote"  # HD43：投一票、數值不公開
    assert config.wn3_mode({"WN3_MODE": "private"}) == "private"  # HD15b：隱形旁觀
    assert "observe" not in config.WN3_MODES  # HD56：數值公開的模式拿掉了
    assert config.wn3_mode({"WN3_MODE": "report-only"}) == "report-only"
    assert config.wn3_mode({"WN3_MODE": "public"}) == "vote"  # 不認得 → 預設
    assert config.wn3_voting({}) is True  # HD43：預設投
    assert config.wn3_voting({"WN3_VOTING": "0"}) is False
    assert config.wn3_voting({"WN3_VOTING": "yes"}) is True
    m = config.WN3_MODEL
    assert (m.id, m.gust_estimated, m.votes_only_high, m.voting) == ("wn3", True, False, True)
    assert (m.ai, m.values_hidden) == (False, True)  # 不當一般模式給 AI、公開的檔不放數值
    assert set(m.name.values()) == {"Google WeatherNext 3"}
    # 預設 vote：wn3 接在 HD33b 的三個旁觀模式後面
    assert [x.id for x in config.MODELS][-2:] == ["cma", "wn3"]
    # 日本、南韓（沖繩、日本、北海道・東北・北陸（HD52）、韓國四個地區）投票與 AI 都不含 WN3
    assert config.WN3_EXCLUDED_REGIONS == {"okinawa", "japan", "japan-north", "korea"}
    assert not config.wn3_allowed("japan") and config.wn3_allowed("taiwan")
    assert not config.wn3_allowed("japan-north") and not config.wn3_allowed("korea")


def test_latest_run_follows_dissemination_schedule():
    # BigQuery 在起報後 8:10 發布、再留 20 分鐘
    assert wn3.latest_run(utc(2026, 10, 20, 8, 29)) == utc(2026, 10, 19, 18)
    assert wn3.latest_run(utc(2026, 10, 20, 8, 30)) == utc(2026, 10, 20, 0)
    assert wn3.lead_window(RUN, utc(2026, 10, 20, 6), utc(2026, 10, 25, 6)) == (6, 126)
    assert wn3.lead_window(RUN, RUN, RUN + timedelta(hours=120)) == (1, 120)  # 統計從 1 小時起
    assert wn3.mslp_leads(1, 120) == list(range(6, 121, 6))
    assert wn3.mslp_leads(8, 20) == [12, 18]


def test_credentials_missing_or_bad():
    with pytest.raises(wn3.Wn3Error) as e:
        wn3.credentials({})
    assert e.value.code == "no_credentials"
    with pytest.raises(wn3.Wn3Error) as e:
        wn3.credentials({"GOOGLE_SERVICE_ACCOUNT_JSON": "{壞的", "GOOGLE_CLOUD_PROJECT": "p"})
    assert e.value.code == "no_credentials" and "壞的" not in str(e.value)
    assert wn3.table_id("proj", {}) == "proj.weathernext_3.weathernext_3_0_0_0p1deg"
    assert wn3.table_id("proj", {"WN3_BQ_TABLE": "a.b.c"}) == "a.b.c"


# ---- BigQuery ----


def _rec(h, p50=10.0, mean=9.0, p90=15.0, u=-9.0, v=0.0, tp=0.001, t2=300.0):
    return {
        "hours": h,
        "wind_speed_10m_p50": p50,
        "wind_speed_10m_mean": mean,
        "wind_speed_10m_p90": p90,
        "u_component_of_wind_10m_mean": u,
        "v_component_of_wind_10m_mean": v,
        "total_precipitation_1hr_mean": tp,
        "temperature_2m_mean": t2,
    }


def _rows(airports, h0, h1, **kw):
    """每個機場兩個格點：最近的一格（照文件的結構）＋ 0.07° 外的一格（風大一倍，不該被選到）。"""
    rows = []
    for a in airports:
        near = round(a.lat, 1), round(a.lon, 1)
        rows.append(
            {"lat": near[0], "lon": near[1], "forecast": [_rec(h, **kw) for h in range(h0, h1 + 1)]}
        )
        far = [_rec(h, p50=20.0) for h in range(h0, h1 + 1)]
        rows.append({"lat": near[0] + 0.07, "lon": near[1], "forecast": far})
    return rows


class FakeJob:
    def __init__(self, rows=(), processed=None, billed=None, error=None):
        self.rows, self.error = list(rows), error
        self.total_bytes_processed, self.total_bytes_billed = processed, billed

    def result(self, timeout=None):
        if self.error is not None:
            raise self.error
        return iter(self.rows)


class FakeClient:
    """`query(sql, job_config)`：dry run 回估計量；真的查回 `rows_by_run[init]`。"""

    def __init__(self, rows_by_run=None, error=None, estimate=5_000_000_000):
        self.rows_by_run = rows_by_run or {}
        self.error, self.estimate = error, estimate
        self.calls = []

    def query(self, sql, job_config=None):
        params = {p.name: p.value for p in job_config.query_parameters}
        self.calls.append((sql, job_config.dry_run, job_config.maximum_bytes_billed, params))
        if self.error is not None:
            raise self.error
        if job_config.dry_run:
            return FakeJob(processed=self.estimate)
        rows = self.rows_by_run.get(params["init"], [])
        return FakeJob(rows, processed=3_100_000_000, billed=3_100_000_000)


def no_zarr(run):
    raise AssertionError("BigQuery 成功時不該讀 Zarr")


def test_build_sql_filters_partition_points_and_columns(airports):
    sql = wn3.build_sql("p.weathernext_3.weathernext_3_0_0_0p1deg", airports[:2])
    assert "FROM `p.weathernext_3.weathernext_3_0_0_0p1deg` AS t" in sql
    assert "WHERE t.init_time = @init" in sql  # 分割欄位
    assert "f.hours BETWEEN @h0 AND @h1" in sql
    a = airports[0]
    assert f"MULTIPOINT(({a.lon:.4f} {a.lat:.4f}), " in sql and ", 8000)" in sql
    for c in wn3.BQ_FIELDS:
        assert f"f.{c}" in sql
    assert "SELECT *" not in sql and "geography_polygon" not in sql  # 只選要的欄位


def test_fetch_bigquery_parses_document_structure(airports):
    aps = _airports(airports, "RCTP", "VHHH")
    client = FakeClient({RUN: _rows(aps, 6, 126)})
    data = wn3.fetch(
        aps, RUN, utc(2026, 10, 20, 6), utc(2026, 10, 25, 6), client=client, open_stats=no_zarr
    )
    assert (data.via, data.run, data.estimate_bytes, data.bytes_billed) == (
        "bigquery",
        RUN,
        5_000_000_000,
        3_100_000_000,
    )
    dry, real = client.calls
    assert dry[1] is True and not real[1]
    assert real[2] == wn3.BQ_MAX_BYTES == 8_000_000_000  # 超過就被 BigQuery 拒絕、不收錢
    assert real[3] == {"init": RUN, "h0": 6, "h1": 126}
    h = data.points["RCTP"][0]
    assert h.valid == utc(2026, 10, 20, 6) and len(data.points["RCTP"]) == 121
    assert h.wind_kt == round(10 * KT_PER_MS, 2)  # p50；遠的那格（20 m/s）沒被選到
    assert (h.wind_mean_kt, h.wind_p90_kt) == (round(9 * KT_PER_MS, 2), round(15 * KT_PER_MS, 2))
    assert h.wdir == 90.0  # u −9、v 0 → 東風
    assert (h.precip_mm, h.temp2m_c) == (1.0, 26.85)  # m → mm、K → °C


def test_fetch_retries_previous_run_when_not_published(airports):
    aps = _airports(airports, "RCTP")
    prev = RUN - timedelta(hours=6)
    client = FakeClient({prev: _rows(aps, 12, 132)})
    data = wn3.fetch(
        aps,
        RUN,
        utc(2026, 10, 20, 6),
        utc(2026, 10, 25, 6),
        retry_previous=True,
        client=client,
        open_stats=no_zarr,
    )
    assert data.run == prev and data.via == "bigquery"
    assert [c[3]["init"] for c in client.calls if not c[1]] == [RUN, prev]


def test_not_approved_403_is_ok_false_not_crash(airports):
    """核准前：BigQuery 403、GCS 也 403 → `Wn3Error("http_403")`（build 記 `ok: false`）。"""
    client = FakeClient(error=gexc.Forbidden("Access Denied: Table p:weathernext_3"))

    def zarr_403(run):
        raise wn3.Wn3Error("GCS 403", "http_403")

    with pytest.raises(wn3.Wn3Error) as e:
        wn3.fetch(
            airports, RUN, RUN, RUN + timedelta(hours=120), client=client, open_stats=zarr_403
        )
    assert e.value.code == "http_403"
    assert e.value.fields == {"bqError": "http_403", "zarrError": "http_403"}


def test_bytes_limit_code():
    err = gexc.BadRequest(
        "Query exceeded limit for bytes billed: 8000000000. bytesBilledLimitExceeded"
    )
    assert wn3._bq_code(err) == "bq_bytes_limit"
    assert wn3._bq_code(gexc.NotFound("Not found: Dataset")) == "http_404"


# ---- Zarr（本機造一個同結構的小網格）----


def stats_dataset(tmp_path, leads=range(1, 127), low=(16.0, 135.0), rain=None):
    """同統計 Zarr 的維度與變數名：`lead_time`（timedelta）、`lat_0p1`、`lon_0p1`（0–360）；
    風 p50 ＝ 10 m/s（RCTP 那格 12）、海平面氣壓 1010 hPa 加一個低壓（每小時往西 0.1°）。
    `rain`（HD49）：給了才有 `total_precipitation_1hr_mean`（m）——RCTP 那格每小時 `rain`、
    其他 0。"""
    lats = np.round(np.arange(10.0, 30.01, 0.1), 1)
    lons = np.round(np.arange(115.0, 140.01, 0.1), 1)
    lt = np.array([np.timedelta64(h, "h") for h in leads]).astype("timedelta64[ns]")
    shape = (len(lt), len(lats), len(lons))
    p50 = np.full(shape, 10.0, dtype="float32")
    i, j = int(np.abs(lats - 25.1).argmin()), int(np.abs(lons - 121.2).argmin())
    p50[:, i, j] = 12.0
    msl = np.full(shape, 101000.0, dtype="float32")
    for k, h in enumerate(leads):
        la, lo = low[0], low[1] - 0.1 * h
        msl[k] -= (
            4000 * np.exp(-((lats[:, None] - la) ** 2 + (lons[None, :] - lo) ** 2) / 2)
        ).astype("float32")
    dims = ("lead_time", "lat_0p1", "lon_0p1")
    data_vars = {
        "wind_speed_10m_p50": (dims, p50),
        "wind_speed_10m_mean": (dims, p50 - 1),
        "wind_speed_10m_p90": (dims, p50 + 5),
        "u_component_of_wind_10m_mean": (dims, np.full(shape, 0.0, "float32")),
        "v_component_of_wind_10m_mean": (dims, np.full(shape, -9.0, "float32")),
        "mean_sea_level_pressure_mean": (dims, msl),
    }
    if rain is not None:
        tp = np.zeros(shape, dtype="float32")
        tp[:, i, j] = rain
        data_vars[wn3.ZARR_RAIN_VAR] = (dims, tp)
    ds = xr.Dataset(data_vars, coords={"lead_time": lt, "lat_0p1": lats, "lon_0p1": lons})
    path = tmp_path / "predictions.zarr"
    ds.to_zarr(
        path,
        zarr_format=3,
        consolidated=False,
        encoding={v: {"chunks": (1, len(lats), len(lons))} for v in ds},
    )
    return xr.open_zarr(path, chunks=None, consolidated=False)


def test_zarr_fallback_six_hourly_winds_no_rain(tmp_path, airports):
    aps = _airports(airports, "RCTP", "RCKH")
    ds = stats_dataset(tmp_path)
    client = FakeClient(error=gexc.BadRequest("bytesBilledLimitExceeded"))
    opened = []
    data = wn3.fetch(
        aps,
        RUN,
        utc(2026, 10, 20, 6),
        utc(2026, 10, 25, 6),
        mslp=True,
        client=client,
        open_stats=lambda run: opened.append(run) or ds,
    )
    assert (data.via, data.bq_error, opened) == ("zarr", "bq_bytes_limit", [RUN])
    rctp = data.points["RCTP"]
    assert [h.valid for h in rctp] == [
        utc(2026, 10, 20, 6) + timedelta(hours=6 * k) for k in range(21)
    ]
    assert rctp[0].wind_kt == round(12 * KT_PER_MS, 2) and data.points["RCKH"][0].wind_kt == round(
        10 * KT_PER_MS, 2
    )
    assert rctp[0].wdir == 0.0 and rctp[0].precip_mm is None  # 北風；這份 Zarr 沒有雨量變數
    assert (data.rain, data.rain_error) == (False, "zarr_no_rain")  # HD49：只有風
    # 一報讀的量（未壓縮、一個 chunk 一整張）：5 個風的變數 × 21 個時間 × 201 × 251 × 4 bytes
    wind = 5 * 21 * 201 * 251 * 4
    assert sorted(data.mslp) == [RUN + timedelta(hours=h) for h in range(6, 127, 6)]
    g = data.mslp[RUN + timedelta(hours=6)]
    assert g.values.min() == pytest.approx(97000, abs=1)
    assert data.bytes_downloaded == wind + 21 * 201 * 251 * 4


# ---- Zarr 的逐時雨量（HD49）----

RAIN_START, RAIN_END = utc(2026, 10, 20, 6), utc(2026, 10, 25, 6)  # 提前 6–126 小時


def _zarr_fetch(aps, ds, start=RAIN_START, end=RAIN_END):
    return wn3.fetch(
        aps,
        RUN,
        start,
        end,
        client=FakeClient(),
        open_stats=lambda run: ds,
        env={"WN3_VIA": "zarr"},
    )


def test_rain_leads_cover_slot_hours():
    assert wn3.rain_leads(6, 126) == list(range(7, 127))  # 第一格 (6, 12] 從 7 起
    assert wn3.rain_leads(1, 132) == list(range(1, 133))  # 起點在起報或更早
    assert wn3.rain_leads(12, 12) == []


def test_zarr_hourly_rain_sums_like_bigquery(tmp_path, airports):
    """逐時雨量（m）→ 每小時 mm（同 BigQuery 的 `_hour`）→ 格內 (from, to] 加總（同一個
    `wn3_for_slot`）：Zarr 與 BigQuery 算出來的 `rain6hMm` 一樣。"""
    aps = _airports(airports, "RCTP", "RCKH")
    ds = stats_dataset(tmp_path, rain=0.0025)  # 每小時 2.5 mm
    data = _zarr_fetch(aps, ds)
    assert (data.rain, data.rain_error) == (True, None)
    rctp = data.points["RCTP"]
    # 6–126 小時：風每 6 小時、雨 7–126 每小時 → 121 筆，6 的倍數以外的小時沒有風
    assert [h.valid for h in rctp] == [RUN + timedelta(hours=h) for h in range(6, 127)]
    assert rctp[0].precip_mm is None and rctp[0].wind_kt == round(12 * KT_PER_MS, 2)
    assert rctp[1].precip_mm == 2.5 and rctp[1].wind_kt is None and rctp[1].wdir is None
    assert data.points["RCKH"][1].precip_mm == 0.0
    # 讀的量：風 5 個變數 × 21 個時效＋雨 120 個時效，每個一整張（這份小網格 201 × 251）
    assert data.bytes_downloaded == (5 * 21 + 120) * 201 * 251 * 4

    bq = wn3.parse_rows(_rows(aps, 6, 126, tp=0.0025), aps, RUN)
    for k in range(20):
        start = RAIN_START + timedelta(hours=6 * k)
        end = start + timedelta(hours=6)
        z = assess.wn3_for_slot(rctp, start, end)
        b = assess.wn3_for_slot(bq["RCTP"], start, end)
        assert z["rain6hMm"] == b["rain6hMm"] == 15.0, k
        assert z["windKt"] == round(12 * KT_PER_MS, 1)  # 風照舊（格頭尾兩個 6 小時點）
    assert (
        assess.wn3_for_slot(data.points["RCKH"], RAIN_START, RAIN_START + timedelta(hours=6))[
            "rain6hMm"
        ]
        == 0.0
    )


def test_zarr_rain_missing_hours_same_rule_as_bigquery(tmp_path, airports):
    """缺幾個小時：格內有的小時照加（同 BigQuery 那條路的 `rain_sum`）；整格都沒有是 None。"""
    aps = _airports(airports, "RCTP")
    missing = {8, 9} | set(range(13, 19))  # (6, 12] 缺 2 小時、(12, 18] 全缺
    leads = [h for h in range(1, 127) if h not in missing]
    data = _zarr_fetch(aps, stats_dataset(tmp_path, leads=leads, rain=0.001))
    assert data.rain is True
    bq = wn3.parse_rows(
        [
            {**r, "forecast": [f for f in r["forecast"] if f["hours"] not in missing]}
            for r in _rows(aps, 6, 126, tp=0.001)
        ],
        aps,
        RUN,
    )
    for pts in (data.points["RCTP"], bq["RCTP"]):
        first = assess.wn3_for_slot(pts, RAIN_START, RAIN_START + timedelta(hours=6))
        second = assess.wn3_for_slot(
            pts, RAIN_START + timedelta(hours=6), RAIN_START + timedelta(hours=12)
        )
        assert (first["rain6hMm"], second["rain6hMm"]) == (4.0, None)


def test_zarr_rain_not_hourly_keeps_wind(tmp_path, airports):
    """時間軸只有 6 的倍數（沒有逐時）：不拿每 6 小時那一個小時硬湊，雨當沒有、風照用。"""
    aps = _airports(airports, "RCTP")
    ds = stats_dataset(tmp_path, leads=range(6, 127, 6), rain=0.001)
    data = _zarr_fetch(aps, ds)
    assert (data.rain, data.rain_error) == (False, "zarr_not_hourly")
    assert all(h.precip_mm is None for h in data.points["RCTP"])
    assert len(data.points["RCTP"]) == 21 and data.points["RCTP"][0].wind_kt is not None


def test_zarr_rain_read_failure_keeps_wind(tmp_path, airports, monkeypatch, caplog):
    aps = _airports(airports, "RCTP")
    ds = stats_dataset(tmp_path, rain=0.001)

    def forbidden(da, leads, pts):
        raise OSError("Forbidden: gs://bucket/path 0.001")

    monkeypatch.setattr(wn3, "_rain_batch", forbidden)
    caplog.set_level("INFO")
    data = _zarr_fetch(aps, ds)
    assert (data.via, data.rain, data.rain_error) == ("zarr", False, "http_403")
    assert all(h.precip_mm is None for h in data.points["RCTP"])
    assert data.points["RCTP"][0].wind_kt == round(12 * KT_PER_MS, 2)
    assert data.bytes_downloaded == 5 * 21 * 201 * 251 * 4  # 雨一批都沒讀到
    assert "http_403" in caplog.text and "Forbidden" not in caplog.text  # 日誌只有錯誤碼


def test_zarr_rain_timeout_keeps_wind(tmp_path, airports, monkeypatch):
    """雨量自己的期限（`RAIN_TIMEOUT_S`）到了：沒讀完的批放棄、雨當沒有，風照用。"""
    import threading

    aps = _airports(airports, "RCTP")
    ds = stats_dataset(tmp_path, rain=0.001)
    release = threading.Event()

    def slow(da, leads, pts):
        release.wait(5)
        return np.zeros((len(leads), 1))

    monkeypatch.setattr(wn3, "_rain_batch", slow)
    monkeypatch.setattr(wn3, "RAIN_TIMEOUT_S", 0.2)
    try:
        data = _zarr_fetch(aps, ds)
    finally:
        release.set()
    assert (data.rain, data.rain_error) == (False, "rain_timeout")
    assert all(h.precip_mm is None for h in data.points["RCTP"])
    assert len(data.points["RCTP"]) == 21


def test_zarr_rain_cancelled_by_budget_stops(tmp_path, airports, monkeypatch):
    """整個來源被預算放棄（`budget.Cancelled`）：照樣往外丟（不吞掉），沒開始的批不再讀。"""
    from hongthai import budget

    aps = _airports(airports, "RCTP")
    ds = stats_dataset(tmp_path, rain=0.001)
    calls = []

    def batch(da, leads, pts):
        calls.append(leads)
        return np.zeros((len(leads), 1))

    def cancel():  # 第一批讀完之後，主執行緒發現已經被放棄
        if calls:
            raise budget.Cancelled()

    monkeypatch.setattr(wn3, "_rain_batch", batch)
    monkeypatch.setattr(wn3, "RAIN_WORKERS", 1)
    li, lj = wn3._point_index(ds, aps)
    monkeypatch.setattr(wn3, "check_cancelled", cancel)
    with pytest.raises(budget.Cancelled):
        wn3.zarr_rain(ds, list(range(7, 127)), li, lj)
    assert len(calls) < 20


def test_zarr_missing_run_retries_previous(tmp_path, airports):
    ds = stats_dataset(tmp_path)
    tried = []

    def open_stats(run):
        tried.append(run)
        if run == RUN:
            raise wn3.Wn3Error("沒有", "zarr_not_found")
        return ds

    client = FakeClient()  # BigQuery 兩報都沒有列
    data = wn3.fetch(
        _airports(airports, "RCTP"),
        RUN,
        utc(2026, 10, 20, 6),
        utc(2026, 10, 25, 0),
        retry_previous=True,
        client=client,
        open_stats=open_stats,
    )
    assert tried == [RUN, RUN - timedelta(hours=6)] and data.run == RUN - timedelta(hours=6)
    assert data.bq_error == "no_rows"


# ---- 每格的數字 ----


def hours(wind=20.0, p90=30.0, rain=1.0, start=RUN, n=127):
    return [
        wn3.Wn3Hour(start + timedelta(hours=h), wind + (h == 9), 19.0, p90 + h % 3, 90.0, rain)
        for h in range(n)
    ]


def test_wn3_for_slot_estimated_gust_no_ptype():
    start, end = RUN + timedelta(hours=6), RUN + timedelta(hours=12)
    f = GustFactor(1.5, "airport30d")
    out = assess.wn3_for_slot(hours(), start, end, (), f)
    assert out["windKt"] == 21.0  # [from, to] 最大（9 時 21 節）
    assert (out["gustKt"], out["gustFactor"], out["gustFactorBasis"]) == (31.5, 1.5, "airport30d")
    assert out["rain6hMm"] == 6.0  # (from, to] 六個小時
    assert out["ptype"] is None and out["visibilityM"] is None  # 不投雪、霧
    assert out["windKtP90"] == 32.0
    empty = assess.wn3_for_slot(None, start, end)
    assert empty["windKt"] is None and empty["windKtP90"] is None and empty["rain6hMm"] is None


def test_model_entry_wn3_has_p90_only_there():
    src = assess.wn3_for_slot(
        hours(wind=35.0, rain=0.0), RUN + timedelta(hours=6), RUN + timedelta(hours=12)
    )
    e = assess.model_entry(config.WN3_MODEL, {}, {}, src, {"wn3": "x"}, Thresholds())
    assert e["id"] == "wn3" and e["run"] == "x"
    assert (e["gustKt"], e["gustEstimated"], e["windKtP90"]) == (50.4, True, 32.0)
    assert e["levels"] == {"wind": "high", "rain": "low", "snow": None, "fog": None}
    other = assess.model_entry(config.MODELS[3], {}, {}, {}, {}, Thresholds())
    assert "windKtP90" not in other


def test_observe_non_voting_wn3_listed_but_not_counted(monkeypatch):
    """旁觀（`voting=False`）：`models[]` 有 wn3 那筆（等級照算），但不算分母、不投票。"""
    base = tuple(m for m in config.MODELS if m.id != "wn3")
    monkeypatch.setattr(assess, "MODELS", (*base, replace(config.WN3_MODEL, voting=False)))
    slots = assess.assess_slots(
        now=RUN,
        slots=[(RUN, RUN + timedelta(hours=6))],
        thresholds=Thresholds(),
        ec=None,
        gfs=None,
        taf_periods=None,
        warnings=[],
        confirmed=[],
        wn3=hours(wind=40.0),
    )
    m = slots[0]["model"]
    e = m["models"][-1]
    assert e["id"] == "wn3" and e["level"] == "high"
    assert m["vote"]["total"] == 0 and m["level"] is None  # 只有它有資料，但它不投
    monkeypatch.setattr(assess, "MODELS", (*base, replace(config.WN3_MODEL, voting=True)))
    m = assess.assess_slots(
        now=RUN,
        slots=[(RUN, RUN + timedelta(hours=6))],
        thresholds=Thresholds(),
        ec=None,
        gfs=None,
        taf_periods=None,
        warnings=[],
        confirmed=[],
        wn3=hours(wind=40.0),
    )[0]["model"]
    assert m["vote"]["total"] == 1 and m["level"] == "high"  # 解凍後 WN3_VOTING=1


# ---- 路徑：通用的找中心函式 ----


def test_grid_field_same_as_grib_reader(tmp_path):
    """GRIB 的三個模式改用 `grid_field` 後結果不變：同一張場直接給陣列也得到一樣的 `Field`。"""
    path = tmp_path / "m.grib2"
    path.write_bytes(mslp_grib("prmsl", (6,), 0.0, {6: (16, 135, 50)}))
    via_grib = tracks.read_mslp([path])[RUN + timedelta(hours=6)]
    ds = xr.open_dataset(path, engine="cfgrib", backend_kwargs={"indexpath": ""})
    direct = tracks.grid_field(ds["latitude"].values, ds["longitude"].values, ds["prmsl"].values)
    np.testing.assert_array_equal(direct.lats, via_grib.lats)
    np.testing.assert_array_equal(direct.lons, via_grib.lons)
    np.testing.assert_array_equal(direct.hpa, via_grib.hpa)


def test_find_track_on_wn3_tenth_degree_grid(tmp_path):
    ds = stats_dataset(tmp_path, leads=range(6, 31, 6))
    grids, _ = wn3.zarr_mslp(ds, RUN, [6, 12, 18, 24, 30])
    data = wn3.Wn3Data(RUN, {}, "zarr", mslp=grids)
    fields = wn3report.grid_fields(data)
    points, stop = tracks.find_track(fields, 16.0, 134.5)
    assert stop == "end"
    assert [(p["lat"], p["lon"]) for p in points] == [
        (16.0, 134.4),
        (16.0, 133.8),
        (16.0, 133.2),
        (16.0, 132.6),
        (16.0, 132.0),
    ]
    assert points[0]["mslpHpa"] == 970.0


def test_build_tracks_with_grids(tmp_path):
    d = tmp_path / "events" / "29W"
    p = d / "position" / "jtwc-2026-10-20.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text(
        json.dumps({"kind": "analysis", "validAt": "2026-10-20T00:00:00Z", "lat": 16, "lon": 135})
        + "\n",
        encoding="utf-8",
    )
    ds = stats_dataset(tmp_path, leads=range(6, 19, 6))
    grids, _ = wn3.zarr_mslp(ds, RUN, [6, 12, 18])
    fields = wn3report.grid_fields(wn3.Wn3Data(RUN, {}, "zarr", mslp=grids))
    res = tracks.build_tracks(tmp_path, [EV], None, {}, tmp_path / "work", {"wn3": (RUN, fields)})
    assert [x.name for x in res.written] == ["20261020T0000Z-wn3.json"]
    doc = json.loads(res.written[0].read_text("utf-8"))
    assert doc["model"] == "wn3" and doc["seed"]["source"] == "jtwc" and len(doc["points"]) == 3


# ---- 事件檔與補報 ----


def test_report_run_is_cc_by_window():
    now = utc(2026, 10, 25, 1, 5)
    run = wn3report.report_run(now)
    assert run == utc(2026, 10, 20, 0)
    assert run + timedelta(hours=120) <= now - timedelta(hours=1)  # 最後一個有效時間也過了 1 小時
    assert wn3report.report_run(utc(2026, 10, 25, 0, 59)) == utc(2026, 10, 19, 18)


def test_observe_mode_removed_falls_back_to_vote(monkeypatch, caplog):
    """HD56：`WN3_MODE=observe`（數值公開）拿掉了：退回預設 `vote`，印一行警告（一個行程一次）。"""
    monkeypatch.setattr(config, "_warned_removed", set())
    caplog.set_level(logging.WARNING, logger="hongthai")
    assert config.wn3_mode({"WN3_MODE": "observe"}) == "vote"
    assert config.wn3_mode({"WN3_MODE": " observe "}) == "vote"
    warns = [r.getMessage() for r in caplog.records if "已經移除" in r.getMessage()]
    assert warns == ["WN3_MODE=observe 這個模式已經移除（HD56），改用預設 vote"]
    assert config.wn3_mode({"WN3_MODE": "private"}) == "private"  # 其他模式照舊
    assert config.wn3_mode({"WN3_MODE": "report-only"}) == "report-only"


def _data(airports, wind=30.0):
    return wn3.Wn3Data(RUN, {a.icao: hours(wind=wind) for a in airports}, "bigquery")


def test_report_doc_and_write_event_files(tmp_path, airports):
    aps = _airports(airports, "RCTP", "VHHH")
    data = _data(aps)
    f = {"RCTP": GustFactor(1.6, "airport30d")}
    res = wn3report.write_event_files(
        tmp_path, [EV], data, aps, f, "report-only", tmp_path / "w", with_tracks=False
    )
    path = tmp_path / "events" / "29W" / "wn3" / "20261020T0000Z.json"
    assert res.written == [path]
    doc = json.loads(path.read_text("utf-8"))
    assert (doc["model"], doc["run"], doc["mode"], doc["via"], doc["license"]) == (
        "wn3",
        "2026-10-20T00:00:00Z",
        "report-only",
        "bigquery",
        "CC BY 4.0",
    )
    assert "Google LLC" in doc["attribution"]
    rows = doc["airports"]["RCTP"]
    assert len(rows) == 20 and rows[0]["from"] == "2026-10-20T00:00:00Z"
    assert [r["leadHours"] for r in rows[:2]] == [6, 12]
    assert (rows[1]["windKt"], rows[1]["gustKt"], rows[1]["gustFactor"]) == (31.0, 49.6, 1.6)
    assert rows[1]["windKtP90"] == 32.0 and rows[1]["ptype"] is None and rows[1]["level"] == "high"
    assert doc["airports"]["VHHH"][1]["gustFactorBasis"] == "default"
    # 再寫一次跳過
    again = wn3report.write_event_files(
        tmp_path, [EV], data, aps, f, "report-only", tmp_path / "w", with_tracks=False
    )
    assert again.written == [] and again.skipped == 1
    vote = wn3report.report_doc(data, aps, f, "vote")  # 私人 bucket 那份：即時資料的條款
    assert vote["license"] == wn3.TERMS_URL and "experimental modelling" in vote["attribution"]


def test_write_event_files_tracks_need_seed_and_mslp(tmp_path, airports, monkeypatch):
    """`report-only` 的路徑在這裡抽：沒有起點 → 跳過（不算失敗）；有起點但沒讀到氣壓 → 失敗；
    兩種情況事件檔都照寫。"""
    monkeypatch.setattr(tracks, "Downloads", lambda workdir: _NoTf(workdir))
    aps = _airports(airports, "RCTP")
    res = wn3report.write_event_files(tmp_path, [EV], _data(aps), aps, {}, "report-only", tmp_path)
    assert [p.name for p in res.written] == ["20261020T0000Z.json"] and res.failed == []
    p = tmp_path / "events" / "29W" / "position" / "jtwc-2026-10-20.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text(
        json.dumps({"kind": "analysis", "validAt": "2026-10-20T00:00:00Z", "lat": 16, "lon": 135})
        + "\n",
        encoding="utf-8",
    )
    res = wn3report.write_event_files(tmp_path, [EV], _data(aps), aps, {}, "report-only", tmp_path)
    assert res.failed == ["wn3@2026-10-20T00:00:00Z"] and res.skipped == 1


def test_event_runs_taipei_dates():
    runs = wn3report.event_runs(EV, utc(2026, 10, 1), utc(2026, 10, 20, 0))
    # 10/19 台灣 00:00 ＝ 10/18 16Z → 第一個主報 10/18 18Z
    assert runs[0] == utc(2026, 10, 18, 18) and runs[-1] == utc(2026, 10, 20, 0)
    assert len(runs) == 6
    end = wn3report.event_runs(EV, utc(2026, 10, 1), utc(2026, 11, 30))
    assert end[-1] == utc(2026, 10, 28, 12)  # 10/28 台灣 24:00 ＝ 10/28 16Z


class _NoTf(tracks.Downloads):
    def tf(self, stream, run):
        raise tracks.TracksError("測試不連網", "tf_failed")


def test_saved_factors(tmp_path):
    assert wn3report.saved_factors(tmp_path) == {}
    p = tmp_path / "gustfactor" / "latest.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"airports": {"RCTP": {"g": 1.9, "basis": "airport30d"}}}), "utf-8")
    assert wn3report.saved_factors(tmp_path) == {"RCTP": GustFactor(1.9, "airport30d")}
    assert DEFAULT_GUST_FACTOR.g == 1.4


def test_env_switches_at_import():
    """`MODELS` 在載入時看環境變數：`WN3_MODE` 是 `vote`（預設）才有 wn3，`WN3_VOTING=0` 才不投；
    一律藏值、不當一般模式給 AI。HD56：`observe` 拿掉了，設了退回 `vote`（藏值）並印一行警告。"""
    import os
    import subprocess
    import sys

    from conftest import ROOT

    code = (
        "from hongthai.config import MODELS; m = MODELS[-1]; "
        "print(len(MODELS), m.id, m.voting, m.values_hidden, m.ai)"
    )

    def run(**env):
        base = {k: v for k, v in os.environ.items() if not k.startswith("WN3_")}
        base["PYTHONPATH"] = str(ROOT / "src")
        out = subprocess.run(
            [sys.executable, "-c", code], env={**base, **env}, capture_output=True, text=True
        )
        return out.stdout.split(), out.stderr

    assert run()[0] == ["12", "wn3", "True", "True", "False"]  # HD43：8 票＋3 個旁觀＋WN3
    assert run(WN3_MODE="private")[0] == ["11", "cma", "False", "False", "False"]  # HD33b
    assert run(WN3_VOTING="0")[0] == ["12", "wn3", "False", "True", "False"]
    # HD56：`observe` 當不認得的值 → 預設 `vote`（藏值、不給 AI），印一次警告
    out, err = run(WN3_MODE="observe")
    assert out == ["12", "wn3", "True", "True", "False"]
    assert err.count("WN3_MODE=observe 這個模式已經移除") == 1
    assert run(WN3_MODE="observe", WN3_VOTING="0")[0] == ["12", "wn3", "False", "True", "False"]
    assert "已經移除" not in run(WN3_MODE="public")[1]  # 單純不認得的值照舊不印


def test_budget_and_workflow_timeout():
    """HD15 加 wn3 120 秒：總和 1785 秒；HD29 加 swic 45 秒，總和 1830 秒（30.5 分鐘）；HD38 加
    tdx 45 秒、HD34 加 cwaTyphoon 15＋jmaTyphoon 20 秒，總和 1910 秒（約 31.8 分鐘），
    `build.yml` 那一步 2026-10-25 起 45 分鐘、job 55 分鐘（之前 32／42，總和已逼近 32 分鐘）。
    HD49：wn3 多 90 秒讀逐時雨量（120 → 210），總和 2000 秒（約 33.3 分鐘）。
    HD52：openmeteo 等每分鐘上限（90 → 150），總和 2060 秒（約 34.3 分鐘）。"""
    from conftest import ROOT

    from hongthai import build

    assert build.BUDGET_S["wn3"] == 120 + wn3.RAIN_TIMEOUT_S and build.BUDGET_S["swic"] == 45
    assert (build.BUDGET_S["cwaTyphoon"], build.BUDGET_S["jmaTyphoon"]) == (15, 20)
    assert build.BUDGET_S["openmeteo"] == 150
    # HD66：northMetar 45；HD64：icon 180（和 openmeteo 不會同時跑）
    assert sum(build.BUDGET_S.values()) == 2105 + 180
    yml = (ROOT / ".github" / "workflows" / "build.yml").read_text("utf-8")
    assert "timeout-minutes: 45" in yml and "timeout-minutes: 55" in yml
    assert sum(build.BUDGET_S.values()) / 60 < 45


def test_via_zarr_skips_bigquery(tmp_path, airports):
    """`WN3_VIA=zarr`（2026-10-26：Analytics Hub 訂閱滿 1000、BigQuery 用不了）：不查 BigQuery、
    直接讀 Zarr。"""
    ds = stats_dataset(tmp_path)
    client = FakeClient({RUN: _rows(_airports(airports, "RCTP"), 6, 126)})
    data = wn3.fetch(
        _airports(airports, "RCTP"),
        RUN,
        utc(2026, 10, 20, 6),
        utc(2026, 10, 25, 6),
        client=client,
        open_stats=lambda run: ds,
        env={"WN3_VIA": "zarr"},
    )
    assert client.calls == [] and (data.via, data.bq_error) == ("zarr", "skipped")


def test_via_zarr_failure_reports_zarr_code(airports):
    """只走 Zarr 時失敗：`code` 是 Zarr 的、`fields` 兩個都記（服務帳號讀不到 Zarr 時看得出來）。"""

    def zarr_403(run):
        raise wn3.Wn3Error("GCS 403", "http_403")

    with pytest.raises(wn3.Wn3Error) as e:
        wn3.fetch(
            airports,
            RUN,
            RUN,
            RUN + timedelta(hours=120),
            client=FakeClient(),
            open_stats=zarr_403,
            env={"WN3_VIA": "zarr"},
        )
    assert e.value.code == "http_403"
    assert e.value.fields == {"bqError": "skipped", "zarrError": "http_403"}


def test_via_mode_values():
    assert wn3.via_mode({}) == "auto"
    assert wn3.via_mode({"WN3_VIA": " Zarr "}) == "zarr"
    assert wn3.via_mode({"WN3_VIA": "bigquery"}) == "bigquery"
    assert wn3.via_mode({"WN3_VIA": "gcs"}) == "auto"


def test_gcs_forbidden_oserror_is_http_403(monkeypatch):
    """gcsfs 的 403 是 `OSError("Forbidden: …")`（2026-10-26 服務帳號讀 Zarr 的實況），記成
    `http_403`；其他 OSError 照類別名稱。"""
    import sys
    import types

    def fake_fs(message):
        class FS:
            def __init__(self, **kw):
                pass

            def glob(self, pattern):
                raise OSError(message)

        return types.SimpleNamespace(GCSFileSystem=FS)

    monkeypatch.setitem(sys.modules, "gcsfs", fake_fs("Forbidden: weathernext3_statistics_spatial"))
    with pytest.raises(wn3.Wn3Error) as e:
        wn3.open_stats_gcs(None, "p")(RUN)
    assert e.value.code == "http_403"

    monkeypatch.setitem(sys.modules, "gcsfs", fake_fs("connection reset"))
    with pytest.raises(wn3.Wn3Error) as e:
        wn3.open_stats_gcs(None, "p")(RUN)
    assert e.value.code == "OSError"
