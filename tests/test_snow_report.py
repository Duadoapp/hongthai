"""HD55：雪的回測報告工具（`tools/snow_report.py`）——手造一個小 `history/`：新千歲幾報快照
（官方層亮雪、模式層亮雪、都低）、`raw/` 的 METAR 原文、快照補的 METAR。"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import timedelta

import pytest
from conftest import ROOT, utc

from hongthai import assess
from hongthai.config import Thresholds
from hongthai.sources import taf
from hongthai.timeutil import iso

_spec = importlib.util.spec_from_file_location("snow_report", ROOT / "tools" / "snow_report.py")
assert _spec and _spec.loader
sr = importlib.util.module_from_spec(_spec)
sys.modules["snow_report"] = sr  # dataclass 要找得到模組
_spec.loader.exec_module(sr)

H6 = timedelta(hours=6)
S1 = utc(2026, 12, 3, 0)  # 官方層雪中；實測 SN 900 m（大雪、達中）
S2 = utc(2026, 12, 3, 6)  # 模式投票雪中；實測 -SHSN 6000 m（有雪、不是大雪）
S3 = utc(2026, 12, 3, 12)  # 都低；實測沒有雪
S4 = utc(2026, 12, 3, 18)  # 都低；格內沒有 METAR
RA = utc(2026, 12, 2, 13)  # S1 提前 11 小時
RB = utc(2026, 12, 2, 11)  # S1 提前 13 小時（和 RA 一樣靠近 12，取比較新的 RA）
RC = utc(2026, 12, 3, 0, 30)  # S1 是這報所在的格（離 12 最遠）；S3 提前 11.5 小時


# ---- 判讀 ----


@pytest.mark.parametrize(
    ("wx", "expected"),
    [
        (["-SHSN"], ["-SHSN"]),
        (["SN", "BR"], ["SN"]),
        (["BLSN"], ["BLSN"]),
        (["-RA", "-SN"], ["-SN"]),
        (["FZRA"], ["FZRA"]),
        (["-FZDZ"], ["-FZDZ"]),
        (["PL"], ["PL"]),
        (["+SHSN"], ["+SHSN"]),
        (["VCSN"], []),  # 附近的不算
        (["FZFG"], []),  # 凍霧走霧
        (["-SHRA", "BR"], []),
        ([], []),
    ],
)
def test_snow_tokens(wx, expected):
    assert sr.snow_tokens(wx) == expected


def _obs(wx, vis):
    return sr.Obs("RJCC", S1, tuple(wx), vis, "")


@pytest.mark.parametrize(
    ("wx", "vis", "snow", "heavy", "hd8"),
    [
        (["+SN"], 9999, True, True, "high"),  # + 就是大雪
        (["SN"], 900, True, True, "medium"),  # 能見度 < 1000 且有雪
        (["SN"], 1500, True, False, "medium"),  # HD8 中，但不到「大雪」
        (["SN"], 2000, True, False, "low"),
        (["-SN"], 800, True, True, "low"),  # 小雪但能見度 < 1000 → 大雪（HD8 不升級）
        (["-SHSN"], 6000, True, False, "low"),
        (["FZRA"], 9999, True, False, "high"),
        (["FZFG"], 200, False, False, "low"),  # 能見度低但不是雪
        (["-RA"], 3000, False, False, "low"),
        ([], None, False, False, "low"),
    ],
)
def test_obs_flags(wx, vis, snow, heavy, hd8):
    o = _obs(wx, vis)
    assert bool(o.snow) is snow
    assert o.heavy is heavy
    assert o.hd8 == hd8


@pytest.mark.parametrize(
    ("wx", "vis"),
    [
        (("SN",), 1600),
        (("SN",), 1650),
        (("SHSN", "BR"), 500),
        (("-SN",), 300),
        (("+SHSN",), 9999),
        (("RASN",), 1000),
        (("FZDZ",), None),
        (("-PL",), 9999),
        (("BLSN",), 1200),
        (("FZFG",), 100),
        ((), None),
    ],
)
def test_snow_rule_matches_assess(wx, vis):
    """照抄的 HD8 雪規則與 `assess.snow_wx_level` 一致。"""
    assert sr.snow_wx_level(wx, vis) == assess.snow_wx_level(wx, vis, Thresholds())


@pytest.mark.parametrize("v", [0.5, 0.56, 1.24, 2, "6+", "10+", "1/2", "1 1/2", "P6SM", "", None])
def test_vis_matches_taf(v):
    assert sr.vis_m(v) == taf.vis_m(v)


def test_snow_warning_kinds_match_assess():
    assert sr.SNOW_WARNING_KINDS == assess.SNOW_WARNING_KINDS


@pytest.mark.parametrize(
    "rows",
    [
        [("ifs", "medium"), ("gfs", "medium"), ("icon", "low"), ("aifs", "low")],
        [("ifs", "medium"), ("gfs", "low"), ("icon", "low"), ("aifs", "low")],
        [("ifs", "high"), ("gfs", "high"), ("icon", "low")],
        [("ifs", "high"), ("gem", "high"), ("arpege", "high"), ("gfs", "low"), ("icon", "low")],
        [("ifs-ens", "high"), ("ifs", "low")],
        [("ifs-ens", "low"), ("ifs", "medium")],
        [("gem", "high")],
        [],
    ],
)
def test_vote_matches_assess(rows):
    entries = [{"id": mid, "levels": {"snow": lv}} for mid, lv in rows]
    cats, _ = assess.model_vote(entries)
    assert sr.vote(rows) == cats["snow"]


# ---- 手造的 history ----


def _models(levels):
    return [{"id": mid, "levels": {"snow": lv}} for mid, lv in levels]


def _slot(start, level, snow_off=None, model=(), causes=(), basis=None, warnings=()):
    off = None
    if snow_off is not None or warnings:
        off = {
            "level": level,
            "warnings": [{"kind": k, "level": lv} for k, lv in warnings],
            "wx": None
            if snow_off is None
            else {
                "phenomena": ["SN"],
                "visibilityM": 700,
                "ceilingFt": 300,
                "rain": "low",
                "snow": snow_off,
                "fog": "medium",
            },
        }
    return {
        "from": iso(start),
        "to": iso(start + H6),
        "level": level,
        "basis": basis or ("official" if off else "model"),
        "causes": list(causes),
        "official": off,
        "model": {"level": level, "models": _models(model)},
    }


LOW = (("ifs", "low"), ("gfs", "low"), ("icon", "low"))
MODEL_SNOW = (("ifs", "medium"), ("gfs", "medium"), ("icon", "low"))


def _snapshot(history, run, slots, metar=None):
    a = {"icao": "RJCC", "iata": "CTS", "tz": "Asia/Tokyo", "slots": slots, "warnings": []}
    if metar is not None:
        a["metar"] = metar
    doc = {"generatedAt": iso(run), "airports": [a]}
    (history / f"{run:%Y%m%dT%H%MZ}.json").write_text(json.dumps(doc), "utf-8")


def _metar_file(history, t, rows):
    d = history / "raw" / f"{t:%Y-%m-%d}"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{t:%H%M}Z-metar.json").write_text(json.dumps(rows), "utf-8")


def _row(icao, t, wx, visib, raw):
    return {
        "icaoId": icao,
        "obsTime": int(t.timestamp()),
        "reportTime": iso(t),
        "wxString": wx,
        "visib": visib,
        "rawOb": raw,
    }


@pytest.fixture
def archive(tmp_path):
    h = tmp_path / "history"
    h.mkdir()
    # 三報都預報 S1–S4：RA、RB 一樣靠近 12 小時，取比較新的 RA；RC 離得遠
    full = [
        _slot(S1, "medium", "medium", LOW, ("snow", "fog")),
        _slot(S2, "medium", None, MODEL_SNOW, ("snow",)),
        _slot(S3, "low", "low", LOW),
        _slot(S4, "low", None, LOW),
    ]
    _snapshot(h, RA, full)
    _snapshot(h, RB, [_slot(S1, "low", "low", LOW), *full[1:]])  # 同樣靠近，但比較舊
    _snapshot(
        h,
        RC,
        [_slot(S1, "low", "low", LOW), _slot(S2, "low", None, LOW), *full[2:]],
        # 快照的 METAR：S3 那格原文沒有，快照補
        metar={
            "observedAt": iso(S3 + timedelta(hours=1)),
            "wx": ["-RA"],
            "visibilityM": 9999,
            "raw": "METAR RJCC 031300Z 9999 -RA",
        },
    )
    t1 = S1 + timedelta(hours=1)
    t2 = S2 + timedelta(hours=2)
    _metar_file(
        h,
        t1,
        [
            _row("RJCC", t1, "SN", 0.56, "METAR RJCC 030100Z 0900 SN VV007"),
            _row("RJSS", t1, "-RA -SN", "6+", "METAR RJSS 030100Z 9999 -RASN"),
        ],
    )
    _metar_file(h, t2, [_row("RJCC", t2, "-SHSN", 3.73, "METAR RJCC 030800Z 6000 -SHSN")])
    # 最後一筆觀測晚於 S4 結束，所以 S4 有結果但格內沒有 METAR
    t5 = S4 + H6 + timedelta(hours=1)
    _metar_file(h, t5, [_row("RJCC", t5, None, "6+", "METAR RJCC 040100Z 9999")])
    return tmp_path


def _compute(archive):
    return sr.compute(
        archive, utc(2026, 12, 2), utc(2026, 12, 4), ("RJCC", "RJSS"), args={}, git=False
    )


def test_metars_raw_and_snapshot(archive):
    res = _compute(archive)
    m = res.metars
    assert m.files == 3
    assert m.stations == {"RJCC", "RJSS"}
    assert m.from_snapshots == 1
    assert len(m.obs["RJCC"]) == 4
    assert m.obs["RJCC"][S1 + timedelta(hours=1)].vis_m == 900


def test_dedupe_and_truth(archive):
    res = _compute(archive)
    assert len(res.arc.forecasts) == 12
    assert not res.mismatch
    # 每格每段只留一報；S1 0–24 h 那段留 RA
    by = {(f.start, f.bucket): f for f in res.deduped}
    assert by[(S1, 0)].run == RA
    assert by[(S1, 0)].snow == "medium"
    assert by[(S1, 0)].official_snow == "medium"
    assert by[(S2, 0)].run == RA
    assert by[(S2, 0)].snow == "medium" and by[(S2, 0)].model_snow == "medium"
    assert by[(S2, 0)].official_snow is None
    t = res.truth.slots
    assert t[("RJCC", S1)].heavy and t[("RJCC", S1)].hd8 == "medium"
    assert t[("RJCC", S1)].min_vis == 900
    assert t[("RJCC", S2)].snow and not t[("RJCC", S2)].heavy
    assert not t[("RJCC", S3)].snow
    assert ("RJCC", S4) not in t
    assert res.truth.empty["RJCC"] == 1


def test_table(archive):
    res = _compute(archive)
    c = res.calib
    med, low = c["medium"], c["low"]
    assert (med["snow"][0].n, med["snow"][0].k) == (2, 2)
    assert (med["heavy"][0].n, med["heavy"][0].k) == (2, 1)
    assert (med["hd8"][-1].n, med["hd8"][-1].k) == (2, 1)
    assert (low["snow"][-1].n, low["snow"][-1].k) == (2, 0)  # S3 在 0–24、24–48 各一筆
    # 不去重的 0–24 h：中＝S1 的 RA、S2 的 RA 與 RB
    a0 = res.calib_all0
    assert (a0["medium"]["snow"][0].n, a0["medium"]["snow"][0].k) == (3, 3)
    # 低：S1 兩報（有雪）、S2 一報（有雪）、S3 兩報（RB 的 S3 提前 25 小時，在下一段）
    assert (a0["low"]["snow"][0].n, a0["low"]["snow"][0].k) == (5, 3)
    # 分層：官方層只有有官方層的格
    assert res.calib_official["medium"]["snow"][-1].n == 1
    assert res.calib_model["medium"]["snow"][-1].n == 1
    assert res.per_model["ifs:medium"]["snow"].n == 1


def test_observed_and_runs(archive):
    res = _compute(archive)
    obs = {(i, s): t for i, s, t, _ in res.observed}
    # 仙台有 METAR 但沒有快照（沒有預報的格不列）
    assert set(obs) == {("RJCC", S1), ("RJCC", S2)}
    assert res.metars.obs["RJSS"][S1 + timedelta(hours=1)].snow == ["-SN"]
    assert res.runs_by_slot[("RJCC", S1)] == (1, 3)
    assert res.runs_by_slot[("RJCC", S2)] == (2, 3)
    cts = next(s for s in res.airports if s.icao == "RJCC")
    assert cts.snow_slots == 2 and cts.heavy_slots == 1
    assert cts.risky_causes == {"snow": 2}


def test_official_snow_warning():
    s = _slot(S1, "medium", None, LOW, ("snow",), warnings=(("jma_heavy_snow", "medium"),))
    f, why = sr.slot_forecast("RJCC", RA, s)
    assert why is None and f is not None
    assert f.snow == "medium" and f.snow_warnings == ("jma_heavy_snow",)
    # 低的暴風雪警報不撐起雪
    s = _slot(S1, "low", "low", LOW, warnings=(("jma_snowstorm", "low"),))
    f, _ = sr.slot_forecast("RJCC", RA, s)
    assert f is not None and f.snow == "low"


def test_confirmed_uses_underlying_layer():
    s = _slot(S1, "confirmed", "medium", LOW, ("snow",), basis="confirmed")
    f, _ = sr.slot_forecast("RJCC", RA, s)
    assert f is not None and f.snow == "medium"
    s = _slot(S1, "confirmed", None, MODEL_SNOW, ("snow",), basis="confirmed")
    f, _ = sr.slot_forecast("RJCC", RA, s)
    assert f is not None and f.snow == "medium"


def test_render_and_cli(archive, tmp_path):
    out, js = tmp_path / "r.md", tmp_path / "r.json"
    rc = sr.main(
        [
            "--archive",
            str(archive),
            "--from",
            "2026-12-02",
            "--to",
            "2026-12-03",
            "--icao",
            "RJCC,RJSS",
            "--out",
            str(out),
            "--json",
            str(js),
        ]
    )
    assert rc == 0
    md = out.read_text("utf-8")
    assert md.index("## 限制") < md.index("## 1. 資料盤點")
    assert "不下門檻該改成多少的結論" in md
    assert "## 5. 航班" in md and "**沒有。**" in md
    assert "值得 Shawn 看的現象" in md
    assert "`METAR RJCC 030100Z 0900 SN VV007`" in md
    doc = json.loads(js.read_text("utf-8"))
    assert doc["meta"]["airports"] == ["RJCC", "RJSS"]
    assert doc["calibration"]["medium"]["snow"]["0–24 h"]["k"] == 2
    assert len(doc["snowLitAll"]) == 3
    assert doc["observedSnowSlots"][0]["truth"]["heavy"] is True
