"""`tools/winter_review.py`（HD65）：實測的判讀、提前時間、漏掉與誤報、模擬、健康狀況。"""

from __future__ import annotations

import json
from datetime import timedelta

from conftest import utc

from hongthai.config import Runway
from hongthai.timeutil import iso
from tools import winter_review as wr

DAY = utc(2026, 12, 10)
H = timedelta(hours=1)
RUNWAYS = [Runway("18/36", (180.0, 360.0))]


def metar(t, wind=5, gust=None, wdir=360, vis=9999, wx=(), ceiling=None) -> dict:
    return {
        "observedAt": iso(t),
        "windDirDeg": wdir,
        "windKt": wind,
        "gustKt": gust,
        "raw": f"{t:%d%H} {vis}",
        "visibilityM": vis,
        "wx": list(wx),
        "ceilingFt": ceiling,
    }


def model(mid="ifs", wind=10.0, gust=15.0, cross=5.0, est=False, **levels) -> dict:
    lv = {"wind": "low", "rain": "low", "snow": "low", "fog": None} | levels
    return {
        "id": mid,
        "windKt": wind,
        "gustKt": gust,
        "gustEstimated": est,
        "crosswindKt": cross,
        "rain6hMm": 0.0,
        "ptype": "none",
        "levels": lv,
    }


def slot(start, level="low", basis="model", causes=(), models=(), vis=9999, official=None) -> dict:
    return {
        "from": iso(start),
        "to": iso(start + 6 * H),
        "level": level,
        "basis": basis,
        "causes": list(causes),
        "official": official,
        "model": {"level": level, "gfs": {"visibilityM": vis}, "models": list(models)},
    }


def row(start, run, level="low", icao="RJCC", basis="model", causes=()) -> wr.Row:
    lead = (start - run) / H
    b = wr.cal.bucket_of(lead)
    return wr.Row(
        icao, start, run, lead, b, level, basis, None, None, tuple(causes), {}, {"now": 0}
    )


def truth(*obs) -> wr.Truth:
    return wr.truth_of([wr.metar_of(o) for o in obs], RUNWAYS)


def test_truth_uses_official_rules():
    assert truth(metar(DAY)).level == 0 and truth(metar(DAY)).calm
    assert truth(metar(DAY, 20, 38)).levels["wind"] == 1  # 順著跑道，陣風 ≥ 37
    assert truth(metar(DAY, 20, 34, wdir=270)).levels["wind"] == 2  # 正側風 ≥ 33
    t = truth(metar(DAY, vis=9999), metar(DAY + H, vis=300, wx=["+SN"]))
    assert (t.levels["snow"], t.levels["fog"], t.causes) == (2, 2, ["snow", "fog"])
    assert t.first == DAY and t.raw.endswith(" 300") and not t.calm
    assert truth(metar(DAY, vis=2000, wx=["-SN"])).level == 0
    assert not truth(metar(DAY, vis=2000, wx=["-SN"])).calm


def test_lead_streak_breaks_on_a_dark_run():
    """120 小時前亮、30 小時前沒亮、12 小時前又亮：連續只算 12 小時；觀測之後的報不看。"""
    s = DAY + 120 * H
    first = s + H
    rows = [row(s, DAY, "medium"), row(s, s - 30 * H), row(s, s - 11 * H, "high")]
    ld = wr.lead_of([*rows, row(s, s + 2 * H, "high")], first)
    assert (ld.any_lit, ld.streak, ld.last_lit, ld.runs, ld.lit_runs) == (121, 12, True, 3, 2)
    assert wr.lead_of(rows[:2], first).streak is None
    assert wr.lead_of([row(s, s + 2 * H)], first) is None


def test_misses_and_false_alarms():
    bad, calm = DAY + 24 * H, DAY + 48 * H
    ts = {
        ("RJCC", bad): truth(metar(bad + H, vis=300)),
        ("RJCC", calm): truth(metar(calm + H)),
    }
    by = {
        ("RJCC", bad): [row(bad, DAY), row(bad, DAY + 12 * H, "medium")],
        ("RJCC", calm): [row(calm, DAY, "high", causes=["wind"]), row(calm, DAY + 6 * H)],
    }
    (m,) = wr.misses(by, ts, {"RJCC"})
    assert (m.detail["darkRuns"], m.detail["runs"], m.detail["lastDarkSlots"]) == (1, 2, 0)
    assert m.score == 1.0  # 實測高（2）× 一半的報沒亮、最後一報有亮
    (f,) = wr.false_alarms(by, ts, {"RJCC"})
    assert (f.starts, f.score, f.detail["causes"]) == ([calm], 3.0, {"wind": 1})
    ts[("RJCC", calm + 6 * H)] = truth(metar(calm + 7 * H, vis=800))  # 下一格就起霧：不算誤報
    assert wr.false_alarms(by, ts, {"RJCC"}) == []


