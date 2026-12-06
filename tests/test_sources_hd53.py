"""HD53：中國北方 10 個機場（`north-china`）的中國氣象局預警（經 WMO SWIC，只列出、不升級）與
冬天三種 `cma_*`（暴雪、道路結冰、寒潮）。

樣本是 2026-12-05 23Z 前後從 SWIC 實抓的（`tests/fixtures/swic_cn_winter/`，
見 fixtures 的 README）。
"""

from __future__ import annotations

import json

from dataclasses import replace

import pytest
from conftest import ROOT, utc

from hongthai import assess
from hongthai.config import load_airports
from hongthai.sources import swic

FIX = ROOT / "tests" / "fixtures" / "swic_cn_winter"
NOW = utc(2026, 12, 5, 23, 0)
NORTH = ("HRB", "CGQ", "NBS", "SHE", "PEK", "PKX", "TSN", "DLC", "YNT", "TAO")


def cap(name: str) -> str:
    return (FIX / name).read_text("utf-8")


BLIZZARD = cap("blizzard-kangbao-yellow.xml")  # 河北康保縣 130723
ICY_ROAD = cap("icy-road-youyu-yellow.xml")  # 山西右玉縣 140623，沒有 expires
ROAD_SNOW_BLUE = cap("road-ice-snow-jiutai-blue.xml")  # 長春九台區 220113（長春機場所在）
ROAD_SNOW_YELLOW = cap("road-ice-snow-baishan-yellow.xml")  # 白山市台，只發渾江區 220602
COLD_WAVE = cap("cold-wave-qilian-yellow.xml")  # 青海祁連縣 632222
PENGLAI_GALE = cap("gale-penglai-yellow.xml")  # 煙台蓬萊區 370614（煙台機場所在）


@pytest.fixture(scope="module")
def ap():
    return {a.iata: a for a in load_airports(ROOT / "airports.json")}


def parse(xml: str, now=NOW):
    return swic.parse_cap(xml, "cma", now, "x.xml")


def kinds(alerts, airport):
    return [w.kind for w in swic.for_airport(alerts, airport)]


def hits(alert, ap) -> set[str]:
    return {a.iata for a in ap.values() if kinds([alert], a)}


def move(xml: str, old: str, new: str) -> str:
    assert f"<value>{old}</value>" in xml
    return xml.replace(f"<value>{old}</value>", f"<value>{new}</value>")


# ---- 機場設定 ----


def test_north_china_airports_use_cma(ap):
    assert {ap[i].region for i in NORTH} == {"north-china"}
    for i in NORTH:
        a = ap[i]
        assert a.warning_sources == ("cma",) and a.tz == "Asia/Shanghai", i
    assert {i: ap[i].cma_areas for i in NORTH} == {
        "HRB": ("230102",),  # 哈爾濱市道里區
        "CGQ": ("220113",),  # 長春市九台區
        "NBS": ("220621",),  # 白山市撫松縣
        "SHE": ("210112",),  # 瀋陽市渾南區
        "PEK": ("110113", "110105"),  # 北京市順義區、朝陽區（首都機場街道）
        "PKX": ("110115", "131003"),  # 北京市大興區、河北省廊坊市廣陽區
        "TSN": ("120110",),  # 天津市東麗區
        "DLC": ("210211",),  # 大連市甘井子區
        "YNT": ("370614",),  # 煙台市蓬萊區（2020 年蓬萊市改區，370684 → 370614）
        "TAO": ("370281",),  # 青島市膠州市（膠東機場）
    }


def test_list_filter_north_china_sample(ap):
    """2026-12-05 23Z 的清單裡跟新機場的地市、省有關的 37 則：大風、大霧、道路結冰／冰雪、寒潮
    都抓（顏色不篩，降級時要拿來蓋掉）；強對流、海上大風不在種類裡。"""
    airports = [a for a in ap.values() if swic.SOURCES & set(a.warning_sources)]
    cities, issuers = swic.cn_prefixes(airports)
    north = {"2301", "2201", "2206", "2101", "1101", "1310", "1201", "2102", "3706", "3702"}
    assert north <= cities
    assert {"230000", "220000", "210000", "110000", "130000", "120000", "370000"} <= issuers
    items = json.loads((FIX / "wmo_all-north-china.json").read_text("utf-8"))["items"]
    picked = [i for i in items if swic._wanted(i, cities, issuers, NOW)]
    events = {i["event"] for i in picked}
    assert events == {"gale", "Dense fog", "Icy Road", "Road ice and snow"}
    ids = {i["id"][:6] for i in picked}
    # 蓬萊、膠州的大風、九台、撫松的道路冰雪（藍色）、哈爾濱市台的大霧、房山的道路結冰
    assert {"370614", "370281", "220113", "220621", "230100", "110111"} <= ids


