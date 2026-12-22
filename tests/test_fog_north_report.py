"""`tools/fog_north_report.py`（HD61 的回測工具）：兩種規則重算、少亮的格對實測。"""

from __future__ import annotations

import json
from datetime import timedelta

from conftest import utc

from hongthai.timeutil import iso
from tools import fog_north_report as rpt

DAY = utc(2026, 12, 10)


def slot(start, level="low", basis="model", causes=(), vis=9999, wx=None) -> dict:
    return {
        "from": iso(start),
        "to": iso(start + timedelta(hours=6)),
        "level": level,
        "basis": basis,
        "causes": list(causes),
        "official": None if wx is None else {"wx": wx},
        "model": {"gfs": {"visibilityM": vis}},
    }


def write(history, run, slots, icao="RJCC") -> None:
    doc = {"generatedAt": iso(run), "airports": [{"icao": icao, "slots": slots}]}
    history.mkdir(parents=True, exist_ok=True)
    (history / f"{run:%Y%m%dT%H%M}Z.json").write_text(json.dumps(doc), "utf-8")


def test_slot_row_recomputes_both_rules():
    """HD61 前的快照（等級含霧）與之後的快照（等級已經不含霧）算出來一樣。"""
    far = DAY + timedelta(hours=60)

    def pair(**kw):
        r = rpt.slot_row("RJCC", DAY, slot(far, **kw))
        return r.old, r.new

    assert pair(level="medium", causes=["fog"], vis=300) == (1, 0)  # HD61 前
    assert pair(level="low", vis=300) == (1, 0)  # HD61 後：同一格
    assert pair(level="medium", causes=["snow", "fog"], vis=300) == (1, 1)
    assert pair(level="high", causes=["wind", "fog"], vis=300) == (2, 2)
    assert pair(level="low", vis=1000) == (0, 0)
    # 官方層的格兩種規則一樣
    fog = {"fog": "medium", "snow": "low"}
    r = rpt.slot_row("RJCC", DAY, slot(DAY, "medium", "official", ["fog"], 300, fog))
    assert (r.old, r.new, r.official) == (1, 1, 1)
    assert rpt.slot_row("RJCC", DAY, slot(DAY - timedelta(hours=6))) is None  # 已經結束
    assert rpt.slot_row("RJCC", DAY, slot(far, level="unknown", basis="none")) is None


def test_report_counts(tmp_path, capsys):
    """兩格三天前只因霧亮中：一格後來 TAF 也報霧、一格沒有。"""
    h = tmp_path / "history"
    a, b = DAY + timedelta(hours=72), DAY + timedelta(hours=78)
    write(h, DAY, [slot(a, "medium", causes=["fog"], vis=200), slot(b, vis=200)])
    late = a - timedelta(hours=6)
    write(
        h,
        late,
        [
            slot(a, "medium", "official", ["fog"], 200, {"fog": "medium", "snow": "low"}),
            slot(b, "low", "official", [], 200, {"fog": "low", "snow": "low"}),
        ],
    )
    raw = h / "raw" / f"{a:%Y-%m-%d}"
    raw.mkdir(parents=True)
    obs = {"icaoId": "RJCC", "reportTime": iso(a + timedelta(hours=1)), "visib": 0.5}
    (raw / "0100Z-metar.json").write_text(json.dumps([obs]), "utf-8")

    rows = rpt.load(h, DAY, DAY + timedelta(days=5), ["RJCC"])
    s = rpt.summary(rows, rpt.load_metars(h, DAY, DAY + timedelta(days=5)))
    assert (s["slots"], s["old"], s["new"]) == (4, 3, 1)
    assert (s["fogLit"], s["fogLitConfirmed"]) == (2, 1)
    assert (s["events"], s["eventsOld"], s["eventsNew"]) == (1, 1, 0)
    # 那格實測 800 公尺：改之前三天前就亮，改之後靠 TAF 還是亮過
    assert (s["lowVis"], s["lowVisOld"], s["lowVisNew"]) == (1, 1, 1)
    assert s["fogVis"] == {"< 1,000 公尺": 1, "沒有 METAR": 1}
    assert (s["lights"], s["lightsOld"], s["lightsNew"]) == (2, 2, 1)

    args = ["--archive", str(tmp_path), "--from", "2026-12-10", "--to", "2026-12-14"]
    assert rpt.main(args) == 0
    text = capsys.readouterr().out
    assert "| 全部 | 3/4（75%） → 1/4（25%） |" in text and "| CTS |" in text
