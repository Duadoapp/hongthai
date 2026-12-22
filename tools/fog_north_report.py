"""北方機場模式層霧規則（HD61）的回測：改之前、改之後各亮多少，少亮的格後來怎麼了。

在 repo 根目錄跑（`data` 是 `data` 分支的 checkout，底下有 `history/`）：

    python -m tools.fog_north_report --archive data --from 2026-10-20 --to 2026-12-22

純讀、只印 Markdown 到標準輸出，不連網、不改任何檔案。METAR 的讀法借 `tools/snow_report.py`。

- 機場：`airports.json` 裡 `modelFogNeedsOfficial` 是真的（28 個；12/6 以前的快照只有 6 個）
- **兩種規則都從快照重算**，所以 HD61 上線前後的快照可以一起用。只動依據是模式層的格：
  「改之後」＝拿掉霧（`causes` 除了 `fog` 還有別的才亮）、「改之前」＝再加上 GFS 能見度
  （`model.gfs.visibilityM`）< 1,000 公尺 → 中。官方層的格兩種一樣
- 沒有北方機場的停飛紀錄（`history/cancellations/` 只有桃園、松山、高雄、香港、澳門），用兩種實測
  代替：
  - **METAR**：格內各筆觀測的最低能見度（每報抓一次、一格大約一筆，所以低能見度是下限）
  - **官方後來怎麼說**：同一格在 30 小時內的那幾報，官方層（TAF、第一格 METAR）的霧或雪有沒有達中
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT / "src", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from hongthai.config import Airport, Thresholds, load_airports  # noqa: E402
from hongthai.timeutil import parse_time  # noqa: E402
from tools import calibration_report as cal  # noqa: E402
from tools import snow_report as snow  # noqa: E402

RANK = {"low": 0, "medium": 1, "high": 2, "confirmed": 3}
SLOT = timedelta(hours=6)
FAR_H = 30  # 官方層管到 30 小時；之後只有模式層
TH = Thresholds()
VIS_BINS = ((1000, "< 1,000 公尺"), (1600, "1,000–1,600"), (5000, "1,600–5,000"))
VIS_REST = "≥ 5,000 公尺"


@dataclass(frozen=True)
class Row:
    icao: str
    start: datetime
    run: datetime
    lead: float  # 小時
    old: int  # 改之前的等級（`RANK`）
    new: int  # 改之後
    official: int | None  # 官方層的霧或雪（取高）；依據不是官方層、沒有 `wx` 是 None

    @property
    def fog_only(self) -> bool:
        return self.old >= 1 and self.new == 0

    @property
    def key(self) -> tuple[str, datetime]:
        return self.icao, self.start


def slot_row(icao: str, run: datetime, s: dict) -> Row | None:
    start, end = parse_time(s.get("from")), parse_time(s.get("to"))
    level = s.get("level")
    if start is None or end is None or end <= run or level not in RANK:
        return None
    old = new = RANK[level]
    official = None
    if s.get("basis") == "model":
        others = [c for c in s.get("causes") or [] if c != "fog"]
        new = min(new, 1) if others and new < 2 else new if others else 0
        vis = snow._num(((s.get("model") or {}).get("gfs") or {}).get("visibilityM"))
        old = max(new, 1 if vis is not None and vis < TH.fog_medium_vis_m else 0)
    elif s.get("basis") == "official":
        wx = (s.get("official") or {}).get("wx")
        if isinstance(wx, dict):
            official = max(RANK.get(wx.get(k) or "low", 0) for k in ("fog", "snow"))
    return Row(icao, start, run, (start - run).total_seconds() / 3600, old, new, official)


def load(history: Path, start: datetime, end: datetime, icaos: Iterable[str]) -> list[Row]:
    want = set(icaos)
    out = []
    for stamp, path in cal.snapshot_files(history, start, end):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        run = parse_time(doc.get("generatedAt")) or stamp
        for a in doc.get("airports") or []:
            if a.get("icao") in want:
                rows = (slot_row(a["icao"], run, s) for s in a.get("slots") or [])
                out += [r for r in rows if r is not None]
    return out


def load_metars(history: Path, start: datetime, end: datetime) -> dict[str, dict[datetime, int]]:
    """機場 → 觀測時間 → 能見度（公尺）。"""
    out: dict[str, dict[datetime, int]] = defaultdict(dict)
    for path in sorted((history / "raw").glob("*/*-metar.json")):
        if not f"{start:%Y-%m-%d}" <= path.parent.name <= f"{end:%Y-%m-%d}":
            continue
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for r in rows if isinstance(rows, list) else []:
            obs = snow.raw_obs(r) if isinstance(r, dict) else None
            if obs is not None and obs.vis_m is not None:
                out[obs.icao][obs.time] = obs.vis_m
    return out


def slot_vis(metars: dict[str, dict[datetime, int]], key: tuple[str, datetime]) -> int | None:
    icao, start = key
    return min(
        (v for t, v in metars.get(icao, {}).items() if start <= t < start + SLOT), default=None
    )


def vis_bin(v: int) -> str:
    return next((name for top, name in VIS_BINS if v < top), VIS_REST)


def lights(rows: Iterable[Row]) -> dict[tuple[str, datetime], tuple[int, int]]:
    """每報每機場的 5 天燈（全部格取最高）：（改之前, 改之後）。"""
    out: dict[tuple[str, datetime], tuple[int, int]] = {}
    for r in rows:
        a, b = out.get((r.icao, r.run), (0, 0))
        out[(r.icao, r.run)] = (max(a, r.old), max(b, r.new))
    return out


def official_outcome(rows: Iterable[Row]) -> dict[tuple[str, datetime], bool]:
    """有官方結果的格 → 官方的霧或雪有沒有達中（任一報）。"""
    out: dict[tuple[str, datetime], bool] = {}
    for r in rows:
        if r.official is not None:
            out[r.key] = out.get(r.key, False) or r.official >= 1
    return out


def ratio(n: int, d: int) -> str:
    return f"{n}/{d}（{n / d:.0%}）" if d else "-"


def summary(rows: Sequence[Row], metars: dict[str, dict[datetime, int]]) -> dict:
    """一群機場的數字（`render` 用，測試也直接看這個）。"""
    lt = list(lights(rows).values())
    outcome = official_outcome(rows)
    far = [r for r in rows if r.lead >= FAR_H and r.key in outcome]
    lit = {r.key for r in far if r.fog_only}
    events = {k for k in {r.key for r in far} if outcome[k]}
    fog_vis: Counter[str] = Counter()
    for key in {r.key for r in rows if r.fog_only}:
        v = slot_vis(metars, key)
        fog_vis["沒有 METAR" if v is None else vis_bin(v)] += 1
    low = {k for k in {r.key for r in rows} if (v := slot_vis(metars, k)) is not None and v < 1000}
    return {
        "slots": len(rows),
        "old": sum(r.old >= 1 for r in rows),
        "new": sum(r.new >= 1 for r in rows),
        "lights": len(lt),
        "lightsOld": sum(a >= 1 for a, _ in lt),
        "lightsNew": sum(b >= 1 for _, b in lt),
        "fogLit": len(lit),
        "fogLitConfirmed": sum(outcome[k] for k in lit),
        "events": len(events),
        "eventsOld": len({r.key for r in far if r.old >= 1} & events),
        "eventsNew": len({r.key for r in far if r.new >= 1} & events),
        "fogVis": dict(fog_vis),
        "lowVis": len(low),
        "lowVisOld": len({r.key for r in rows if r.old >= 1} & low),
        "lowVisNew": len({r.key for r in rows if r.new >= 1} & low),
    }


def render(rows: Sequence[Row], metars: dict, airports: Sequence[Airport]) -> str:
    region = {a.icao: a.region for a in airports}
    iata = {a.icao: a.iata for a in airports}
    groups = [("全部", list(rows))]
    groups += [
        (g, [r for r in rows if region[r.icao] == g]) for g in dict.fromkeys(region.values())
    ]
    out = [
        f"{len({r.run for r in rows})} 報、{len({r.icao for r in rows})} 個機場",
        "",
        "| 地區（改前→改後） | 中以上的格 | 5 天燈中以上（每報每機場） | "
        "30 h 以外只因模式霧亮過的格，後來官方也達中 | 官方達中的格，30 h 以前亮過 | "
        "METAR < 1,000 公尺的格，亮過 |",
        "|---|---|---|---|---|---|",
    ]
    for name, rs in groups:
        if not rs:
            continue
        s = summary(rs, metars)
        out.append(
            f"| {name} | {ratio(s['old'], s['slots'])} → {ratio(s['new'], s['slots'])} | "
            f"{ratio(s['lightsOld'], s['lights'])} → {ratio(s['lightsNew'], s['lights'])} | "
            f"{ratio(s['fogLitConfirmed'], s['fogLit'])} | "
            f"{ratio(s['eventsOld'], s['events'])} → {ratio(s['eventsNew'], s['events'])} | "
            f"{ratio(s['lowVisOld'], s['lowVis'])} → {ratio(s['lowVisNew'], s['lowVis'])} |"
        )
    vis = summary(rows, metars)["fogVis"]
    out += [
        "",
        "少亮的格（不重複）實測最低能見度：" + "、".join(f"{k} {n}" for k, n in vis.items()),
    ]
    out += ["", "| 機場 | 5 天燈中以上 改前→改後 |", "|---|---|"]
    by = defaultdict(list)
    for (icao, _), v in lights(rows).items():
        by[icao].append(v)
    for icao in sorted(by, key=lambda i: (region[i], i)):
        v = by[icao]
        a, b = sum(x >= 1 for x, _ in v), sum(y >= 1 for _, y in v)
        out.append(f"| {iata[icao]} | {ratio(a, len(v))} → {ratio(b, len(v))} |")
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="北方機場模式層霧規則（HD61）的回測")
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    args = p.parse_args(argv)
    start = datetime.fromisoformat(args.start).replace(tzinfo=UTC)
    end = datetime.fromisoformat(args.end).replace(tzinfo=UTC) + timedelta(days=1)
    airports = [
        a for a in load_airports(ROOT / "airports.json") if a.thresholds.model_fog_needs_official
    ]
    history = args.archive / "history"
    rows = load(history, start, end, [a.icao for a in airports])
    print(render(rows, load_metars(history, start, end), airports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
