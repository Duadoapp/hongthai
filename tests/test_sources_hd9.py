"""日本氣象廳（JMA）大雪警報（HD9）：防災 JSON `warning/data/r8/<office>.json` 的解析與請求。
HD16 加暴風雪特別警報（代碼 32）。"""

from __future__ import annotations

import pytest
from conftest import load_json

from hongthai.config import JmaArea
from hongthai.sources import jma

CHITOSE = JmaArea("016000", "0122400", "千歳市", "Chitose City")
SAPPORO = JmaArea("016000", "0110000", "札幌市", "Sapporo City")
EBETSU = JmaArea("016000", "0121700", "江別市", "Ebetsu City")
ENIWA = JmaArea("016000", "0123100", "恵庭市", "Eniwa City")
ISHIGAKI = JmaArea("474000", "4720700", "石垣市", "Ishigaki City")


def _kinds(ws):
    return [(w.kind, w.level, w.code, w.issued_at) for w in ws]


def test_real_response_no_snow_warnings():
    # 2026-10-20 實抓：千歲市當時有濃霧注意報（20）、土砂的注意報已解除（29），都不是要的種類
    doc = load_json("jma_r8_016000_none.json")
    assert {r["dataTypeCode"] for r in doc} == {"VPWW55", "VPWW56", "VPWW58", "VPWW59", "VPWW61"}
    for area in (CHITOSE, SAPPORO, EBETSU, ENIWA):
        assert jma.parse_area(doc, area) == []
    assert jma.parse_area(load_json("jma_r8_474000_none.json"), ISHIGAKI) == []


def test_snow_warnings_only_three_kinds_on_the_right_row():
    doc = load_json("jma_r8_016000_snow.json")
    # 千歲：大雪警報（雪的電文）＋暴風雪警報（風的電文），中的在前；取消的那筆不算
    assert _kinds(jma.parse_area(doc, CHITOSE)) == [
        ("jma_heavy_snow", "medium", "06", "2026-12-10T07:40:00Z"),
        ("jma_snowstorm", "low", "02", "2026-12-10T07:40:00Z"),
    ]
    # 札幌：雪的電文舊的那筆是大雪警報、新的那筆整份取代成大雪特別警報；風雪注意報（13）不列
    assert _kinds(jma.parse_area(doc, SAPPORO)) == [
        ("jma_heavy_snow_emergency", "high", "36", "2026-12-10T07:40:00Z"),
    ]
    # 江別：大雪注意報（12）、風雪注意報（13）不列
    assert jma.parse_area(doc, EBETSU) == []
    # 惠庭：舊的那筆發布大雪警報，新的那筆解除 → 不算
    assert jma.parse_area(doc, ENIWA) == []


def test_snowstorm_emergency_hd16():
    """HD16：暴風雪特別警報（32）→ 高、算 `snow`（和大雪特別警報同級），四語文字。"""
    from hongthai.assess import SNOW_WARNING_KINDS, warning_cause

    doc = load_json("jma_r8_016000_snow.json")
    wind = next(r for r in doc if r["dataTypeCode"] == "VPWW58")
    row = next(r for r in wind["warning"]["class20Items"] if r["areaCode"] == CHITOSE.class20)
    row["kinds"] = [{"code": "32", "status": "発表"}]  # 暴風雪警報 02 升級成特別警報
    assert _kinds(jma.parse_area(doc, CHITOSE)) == [
        ("jma_snowstorm_emergency", "high", "32", wind_issued(wind)),
        ("jma_heavy_snow", "medium", "06", "2026-12-10T07:40:00Z"),
    ]
    assert "jma_snowstorm_emergency" in SNOW_WARNING_KINDS
    assert warning_cause("jma_snowstorm_emergency") == "snow"
    assert jma.text_for("jma_snowstorm_emergency", CHITOSE) == {
        "zh-TW": "日本氣象廳暴風雪特別警報（千歳市）",
        "zh-HK": "日本氣象廳暴風雪特別警報（千歳市）",
        "zh-CN": "日本气象厅暴风雪特别警报（千歳市）",
        "en": "JMA snowstorm emergency warning (Chitose)",
    }


def wind_issued(report):
    from hongthai.timeutil import iso, parse_time

    return iso(parse_time(report["reportDatetime"]))


def test_text_four_languages():
    (w, _) = jma.parse_area(load_json("jma_r8_016000_snow.json"), CHITOSE)
    assert w.text == {
        "zh-TW": "日本氣象廳大雪警報（千歳市）",
        "zh-HK": "日本氣象廳大雪警報（千歳市）",
        "zh-CN": "日本气象厅大雪警报（千歳市）",
        "en": "JMA heavy snow warning (Chitose)",
    }
    assert jma.text_for("jma_heavy_snow_emergency", SAPPORO) == {
        "zh-TW": "日本氣象廳大雪特別警報（札幌市）",
        "zh-HK": "日本氣象廳大雪特別警報（札幌市）",
        "zh-CN": "日本气象厅大雪特别警报（札幌市）",
        "en": "JMA heavy snow emergency warning (Sapporo)",
    }
    assert jma.text_for("jma_snowstorm", JmaArea("130000", "1311100", "大田区", "Ota City")) == {
        "zh-TW": "日本氣象廳暴風雪警報（大田区）",
        "zh-HK": "日本氣象廳暴風雪警報（大田区）",
        "zh-CN": "日本气象厅暴风雪警报（大田区）",
        "en": "JMA snowstorm warning (Ota)",
    }
    assert jma.en_name("Tajiri Town") == "Tajiri"
    assert jma.en_name("Ishigaki") == "Ishigaki"