# ---- 冬天三種 ----


def test_blizzard_yellow(ap):
    a = parse(BLIZZARD)
    assert (a.kind, a.family, a.code) == ("cma_blizzard_yellow", "cma_blizzard", "Blizzard")
    assert hits(a, ap) == set()  # 河北康保縣：沒有機場
    a = parse(move(BLIZZARD, "130723000000", "230102000000"))
    assert hits(a, ap) == {"HRB"}
    w = swic.for_airport([a], ap["HRB"])[0]
    assert (w.source, w.level, w.kind) == ("cma", "low", "cma_blizzard_yellow")
    assert w.detail == "康保县气象台发布暴雪黄色预警[III级/较重]"
    assert w.text["zh-CN"] == "康保县气象台发布暴雪黄色预警[III级/较重]（中国气象局，经 WMO SWIC）"
    assert w.text["zh-TW"].endswith("暴雪黃色預警[III級/較重]（中國氣象局，經 WMO SWIC）")
    assert w.text["en"] == (
        "Kangbao County Meteorological Observatory issues a yellow blizzard warning "
        "[Level III/Heavy] (CMA via WMO SWIC)"
    )


def test_icy_road_and_road_ice_and_snow_same_family(ap):
    """道路結冰（`Icy Road`）與吉林、黑龍江的道路冰雪（`Road ice and snow`）是同一類。"""
    icy = parse(move(ICY_ROAD, "140623000000", "110113000000"))
    assert (icy.kind, icy.family, icy.code) == (
        "cma_road_icing_yellow",
        "cma_road_icing",
        "Icy Road",
    )
    assert hits(icy, ap) == {"PEK"}
    snow = parse(ROAD_SNOW_YELLOW)
    assert (snow.kind, snow.family, snow.code) == (
        "cma_road_icing_yellow",
        "cma_road_icing",
        "Road ice and snow",
    )
    # 白山市台只發市區（渾江區 220602），長白山機場在撫松縣，不中；發到全市才中
    assert hits(snow, ap) == set()
    assert hits(parse(move(ROAD_SNOW_YELLOW, "220602000000", "220600000000")), ap) == {"NBS"}


def test_road_ice_blue_not_listed_and_downgrades(ap):
    """道路冰雪藍色（九台區＝長春機場）不列；比較新的藍色會蓋掉較舊的黃色（降級）。"""
    blue = parse(ROAD_SNOW_BLUE)
    assert (blue.kind, blue.family) == (None, "cma_road_icing")
    assert kinds([blue], ap["CGQ"]) == []
    older_yellow = parse(
        ROAD_SNOW_BLUE.replace("蓝色", "黄色")
        .replace("blue", "yellow")
        .replace("2026-12-05T10:45:25+08:00</sent>", "2026-12-04T10:45:25+08:00</sent>")
    )
    assert older_yellow.kind == "cma_road_icing_yellow"
    assert kinds([older_yellow], ap["CGQ"]) == ["cma_road_icing_yellow"]
    assert kinds([older_yellow, blue], ap["CGQ"]) == []


def test_other_station_does_not_override(ap):
    """別的發布台（地區代碼那組不同，例如市台）較舊的紅色還有效時，區台比較新的藍色不會蓋掉它；
    同一個台的降級照舊蓋掉。幾個台都有時列顏色最嚴重的。"""
    blue = parse(ROAD_SNOW_BLUE)
    older = ROAD_SNOW_BLUE.replace(
        "2026-12-05T10:45:25+08:00</sent>", "2026-12-04T10:45:25+08:00</sent>"
    )
    city_red = replace(
        parse(older.replace("蓝色", "红色").replace("blue", "red")),
        areas=(*blue.areas, "220100000000"),
    )
    assert city_red.kind == "cma_road_icing_red"
    assert kinds([city_red, blue], ap["CGQ"]) == ["cma_road_icing_red"]
    district_yellow = parse(older.replace("蓝色", "黄色").replace("blue", "yellow"))
    assert kinds([city_red, district_yellow], ap["CGQ"]) == ["cma_road_icing_red"]
    assert kinds([district_yellow, blue], ap["CGQ"]) == []
    newer_orange = replace(
        parse(ROAD_SNOW_BLUE.replace("蓝色", "橙色").replace("blue", "orange")),
        areas=("220113000000", "220100000001"),
    )
    assert kinds([district_yellow, newer_orange], ap["CGQ"]) == ["cma_road_icing_orange"]


