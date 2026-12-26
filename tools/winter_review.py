"""冬季上線回顧（HD65）：北方機場的燈號對機場實測、漏掉與誤報、門檻模擬、每報的健康狀況。

在 repo 根目錄跑（`data` 是 `data` 分支的 checkout，底下有 `history/`）：

    python -m tools.winter_review --archive data --from 2026-12-06 --to 2026-12-26 \\
      [--split 2026-12-22T20:00Z] [--compare 2026-10-18 2026-11-10] \\
      [--out report/winter-review-2026-12.md] \\
      [--json report/winter-review-2026-12.json]

純讀、不連網，不改 `assess.py`、門檻、每報的輸出。`--out` 只換掉檔案裡 `MARK` 那一行以後的內容
（前面的結論與例子是人寫的），沒給就印在標準輸出。

- 分桶、去重、Wilson 區間、停飛實測都借 `tools/calibration_report.py`（HD46），定義一樣：一格＝一個
  機場一個 UTC 6 小時格、提前時間五段、同一（機場、格、段）只留最靠近那段中間的一報
- **北方 28 個機場沒有停飛紀錄**（`history/cancellations/` 只有桃園、松山、高雄、香港、澳門），所以
  北方的「出事」用機場實測代替：那格的 METAR 照官方層的規則（`assess`：陣風、側風、雪、霧、雨）
  自己就達中（或高）。METAR 每報抓一次，一格大約一筆，所以出事的格是**下限**；積雪、除冰、關跑道
  造成的取消看不到
- 避免自己驗自己：只拿**那格第一筆 METAR 觀測之前**產出的預報來比（第一格的官方層會用到 METAR）
- 模擬（`SCENARIOS`）從快照重算：往上加的只動提到的那一條；側風兩種把模式層的風重新投票（快照沒有
  WeatherNext 3 的風速，重投時不算它）
- 誤報：燈亮中以上的一段（同機場相鄰的格合成一段），整段與前後各一格的 METAR 都離門檻很遠
  （`calm`）；用「亮燈的報 × 格」排序，高算三倍
- 每報的健康狀況讀 `history/timing/*.jsonl`，AI 評了幾個機場讀 `history/ai/<日期>.json`
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT / "src", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from hongthai import assess  # noqa: E402
from hongthai.config import Airport, Thresholds, load_airports  # noqa: E402
from hongthai.sources.taf import Metar  # noqa: E402
from hongthai.timeutil import iso, parse_time  # noqa: E402
from tools import calibration_report as cal  # noqa: E402

MARK = "<!-- 以下由 tools/winter_review.py 產生，不要手改 -->"
NORTH = ("japan-north", "korea", "north-china")
REGION_NAMES = {"japan-north": "北海道・東北・北陸", "korea": "韓國", "north-china": "華北・東北"}
OLD_NORTH = frozenset({"RJCC", "RJSS", "RKSI", "RKSS", "RKPK", "RKPC"})  # HD52 以前就有的
CAUSES = ("wind", "snow", "fog", "rain")
RANK = {"low": 0, "medium": 1, "high": 2, "confirmed": 2}
SLOT = timedelta(hours=6)
TH = Thresholds()
SLOTS_UTC = ("01:05", "08:25", "13:05", "20:25")  # Worker 的四個排程
SOURCES = (
    "ecmwf", "gfs", "aifs", "aigfs", "openmeteo", "taf", "hko", "cwa", "smg", "nws", "jma",
    "cwaTyphoon", "jmaTyphoon", "swic", "flights", "tdx", "wn3",
)  # fmt: skip
SNOW_WARNINGS = ("cma_blizzard_", "cma_road_icing_", "jma_snowstorm", "kma_heavy_snow_warning")
WIND_WARNINGS = ("cma_gale_", "jma_storm", "kma_strong_wind_")


# ---- 實測 ----


@dataclass(frozen=True)
class Truth:
    levels: dict[str, int]  # 四類各自的等級
    first: datetime  # 格內第一筆觀測
    vis: float | None
    gust: float
    ceiling: float | None
    heavy_snow: bool  # 中雪以上（`SN`、`+SN`…，不含 `-SN`）
    raw: str  # 最嚴重的那筆（同級取最早）

    @property
    def level(self) -> int:
        return max(self.levels.values())

    @property
    def causes(self) -> list[str]:
        return [c for c in CAUSES if self.levels[c] >= 1]

    @property
    def calm(self) -> bool:
        """離門檻很遠：能見度 ≥ 5,000 公尺、陣風 < 30 節、雲底 > 500 呎、沒有中雪以上。"""
        return (
            (self.vis is None or self.vis >= 5000)
            and self.gust < 30
            and (self.ceiling is None or self.ceiling > 500)
            and not self.heavy_snow
        )


def metar_of(m: object) -> Metar | None:
    if not isinstance(m, dict) or (t := parse_time(m.get("observedAt"))) is None:
        return None
    return Metar(
        t,
        m.get("windDirDeg"),
        m.get("windKt"),
        m.get("gustKt"),
        str(m.get("raw") or ""),
        m.get("visibilityM"),
        tuple(m.get("wx") or ()),
        m.get("ceilingFt"),
    )


def truth_of(obs: Iterable[Metar], runways: Sequence) -> Truth:
    rows = sorted(obs, key=lambda o: o.observed)
    levels = dict.fromkeys(CAUSES, 0)
    worst = (-1, "")
    for o in rows:
        one = dict.fromkeys(CAUSES, 0)
        cross = assess.crosswind_kt(o.gust_kt or o.wind_kt, o.wdir, runways)
        wind = assess.max_level(
            [assess.taf_level(o.wind_kt, o.gust_kt, TH), assess.crosswind_level(cross, TH)]
        )
        wx = assess.official_wx([o], TH)
        for c, lv in (("wind", wind), *((c, wx[c]) for c in ("snow", "fog", "rain"))):
            one[c] = RANK[lv or "low"]
            levels[c] = max(levels[c], one[c])
        if max(one.values()) > worst[0]:
            worst = (max(one.values()), o.raw)
    return Truth(
        levels,
        rows[0].observed,
        min((o.vis_m for o in rows if o.vis_m is not None), default=None),
        max(max(o.gust_kt or 0, o.wind_kt or 0) for o in rows),
        min((o.ceiling_ft for o in rows if o.ceiling_ft is not None), default=None),
        any("SN" in w and not w.startswith(("-", "VC")) for o in rows for w in o.wx),
        worst[1],
    )


def slot_start(t: datetime) -> datetime:
    return t.replace(hour=t.hour // 6 * 6, minute=0, second=0, microsecond=0)


# ---- 模擬 ----


def _off(s: dict) -> dict:
    return s.get("official") or {}


def scen_max(s: dict) -> int:
    """30 小時內官方與模式取較高（不讓 TAF 的低蓋掉模式的中、高）。"""
    return RANK.get((s.get("model") or {}).get("level"), 0) if s.get("official") else 0


def _model_wind(s: dict) -> int:
    """模式層只看風的投票（`models[]` 的 `levels.wind`；WN3 只公開整體等級，不算）。"""
    cats, _ = assess.model_vote((s.get("model") or {}).get("models") or [])
    return RANK.get(cats.get("wind"), 0)


def scen_max_wind(s: dict) -> int:
    """同上，但只有風：TAF 說低、模式的風說中以上才補亮。"""
    return _model_wind(s) if s.get("official") else 0


def scen_taf35(s: dict) -> int:
    """官方層（TAF）陣風 ≥ 35 節就算中（現在 37 節）。"""
    return int((_off(s).get("gustKt") or 0) >= 35)


def _snow_vote(mm: float) -> Callable[[dict], int]:
    def f(s: dict) -> int:
        if s.get("official"):
            return 0
        th = Thresholds(model_snow_medium_mm6h=mm)
        levels = [
            assess.snow_model_level(e.get("rain6hMm"), e.get("ptype"), th)
            for e in (s.get("model") or {}).get("models") or []
            if e.get("id") not in assess.non_voting() and e.get("ptype") is not None
        ]
        return RANK.get(assess.vote(levels), 0)

    return f


def scen_warn_snow(s: dict) -> int:
    """現在只列出的雪類警報（中國暴雪、道路結冰，日本暴風雪，韓國大雪）升成中。"""
    return int(any(k.startswith(SNOW_WARNINGS) for k in _off(s).get("warnings") or []))


def scen_warn_wind(s: dict) -> int:
    """現在只列出的風類警報（中國大風、日本暴風、韓國強風）升成中。"""
    return int(any(k.startswith(WIND_WARNINGS) for k in _off(s).get("warnings") or []))


def scen_old_fog(s: dict) -> int:
    """HD61 以前：模式層的格 GFS 能見度 < 1,000 公尺就是中。"""
    if s.get("basis") != "model":
        return 0
    vis = ((s.get("model") or {}).get("gfs") or {}).get("visibilityM")
    return int(isinstance(vis, int | float) and vis < TH.fog_medium_vis_m)


def without_model_fog(s: dict) -> int:
    """HD61 之後的等級（只用在北方機場）：模式層的格拿掉霧，只因霧亮的變低。"""
    lv = RANK[s["level"]]
    if s.get("basis") != "model":
        return lv
    others = [c for c in s.get("causes") or [] if c != "fog"]
    return lv if others else 0


def _rewind(wind_of: Callable[[dict], str | None]) -> Callable[[dict, int], int]:
    """模式層的格用 `wind_of(models[] 一筆)` 重判風、重新投票；雪、雨、霧照舊（北方機場的模式霧照
    HD61 不算）。官方層的格、HD14 以前沒有 `models[]` 的快照不動。WeatherNext 3 沒有公開風速、不能
    重判，不算進重投的票。"""

    def f(s: dict, base: int) -> int:
        entries = [e for e in (s.get("model") or {}).get("models") or [] if e.get("levels")]
        if s.get("basis") != "model" or not entries:
            return base
        redo = []
        for e in entries:
            lv = {**e["levels"], "wind": wind_of(e)}
            redo.append({**e, "levels": lv | ({"fog": None} if s.get("noFog") else {})})
        cats, _ = assess.model_vote(redo)
        return max(RANK.get(v, 0) for v in cats.values())

    return f


def _wind(e: dict, cross: float | None, th: Thresholds = TH) -> str | None:
    if e.get("id") in assess.ONLY_HIGH:
        return (e.get("levels") or {}).get("wind")
    return assess.max_level(
        [assess.gust_level(e.get("gustKt"), th), assess.crosswind_level(cross, th)]
    )


def wind_same(e: dict) -> str | None:
    return (e.get("levels") or {}).get("wind")


def wind_mean_cross(e: dict) -> str | None:
    """沒有自己陣風的模式（估算陣風），側風改用平均風算；陣風規則不變。"""
    x, w, g = e.get("crosswindKt"), e.get("windKt"), e.get("gustKt")
    # HD67 上線以後的報，那幾個模式的側風本來就是平均風
    mean = e.get("crosswindBasis") == "mean"
    if e.get("gustEstimated") and not mean and x is not None and w is not None and g:
        x = x * w / g
    return _wind(e, x)


TH_CROSS = Thresholds(crosswind_medium_kt=33, crosswind_high_kt=40)


def wind_cross33(e: dict) -> str | None:
    """模式層的側風門檻 27／33 → 33／40 節。"""
    return _wind(e, e.get("crosswindKt"), TH_CROSS)


def _raise(f: Callable[[dict], int]) -> Callable[[dict, int], int]:
    return lambda s, base: max(base, f(s))


# 名稱 → （說明, （格, 現在規則的等級）→ 新的等級）
SCENARIOS: dict[str, tuple[str, Callable[[dict, int], int]]] = {
    "now": ("現在的規則（HD61）", lambda s, base: base),
    "oldfog": ("HD61 以前的規則（模式霧直接算中）", _raise(scen_old_fog)),
    "max": ("30 小時內官方與模式取較高", _raise(scen_max)),
    "maxwind": ("30 小時內只有風取較高", _raise(scen_max_wind)),
    "taf35": ("TAF 陣風 ≥ 35 節算中（現在 37）", _raise(scen_taf35)),
    "snow3": ("模式雪量 ≥ 3 mm／6 h 算中（現在 5）", _raise(_snow_vote(3))),
    "warnsnow": ("只列出的雪類警報升成中", _raise(scen_warn_snow)),
    "warnwind": ("只列出的風類警報升成中", _raise(scen_warn_wind)),
    "revote": ("（對照）模式層只拿掉 WeatherNext 3 重投", _rewind(wind_same)),
    "meancross": ("估算陣風的模式，側風改用平均風", _rewind(wind_mean_cross)),
    "cross33": ("模式層側風門檻 33／40 節（現在 27／33）", _rewind(wind_cross33)),
    "both": (
        "TAF 陣風 35 節＋估算陣風的模式側風用平均風",
        lambda s, base: max(_rewind(wind_mean_cross)(s, base), scen_taf35(s)),
    ),
}


# ---- 讀快照 ----


@dataclass(frozen=True)
class Row:
    airport: str
    start: datetime
    run: datetime
    lead: float
    bucket: int
    level: str
    basis: str
    official: str | None
    model: str | None
    causes: tuple[str, ...]
    gusts: dict[str, float]  # `ifs`（自己的陣風）、`aifs`（估算陣風）
    sims: dict[str, int]

    @property
    def rank(self) -> int:
        return RANK[self.level]


@dataclass
class Data:
    runs: list[datetime] = field(default_factory=list)
    rows: list[Row] = field(default_factory=list)
    obs: dict[str, dict[datetime, Metar]] = field(default_factory=lambda: defaultdict(dict))
    dead: dict[str, list[str]] = field(default_factory=dict)  # 報 → 完全沒有資料的模式
    ai: dict[str, dict[str, Counter]] = field(default_factory=dict)  # 報 → 哪家 → 狀態
    rated: dict[str, dict[str, list[str]]] = field(default_factory=dict)  # 報 → 哪家 → 評完的


def load(history: Path, start: datetime, end: datetime, north: set[str]) -> Data:
    d = Data()
    for stamp, path in cal.snapshot_files(history, start, end):
        doc = json.loads(path.read_text(encoding="utf-8"))
        run = parse_time(doc.get("generatedAt")) or stamp
        d.runs.append(run)
        d.dead[iso(run)] = [m for m in ("ecmwf", "aifs", "aigfs") if not doc["runs"].get(m)]
        d.ai[iso(run)] = {k: Counter() for k in cal.AI_KEYS}
        d.rated[iso(run)] = {k: [] for k in cal.AI_KEYS}
        for a in doc.get("airports") or []:
            for k in cal.AI_KEYS:
                one = (a.get("ai") or {}).get(k) or {}
                st = one.get("status")
                d.ai[iso(run)][k][str(one.get("error")) if st == "error" else str(st)] += 1
                if st == "ok":
                    d.rated[iso(run)][k].append(a["icao"])
            if (m := metar_of(a.get("metar"))) is not None:
                d.obs[a["icao"]].setdefault(m.observed, m)
            for s in a.get("slots") or []:
                f, t = parse_time(s.get("from")), parse_time(s.get("to"))
                if f is None or t is None or t <= run or s.get("level") not in RANK:
                    continue
                lead = (f - run).total_seconds() / 3600
                if (b := cal.bucket_of(lead)) is None:
                    continue
                is_north = a["icao"] in north
                s["noFog"] = is_north
                base = without_model_fog(s) if is_north else RANK[s["level"]]
                d.rows.append(
                    Row(
                        a["icao"],
                        f,
                        run,
                        lead,
                        b,
                        s["level"],
                        str(s.get("basis")),
                        (s.get("official") or {}).get("level"),
                        (s.get("model") or {}).get("level"),
                        tuple(s.get("causes") or ()),
                        {
                            e["id"]: e["gustKt"]
                            for e in (s.get("model") or {}).get("models") or []
                            if e.get("id") in ("ifs", "aifs") and e.get("gustKt") is not None
                        },
                        {
                            k: base if k == "oldfog" and not is_north else fn(s, base)
                            for k, (_, fn) in SCENARIOS.items()
                        },
                    )
                )
    return d


def truths(d: Data, airports: dict[str, Airport]) -> dict[tuple[str, datetime], Truth]:
    by: dict[tuple[str, datetime], list[Metar]] = defaultdict(list)
    for icao, rows in d.obs.items():
        for t, m in rows.items():
            by[(icao, slot_start(t))].append(m)
    return {k: truth_of(v, airports[k[0]].runways) for k, v in by.items() if k[0] in airports}


# ---- 統計 ----


@dataclass
class Score:
    """一群（預報, 有沒有出事）的命中、誤報、漏報、沒事。"""

    hit: int = 0
    false: int = 0
    miss: int = 0
    quiet: int = 0

    def add(self, lit: bool, event: bool) -> None:
        name = ("hit" if event else "false") if lit else ("miss" if event else "quiet")
        setattr(self, name, getattr(self, name) + 1)

    @property
    def lit(self) -> int:
        return self.hit + self.false

    @property
    def events(self) -> int:
        return self.hit + self.miss


def share(k: int, n: int, ci: bool = True) -> str:
    if n == 0:
        return "-"
    out = f"{k / n:.0%}（{k}/{n}）"
    if ci and (w := cal.wilson(k, n)):
        out += f" [{w[0] * 100:.0f}–{w[1] * 100:.0f}]"
    return out


Pair = tuple[Row, Truth]


def pairs_of(rows: Iterable[Row], truth: dict[tuple[str, datetime], Truth]) -> list[Pair]:
    """有實測、而且在那格第一筆觀測之前產出的預報，去重（HD46）。"""
    ok = [r for r in rows if (t := truth.get((r.airport, r.start))) and r.run < t.first]
    return [(r, truth[(r.airport, r.start)]) for r in cal.dedupe(ok)]  # type: ignore[arg-type]


def level_table(pairs: Sequence[Pair], need: int) -> list[str]:
    """等級 × 提前時間 → 實測達 `need`（1 中、2 高）的比例。"""
    out = ["| 提前時間 | 低 | 中 | 高 |", "|---|---|---|---|"]
    for i, name in enumerate((*cal.BUCKET_LABELS, "全部")):
        cells = []
        for lv in range(3):
            sel = [t for r, t in pairs if r.rank == lv and (i == len(cal.BUCKETS) or r.bucket == i)]
            cells.append(share(sum(t.level >= need for t in sel), len(sel)))
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return out


@dataclass(frozen=True)
class Lead:
    any_lit: float | None  # 最早亮中以上是幾小時前
    streak: float | None  # 觀測前最後一報往回、連續亮著的最早那報是幾小時前（最後一報沒亮是 None）
    last_lit: bool
    runs: int
    lit_runs: int


def lead_of(rows: Sequence[Row], first: datetime, need: int = 1) -> Lead | None:
    """`rows` 是同一格的全部預報；提前時間算到第一筆觀測。"""
    rs = sorted((r for r in rows if r.run < first), key=lambda r: r.run)
    if not rs:
        return None

    def h(r: Row) -> float:
        return (first - r.run).total_seconds() / 3600

    lit = [r for r in rs if r.rank >= need]
    streak = None
    for r in reversed(rs):
        if r.rank < need:
            break
        streak = h(r)
    return Lead(h(lit[0]) if lit else None, streak, rs[-1].rank >= need, len(rs), len(lit))


@dataclass
class Episode:
    airport: str
    starts: list[datetime]
    score: float
    detail: dict


def _group(keys: Iterable[tuple[str, datetime]], gap: timedelta = SLOT) -> list[list[tuple]]:
    out: list[list[tuple]] = []
    for k in sorted(keys):
        if out and out[-1][-1][0] == k[0] and k[1] - out[-1][-1][1] <= gap:
            out[-1].append(k)
        else:
            out.append([k])
    return out


def misses(by_slot: dict, truth: dict, icaos: set[str]) -> list[Episode]:
    """實測達中以上的格（相鄰的合一段，中間最多空一格）。分數＝實測等級 ×（沒亮的報 ÷ 48 小時內的
    全部報），最後一報還沒亮再加 1；全部都亮著的不列。"""
    ev = [k for k, t in truth.items() if k[0] in icaos and t.level >= 1]
    out = []
    for g in _group(ev, 2 * SLOT):
        dark = total = last_dark = 0
        for k in g:
            rs = [r for r in by_slot.get(k, []) if r.run < truth[k].first]
            near = sorted((r for r in rs if r.lead <= 48), key=lambda r: r.run)
            total += len(near)
            dark += sum(r.rank == 0 for r in near)
            last_dark += bool(near) and near[-1].rank == 0
        if not dark:
            continue
        sev = max(truth[k].level for k in g)
        worst = max(g, key=lambda k: truth[k].level)
        t = truth[worst]
        out.append(
            Episode(
                g[0][0],
                [k[1] for k in g],
                round(sev * dark / total + (last_dark > 0), 3),
                {
                    "level": sev,
                    "causes": sorted({c for k in g for c in truth[k].causes}),
                    "darkRuns": dark,
                    "runs": total,
                    "lastDarkSlots": last_dark,
                    "metar": t.raw,
                },
            )
        )
    return sorted(out, key=lambda e: (-e.score, e.airport, e.starts[0]))


def false_alarms(
    by_slot: dict, truth: dict, icaos: set[str], rank: Callable[[Row], int] = lambda r: r.rank
) -> list[Episode]:
    """`rank` 換成 `sims["now"]` 就是照現在的規則（HD61）重看。"""
    lit: dict[tuple[str, datetime], list[Row]] = {}
    for k, rs in by_slot.items():
        if k[0] in icaos and k in truth:
            on = [r for r in rs if rank(r) >= 1 and r.run < truth[k].first]
            if on:
                lit[k] = on
    out = []
    for g in _group(lit):
        around = [(g[0][0], g[0][1] - SLOT), *g, (g[-1][0], g[-1][1] + SLOT)]
        if not all(truth[k].calm for k in around if k in truth):
            continue
        rows = [r for k in g for r in lit[k]]
        t = [truth[k] for k in g]
        out.append(
            Episode(
                g[0][0],
                [k[1] for k in g],
                float(sum(3 if rank(r) == 2 else 1 for r in rows)),
                {
                    "litRuns": len(rows),
                    "highRuns": sum(rank(r) == 2 for r in rows),
                    "causes": dict(Counter(c for r in rows for c in r.causes[:1])),
                    "days": len({r.run.date() for r in rows}),
                    "basis": dict(Counter(r.basis for r in rows)),
                    "maxGust": max(x.gust for x in t),
                    "minVis": min((x.vis for x in t if x.vis is not None), default=None),
                },
            )
        )
    return sorted(out, key=lambda e: (-e.score, e.airport, e.starts[0]))


def simulate(items: Iterable[tuple[Row, bool]]) -> dict[str, dict[str, Score]]:
    """`items`：去重後的（預報, 有沒有出事）。每個做法一份：全部提前時間、只看 0–24 小時。"""
    out = {k: {"all": Score(), "near": Score()} for k in SCENARIOS}
    for r, event in items:
        for k, v in out.items():
            v["all"].add(r.sims[k] >= 1, event)
            if r.bucket == 0:
                v["near"].add(r.sims[k] >= 1, event)
    return out


def flight_items(
    rows: Iterable[Row], truth: cal.TruthSet, min_flights: int = 10
) -> tuple[float, list[tuple[Row, bool]]]:
    """有停飛紀錄的機場、表定 ≥ `min_flights` 班的格：出事＝取消率 ≥ 25%；整段期間一格都沒有時退到
    10%。回（用哪個比例, 項目）。"""
    ok = [
        (r, t.cancelled / t.total)
        for r in cal.dedupe(r for r in rows if (r.airport, r.start) in truth.slots)
        if (t := truth.slots[(r.airport, r.start)]).total >= min_flights
    ]
    rate = 0.25 if any(x >= 0.25 for _, x in ok) else 0.10
    return rate, [(r, x >= rate) for r, x in ok]


# ---- 每報的健康狀況 ----


@dataclass
class Health:
    runs: dict[str, dict[str, dict]]  # 報 → 來源 → 那行
    start: datetime
    end: datetime

    def scheduled(self) -> list[datetime]:
        out, day = [], self.start.replace(hour=0, minute=0)
        while day < self.end:
            for hm in SLOTS_UTC:
                h, m = map(int, hm.split(":"))
                t = day.replace(hour=h, minute=m)
                if self.start <= t < self.end:
                    out.append(t)
            day += timedelta(days=1)
        return out


def load_health(history: Path, start: datetime, end: datetime) -> Health:
    runs: dict[str, dict[str, dict]] = defaultdict(dict)
    for p in sorted((history / "timing").glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            r = json.loads(line) if line.strip() else {}
            t = parse_time(r.get("run"))
            if t is not None and start <= t < end and r.get("source") != "skip":
                runs[r["run"]][r["source"]] = r
    return Health({k: v for k, v in sorted(runs.items()) if "done" in v}, start, end)


def health_stats(h: Health) -> dict:
    slots = {b.get("start", {}).get("slot") for b in h.runs.values()}
    sched = h.scheduled()
    om = {"runs": 0, "ok": 0, "http429": [], "otherFail": [], "partial": 0}
    fails: dict[str, Counter] = {s: Counter() for s in SOURCES}
    last_day = {}
    for run, b in h.runs.items():
        for s in SOURCES:
            if s in b and not b[s].get("ok"):
                fails[s][str(b[s].get("error"))] += 1
        o = b.get("openmeteo") or {}
        om["runs"] += 1
        om["ok"] += bool(o.get("ok"))
        tries = [a for a in o.get("attempts") or [] if a.get("status") == 429]
        if tries or o.get("error") == "http_429":
            om["http429"].append(
                {"run": run, "reason": tries[0].get("reason") if tries else None, "ok": o["ok"]}
            )
        elif not o.get("ok"):
            om["otherFail"].append({"run": run, "error": o.get("error")})
        parts = o.get("parts") or {}
        om["partial"] += bool(parts) and not all(parts.values())
        last_day.setdefault(run[:10], []).append(b["done"]["seconds"])
    return {
        "runs": len(h.runs),
        "scheduled": len(sched),
        "missing": [iso(t) for t in sched if iso(t) not in slots],
        "manual": sum(b.get("start", {}).get("trigger") == "manual" for b in h.runs.values()),
        "maxDelayMin": max(
            (b["start"].get("delayMinutes") or 0 for b in h.runs.values() if "start" in b),
            default=0,
        ),
        "openmeteo": om,
        "fails": {s: dict(c) for s, c in fails.items() if c},
        "seconds": last_day,
    }


def health_lines(h: Health, d: Data, split: datetime | None) -> list[str]:
    """排程報的執行時間（`split` 前後）、三個模式完全沒資料的報數。"""
    sched = {k: b for k, b in h.runs.items() if b.get("start", {}).get("trigger") != "manual"}
    out = []
    cut = iso(split) if split else "9"
    for name, keep in (("之前", lambda k: k < cut), ("之後", lambda k: k >= cut)):
        secs = [b["done"]["seconds"] for k, b in sched.items() if keep(k)]
        if not secs:
            continue
        bad = sum(
            any(s in b and not b[s].get("ok") for s in ("ecmwf", "aifs"))
            for k, b in sched.items()
            if keep(k)
        )
        label = f"{iso(split)} {name}" if split else "全部"
        out.append(
            f"- 排程報（{label}）{len(secs)} 報：執行時間中位數 {_median(secs)} 秒、最長 "
            f"{max(secs):.0f} 秒；ECMWF 或 AIFS 抓不到 {bad} 報"
        )
    dead = {m: [k for k, v in d.dead.items() if m in v] for m in ("ecmwf", "aifs", "aigfs")}
    out.append(
        "- 沿用也過期、那一報完全沒有資料的報數："
        + "、".join(f"{m} {len(v)}（{v[0]} 起）" if v else f"{m} 0" for m, v in dead.items())
        + f"；三個同時沒有 {sum(len(v) == 3 for v in d.dead.values())} 報"
    )
    return out


def ai_stats(d: Data, health: Health) -> list[dict]:
    """每天有呼叫 AI 的那報：送出幾次、算幾個名額、評完幾個機場、沒評到的原因。"""
    out = []
    for run, b in health.runs.items():
        ai = b.get("ai") or {}
        if not any((ai.get("calls") or {}).values()) or run not in d.ai:
            continue
        row = {"run": run, "calls": ai["calls"], "counted": ai.get("counted")}
        row |= {"seconds": ai.get("seconds"), "costUsd": ai.get("costUsd")}
        row["models"] = {
            m: {"status": dict(d.ai[run][m]), "airports": d.rated[run][m]} for m in cal.AI_KEYS
        }
        out.append(row)
    return out


# ---- 輸出 ----


def _when(starts: Sequence[datetime]) -> str:
    a, b = starts[0], starts[-1] + SLOT
    return f"{a:%m/%d %H}Z–{b:%m/%d %H}Z"


def _median(v: Sequence[float]) -> str:
    return f"{statistics.median(v):.0f}" if v else "-"


def lead_table(leads: dict[str, list[Lead]]) -> list[str]:
    out = [
        "| 實測達中的格 | 格數 | 事先亮過 | 觀測前最後一報亮著 | 連續亮著的提前時間（小時）"
        "中位數［最短–最長］ | 連續 ≥ 24 小時 | 連續 ≥ 48 小時 |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, ls in leads.items():
        st = [x.streak for x in ls if x.streak is not None]
        rng = f"{_median(st)}［{min(st):.0f}–{max(st):.0f}］" if st else "-"
        n = len(ls)
        out.append(
            f"| {name} | {n} | {share(sum(x.any_lit is not None for x in ls), n, False)} | "
            f"{share(len(st), n, False)} | {rng} | "
            f"{share(sum(s >= 24 for s in st), n, False)} | "
            f"{share(sum(s >= 48 for s in st), n, False)} |"
        )
    return out


def sim_table(res: dict[str, dict]) -> list[str]:
    out = [
        "| 做法 | 亮中以上的格 | 亮了真的出事 | 出事的格抓到 | 0–24 小時：亮了真的出事 | "
        "0–24 小時：抓到 |",
        "|---|---|---|---|---|---|",
    ]
    for k, v in res.items():
        a, n = v["all"], v["near"]
        out.append(
            f"| {SCENARIOS[k][0]} | {a.lit} | {share(a.hit, a.lit)} | "
            f"{share(a.hit, a.events, False)} | {share(n.hit, n.lit)} | "
            f"{share(n.hit, n.events, False)} |"
        )
    return out


def review(args: argparse.Namespace) -> tuple[str, dict]:
    start, end = cal.parse_day(args.start, False), cal.parse_day(args.end, True)
    split = parse_time(args.split) if args.split else None
    history = args.archive / "history"
    airports = {a.icao: a for a in load_airports(ROOT / "airports.json")}
    north = {i for i, a in airports.items() if a.region in NORTH}
    iata = {i: a.iata for i, a in airports.items()}
    d = load(history, start, end, north)
    end = min(end, d.runs[-1] + timedelta(minutes=1))
    truth = truths(d, airports)
    rows = [r for r in d.rows if r.airport in north]
    pairs = pairs_of(rows, truth)
    by_slot: dict[tuple[str, datetime], list[Row]] = defaultdict(list)
    for r in rows:
        by_slot[(r.airport, r.start)].append(r)
    slots = {k for k in by_slot if k in truth}
    events = {k for k in slots if truth[k].level >= 1}
    last_obs = max((t.first for k, t in truth.items() if k[0] in north), default=end)
    no_metar = [k for k in by_slot if k not in truth and k[1] + SLOT <= last_obs]

    md: list[str] = [MARK, ""]
    js: dict = {"from": iso(start), "to": iso(end), "runs": len(d.runs)}
    add = md.extend
    add([
        "## 附表 A：北方機場的燈號對機場實測",
        "",
        f"- {len(d.runs)} 報（{iso(d.runs[0])} – {iso(d.runs[-1])}）、{len(north)} 個機場；有"
        f" METAR 的格 {len(slots)} 個、沒有的 {len(no_metar)} 個（"
        + "、".join(f"{iata[i]} {n}" for i, n in Counter(k[0] for k in no_metar).most_common())
        + "）",
        f"- 實測達中以上的格 {len(events)} 個（其中達高 "
        f"{sum(truth[k].level == 2 for k in events)} 個）、合成 "
        f"{len(_group(events, 2 * SLOT))} 段；去重後的配對 {len(pairs)} 筆",
        "",
        "### A1. 說低／中／高 → 實測達中以上",
        "",
        *level_table(pairs, 1),
        "",
        "### A2. 說低／中／高 → 實測達高",
        "",
        *level_table(pairs, 2),
        "",
    ])  # fmt: skip

    def group_line(name: str, ps: Sequence[Pair]) -> str:
        cells = []
        for lv in range(3):
            sel = [t for r, t in ps if r.rank == lv]
            cells.append(share(sum(t.level >= 1 for t in sel), len(sel)))
        sc = Score()
        for r, t in ps:
            sc.add(r.rank >= 1, t.level >= 1)
        return f"| {name} | " + " | ".join(cells) + f" | {share(sc.hit, sc.events, False)} |"

    head = ["| 分組 | 低 | 中 | 高 | 達中的格抓到 |", "|---|---|---|---|---|"]
    add(["### A3. 分地區、新舊機場、原因（全部提前時間，實測達中以上）", "", *head])
    for g in NORTH:
        ps = [p for p in pairs if airports[p[0].airport].region == g]
        md.append(group_line(REGION_NAMES[g], ps))
    md.append(group_line("新加的 22 個", [p for p in pairs if p[0].airport not in OLD_NORTH]))
    md.append(group_line("原本的 6 個", [p for p in pairs if p[0].airport in OLD_NORTH]))
    add([
        "",
        "| 主因（中以上的格） | 格數 | 實測達中（任何原因） | 實測同一類達中 |",
        "|---|---|---|---|",
    ])  # fmt: skip
    js["byCause"] = {}
    for c in CAUSES:
        sel = [t for r, t in pairs if r.rank >= 1 and r.causes[:1] == (c,)]
        any_, same = sum(t.level >= 1 for t in sel), sum(t.levels[c] >= 1 for t in sel)
        js["byCause"][c] = [len(sel), any_, same]
        md.append(
            f"| {cal.CAUSE_NAMES[c]} | {len(sel)} | {share(any_, len(sel))} | "
            f"{share(same, len(sel))} |"
        )
    windy = [t.gust for r, t in pairs if r.rank >= 1 and r.causes[:1] == ("wind",)]
    js["windObs"] = {str(k): sum(g >= k for g in windy) for k in (20, 25, 30, 37)} | {
        "n": len(windy)
    }
    add([
        "",
        "主因是風的格，那筆 METAR 的陣風（沒報陣風用平均風）≥ 20 節 "
        f"{share(sum(g >= 20 for g in windy), len(windy), False)}、≥ 25 節 "
        f"{share(sum(g >= 25 for g in windy), len(windy), False)}、≥ 30 節 "
        f"{share(sum(g >= 30 for g in windy), len(windy), False)}。",
        "",
        "| 機場 | 有 METAR 的格 | 實測達中 | 亮中以上的配對 | 亮了真的達中 | "
        "照現在的規則（HD61）亮 | 亮了真的達中 | 模式陣風 ÷ METAR 中位數 IFS／AIFS |",
        "|---|---|---|---|---|---|---|---|",
    ])  # fmt: skip
    for a in (a for a in airports.values() if a.icao in north):
        ps = [p for p in pairs if p[0].airport == a.icao]
        old_, new_ = Score(), Score()
        for r, t in ps:
            old_.add(r.rank >= 1, t.level >= 1)
            new_.add(r.sims["now"] >= 1, t.level >= 1)
        ratio = [
            [r.gusts[m] / t.gust for r, t in ps if m in r.gusts and t.gust >= 8 and r.lead <= 72]
            for m in ("ifs", "aifs")
        ]
        bias = "／".join(f"{statistics.median(v):.1f}" if v else "-" for v in ratio)
        n_slots = sum(k[0] == a.icao for k in slots)
        n_ev = sum(k[0] == a.icao for k in events)
        md.append(
            f"| {a.iata} | {n_slots} | {n_ev} | {old_.lit} | {share(old_.hit, old_.lit, False)} | "
            f"{new_.lit} | {share(new_.hit, new_.lit, False)} | {bias} |"
        )
    md += [
        "",
        "最後一欄只看提前 72 小時內、METAR 有 8 節以上的格。模式是 6 小時內最大的陣風、"
        "METAR 是其中一筆，本來就會大於 1；看的是機場之間的差別。",
    ]
    if split:
        add(["", f"### A4. HD61 前後（產出時間 {iso(split)} 為界）", "", *head])
        before = [p for p in pairs_of([r for r in rows if r.run < split], truth)]
        after = [p for p in pairs_of([r for r in rows if r.run >= split], truth)]
        md.append(group_line("之前", before))
        md.append(group_line("之後", after))
        n_after = len({(r.airport, r.start) for r, t in after if t.level >= 1})
        n_runs = len({r.run for r in rows if r.run >= split})
        add(["", f"之後只有 {n_runs} 報、實測達中的格 {n_after} 個。"])
        js["split"] = {"afterRuns": n_runs, "afterEvents": n_after}

    leads: dict[str, list[Lead]] = {"全部": [], **{cal.CAUSE_NAMES[c]: [] for c in CAUSES}}
    leads["達高"] = []
    js["episodes"] = [[g[0][0], _when([k[1] for k in g])] for g in _group(events, 2 * SLOT)]
    for k in sorted(events):
        ld = lead_of(by_slot[k], truth[k].first)
        if ld is None:
            continue
        leads["全部"].append(ld)
        for c in truth[k].causes:
            leads[cal.CAUSE_NAMES[c]].append(ld)
        if truth[k].level == 2:
            leads["達高"].append(ld)
    add(["", "### A5. 提前多久", "", *lead_table({k: v for k, v in leads.items() if v}), ""])

    miss, fa = misses(by_slot, truth, north), false_alarms(by_slot, truth, north)
    add([
        "## 附表 B：漏掉與誤報（程式排序，前 15）",
        "",
        f"漏掉（實測達中，但 48 小時內有報沒亮），共 {len(miss)} 段：",
        "",
        "| 機場 | 時段（UTC） | 實測 | 48 小時內沒亮的報 | 最後一報沒亮的格 | METAR |",
        "|---|---|---|---|---|---|",
    ])  # fmt: skip
    for e in miss[:15]:
        x = e.detail
        cs = "、".join(cal.CAUSE_NAMES[c] for c in x["causes"])
        md.append(
            f"| {iata[e.airport]} | {_when(e.starts)} | {'高' if x['level'] == 2 else '中'}（{cs}）"
            f" | {x['darkRuns']}/{x['runs']} | {x['lastDarkSlots']} | `{x['metar']}` |"
        )
    fa_now = false_alarms(by_slot, truth, north, lambda r: r.sims["now"])
    for title, eps in (("當時寫出來的燈", fa), ("照現在的規則（HD61）重算", fa_now)):
        add([
            "",
            f"誤報（{title}），共 {len(eps)} 段：",
            "",
            "| 機場 | 時段（UTC） | 亮燈的報 × 格（高） | 主因 | 依據 | 實測最大陣風／最低能見度 |",
            "|---|---|---|---|---|---|",
        ])  # fmt: skip
        for e in eps[:15]:
            x = e.detail
            cs = "、".join(f"{cal.CAUSE_NAMES[c]} {n}" for c, n in x["causes"].items())
            bs = "、".join(
                f"{'官方' if k == 'official' else '模式'} {n}" for k, n in x["basis"].items()
            )
            md.append(
                f"| {iata[e.airport]} | {_when(e.starts)} | {x['litRuns']}（{x['highRuns']}） | "
                f"{cs} | {bs} | {x['maxGust']:.0f} 節／{x['minVis']} 公尺 |"
            )
    js["falseAlarmsNow"] = [[e.airport, _when(e.starts), e.score, e.detail] for e in fa_now]
    js["misses"] = [[e.airport, _when(e.starts), e.score, e.detail] for e in miss]
    js["falseAlarms"] = [[e.airport, _when(e.starts), e.score, e.detail] for e in fa]

    sims = {"north": simulate((r, t.level >= 1) for r, t in pairs)}
    add(["", "## 附表 C：門檻模擬（只算、沒有改）", "", "### C1. 北方機場對實測", ""])
    add([*sim_table(sims["north"]), ""])
    ft = cal.load_truth(history, {i: a.tz for i, a in airports.items()}, airports)
    spans = [("C2", "flights", args.start, args.end, d.rows)]
    if args.compare:
        c0, c1 = args.compare
        other = load(history, cal.parse_day(c0, False), cal.parse_day(c1, True), north)
        spans.append(("C3", "compare", c0, c1, other.rows))
    for no, key, x, y, rs in spans:
        rate, items = flight_items(rs, ft)
        sims[key] = simulate(items)
        add([
            f"### {no}. 有停飛紀錄的機場，{x} – {y}（出事＝取消率 ≥ {rate:.0%}，≥ 10 班的格）",
            "",
            *sim_table(sims[key]),
            "",
        ])  # fmt: skip
    js["sims"] = {
        g: {k: {p: vars(sc) for p, sc in v.items()} for k, v in one.items()}
        for g, one in sims.items()
    }

    h = load_health(history, start, end)
    hs = health_stats(h)
    ai = ai_stats(d, h)
    js["health"], js["ai"] = hs, ai
    om = hs["openmeteo"]
    add([
        "",
        "## 附表 D：每報的健康狀況",
        "",
        f"- 排程應有 {hs['scheduled']} 報、缺 {len(hs['missing'])} 報"
        + (f"（{'、'.join(hs['missing'])}）" if hs["missing"] else "")
        + f"；另外手動 {hs['manual']} 報。最晚一次比排程晚 {hs['maxDelayMin']} 分鐘開始",
        f"- Open-Meteo：{om['runs']} 報裡兩半都成功 {om['ok']} 報；429 有 {len(om['http429'])} 報（"
        + "、".join(f"{x['run']} `{x['reason']}`" for x in om["http429"])
        + f"）、其他失敗 {len(om['otherFail'])} 報（"
        + "、".join(f"{x['run']} `{x['error']}`" for x in om["otherFail"])
        + f"）；只成功一半、另一半沿用上一報的 {om['partial']} 報",
        "",
        *health_lines(h, d, split),
        "",
        "| 來源 | 失敗的報 | 比例 | 錯誤 |",
        "|---|---|---|---|",
    ])  # fmt: skip
    for s, c in sorted(hs["fails"].items(), key=lambda x: -sum(x[1].values())):
        n = sum(c.values())
        errs = "、".join(f"`{e}` {k}" for e, k in c.items())
        md.append(f"| {s} | {n} | {n / hs['runs']:.0%} | {errs} |")
    add([
        "",
        "| 日期（UTC） | 報數 | 執行時間中位數（秒） | 最長 | 失敗的來源次數 |",
        "|---|---|---|---|---|",
    ])  # fmt: skip
    for day, secs in hs["seconds"].items():
        n = sum(
            not b[s].get("ok")
            for run, b in h.runs.items()
            if run.startswith(day)
            for s in SOURCES
            if s in b
        )
        md.append(f"| {day} | {len(secs)} | {_median(secs)} | {max(secs):.0f} | {n} |")
    add([
        "",
        "### AI 對決（一天一次，台北 09:05 那報）",
        "",
        "| 日期 | Claude 送出／評完 | Gemini 送出／算名額／評完 | Gemini 沒評到：429／名額用完 | "
        "費用（Claude＋Gemini，美元） |",
        "|---|---|---|---|---|",
    ])  # fmt: skip
    for r in ai:
        c, g = r["models"]["claude"], r["models"]["gemini"]
        cost = r["costUsd"] or {}
        counted = (r["counted"] or {}).get("gemini", "-")
        md.append(
            f"| {r['run'][:10]} | {r['calls'].get('claude', 0)}／{c['status'].get('ok', 0)} | "
            f"{r['calls'].get('gemini', 0)}／{counted}／{g['status'].get('ok', 0)} | "
            f"{g['status'].get('http_429', 0)}／{g['status'].get('daily_cap', 0)} | "
            f"{cost.get('claude') or 0:.2f}＋{cost.get('gemini') or 0:.2f} |"
        )
    for name, keep in (("之前", True), ("之後", False)) if split else ():
        sel = [x for x in ai if (parse_time(x["run"]) < split) == keep]
        done = {m: sum(len(x["models"][m]["airports"]) for x in sel) for m in cal.AI_KEYS}
        blocked = sum(x["models"]["gemini"]["status"].get("http_429", 0) for x in sel)
        md += [
            "",
            f"- {iso(split)} {name} {len(sel)} 天：Claude 評完 {done['claude']}、Gemini 評完 "
            f"{done['gemini']}（平均一天 {done['gemini'] / max(len(sel), 1):.1f}），"
            f"Gemini 因 429 沒評到 {blocked}",
        ]
    for m in cal.AI_KEYS:
        names = Counter(i for r in ai for i in r["models"][m]["airports"])
        md.append("")
        md.append(
            f"- {cal.AI_NAMES[m]}：{len(ai)} 天評完 {sum(names.values())} 次、"
            f"{len(names)} 個不同機場（"
            + "、".join(f"{iata.get(i, i)} {n}" for i, n in names.most_common())
            + "）"
        )
    return "\n".join(md) + "\n", js


def merge(old: str, tables: str) -> str:
    """`MARK` 之前（人寫的）留著，之後換成新的表。"""
    top = old.split(MARK)[0].rstrip()
    return f"{top}\n\n{tables}" if top else tables


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="冬季上線回顧（HD65）")
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    p.add_argument("--split", help="規則改變的產出時間（ISO，前後分開看）")
    p.add_argument("--compare", nargs=2, metavar=("FROM", "TO"), help="附表 C 另外算的一段期間")
    p.add_argument("--out", type=Path)
    p.add_argument("--json", type=Path)
    args = p.parse_args(argv)
    md, js = review(args)
    if args.out:
        old = args.out.read_text(encoding="utf-8") if args.out.is_file() else ""
        args.out.write_text(merge(old, md), encoding="utf-8")
    else:
        print(md)
    if args.json:
        args.json.write_text(json.dumps(js, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