def test_old_format_rejected():
    # 2026-05-28 以前的格式（`areaTypes`）：最上層是 dict，當格式錯誤
    with pytest.raises(jma.JmaError) as e:
        jma.parse_area({"reportDatetime": "2026-05-28T04:03:00+09:00", "areaTypes": []}, CHITOSE)
    assert e.value.code == "bad_format"


class _Resp:
    def __init__(self, doc):
        self.doc = doc

    def json(self):
        return self.doc


def test_fetch_one_request_per_office(monkeypatch):
    docs = {
        "016000": load_json("jma_r8_016000_snow.json"),
        "474000": load_json("jma_r8_474000_none.json"),
    }
    asked = []

    def fake_get(url, **kw):
        asked.append(url)
        return _Resp(docs[url.rsplit("/", 1)[-1].removesuffix(".json")])

    monkeypatch.setattr(jma, "http_get", fake_get)
    data = jma.fetch([CHITOSE, ISHIGAKI, SAPPORO, EBETSU])
    assert asked == [
        "https://www.jma.go.jp/bosai/warning/data/r8/016000.json",
        "https://www.jma.go.jp/bosai/warning/data/r8/474000.json",
    ]
    assert set(data.raw) == {"016000", "474000"}
    assert [w.kind for w in data.warnings["0122400"]] == ["jma_heavy_snow", "jma_snowstorm"]
    assert data.warnings["4720700"] == [] and data.warnings["0121700"] == []
    assert [w.code for w in data.warnings["0110000"]] == ["36"]


def test_fetch_without_areas():
    with pytest.raises(jma.JmaError) as e:
        jma.fetch([])
    assert e.value.code == "no_area"


def test_bad_json(monkeypatch):
    class Bad:
        def json(self):
            raise ValueError("not json")

    monkeypatch.setattr(jma, "http_get", lambda url, **kw: Bad())
    with pytest.raises(jma.JmaError) as e:
        jma.fetch([CHITOSE])
    assert e.value.code == "bad_json"


# ---- HD52：北海道・東北・北陸的十個機場 ----


def _north_areas():
    from conftest import ROOT

    from hongthai.config import load_airports

    aps = load_airports(ROOT / "airports.json")
    return {a.icao: a.jma_area for a in aps if a.region == "japan-north"}


def test_north_airports_jma_area_matches_warnings_hd52():
    """HD52：`japan-north` 12 個機場的 `jmaArea` 對得到警報：把 HD9 假電文裡千歲市那幾列的地區代碼
    換成各機場的 `class20`，就得到同樣的大雪警報與暴風雪警報（規則不變）。"""
    import copy

    areas = _north_areas()
    assert len(areas) == 12 and all(areas.values())
    base = load_json("jma_r8_016000_snow.json")
    for icao, area in areas.items():
        doc = copy.deepcopy(base)
        for report in doc:
            for row in (report.get("warning") or {}).get("class20Items") or []:
                if row.get("areaCode") == CHITOSE.class20:
                    row["areaCode"] = area.class20
        got = [(w.kind, w.level) for w in jma.parse_area(doc, area)]
        assert got == [("jma_heavy_snow", "medium"), ("jma_snowstorm", "low")], icao
        # 原本千歲那一列已經不在，換過代碼的機場以外對不到
        if icao != "RJCC":
            assert jma.parse_area(doc, CHITOSE) == []


def test_north_airports_real_response_hd52():
    """2026-12-05 實抓石川（小松所在，office 170000）：小松市有強風注意報（15）等注意報，都不列。"""
    doc = load_json("jma_r8_170000_none.json")
    komatsu = _north_areas()["RJNK"]
    assert komatsu.office == "170000" and komatsu.class20 == "1720300"
    rows = [
        r
        for report in doc
        for r in (report.get("warning") or {}).get("class20Items") or []
        if r.get("areaCode") == komatsu.class20
    ]
    assert rows  # 這一列存在
    assert jma.parse_area(doc, komatsu) == []


def test_en_name_keeps_sub_areas_hd52():
    """市町村再分區的 `enName`（釧路市釧路、富山市平地）照原文，不拿掉 City。"""
    assert jma.en_name("Kushiro, Kushiro City") == "Kushiro, Kushiro City"
    assert jma.en_name("Plain Area of Toyama City") == "Plain Area of Toyama City"
    assert jma.en_name("Ozora Town") == "Ozora"
    assert jma.en_name("Higashikagura Town") == "Higashikagura"
    toyama = _north_areas()["RJNT"]
    assert jma.text_for("jma_heavy_snow", toyama)["en"] == (
        "JMA heavy snow warning (Plain Area of Toyama City)"
    )
    assert jma.text_for("jma_heavy_snow", toyama)["zh-TW"] == "日本氣象廳大雪警報（富山市平地）"


def test_fetch_one_request_per_office_hd52():
    """63 個機場：日本與沖繩 21 個機場各在不同的 office，一報 21 個請求（HD9 時 11 個）。"""
    from conftest import ROOT

    from hongthai.config import load_airports

    aps = [a for a in load_airports(ROOT / "airports.json") if "jma" in a.warning_sources]
    assert len(aps) == 21
    assert len({a.jma_area.office for a in aps}) == 21