def test_scenarios():
    def sim(key, s, base=0):
        return wr.SCENARIOS[key][1](s, base)

    taf = {"level": "low", "gustKt": 35, "warnings": ["cma_blizzard_yellow"]}
    windy = model()
    windy["levels"]["wind"] = "medium"
    s = slot(DAY, "medium", models=[windy], official=taf) | {"basis": "official"}
    assert [sim(k, s) for k in ("now", "max", "maxwind", "taf35", "warnsnow", "warnwind")] == [
        0, 1, 1, 1, 1, 0,
    ]  # fmt: skip
    assert sim("oldfog", slot(DAY, vis=900)) == 1 and sim("oldfog", s) == 0
    # 估算陣風的模式：側風 30 節（平均風只有一半）→ 改用平均風就不到門檻；有自己陣風的模式不變
    est = model("aifs", wind=18.0, gust=36.0, cross=30.0, est=True)
    own = model("ifs", wind=20.0, gust=36.0, cross=30.0)
    assert sim("meancross", slot(DAY, "medium", models=[est]), 1) == 0
    assert sim("meancross", slot(DAY, "medium", models=[own]), 1) == 1
    assert sim("cross33", slot(DAY, "medium", models=[own]), 1) == 0
    assert sim("meancross", slot(DAY, "medium"), 1) == 1  # 沒有 models[] 的舊快照不動
    snowy = model() | {"ptype": "snow", "rain6hMm": 4.0}
    assert (sim("snow3", slot(DAY, models=[snowy])), sim("now", slot(DAY, models=[snowy]))) == (
        1,
        0,
    )


def test_without_model_fog():
    assert wr.without_model_fog(slot(DAY, "medium", causes=["fog"])) == 0
    assert wr.without_model_fog(slot(DAY, "medium", causes=["wind", "fog"])) == 1
    assert wr.without_model_fog(slot(DAY, "medium", "official", causes=["fog"])) == 1


def test_merge_keeps_the_handwritten_part():
    first = wr.merge("", f"{wr.MARK}\n甲\n")
    assert first == f"{wr.MARK}\n甲\n"
    assert wr.merge(f"# 結論\n\n{first}", f"{wr.MARK}\n乙\n") == f"# 結論\n\n{wr.MARK}\n乙\n"


def test_review_end_to_end(tmp_path, capsys):
    """兩報、一個北方機場：格數、429、缺的排程報、Gemini 的 429 都數得到。"""
    h = tmp_path / "history"
    (h / "timing").mkdir(parents=True)
    lines = []
    for run, reason in ((DAY + timedelta(hours=1, minutes=6), "hourly"), (DAY + 13.1 * H, None)):
        first = run.replace(hour=run.hour // 6 * 6, minute=0)
        ai = {"claude": {"status": "ok"}, "gemini": {"status": "error", "error": "http_429"}}
        doc = {
            "generatedAt": iso(run),
            "runs": {"ecmwf": None, "aifs": iso(DAY), "aigfs": iso(DAY)},
            "airports": [
                {
                    "icao": "RJCC",
                    "metar": metar(run.replace(minute=0), vis=300 if reason is None else 9999),
                    "slots": [slot(first + 6 * i * H, "medium", causes=["snow"]) for i in range(4)],
                    "ai": ai,
                }
            ],
        }
        (h / f"{run:%Y%m%dT%H%M}Z.json").write_text(json.dumps(doc), "utf-8")
        om = {"ok": reason is None, "parts": {"forecast": reason is None, "ensemble": True}}
        om["attempts"] = [{"status": 200 if reason is None else 429, "reason": reason}]
        rec = {
            "start": {"trigger": "cloudflare", "slot": iso(run.replace(minute=5)), "ok": True},
            "openmeteo": om,
            "ai": {"ok": True, "calls": {"claude": 1, "gemini": 3}},
            "done": {"ok": True, "seconds": 300.0},
        }
        lines += [json.dumps({"run": iso(run), "source": k} | v) for k, v in rec.items()]
    (h / "timing" / "2026-12.jsonl").write_text("\n".join(lines) + "\n", "utf-8")
    js = tmp_path / "out.json"
    args = ["--archive", str(tmp_path), "--from", "2026-12-10", "--to", "2026-12-10"]
    assert wr.main([*args, "--json", str(js)]) == 0
    md = capsys.readouterr().out
    assert md.startswith(wr.MARK) and "實測達中以上的格 1 個" in md
    d = json.loads(js.read_text("utf-8"))
    assert d["health"]["missing"] == ["2026-12-10T08:25:00Z"]
    assert [x["reason"] for x in d["health"]["openmeteo"]["http429"]] == ["hourly"]
    assert d["health"]["openmeteo"]["partial"] == 1
    assert d["ai"][0]["models"]["gemini"]["status"] == {"http_429": 1}
    assert d["sims"]["north"]["now"]["all"] == {"hit": 1, "false": 0, "miss": 0, "quiet": 0}
