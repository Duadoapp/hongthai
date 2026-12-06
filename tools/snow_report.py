"""雪的回測報告（HD55）：現有的雪燈號（`causes` 含 `snow`）對機場 METAR 實測。

在 repo 根目錄跑（`data` 是 `data` 分支的 checkout，底下有 `history/`）：

    python -m tools.snow_report --archive data --from 2026-10-20 --to 2026-12-05 \\
      [--icao RJCC,RJSS,RKSI,RKSS,RKPK,RKPC] [--out report/snow-2026-12.md] \\
      [--json report/snow-2026-12.json]

純讀，只用標準函式庫；不改任何檔案（除了 `--out`／`--json`），**不改 `assess.py`、門檻、
`airports.json`、每報的輸出**，**不另外連網抓 METAR**。分桶、去重、Wilson 區間借
`tools/calibration_report.py`（HD46，import 進來用，不改它）。

讀什麼：

- 預報：`history/<YYYYMMDDTHHMM>Z.json`（每報的 `latest.json` 快照），`generatedAt` 落在
  `--from` 那天 00:00Z 到 `--to` 那天 24:00Z（UTC 日期，兩端都含）
- 實測：`history/raw/<日期>/<時間>-metar.json`（AviationWeather 的 METAR 原文；每報抓一次、
  每站只有當時最新的一筆）＋快照的 `airports[].metar`（補原文缺的那幾報）；同站同觀測時間只算一次

做法：

- 「雪的等級」：每格決定 `level` 的那一層（`basis`，`confirmed` 看被它蓋掉的那一層）裡 `snow`
  這一類的等級——官方層＝`official.wx.snow` 與 `official.warnings[]` 裡算雪的警報（JMA 大雪、
  暴風雪、KMA 大雪）取最高；模式層＝`model.models[]` 各模式 `levels.snow` 重新投票（同
  `assess.vote`：旁觀模式不算、只投高的模式判中時不算分母）。中以上就是 `causes` 含 `snow`
  （盤點列出對不上的筆數）
- 提前時間、去重：同 HD46（五段 0–24…96–120 小時；同一（機場、格、段）只取提前時間最靠近那段
  中間的一報，一樣近取比較新的）
- 一格的實測：觀測時間落在 [from, to) 的 METAR。**有雪**＝任一筆的天氣現象有 HD8 雪類的字
  （含 `SN` 的：`SN`、`-SN`、`+SN`、`SHSN`、`RASN`、`BLSN`、`DRSN`…，以及 `FZRA`、`FZDZ`、`PL`；
  `VC` 開頭的附近天氣不算）；**大雪**＝同一筆 `+` 開頭且含 `SN`，或能見度 < 1,000 公尺且有雪；
  **METAR 本身達中**＝那筆 METAR 照 HD8 官方層的雪規則（`assess.snow_wx_level`，這裡照抄）就是
  中以上。格的 `to` 晚於那站最新一筆觀測的格還沒有結果、不算；格內沒有任何 METAR 的不算
- 區間：Wilson 95%。同一格在五個提前時間段各算一次、相鄰的格也不獨立，所以區間偏窄
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from math import floor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT / "src", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from hongthai.config import MODELS, Thresholds  # noqa: E402
from hongthai.timeutil import iso, parse_time  # noqa: E402
from tools import calibration_report as cal  # noqa: E402

DEFAULT_AIRPORTS = ("RJCC", "RJSS", "RKSI", "RKSS", "RKPK", "RKPC")
BUCKET_LABELS = cal.BUCKET_LABELS
NB = len(cal.BUCKETS)
SLOT = timedelta(hours=6)
LEVELS = ("low", "medium", "high")
LEVEL_NAMES = {"low": "低", "medium": "中", "high": "高", "confirmed": "已確認"}
RANK = {"low": 0, "medium": 1, "high": 2}
SLOT_LEVELS = ("low", "medium", "high", "confirmed")
RISKY = ("medium", "high", "confirmed")
CAUSES = ("wind", "rain", "snow", "fog")
# 同 `assess.SNOW_WARNING_KINDS`（這支只用標準函式庫，不 import assess；測試對過）
SNOW_WARNING_KINDS = frozenset(
    {
        "jma_heavy_snow",
        "jma_heavy_snow_emergency",
        "jma_snowstorm",
        "jma_snowstorm_emergency",
        "kma_heavy_snow_warning",
        # HD53：中國氣象局暴雪、道路結冰（只列出）
        *(f"cma_{t}_{c}" for t in ("blizzard", "road_icing") for c in ("red", "orange", "yellow")),
    }
)
ONLY_HIGH = frozenset(m.id for m in MODELS if m.votes_only_high)
NON_VOTING = frozenset(m.id for m in MODELS if not m.voting)
# `history/raw/<日期>/<時間>-metar.json` 的 `visib` 換算（同 `sources/taf.vis_m`）
SM_TO_M = 1609
VIS_STEP_M = 50
VIS_PLUS_M = 9999
HEAVY_VIS_M = 1000
FREEZING = ("FZRA", "FZDZ", "PL")
TRUTH_KEYS = ("snow", "heavy", "hd8")
TRUTH_NAMES = {
    "snow": "實測有雪",
    "heavy": "實測大雪",
    "hd8": "METAR 本身達中",
}
TH = Thresholds()


# ---- 小工具 ----


def level_max(levels: Iterable[str | None]) -> str | None:
    best = None
    for lv in levels:
        if lv in RANK and (best is None or RANK[lv] > RANK[best]):
            best = lv
    return best


def _num(v: object) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) else None


def vis_m(v: object) -> int | None:
    """AviationWeather 的 `visib`（法定英里；`"6+"`／`"10+"` 是以上）→ 公尺（50 公尺一級）。"""
    if isinstance(v, bool):
        return None
    if isinstance(v, int | float):
        return floor(v * SM_TO_M / VIS_STEP_M + 0.5) * VIS_STEP_M
    if not isinstance(v, str):
        return None
    t = v.strip().upper().removesuffix("SM").strip()
    if not t:
        return None
    if t.endswith("+") or t.startswith("P"):
        return VIS_PLUS_M
    total = 0.0
    for part in t.removeprefix("M").split():
        a, slash, b = part.partition("/")
        try:
            total += float(a) / float(b) if slash else float(part)
        except (ValueError, ZeroDivisionError):
            return None
    return floor(total * SM_TO_M / VIS_STEP_M + 0.5) * VIS_STEP_M


def snow_tokens(wx: Iterable[str]) -> list[str]:
    """天氣現象裡算「有雪」的字（HD8 雪類：含 SN 的、FZRA、FZDZ、PL；VC 開頭的不算）。"""
    out = []
    for w in wx:
        u = w.upper()
        if u.startswith("VC"):
            continue
        if "SN" in u or any(k in u for k in FREEZING):
            out.append(u)
    return out


def snow_wx_level(wx: Sequence[str], vis: float | None, th: Thresholds = TH) -> str:
    """HD8 官方層的雪規則（照抄 `assess.snow_wx_level`，測試對過）。"""
    if any(k in w for w in wx for k in FREEZING):
        return "high"
    if any(w.startswith("+") and "SN" in w for w in wx):
        return "high"
    moderate = any("SN" in w and not w.startswith(("-", "+")) for w in wx)
    if moderate and vis is not None and vis <= th.taf_snow_medium_vis_m:
        return "medium"
    return "low"


def vote(levels: Sequence[tuple[str, str | None]]) -> str | None:
    """`models[]` 一類的投票（同 `assess.vote`）：(模式 id, 等級)；旁觀模式不算；判中時只投高的
    模式不算；票數（等級 ≥ 目標的模式數）× 2 ≥ 分母就成立，取成立的最高；分母 0 回 None。"""
    rows = [(mid, lv) for mid, lv in levels if mid not in NON_VOTING and lv in RANK]
    for target in ("high", "medium", "low"):
        pool = [lv for mid, lv in rows if not (target == "medium" and mid in ONLY_HIGH)]
        if pool and sum(RANK[lv] >= RANK[target] for lv in pool) * 2 >= len(pool):
            return target
    return None


def _utc(t: datetime | None) -> str:
    return "-" if t is None else t.astimezone(UTC).strftime("%m/%d %H")


def _slot_text(t: datetime) -> str:
    return f"{t:%m/%d %H}–{(t + SLOT):%H}Z"


def _pct(v: float | None) -> str:
    return "-" if v is None else f"{v * 100:.0f}%"


# ---- 預報 ----


@dataclass(frozen=True)
class Forecast:
    airport: str
    start: datetime
    run: datetime
    lead: float
    bucket: int
    level: str  # 綜合等級（low／medium／high／confirmed）
    basis: str
    causes: tuple[str, ...]
    snow: str  # 決定等級那一層的雪（low／medium／high）
    official_snow: str | None  # 官方層的雪（沒有官方層 None）
    model_snow: str | None  # 模式投票的雪
    official_vis: int | None  # `official.wx.visibilityM`
    official_wx: tuple[str, ...]
    snow_warnings: tuple[str, ...]  # 這格官方層裡算雪的警報種類
    per_model: tuple[tuple[str, str], ...]  # (模式 id, levels.snow)，沒有等級的不列


def official_snow(official: object) -> str | None:
    if not isinstance(official, dict):
        return None
    wx = official.get("wx")
    levels = [wx.get("snow")] if isinstance(wx, dict) else []
    for w in official.get("warnings") or []:
        if isinstance(w, dict) and w.get("kind") in SNOW_WARNING_KINDS:
            levels.append(w.get("level"))
    return level_max(levels) or "low"


def model_snow(model: object) -> tuple[str | None, tuple[tuple[str, str], ...]]:
    if not isinstance(model, dict):
        return None, ()
    entries = model.get("models")
    if isinstance(entries, list):
        rows = []
        for e in entries:
            if not isinstance(e, dict) or not isinstance(e.get("id"), str):
                continue
            lv = (e.get("levels") or {}).get("snow") if isinstance(e.get("levels"), dict) else None
            if lv in RANK:
                rows.append((e["id"], lv))
        return vote(rows), tuple(rows)
    # HD14 以前的快照：EC、GFS 取較高
    ec, gfs = model.get("ec") or {}, model.get("gfs") or {}
    return level_max([ec.get("snow"), gfs.get("snow")]), ()


def slot_forecast(icao: str, run: datetime, s: dict) -> tuple[Forecast | None, str | None]:
    """一格 → Forecast；不算的回 (None, 原因)。"""
    f, t = parse_time(s.get("from")), parse_time(s.get("to"))
    if f is None or t is None:
        return None, "badSlot"
    if t <= run:
        return None, "endedSlots"
    lead = (f - run).total_seconds() / 3600
    b = cal.bucket_of(lead)
    if b is None:
        return None, "beyond120"
    level = s.get("level")
    if level not in SLOT_LEVELS:
        return None, "unknownLevel"
    off = s.get("official")
    o_snow = official_snow(off)
    m_snow, per_model = model_snow(s.get("model"))
    basis = str(s.get("basis") or "")
    layer = basis
    if basis == "confirmed":
        layer = "official" if o_snow is not None else "model"
    snow = (o_snow if layer == "official" else m_snow) or "low"
    wx = off.get("wx") if isinstance(off, dict) else None
    warns = tuple(
        str(w.get("kind"))
        for w in ((off or {}).get("warnings") or [] if isinstance(off, dict) else [])
        if isinstance(w, dict) and w.get("kind") in SNOW_WARNING_KINDS
    )
    vis = _num(wx.get("visibilityM")) if isinstance(wx, dict) else None
    return (
        Forecast(
            icao,
            f,
            run,
            lead,
            b,
            level,
            basis,
            tuple(c for c in s.get("causes") or [] if c in CAUSES),
            snow,
            o_snow,
            m_snow,
            None if vis is None else int(vis),
            tuple(str(x) for x in (wx.get("phenomena") or [])) if isinstance(wx, dict) else (),
            warns,
            per_model,
        ),
        None,
    )


@dataclass
class Archive:
    runs: list[datetime] = field(default_factory=list)
    forecasts: list[Forecast] = field(default_factory=list)
    counts: Counter[str] = field(default_factory=Counter)
    tz: dict[str, str] = field(default_factory=dict)
    iata: dict[str, str] = field(default_factory=dict)
    # 每報每機場的 20 格（含已結束以外全部；給「每報 5 天燈」）：(機場, 報) → 等級, 有沒有雪
    run_lights: dict[tuple[str, datetime], tuple[str, bool]] = field(default_factory=dict)
    # 算雪的警報：(機場, 種類) → 出現在哪幾報
    warnings: dict[tuple[str, str], list[datetime]] = field(
        default_factory=lambda: defaultdict(list)
    )
    # 快照裡的 METAR（補原文）：機場 → 觀測
    snapshot_metars: dict[str, list[Obs]] = field(default_factory=lambda: defaultdict(list))
    flight_slots: Counter[str] = field(default_factory=Counter)  # 快照 `slots[].flights` 有值的格


def load_archive(history: Path, start: datetime, end: datetime, icaos: Sequence[str]) -> Archive:
    want = set(icaos)
    arc = Archive()
    for stamp, path in cal.snapshot_files(history, start, end):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            doc = None
        if not isinstance(doc, dict):
            arc.counts["badSnapshot"] += 1
            continue
        run = parse_time(doc.get("generatedAt")) or stamp
        if not start <= run < end:
            continue
        arc.runs.append(run)
        for a in doc.get("airports") or []:
            if not isinstance(a, dict) or a.get("icao") not in want:
                continue
            icao = a["icao"]
            arc.tz.setdefault(icao, str(a.get("tz") or "UTC"))
            arc.iata.setdefault(icao, str(a.get("iata") or icao))
            for w in a.get("warnings") or []:
                if isinstance(w, dict) and w.get("kind") in SNOW_WARNING_KINDS:
                    arc.warnings[(icao, str(w["kind"]))].append(run)
            m = a.get("metar")
            if isinstance(m, dict) and (obs := snapshot_obs(icao, m)) is not None:
                arc.snapshot_metars[icao].append(obs)
            levels, snowy = [], False
            for s in a.get("slots") or []:
                if not isinstance(s, dict):
                    continue
                if s.get("flights"):
                    arc.flight_slots[icao] += 1
                fc, why = slot_forecast(icao, run, s)
                if fc is None:
                    arc.counts[why or "skip"] += 1
                    continue
                arc.forecasts.append(fc)
                levels.append(fc.level)
                snowy = snowy or "snow" in fc.causes
            if levels:
                arc.run_lights[(icao, run)] = (cal.max_level(levels), snowy)
    arc.runs.sort()
    return arc


def dedupe(forecasts: Iterable[Forecast]) -> list[Forecast]:
    """同 HD46：每個（機場、格、提前時間段）只留提前時間最靠近那段中間的一報；一樣近留比較新的。"""
    return cal.dedupe(forecasts)  # type: ignore[arg-type]


# ---- 實測 ----


@dataclass(frozen=True)
class Obs:
    icao: str
    time: datetime
    wx: tuple[str, ...]
    vis_m: int | None
    raw: str

    @property
    def snow(self) -> list[str]:
        return snow_tokens(self.wx)

    @property
    def heavy(self) -> bool:
        toks = self.snow
        if any(t.startswith("+") and "SN" in t for t in toks):
            return True
        return bool(toks) and self.vis_m is not None and self.vis_m < HEAVY_VIS_M

    @property
    def hd8(self) -> str:
        return snow_wx_level(self.wx, self.vis_m)


def raw_obs(row: dict) -> Obs | None:
    icao = row.get("icaoId")
    t = parse_time(row.get("obsTime")) or parse_time(row.get("reportTime"))
    if not isinstance(icao, str) or t is None:
        return None
    wx = row.get("wxString")
    return Obs(
        icao,
        t,
        tuple(wx.upper().split()) if isinstance(wx, str) else (),
        vis_m(row.get("visib")),
        str(row.get("rawOb") or ""),
    )


def snapshot_obs(icao: str, m: dict) -> Obs | None:
    t = parse_time(m.get("observedAt"))
    if t is None:
        return None
    v = _num(m.get("visibilityM"))
    return Obs(
        icao,
        t,
        tuple(str(x).upper() for x in m.get("wx") or []),
        None if v is None else int(v),
        str(m.get("raw") or ""),
    )


@dataclass
class MetarSet:
    obs: dict[str, dict[datetime, Obs]] = field(default_factory=lambda: defaultdict(dict))
    files: int = 0
    bad_files: int = 0
    stations: set[str] = field(default_factory=set)  # 原文裡出現過的所有站
    from_snapshots: int = 0  # 只在快照有、原文沒有的觀測

    def last(self, icao: str) -> datetime | None:
        return max(self.obs.get(icao, {}), default=None)


def load_metars(
    history: Path, icaos: Sequence[str], snapshot: dict[str, list[Obs]] | None = None
) -> MetarSet:
    want = set(icaos)
    out = MetarSet()
    raw_dir = history / "raw"
    for p in sorted(raw_dir.glob("*/*-metar.json")) if raw_dir.is_dir() else []:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.bad_files += 1
            continue
        if isinstance(data, dict):  # 保險：`{"metar": [...]}` 這種包法
            data = data.get("metar")
        if not isinstance(data, list):
            out.bad_files += 1
            continue
        out.files += 1
        for row in data:
            if not isinstance(row, dict):
                continue
            if isinstance(row.get("icaoId"), str):
                out.stations.add(row["icaoId"])
            if row.get("icaoId") not in want:
                continue
            o = raw_obs(row)
            if o is not None:
                out.obs[o.icao].setdefault(o.time, o)
    for icao, rows in (snapshot or {}).items():
        for o in rows:
            if icao in want and o.time not in out.obs[icao]:
                out.obs[icao][o.time] = o
                out.from_snapshots += 1
    return out


@dataclass(frozen=True)
class SlotTruth:
    n: int  # 格內 METAR 筆數
    snow: bool
    heavy: bool
    hd8: str
    min_vis: int | None
    tokens: tuple[str, ...]  # 格內出現過的雪類字（去重、照時間）
    obs: tuple[Obs, ...]

    def hit(self, key: str) -> bool:
        if key == "snow":
            return self.snow
        if key == "heavy":
            return self.heavy
        return RANK[self.hd8] >= 1


def slot_truth(obs: Iterable[Obs]) -> SlotTruth | None:
    rows = sorted(obs, key=lambda o: o.time)
    if not rows:
        return None
    toks: list[str] = []
    for o in rows:
        toks += [t for t in o.snow if t not in toks]
    vis = [o.vis_m for o in rows if o.vis_m is not None]
    return SlotTruth(
        len(rows),
        any(o.snow for o in rows),
        any(o.heavy for o in rows),
        level_max(o.hd8 for o in rows) or "low",
        min(vis, default=None),
        tuple(toks),
        tuple(rows),
    )


@dataclass
class TruthSet:
    slots: dict[tuple[str, datetime], SlotTruth] = field(default_factory=dict)
    pending: Counter[str] = field(default_factory=Counter)
    empty: Counter[str] = field(default_factory=Counter)  # 格內沒有 METAR


def truth_for(metars: MetarSet, keys: Iterable[tuple[str, datetime]]) -> TruthSet:
    out = TruthSet()
    by_slot: dict[tuple[str, datetime], list[Obs]] = defaultdict(list)
    for icao, rows in metars.obs.items():
        for t, o in rows.items():
            s = datetime(t.year, t.month, t.day, t.hour // 6 * 6, tzinfo=UTC)
            by_slot[(icao, s)].append(o)
    for icao, start in sorted(set(keys)):
        last = metars.last(icao)
        if last is None or start + SLOT > last:
            out.pending[icao] += 1
            continue
        st = slot_truth(by_slot.get((icao, start), []))
        if st is None:
            out.empty[icao] += 1
            continue
        out.slots[(icao, start)] = st
    return out


# ---- 計算 ----


Pair = tuple[Forecast, SlotTruth]


def table(pairs: Iterable[Pair], level_of) -> dict[str, dict[str, list[cal.Cell]]]:
    """等級 → 實測種類 → 每段（最後一個是全部）的 Cell。`level_of` 回 None 的不算。"""
    out = {lv: {k: [cal.Cell() for _ in range(NB + 1)] for k in TRUTH_KEYS} for lv in LEVELS}
    for f, t in pairs:
        lv = level_of(f)
        if lv not in out:
            continue
        for k in TRUTH_KEYS:
            out[lv][k][f.bucket].add(t.hit(k))
            out[lv][k][-1].add(t.hit(k))
    return out


@dataclass
class AirportStat:
    icao: str
    iata: str
    forecasts: int  # 去重後
    pairs: int  # 去重後、有實測
    slots: int  # 不重複的格（有實測）
    snow_slots: int  # 實測有雪的格（不重複）
    heavy_slots: int
    hd8_slots: int
    snow_lit: Counter[str]  # 雪的等級 → 去重後筆數
    risky: list[cal.Cell]  # 每段：綜合等級 ≥ 中的比例（分母＝去重後全部筆，含沒有實測的）
    snow_risky: list[cal.Cell]  # 每段：雪 ≥ 中的比例
    risky_causes: Counter[str]  # 綜合 ≥ 中的筆（去重後）的主因（`causes[0]`，沒有寫 `-`）


@dataclass
class Result:
    args: dict
    data_commit: dict
    tool_commit: dict
    icaos: tuple[str, ...]
    arc: Archive
    metars: MetarSet
    truth: TruthSet
    deduped: list[Forecast]
    pairs: list[Pair]
    mismatch: list[Forecast]  # 雪 ≥ 中 與 `causes` 含 snow 對不上的（去重前）
    calib: dict[str, dict[str, list[cal.Cell]]]  # 決定等級那一層
    calib_official: dict[str, dict[str, list[cal.Cell]]]
    calib_model: dict[str, dict[str, list[cal.Cell]]]
    per_model: dict[str, dict[str, cal.Cell]]  # 「模式:等級」→ 實測種類 → Cell
    airports: list[AirportStat]
    monthly: dict[str, dict[str, cal.Cell]]  # 機場:月 → risky／snow → Cell（0–24 h）
    run_lights: dict[str, dict[str, cal.Cell]]  # 機場 → risky／snow → Cell（每報 5 天燈）
    observed: list[tuple[str, datetime, SlotTruth, dict[int, Forecast]]]  # 實測有雪的格
    calib_all0: dict[str, dict[str, list[cal.Cell]]]  # 不去重：0–24 h 每報都算
    lit_all: list[Forecast]  # 不去重：雪 ≥ 中的每一筆
    runs_by_slot: dict[tuple[str, datetime], tuple[int, int]]  # 格 → (雪 ≥ 中的報數, 報數)


def compute(
    archive_dir: Path,
    start: datetime,
    end: datetime,
    icaos: Sequence[str] = DEFAULT_AIRPORTS,
    args: dict | None = None,
    git: bool = True,
) -> Result:
    history = archive_dir / "history"
    arc = load_archive(history, start, end, icaos)
    metars = load_metars(history, icaos, arc.snapshot_metars)
    mismatch = [f for f in arc.forecasts if (RANK[f.snow] >= 1) != ("snow" in f.causes)]
    deduped = dedupe(arc.forecasts)
    truth = truth_for(metars, ((f.airport, f.start) for f in deduped))
    pairs = [(f, t) for f in deduped if (t := truth.slots.get((f.airport, f.start)))]
    calib = table(pairs, lambda f: f.snow)
    calib_official = table(pairs, lambda f: f.official_snow)
    calib_model = table(pairs, lambda f: f.model_snow)
    per_model: dict[str, dict[str, cal.Cell]] = defaultdict(
        lambda: {k: cal.Cell() for k in TRUTH_KEYS}
    )
    for f, t in pairs:
        for mid, lv in f.per_model:
            for k in TRUTH_KEYS:
                per_model[f"{mid}:{lv}"][k].add(t.hit(k))
    airports = []
    for icao in icaos:
        fs = [f for f in deduped if f.airport == icao]
        ps = [(f, t) for f, t in pairs if f.airport == icao]
        uniq = {f.start: t for f, t in ps}
        risky = [cal.Cell() for _ in range(NB + 1)]
        snow_risky = [cal.Cell() for _ in range(NB + 1)]
        for f in fs:
            for i in (f.bucket, NB):
                risky[i].add(f.level in RISKY)
                snow_risky[i].add(RANK[f.snow] >= 1)
        airports.append(
            AirportStat(
                icao,
                arc.iata.get(icao, icao),
                len(fs),
                len(ps),
                len(uniq),
                sum(t.snow for t in uniq.values()),
                sum(t.heavy for t in uniq.values()),
                sum(RANK[t.hd8] >= 1 for t in uniq.values()),
                Counter(f.snow for f in fs),
                risky,
                snow_risky,
                Counter((f.causes or ("-",))[0] for f in fs if f.level in RISKY),
            )
        )
    monthly: dict[str, dict[str, cal.Cell]] = defaultdict(
        lambda: {"risky": cal.Cell(), "snow": cal.Cell()}
    )
    for f in deduped:
        if f.bucket != 0:
            continue
        key = f"{f.airport}:{f.start:%Y-%m}"
        monthly[key]["risky"].add(f.level in RISKY)
        monthly[key]["snow"].add(RANK[f.snow] >= 1)
    run_lights: dict[str, dict[str, cal.Cell]] = defaultdict(
        lambda: {"risky": cal.Cell(), "snow": cal.Cell()}
    )
    for (icao, _run), (lv, snowy) in sorted(arc.run_lights.items()):
        run_lights[icao]["risky"].add(lv in RISKY)
        run_lights[icao]["snow"].add(snowy)
    by_key: dict[tuple[str, datetime], dict[int, Forecast]] = defaultdict(dict)
    for f in deduped:
        by_key[(f.airport, f.start)][f.bucket] = f
    observed = [
        (icao, s, t, by_key.get((icao, s), {}))
        for (icao, s), t in sorted(truth.slots.items())
        if t.snow
    ]
    runs_by_slot: dict[tuple[str, datetime], tuple[int, int]] = {}
    for f in arc.forecasts:
        lit, n = runs_by_slot.get((f.airport, f.start), (0, 0))
        runs_by_slot[(f.airport, f.start)] = (lit + (RANK[f.snow] >= 1), n + 1)
    near_all = [
        (f, t)
        for f in arc.forecasts
        if f.bucket == 0 and (t := truth.slots.get((f.airport, f.start)))
    ]
    return Result(
        args=args or {},
        data_commit=cal.git_info(archive_dir) if git else {},
        tool_commit=cal.git_info(ROOT) if git else {},
        icaos=tuple(icaos),
        arc=arc,
        metars=metars,
        truth=truth,
        deduped=deduped,
        pairs=pairs,
        mismatch=mismatch,
        calib=calib,
        calib_official=calib_official,
        calib_model=calib_model,
        per_model=dict(per_model),
        airports=airports,
        monthly=dict(monthly),
        run_lights=dict(run_lights),
        observed=observed,
        calib_all0=table(near_all, lambda f: f.snow),
        lit_all=[f for f in arc.forecasts if RANK[f.snow] >= 1],
        runs_by_slot=runs_by_slot,
    )


# ---- Markdown ----


def _cell(c: cal.Cell | None, ci: bool = True) -> str:
    return "-" if c is None or not c.n else c.text(ci)


def _episodes(runs: list[datetime], gap_h: float = 13) -> int:
    """同一種警報連續出現的報算一次（相鄰兩報間隔 ≤ `gap_h` 小時）。"""
    n, prev = 0, None
    for r in sorted(runs):
        if prev is None or (r - prev).total_seconds() / 3600 > gap_h:
            n += 1
        prev = r
    return n


def limit_lines(res: Result) -> list[str]:
    runs = res.arc.runs
    days = (runs[-1] - runs[0]).total_seconds() / 86400 if runs else 0
    per_day = len(res.metars.obs.get(res.icaos[0], {})) / days if days else 0
    return [
        "## 限制（先讀這段）",
        "",
        f"- **期間短、而且是初冬**：{days:.1f} 天、{len(runs)} 報（10 月下旬到 12 月初）。"
        "北海道 11 月底以後才開始穩定下雪，韓國、仙台幾乎還沒下；這份回答不了隆冬（1–2 月）"
        "或大雪事件時的表現",
        "- **沒有航班取消資料**：這六個機場不在 `history/cancellations/`（只有桃園、松山、高雄、"
        "香港、澳門），也沒有 TDX 逐班紀錄、快照的 `slots[].flights` 也是空的。所以這裡只比"
        "「有沒有下雪」，不是「有沒有停飛」",
        "- **METAR 是點觀測，而且每 6 小時大約只有一筆**：`data` 分支只存每報當下各站最新的一筆"
        f"（新千歲平均每天 {per_day:.1f} 筆，機場實際每 30 分鐘一報），一格裡其他時間下的雪看不到。"
        "所以「實測有雪」是**下限**：說中以上的格實測沒雪，不代表那 6 小時都沒下",
        "- **能見度只有盛行能見度**：跑道視程（RVR）在原文裡有、這裡不用；`visib` 是法定英里換算、"
        "50 公尺一級（同 `sources/taf.py`）",
        "- **樣本不獨立**：同一格在五個提前時間段各算一次，同一場雪的相鄰格一起算。"
        "Wilson 區間假設獨立，實際的不確定性更大",
        "- 規則在期間內改過（HD33b 旁觀模式、HD43 WN3 投票等；WN3 對日本、南韓不給資料），"
        "這裡只看每報當時寫出來的等級；模式層的雪是用快照 `models[].levels.snow` 照現在的"
        "投票規則重算（`causes` 對不上的筆數見盤點）",
        "",
    ]


def inventory_lines(res: Result) -> list[str]:
    a, arc, m = res.args, res.arc, res.metars
    c = arc.counts
    lines = ["## 1. 資料盤點", ""]
    lines.append(
        f"- 期間：`--from {a.get('from')}` `--to {a.get('to')}`（`generatedAt` 的 UTC 日期）；"
        f"{len(arc.runs)} 報，{iso(arc.runs[0]) if arc.runs else '-'} – "
        f"{iso(arc.runs[-1]) if arc.runs else '-'}"
    )
    lines.append(
        f"- 預報格（這 {len(res.icaos)} 個機場）：{len(arc.forecasts)} 筆（每報每機場每格，不含"
        f"已結束的 {c['endedSlots']} 筆、`unknown` {c['unknownLevel']} 筆）→ 去重後 "
        f"{len(res.deduped)} 筆 → 有 METAR 實測的 {len(res.pairs)} 筆"
        f"（格內沒有 METAR 的 {sum(res.truth.empty.values())} 格、"
        f"還沒有結果的 {sum(res.truth.pending.values())} 格，以不重複的格計）"
    )
    lines.append(
        f"- METAR 存在 `history/raw/<日期>/<時間>-metar.json`（AviationWeather 回傳原文，"
        f"{m.files} 個檔，壞檔 {m.bad_files}；每報抓一次、每站一筆最新的），原文裡有 "
        f"{len(m.stations)} 個站，這六個都有；快照 `airports[].metar` 補了 {m.from_snapshots} 筆"
        "原文缺的觀測。**沒有另外連網抓**"
    )
    if res.mismatch:
        lines.append(
            f"- 「雪的等級 ≥ 中」和 `causes` 含 `snow` 對不上的：{len(res.mismatch)} 筆（去重前）"
        )
    else:
        lines.append("- 「雪的等級 ≥ 中」和 `causes` 含 `snow` 全部對得上（去重前每一筆）")
    wn = []
    for icao in res.icaos:
        for (ic, kind), runs in sorted(arc.warnings.items()):
            if ic == icao:
                wn.append(f"{icao} `{kind}` {len(runs)} 報（{_episodes(runs)} 次）")
    lines.append(
        "- 算雪的官方警報（JMA 大雪／暴風雪、KMA 大雪，快照 `airports[].warnings`）："
        + ("、".join(wn) if wn else "**期間內一次都沒有出現**")
    )
    lines.append("")
    rows = []
    for icao in res.icaos:
        fs_all = [f for f in arc.forecasts if f.airport == icao]
        fs = [f for f in res.deduped if f.airport == icao]
        lit_all = Counter(f.snow for f in fs_all)
        lit = Counter(f.snow for f in fs)
        lit_slots = {f.start for f in fs if RANK[f.snow] >= 1}
        lit_level = Counter(f.level for f in fs if RANK[f.snow] >= 1)
        obs = m.obs.get(icao, {})
        rows.append(
            [
                f"{icao}（{arc.iata.get(icao, '?')}）",
                str(len(fs_all)),
                str(sum("snow" in f.causes for f in fs_all)),
                f"{lit_all['medium']}／{lit_all['high']}",
                f"{lit['medium']}／{lit['high']}",
                str(len(lit_slots)),
                "／".join(str(lit_level[lv]) for lv in ("medium", "high", "confirmed")),
                str(len(obs)),
                str(sum(bool(o.snow) for o in obs.values())),
            ]
        )
    lines += cal.md_table(
        [
            "機場",
            "預報格（去重前）",
            "`causes` 含 snow（去重前）",
            "雪 中／高（去重前）",
            "雪 中／高（去重後）",
            "雪 ≥ 中的不重複格",
            "那些格的綜合等級 中／高／已確認（去重後）",
            "METAR 筆數",
            "有雪的 METAR",
        ],
        rows,
    )
    lines.append("")
    return lines


def definition_lines(res: Result) -> list[str]:
    return [
        "## 2. 實測的判讀",
        "",
        "- 一格＝一個機場一個 UTC 6 小時格（00／06／12／18Z）；實測＝觀測時間落在 [from, to) 的"
        "所有 METAR（大多一筆、有時兩筆）",
        "- **實測有雪**：任一筆 METAR 的天氣現象（`wxString`）有 HD8 雪類的字——含 `SN` 的"
        "（`SN`、`-SN`、`+SN`、`SHSN`、`-SHSN`、`RASN`、`BLSN`、`DRSN`…）或 `FZRA`、`FZDZ`、`PL`"
        "（任何強度）；`VC` 開頭（附近）不算。AviationWeather 的 `wxString` 會把混合降水拆開"
        "（原文 `-SHRASN` → `-SHRA -SHSN`、`-RASN` → `-RA -SN`），表裡寫的是拆開後的雪類字",
        f"- **實測大雪**：同一筆 METAR `+` 開頭且含 `SN`（`+SN`、`+SHSN`），或能見度 < "
        f"{HEAVY_VIS_M:,} 公尺而且有雪",
        "- **METAR 本身達中**：那筆 METAR 照 HD8 官方層的雪規則（FZRA／FZDZ／PL、+SN 高；"
        f"`SN`／`SHSN` 不是 `-` 開頭且能見度 ≤ {TH.taf_snow_medium_vis_m:,.0f} 公尺中）就是中以上",
        "- 最低能見度：格內各筆 METAR 盛行能見度的最小值（9999＝10 公里以上）",
        "- 雪的等級：見工具開頭說明（決定等級那一層的 `snow`；官方層含算雪的警報、模式層照投票）",
        "",
    ]


def _calib_table(calib: dict[str, dict[str, list[cal.Cell]]]) -> list[str]:
    rows = []
    for lv in LEVELS:
        first = True
        for i, label in enumerate((*BUCKET_LABELS, "全部")):
            cells = calib[lv]
            if not cells["snow"][i].n:
                continue
            name = LEVEL_NAMES[lv] if first else ""
            first = False
            rows.append(
                [name, label, str(cells["snow"][i].n), *(_cell(cells[k][i]) for k in TRUTH_KEYS)]
            )
    return cal.md_table(
        ["雪的等級", "提前時間", "格數", *(TRUTH_NAMES[k] for k in TRUTH_KEYS)], rows
    ) or ["（沒有資料）"]


def calib_lines(res: Result) -> list[str]:
    lines = [
        "## 3. 對照表：雪的等級 × 提前時間 → 實測",
        "",
        f"{len(res.icaos)} 個機場合計、去重後、有 METAR 的格。每格 `比例（有/格數）[Wilson 95%]`。"
        "沒有資料的列省略。",
        "",
        "### 決定等級那一層的雪（就是 `causes` 的 snow）",
        "",
        *_calib_table(res.calib),
        "",
        "### 對照：0–24 小時不去重（每一報都算，同一格會算很多次）",
        "",
        "去重只留提前時間最靠近 12 小時的那報，所以「這報所在的那格」（TAF 加 METAR、最常亮雪的"
        "報）大多被丟掉；這張表把 0–24 小時每一報都算進來，給對照：",
        "",
        *_calib_table(res.calib_all0),
        "",
        "### 分層：官方層（TAF＋第一格的 METAR＋警報；只有 0–30 小時）",
        "",
        *_calib_table(res.calib_official),
        "",
        "### 分層：模式投票層（不管官方層有沒有蓋掉它）",
        "",
        *_calib_table(res.calib_model),
        "",
        "### 個別模式（`models[].levels.snow`，含旁觀模式；全部提前時間合計）",
        "",
    ]
    ids = sorted({k.split(":")[0] for k in res.per_model})
    rows = []
    for mid in ids:
        for lv in LEVELS:
            g = res.per_model.get(f"{mid}:{lv}")
            if g is None or not g["snow"].n:
                continue
            tag = "（旁觀）" if mid in NON_VOTING else ""
            rows.append(
                [f"{mid}{tag}・{LEVEL_NAMES[lv]}", str(g["snow"].n)]
                + [_cell(g[k]) for k in TRUTH_KEYS]
            )
    lines += cal.md_table(["模式・雪", "格數", *(TRUTH_NAMES[k] for k in TRUTH_KEYS)], rows)
    lines.append("")
    return lines


def airport_lines(res: Result) -> list[str]:
    lines = [
        "## 4. 分機場",
        "",
        "去重後。「亮中以上」的分母是去重後全部的筆數（含沒有 METAR 的格）；實測是不重複的格。",
        "",
    ]
    rows = []
    for s in res.airports:
        rows.append(
            [
                f"{s.icao}（{s.iata}）",
                str(s.forecasts),
                _cell(s.risky[-1], ci=False),
                _cell(s.snow_risky[-1], ci=False),
                _cell(s.risky[0], ci=False),
                _cell(s.snow_risky[0], ci=False),
                str(s.slots),
                str(s.snow_slots),
                str(s.heavy_slots),
                str(s.hd8_slots),
            ]
        )
    lines += cal.md_table(
        [
            "機場",
            "預報格",
            "綜合 ≥ 中（全部）",
            "雪 ≥ 中（全部）",
            "綜合 ≥ 中（0–24 h）",
            "雪 ≥ 中（0–24 h）",
            "有 METAR 的格",
            "實測有雪",
            "實測大雪",
            "METAR 達中",
        ],
        rows,
    )
    lines += ["", *cts_lines(res), *observed_lines(res)]
    return lines


def cts_lines(res: Result, icao: str = "RJCC") -> list[str]:
    st = next((s for s in res.airports if s.icao == icao), None)
    if st is None:
        return []
    lines = [
        f"### 新千歲（{icao}）：「天天亮」的程度",
        "",
        "每格的燈（去重後全部筆，含沒有 METAR 的格）：",
        "",
    ]
    rows = [
        [label, str(st.risky[i].n), _cell(st.risky[i]), _cell(st.snow_risky[i])]
        for i, label in enumerate((*BUCKET_LABELS, "全部"))
    ]
    lines += cal.md_table(["提前時間", "格數", "綜合 ≥ 中", "雪 ≥ 中（`causes` 含 snow）"], rows)
    names = {"wind": "風", "snow": "雪", "fog": "霧", "rain": "雨", "-": "（沒有寫）"}
    lines += [
        "",
        f"亮中以上的 {sum(st.risky_causes.values())} 筆，主因（`causes[0]`）："
        + "、".join(f"{names.get(c, c)} {n}" for c, n in st.risky_causes.most_common())
        + "。",
        "",
        "0–24 小時那段依月份（格的開始時間，UTC）：",
        "",
    ]
    rows = []
    for key in sorted(k for k in res.monthly if k.startswith(f"{icao}:")):
        g = res.monthly[key]
        rows.append([key.split(":")[1], str(g["risky"].n), _cell(g["risky"]), _cell(g["snow"])])
    lines += cal.md_table(["月份", "格數", "綜合 ≥ 中", "雪 ≥ 中"], rows)
    rl = res.run_lights.get(icao)
    if rl:
        lines += [
            "",
            f"每報的 5 天燈（那報還沒結束的格取最高）：{rl['risky'].n} 報裡 ≥ 中的 "
            f"{_cell(rl['risky'], ci=False)}；有任一格 `causes` 含 snow 的 "
            f"{_cell(rl['snow'], ci=False)}。",
        ]
    lines.append("")
    return lines


def _fc_text(f: Forecast | None) -> str:
    if f is None:
        return "-"
    s = LEVEL_NAMES[f.snow]
    if f.level != f.snow:
        s += f"（綜合{LEVEL_NAMES[f.level]}）"
    return s


def observed_lines(res: Result) -> list[str]:
    lines = [
        "### 實測有雪的格（全部列出）",
        "",
        "每格的雪類現象、最低能見度與那格的 METAR 原文；「亮雪的報」＝預報過這格的所有報裡雪 ≥ 中的"
        "報數／報數（不去重）；右邊是去重後各提前時間段那一報的雪的等級（括號是綜合等級，和雪"
        "不同時才寫）。",
        "",
    ]
    if not res.observed:
        return [*lines, "（沒有）", ""]
    rows = []
    for icao, s, t, fcs in res.observed:
        tag = "大雪" if t.heavy else ("達中" if RANK[t.hd8] >= 1 else "")
        rows.append(
            [
                icao,
                _slot_text(s),
                " ".join(t.tokens) + (f"（{tag}）" if tag else ""),
                "-" if t.min_vis is None else f"{t.min_vis:,}",
                "<br>".join(f"`{o.raw}`" for o in t.obs if o.snow) or "-",
                "{}/{}".format(*res.runs_by_slot.get((icao, s), (0, 0))),
                *(_fc_text(fcs.get(i)) for i in range(NB)),
            ]
        )
    lines += cal.md_table(
        ["機場", "格", "雪類現象", "最低能見度（m）", "METAR", "亮雪的報", *BUCKET_LABELS], rows
    )
    lines.append("")
    return lines


def flight_lines(res: Result) -> list[str]:
    n = sum(res.arc.flight_slots.values())
    return [
        "## 5. 航班",
        "",
        "**沒有。** 這六個機場不在 `history/cancellations/`"
        "（H6 只有桃園、松山、高雄、香港、澳門），"
        "`history/events/*/flights/` 的 TDX 逐班只有台灣的機場，快照的 `slots[].flights` "
        f"在這六個機場有值的格：{n} 格。所以沒辦法算取消率，這份只比天氣實測。",
        "",
    ]


# ---- 值得看的現象 ----


def _range(vals: list[int]) -> str:
    if not vals:
        return "-"
    lo, hi = min(vals), max(vals)
    return f"{lo:,} 公尺" if lo == hi else f"{lo:,}–{hi:,} 公尺"


def phenomena(res: Result) -> list[str]:
    """「值得 Shawn 看的現象」：數字從結果來，不下該改門檻的結論。"""
    out = []
    lit = [f for f in res.deduped if RANK[f.snow] >= 1]
    allf = res.lit_all
    slots = {(f.airport, f.start) for f in allf}
    lvls = Counter(f.snow for f in allf)
    off = [f for f in allf if f.official_snow is not None and RANK[f.official_snow] >= 1]
    out.append(
        f"雪亮中以上：不去重 {len(allf)} 筆（{len(slots)} 個不重複的格），"
        + "、".join(f"{a} {n}" for a, n in Counter(f.airport for f in allf).most_common())
        + f"；中 {lvls['medium']}、高 {lvls['high']}；其中官方層（TAF）{len(off)} 筆、"
        f"模式投票 {len(allf) - len(off)} 筆；照 HD46 去重後只剩 {len(lit)} 筆。"
        f"算雪的官方警報（JMA、KMA）期間內 {sum(len(v) for v in res.arc.warnings.values())} 報"
    )
    if off:
        vis = [f.official_vis for f in off if f.official_vis is not None]
        fog = sum("fog" in f.causes for f in off)
        only = sum(f.causes == ("snow",) for f in off)
        toks = Counter(w for f in off for w in f.official_wx if "SN" in w)
        first = sum(f.lead <= 0 for f in off)
        out.append(
            f"官方層亮雪的 {len(off)} 筆（{first} 筆是那報所在的格）：那格 `official.wx` 的最低"
            f"能見度 {_range(vis)}，同一格 `causes` 也有 fog 的 {fog} 筆、只有 snow 的 {only} 筆"
            "（雪到中要 `SN`／`SHSN` 且能見度 ≤ 1,600 公尺，霧到中是能見度 < 1,000 公尺；"
            "霧也是中的格，拿掉雪綜合等級也不變，雪只決定主因的順序）；"
            "TAF 裡的雪類字（每筆去重）：" + "、".join(f"`{w}` {n}" for w, n in toks.most_common())
        )
    for lv, name in (("medium", "中"), ("high", "高")):
        cs, c0 = res.calib[lv], res.calib_all0[lv]
        if cs["snow"][-1].n or c0["snow"][-1].n:
            out.append(
                f"雪說{name}的格：去重後實測有雪 {cs['snow'][-1].text(False)}、大雪 "
                f"{cs['heavy'][-1].text(False)}；0–24 小時不去重實測有雪 "
                f"{c0['snow'][0].text(False)}、大雪 {c0['heavy'][0].text(False)}"
            )
    lo = res.calib["low"]
    if lo["snow"][-1].n:
        out.append(
            f"雪說低的格（去重後）：實測有雪 {lo['snow'][-1].text(False)}、大雪 "
            f"{lo['heavy'][-1].text(False)}、METAR 本身達中 {lo['hd8'][-1].text(False)}"
        )
    obs_slots = res.observed
    if obs_slots:
        ap = Counter(i for i, *_ in obs_slots)
        never = [(i, s) for i, s, *_ in obs_slots if res.runs_by_slot.get((i, s), (0, 0))[0] == 0]
        heavy = [(i, s) for i, s, t, _ in obs_slots if t.heavy]
        heavy_lit = [x for x in heavy if res.runs_by_slot.get(x, (0, 0))[0] > 0]
        hd8 = [(i, s) for i, s, t, _ in obs_slots if RANK[t.hd8] >= 1]
        out.append(
            f"METAR 實測有雪的格 {len(obs_slots)} 個（"
            + "、".join(f"{a} {n}" for a, n in ap.most_common())
            + f"）；沒有任何一報亮過雪的 {len(never)} 格。實測大雪 {len(heavy)} 格（"
            + ("、".join(f"{i} {_slot_text(s)}" for i, s in heavy) or "無")
            + f"），有報亮過雪的 {len(heavy_lit)} 格；METAR 本身達中的 {len(hd8)} 格"
        )
        weak = Counter(tok for *_, t, _ in obs_slots for tok in t.tokens)
        light = sum(n for w, n in weak.items() if w.startswith("-"))
        out.append(
            "實測的雪類字（不重複的格，一格多個字各算一次）："
            + "、".join(f"`{w}` {n}" for w, n in weak.most_common())
            + f"——`-` 開頭的小雪 {light}/{sum(weak.values())}，照 HD8 小雪本來就不升級"
        )
    pm = []
    for mid in sorted({k.split(":")[0] for k in res.per_model}):
        hi = [res.per_model.get(f"{mid}:{lv}") for lv in ("medium", "high")]
        n = sum(g["snow"].n for g in hi if g)
        k = sum(g["snow"].k for g in hi if g)
        if n:
            tag = "（旁觀）" if mid in NON_VOTING else ""
            pm.append(f"{mid}{tag} {k}/{n}")
    mv = res.calib_model
    mv_n = sum(mv[lv]["snow"][-1].n for lv in ("medium", "high"))
    mv_k = sum(mv[lv]["snow"][-1].k for lv in ("medium", "high"))
    if pm:
        out.append(
            "個別模式雪 ≥ 中（去重後、有 METAR 的格；實測有雪／筆數）："
            + "、".join(pm)
            + f"；投票後模式層雪 ≥ 中只有 {mv_n} 筆（實測有雪 {mv_k}）"
        )
    cts = next((s for s in res.airports if s.icao == "RJCC"), None)
    if cts and cts.risky[-1].n:
        dec = res.monthly.get("RJCC:2026-12")
        rl = res.run_lights.get("RJCC")
        names = {"wind": "風", "snow": "雪", "fog": "霧", "rain": "雨", "-": "沒寫"}
        out.append(
            f"新千歲「天天亮」：去重後的格亮中以上 {_cell(cts.risky[-1], ci=False)}（主因 "
            + "、".join(f"{names.get(c, c)} {n}" for c, n in cts.risky_causes.most_common())
            + f"），因為雪 {_cell(cts.snow_risky[-1], ci=False)}"
            + (
                f"；12 月 0–24 小時的格亮中以上 {_cell(dec['risky'], ci=False)}、雪 "
                f"{_cell(dec['snow'], ci=False)}"
                if dec
                else ""
            )
            + (
                f"；每報的 5 天燈 ≥ 中 {_cell(rl['risky'], ci=False)}，有任一格雪亮的報 "
                f"{_cell(rl['snow'], ci=False)}"
                if rl
                else ""
            )
        )
    quiet = [
        s
        for s in res.airports
        if s.icao != "RJCC" and not (s.snow_lit["medium"] + s.snow_lit["high"])
    ]
    if quiet:
        out.append(
            "雪從沒亮中以上的機場："
            + "、".join(f"{s.icao}（實測有雪 {s.snow_slots} 格）" for s in quiet)
        )
    if res.mismatch:
        out.append(f"雪的等級和 `causes` 對不上 {len(res.mismatch)} 筆（見 JSON `mismatch`）")
    return out


def render(res: Result) -> str:
    dc, tc, a = res.data_commit, res.tool_commit, res.args
    runs = res.arc.runs
    last_obs = max((m for i in res.icaos if (m := res.metars.last(i))), default=None)
    head = [
        "# 雪的回測報告：現有的雪燈號對 METAR 實測（HD55）",
        "",
        f"- 資料截止：預報 {iso(runs[-1]) if runs else '-'}（最後一報）；METAR 到 {iso(last_obs)}",
        f"- `data` 分支 commit：`{dc.get('commit') or '?'}`（{dc.get('subject') or '-'}）",
        f"- 報告工具 commit：`{tc.get('commit') or '?'}`"
        + ("（工作目錄有未提交的修改）" if tc.get("dirty") else ""),
        "- 指令：`python -m tools.snow_report --archive <data> "
        f"--from {a.get('from')} --to {a.get('to')}`",
        "- 機場：" + "、".join(f"{i}（{res.arc.iata.get(i, '?')}）" for i in res.icaos),
        "- 這份只回答「雪亮的時候，機場實測真的在下雪嗎、下多大」，**不下門檻該改成多少的結論**",
        "",
    ]
    body = [
        *head,
        *limit_lines(res),
        *inventory_lines(res),
        *definition_lines(res),
        *calib_lines(res),
        *airport_lines(res),
        *flight_lines(res),
        "## 6. 值得 Shawn 看的現象",
        "",
        *(f"- {p}" for p in phenomena(res)),
        "",
    ]
    return "\n".join(body)


# ---- JSON ----


def _calib_json(calib: dict[str, dict[str, list[cal.Cell]]]) -> dict:
    labels = [*BUCKET_LABELS, "all"]
    return {
        lv: {
            k: dict(zip(labels, (c.summary() for c in cells), strict=True))
            for k, cells in by.items()
        }
        for lv, by in calib.items()
    }


def _fc_json(f: Forecast) -> dict:
    return {
        "airport": f.airport,
        "from": iso(f.start),
        "run": iso(f.run),
        "leadH": round(f.lead, 2),
        "bucket": BUCKET_LABELS[f.bucket],
        "level": f.level,
        "basis": f.basis,
        "causes": list(f.causes),
        "snow": f.snow,
        "officialSnow": f.official_snow,
        "modelSnow": f.model_snow,
        "officialVisibilityM": f.official_vis,
        "officialWx": list(f.official_wx),
    }


def _truth_json(t: SlotTruth) -> dict:
    return {
        "metars": t.n,
        "snow": t.snow,
        "heavy": t.heavy,
        "hd8": t.hd8,
        "minVisibilityM": t.min_vis,
        "tokens": list(t.tokens),
        "raw": [o.raw for o in t.obs],
    }


def to_json(res: Result) -> dict:
    runs = res.arc.runs
    return {
        "meta": {
            "args": res.args,
            "dataCommit": res.data_commit,
            "toolCommit": res.tool_commit,
            "airports": list(res.icaos),
            "firstRun": iso(runs[0]) if runs else None,
            "lastRun": iso(runs[-1]) if runs else None,
            "runs": len(runs),
            "buckets": list(BUCKET_LABELS),
            "truth": {
                "snow": "any METAR in [from, to) with a snow-type token (contains SN, or "
                "FZRA/FZDZ/PL; VC excluded)",
                "heavy": f"same METAR: '+' and SN, or visibility < {HEAVY_VIS_M} m with snow",
                "hd8": "the METAR alone reaches medium under the HD8 official snow rule",
            },
            "dedupe": "per (airport, slot, lead bucket) keep the run whose lead is closest to "
            "the bucket centre (12/36/60/84/108 h); ties keep the newer run (HD46)",
        },
        "inventory": {
            "forecasts": len(res.arc.forecasts),
            "deduped": len(res.deduped),
            "pairs": len(res.pairs),
            "counts": dict(sorted(res.arc.counts.items())),
            "metarFiles": res.metars.files,
            "metarBadFiles": res.metars.bad_files,
            "metarStations": sorted(res.metars.stations),
            "metarFromSnapshots": res.metars.from_snapshots,
            "noMetarSlots": dict(sorted(res.truth.empty.items())),
            "pendingSlots": dict(sorted(res.truth.pending.items())),
            "snowWarnings": {
                f"{i}:{k}": [iso(r) for r in v] for (i, k), v in sorted(res.arc.warnings.items())
            },
            "flightSlots": dict(sorted(res.arc.flight_slots.items())),
        },
        "calibration": _calib_json(res.calib),
        "calibration0to24AllRuns": _calib_json(res.calib_all0),
        "calibrationOfficial": _calib_json(res.calib_official),
        "calibrationModel": _calib_json(res.calib_model),
        "perModel": {
            k: {t: c.summary() for t, c in v.items()} for k, v in sorted(res.per_model.items())
        },
        "airports": [
            {
                "icao": s.icao,
                "forecasts": s.forecasts,
                "pairs": s.pairs,
                "slotsWithMetar": s.slots,
                "snowSlots": s.snow_slots,
                "heavySlots": s.heavy_slots,
                "hd8Slots": s.hd8_slots,
                "snowLevels": dict(sorted(s.snow_lit.items())),
                "riskyByBucket": dict(
                    zip([*BUCKET_LABELS, "all"], (c.summary() for c in s.risky), strict=True)
                ),
                "snowRiskyByBucket": dict(
                    zip([*BUCKET_LABELS, "all"], (c.summary() for c in s.snow_risky), strict=True)
                ),
                "runLights": {
                    k: c.summary() for k, c in (res.run_lights.get(s.icao) or {}).items()
                },
            }
            for s in res.airports
        ],
        "monthly0to24": {
            k: {t: c.summary() for t, c in v.items()} for k, v in sorted(res.monthly.items())
        },
        "observedSnowSlots": [
            {
                "airport": i,
                "from": iso(s),
                "truth": _truth_json(t),
                "forecasts": {BUCKET_LABELS[b]: _fc_json(f) for b, f in sorted(fcs.items())},
            }
            for i, s, t, fcs in res.observed
        ],
        "snowLitAll": [
            {
                **_fc_json(f),
                "truth": _truth_json(t)
                if (t := res.truth.slots.get((f.airport, f.start)))
                else None,
            }
            for f in res.lit_all
        ],
        "snowLit": [
            {
                **_fc_json(f),
                "truth": _truth_json(t)
                if (t := res.truth.slots.get((f.airport, f.start)))
                else None,
            }
            for f in res.deduped
            if RANK[f.snow] >= 1
        ],
        "mismatch": [_fc_json(f) for f in res.mismatch],
        "phenomena": phenomena(res),
    }


# ---- CLI ----


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="雪的回測報告（HD55）：雪的等級對 METAR 實測")
    ap.add_argument(
        "--archive", required=True, type=Path, help="data 分支的 checkout（底下有 history/）"
    )
    ap.add_argument("--from", dest="start", required=True, help="第一報的 UTC 日期（YYYY-MM-DD）")
    ap.add_argument("--to", dest="end", required=True, help="最後一報的 UTC 日期（含）")
    ap.add_argument(
        "--icao", default=",".join(DEFAULT_AIRPORTS), help="機場 ICAO，逗號分隔（預設六個）"
    )
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if not (a.archive / "history").is_dir():
        ap.error(f"{a.archive} 底下沒有 history/")
    try:
        start, end = cal.parse_day(a.start, end=False), cal.parse_day(a.end, end=True)
    except ValueError as e:
        ap.error(str(e))
    icaos = tuple(x.strip().upper() for x in a.icao.split(",") if x.strip())
    if not icaos:
        ap.error("--icao 至少一個機場")
    t0 = time.monotonic()
    res = compute(a.archive, start, end, icaos, args={"from": a.start, "to": a.end})
    md = render(res)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(md, encoding="utf-8")
    else:
        print(md)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(
            json.dumps(to_json(res), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    print(
        f"{len(res.arc.runs)} 報、去重後 {len(res.deduped)} 筆、有 METAR 的 {len(res.pairs)} 筆、"
        f"實測有雪的格 {len(res.observed)}、{time.monotonic() - t0:.1f} 秒",
        file=sys.stderr if not a.out else sys.stdout,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