def test_cold_wave_yellow(ap):
    a = parse(move(COLD_WAVE, "632222000000", "370281000000"))
    assert (a.kind, a.family, a.code) == ("cma_cold_wave_yellow", "cma_cold_wave", "cold wave")
    assert hits(a, ap) == {"TAO"}
    assert swic.for_airport([a], ap["TAO"])[0].text["zh-HK"].startswith("祁連縣氣象台")


@pytest.mark.parametrize(
    ("xml", "zh", "en", "kind"),
    [
        (BLIZZARD, "黄色", "yellow", None),  # 暴雪藍色不收
        (COLD_WAVE, "黄色", "yellow", None),  # 寒潮藍色不收
    ],
)
def test_winter_blue_not_listed(xml, zh, en, kind):
    assert parse(xml.replace(zh, "蓝色").replace(en, "blue")).kind == kind


@pytest.mark.parametrize("color", ["orange", "red"])
def test_winter_orange_red(color, ap):
    zh = {"orange": "橙色", "red": "红色"}[color]
    for xml, t in ((BLIZZARD, "blizzard"), (ICY_ROAD, "road_icing"), (COLD_WAVE, "cold_wave")):
        a = parse(xml.replace("黄色", zh).replace("yellow", color))
        assert a.kind == f"cma_{t}_{color}"


def test_text_without_zh_info():
    """沒有簡中 info 時用固定句型（種類有底線的 `road_icing`、`cold_wave` 也拆得對）。"""
    for xml, tw, cn in (
        (ICY_ROAD, "道路結冰橙色預警", "道路结冰橙色预警"),
        (COLD_WAVE, "寒潮橙色預警", "寒潮橙色预警"),
        (BLIZZARD, "暴雪橙色預警", "暴雪橙色预警"),
    ):
        en_only = xml[: xml.index("<info>\n\t\t<language>zh-CN")] + "</alert>"
        a = parse(en_only.replace("yellow", "orange"))
        assert a.headline_zh == ""
        tx = swic.text_for(a, None)
        assert tx["zh-TW"] == f"{tw}（中國氣象局，經 WMO SWIC）"
        assert tx["zh-HK"] == f"{tw}（中國氣象局，經 WMO SWIC）"
        assert tx["zh-CN"] == f"{cn}（中国气象局，经 WMO SWIC）"


def test_winter_causes():
    for c in ("red", "orange", "yellow"):
        assert assess.warning_cause(f"cma_blizzard_{c}") == "snow"
        assert assess.warning_cause(f"cma_road_icing_{c}") == "snow"
        assert assess.warning_cause(f"cma_cold_wave_{c}") == "wind"  # 寒潮的標準含大風
        for t in ("blizzard", "road_icing", "cold_wave"):
            assert swic.KINDS[f"cma_{t}_{c}"] == "low"
    assert "cma_blizzard_blue" not in swic.KINDS and "cma_cold_wave_blue" not in swic.KINDS


# ---- 新機場的行政區對應 ----


def test_penglai_gale_real_sample_hits_yantai_only(ap):
    a = parse(PENGLAI_GALE)
    assert (a.kind, a.areas) == ("cma_gale_yellow", ("370614000000",))
    assert hits(a, ap) == {"YNT"}
    assert kinds([a], ap["YNT"]) == ["cma_gale_yellow"]


@pytest.mark.parametrize(
    ("code", "want"),
    [
        ("230100000000", {"HRB"}),  # 哈爾濱市台（實例：大霧）
        ("230000000000", {"HRB"}),  # 黑龍江省
        ("220000000000", {"CGQ", "NBS"}),  # 吉林省
        ("220600000000", {"NBS"}),  # 白山市
        ("210000000000", {"SHE", "DLC"}),  # 遼寧省
        ("110000000000", {"PEK", "PKX"}),  # 北京市
        ("110105000000", {"PEK"}),  # 朝陽區（首都機場街道）
        ("110115000000", {"PKX"}),  # 大興區
        ("131000000000", {"PKX"}),  # 廊坊市
        ("130000000000", {"PKX"}),  # 河北省
        ("120000000000", {"TSN"}),  # 天津市
        ("370000000000", {"YNT", "TAO"}),  # 山東省
        ("370200000000", {"TAO"}),  # 青島市
        ("370214000000", set()),  # 青島城陽區（流亭舊機場那區）：不中
        ("370684000000", set()),  # 舊的蓬萊市代碼：SWIC 現在用 370614
    ],
)
def test_north_china_area_codes(ap, code, want):
    a = parse(move(PENGLAI_GALE, "370614000000", code))
    assert hits(a, ap) == want
