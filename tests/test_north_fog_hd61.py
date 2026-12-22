"""HD61：北方三個地區的機場，模式層的霧（GFS 能見度）要這一格的官方層自己也判霧才到中。"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from test_assess import NOW, S0, SLOTS, TH, flat_ec, kinmen_fog, run, wxp

from hongthai import assess
from hongthai.ai import prompt
from hongthai.config import MODEL_FOG_NEEDS_OFFICIAL_REGIONS, Thresholds, load_airports
from hongthai.sources.gfs import GustPoint

ROOT = Path(__file__).resolve().parent.parent
NORTH = Thresholds(model_fog_needs_official=True)


def foggy_gfs(vis: float = 300, gust: float = 5, rain: float = 0) -> list[GustPoint]:
    """整段能見度都很低的 GFS。"""
    return [
        GustPoint(S0 + timedelta(hours=h), gust, rain6h_mm=rain, vis_m=vis)
        for h in range(0, 121, 6)
    ]


def north(**kw) -> list[dict]:
    return run(**{"thresholds": NORTH, "gfs": foggy_gfs(), **kw})


def test_regions_and_override():
    """北海道・東北・北陸、韓國、華北・東北的 28 個機場；其他 45 個照舊。"""
    airports = load_airports(ROOT / "airports.json")
    on = {a.icao for a in airports if a.thresholds.model_fog_needs_official}
    assert len(on) == 28 and {"RJCC", "RJCW", "RKSI", "RKPC", "ZYBS", "ZBAA"} <= on
    assert on.isdisjoint({"RCTP", "RCBS", "RJTT", "ROAH", "VHHH", "ZSPD"})
    assert on == {a.icao for a in airports if a.region in MODEL_FOG_NEEDS_OFFICIAL_REGIONS}
    assert Thresholds().model_fog_needs_official is False


def test_model_fog_alone_stays_low():
    """沒有官方層（30 小時以外、或沒有 TAF 的機場）：能見度再低也是低，數字照寫。"""
    s = north()
    assert {x["basis"] for x in s} == {"model"}
    assert all(x["level"] == "low" and x["causes"] == [] for x in s)
    g = s[0]["model"]["gfs"]
    assert (g["visibilityM"], g["fog"]) == (300, "low")
    entry = next(e for e in s[0]["model"]["models"] if e["id"] == "gfs")
    assert entry["visibilityM"] == 300 and entry["levels"]["fog"] == entry["level"] == "low"


def test_other_regions_unchanged():
    s = run(gfs=foggy_gfs())
    assert all(x["level"] == "medium" and x["causes"] == ["fog"] for x in s)


def test_taf_low_visibility_confirms():
    """同一格 TAF 也報低能見度：模式層照舊到中，官方與模式沒有落差；只影響那一格。"""
    s = north(taf_periods=[wxp(("FG",), 800), wxp((), 9999, start_h=6, end_h=24)])
    assert (s[0]["basis"], s[0]["level"], s[0]["causes"]) == ("official", "medium", ["fog"])
    assert s[0]["model"]["level"] == "medium" and s[0]["gap"] is False
    # 下一格 TAF 說能見度好：官方低、模式也低 → 不再標「落差」
    assert (s[1]["level"], s[1]["model"]["level"], s[1]["gap"]) == ("low", "low", False)


def test_official_high_fog_still_high():
    s = north(taf_periods=[wxp(("FG",), 200)])
    assert s[0]["level"] == "high" and s[0]["model"]["level"] == "medium"


def test_metar_confirms_first_slot_without_taf():
    """沒有 TAF 的機場（稚內）：第一格由 METAR 撐起官方層，METAR 有霧就算官方也說。"""
    s = north(metar=kinmen_fog())
    assert s[0]["official"]["kind"] == "metar" and s[0]["level"] == "high"
    assert s[0]["model"]["gfs"]["fog"] == "medium"
    assert s[1]["model"]["gfs"]["fog"] == "low"


@pytest.mark.parametrize(
    "official", [None, {}, {"wx": None}, {"wx": {"fog": "low"}}, {"wx": {"fog": None}}]
)
def test_official_fog_false(official):
    assert assess.official_fog(official) is False
    assert assess.fog_model_level(300, NORTH, official) == "low"
    assert assess.fog_model_level(300, TH, official) == "medium"
    assert assess.fog_model_level(None, NORTH, official) is None  # 沒資料還是沒資料


def test_wind_rain_snow_not_affected():
    """只動霧：同一格的強風、大雨、大雪照舊亮。"""
    windy = north(gfs=foggy_gfs(gust=50), ec=flat_ec(50))
    assert windy[8]["level"] == "high" and windy[8]["causes"] == ["wind"]
    base = run(gfs=foggy_gfs(vis=9999, gust=50, rain=40), ec=flat_ec(50))
    got = north(gfs=foggy_gfs(vis=300, gust=50, rain=40), ec=flat_ec(50))
    assert [(x["level"], x["causes"]) for x in got] == [(x["level"], x["causes"]) for x in base]


def test_rescore_keeps_rule():
    """模式沿用、3 小時格都走 `rescore`：重算後結果一樣（官方層也說霧的那格仍是中）。"""
    s = north(taf_periods=[wxp(("FG",), 800)])
    for x in (s[0], s[10]):
        before = (x["level"], x["causes"], x["model"]["level"], x["model"]["gfs"]["fog"])
        assess.rescore(x, NORTH)
        assert (x["level"], x["causes"], x["model"]["level"], x["model"]["gfs"]["fog"]) == before
    assert s[0]["model"]["gfs"]["fog"] == "medium" and s[10]["model"]["gfs"]["fog"] == "low"


def test_threshold_can_be_overridden_per_airport():
    """`airports.json` 的 `thresholds.modelFogNeedsOfficial` 蓋過地區預設。"""
    from hongthai.config import _thresholds

    assert _thresholds("RJCC", {}, "japan-north").model_fog_needs_official is True
    off = _thresholds("RJCC", {"modelFogNeedsOfficial": False}, "japan-north")
    assert off == replace(Thresholds(), model_fog_needs_official=False)
    assert _thresholds("RCTP", {"modelFogNeedsOfficial": True}, "taiwan").model_fog_needs_official


def test_ai_prompt_mentions_rule_only_in_north():
    """AI 看得到能見度 300 公尺、等級卻是低，要告訴它為什麼；只寫在機場自己那段（共用前綴不變）。"""
    a = {"icao": "RJCC", "iata": "CTS", "name": {"zh-TW": "新千歲"}, "slots": north()[:2]}
    text = prompt.airport_text({**a, "region": "japan-north"}, NOW.strftime("%Y-%m-%dT%H:%MZ"))
    other = prompt.airport_text({**a, "region": "japan"}, NOW.strftime("%Y-%m-%dT%H:%MZ"))
    assert "要同一格的官方層自己判霧" in text.own and "官方層自己判霧" not in other
    assert text.shared == other.shared
    assert len(SLOTS) == 20
