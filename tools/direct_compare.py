"""切換到 `OPENMETEO_MODE=direct` 之前的比對（HD69）：陣風少看幾個小時差多少、拿掉的兩票讓多少格的
燈號改變、哪一邊比較接近機場實測。

在 repo 根目錄跑（直接從 git 讀 `data` 分支，不用 checkout；約 2 分鐘）：

    python -m tools.direct_compare --ref origin/data --from 2026-10-20 --to 2026-12-30 \\
      [--out docs/surveys/2026-12-30-direct-compare.md] [--json direct-compare.json]

純讀、不連網，不改 `assess.py`、門檻、每報的輸出。`--out` 只換掉檔案裡 `MARK` 那一行以後的內容。

**沒有直接從 DWD 抓回來的逐機場數字**（開發機連不到 DWD，HD68 那次試抓只印整體的中位數與最大值），
所以這裡用每報存的 Open-Meteo 原始檔（`history/raw/<日期>/*-openmeteo.json`，ICON 逐時）**模擬**
`sources/icon_dwd.py` 的取法：

- `direct`：陣風只看每格第 3、6 小時，風向用格頭、格尾兩個向量內插，雨雪記在格尾
- `hourly`：陣風六個小時都看，其他同 `direct`。
  2026-12-30 起正式的 `icon_dwd` 就是這樣，上面的 `direct` 是改之前的取法，留著對照
- `votes`：ICON 不變，只拿掉 JMA GSM 與 WeatherNext 2 的票

模擬**看不到**三件事，所以算出來的是差別的一部分，不是全部：

- DWD 原生網格最近的那一格，和 Open-Meteo 挑的格不同
- DWD 的降雪沒有照氣溫修正
- 起報 `HOURLY_H` 小時以後：Open-Meteo 的陣風變成三小時一個值（或內插），看哪兩個小時都一樣。
  所以**陣風的表只算起報 `HOURLY_H` 小時以內的格**；燈號的表算全部的格

比法：

- 三種都和同一報「現在的樣子」比，票照現在的規則重投（AIFS、AIGFS、JMA 的側風用平均風，HD67；北方
  的模式霧要官方也判霧，HD61）。先用存的票重投一次，票數與等級和當時一樣的格才算；WeatherNext 3
  在投票、但沒有公開等級的報（10/28–11/11）不比燈號，只比陣風
- WeatherNext 3 只有整體等級，當成它風的等級（同 HD64 的盤點）
- 「網頁燈號」：依據是模式層的格才會變；官方層、已確認的格不變
- 實測：北方機場 11/26 起逐時的 METAR、29W 期間台灣等地的 METAR。一格至少 `MIN_OBS` 筆才算；其他
  機場每報只存一筆，看不出一格裡的最大陣風，不比。預報要在那格第一筆實測之前產出
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from math import cos, hypot, radians, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT / "src", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from hongthai import assess  # noqa: E402
from hongthai.config import ALL_MODELS, Airport, load_airports  # noqa: E402
from hongthai.grib import wind_dir_from_uv  # noqa: E402
from hongthai.sources import openmeteo  # noqa: E402
from hongthai.sources.openmeteo import OmHour  # noqa: E402
from hongthai.timeutil import SLOT_HOURS, iso, parse_time  # noqa: E402
from tools import calibration_report as cal  # noqa: E402
from tools import winter_review as wr  # noqa: E402

MARK = "<!-- 以下由 tools/direct_compare.py 產生，不要手改 -->"
ICON = next(m for m in ALL_MODELS if m.id == "icon")
DROPPED = frozenset({"jma", "wn2-ens"})  # `direct` 拿掉的投票模式
KINDS = ("votes", "direct", "hourly")
REGIONS = {
    r["id"]: r["name"]["zh-TW"]
    for r in json.loads((ROOT / "airports.json").read_text("utf-8"))["regions"]
}
MIN_OBS = 4  # 一格至少幾筆實測
WINDY_KT = 25.0
SPARSE_H = 3  # `direct` 那一種每幾小時看一個陣風（HD69 改逐時以前的取法）
HOURLY_H = 78  # DWD ICON 逐時的欄位到第幾小時
SECTORS = ("北", "東北", "東", "東南", "南", "西南", "西", "西北")
# ICON 原生網格（R3B07）一格約 173 平方公里的三角形，任何一點離最近的格心不會超過約 11.5 公里
FAR_CELL_KM = 11.5
MEDIUM_KT, HIGH_KT = wr.TH.model_medium_gust_kt, wr.TH.model_high_gust_kt
WINTER = datetime(2026, 11, 15, tzinfo=UTC)  # 逐時實測分兩批：之前是 29W 事件檔、之後是北方存檔
# 人工分的（照地圖；一個機場可以同時屬於兩類）
ISLANDS = frozenset(
    "RCQC RCBS RCFG ROAH ROIG ROMY RKPC VVPQ PGUM PTRO RPVM ZSPD VHHH RKSI RJBB RJGG ZSAM".split()
)
MOUNTAINS = frozenset(
    "RCYU RCFN RCSS VHHH ZYBS RJEC RJSI RJSA RJCH RJNT RJFK RKTN VVDN VVCR RPLC ZYTL".split()
)


# ---- 模擬 `icon_dwd` 的取法 ----


def _uv(h: OmHour | None) -> tuple[float, float] | None:
    if h is None or h.wind_kt is None or h.wdir is None:
        return None
    a = radians(h.wdir)
    return -h.wind_kt * sin(a), -h.wind_kt * cos(a)


def like_direct(
    hours: Iterable[OmHour], starts: Sequence[datetime], every: int = SPARSE_H
) -> list[OmHour]:
    """Open-Meteo 的逐時 ICON → `icon_dwd.slot_hours` 會給的那幾個小時：陣風每 `every` 小時看
    一個，平均風與風向由格頭、格尾的向量內插，雨雪（6 小時的量）與天氣碼記在格尾。"""
    by = {h.valid: h for h in hours}
    out = []
    for start in starts:
        inside = [by.get(start + timedelta(hours=i)) for i in range(1, SLOT_HOURS + 1)]
        ends = _uv(by.get(start)), _uv(inside[-1])
        rain = [None if h is None else h.precip_mm for h in inside]
        snow = [None if h is None else h.snow_mm for h in inside]
        whole = None not in rain and None not in snow
        for i in range(every, SLOT_HOURS + 1, every):
            w, last, src = i / SLOT_HOURS, i == SLOT_HOURS, inside[i - 1]
            uv = None
            if last:
                uv = ends[1]
            elif ends[0] is not None and ends[1] is not None:
                uv = tuple(a + (b - a) * w for a, b in zip(*ends, strict=True))
            out.append(
                OmHour(
                    valid=start + timedelta(hours=i),
                    wind_kt=None if uv is None else hypot(*uv),
                    wdir=None if uv is None else wind_dir_from_uv(*uv),
                    gust_kt=None if src is None else src.gust_kt,
                    precip_mm=sum(rain) if last and whole else None,  # type: ignore[arg-type]
                    snow_mm=sum(snow) if last and whole else None,  # type: ignore[arg-type]
                    vis_m=None,
                    code=src.code if last and src is not None else None,
                )
            )
    return out


# ---- 重新投票 ----


def stored_vote(entries: Sequence[dict]) -> tuple[str | None, int]:
    """存的 `models[]` 重投的（等級, 風的分母）；WeatherNext 3 的整體等級當成風的。"""
    _, v = assess.model_vote([_with_wn3(e) for e in entries])
    return v["level"], v["total"]


def _with_wn3(e: dict) -> dict:
    if e.get("levels") is not None or e.get("level") is None:
        return e
    return {**e, "levels": {**dict.fromkeys(assess.CAUSES), "wind": e["level"]}}


def by_todays_rules(entries: Sequence[dict], official: object, a: Airport) -> list[dict]:
    """存的 `models[]` → 照現在規則的各類等級（HD61 的霧、HD67 的側風），模式的數字不動。"""
    out = []
    for e in map(_with_wn3, entries):
        lv = e.get("levels")
        if isinstance(lv, dict):
            if e.get("id") in assess.MEAN_CROSS:
                e = {**e, "levels": {**lv, "wind": wr.wind_mean_cross(e)}}
            elif e.get("id") == "gfs":
                fog = assess.fog_model_level(e.get("visibilityM"), a.thresholds, official)
                e = {**e, "levels": {**lv, "fog": fog}}
        out.append(e)
    return out


def revote(entries: Sequence[dict], icon: dict | None) -> str | None:
    """拿掉 `DROPPED`、ICON 換成 `icon`（None 是照舊）重投的模式層等級。"""
    rows = [
        icon if icon is not None and e.get("id") == "icon" else e
        for e in entries
        if e.get("id") not in DROPPED
    ]
    return assess.model_vote(rows)[1]["level"]


# ---- 讀資料 ----


class Git:
    """從 git 讀某個 commit 的檔（`git cat-file --batch`，不 checkout）。"""

    def __init__(self, repo: Path, ref: str):
        self.repo = repo
        self.commit = self._run("rev-parse", f"{ref}^{{commit}}").strip()
        self.p = subprocess.Popen(
            ["git", "-C", str(repo), "cat-file", "--batch"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )

    def _run(self, *args: str) -> str:
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def names(self, prefix: str) -> list[str]:
        out = self._run("ls-tree", "-r", "--name-only", self.commit, "--", prefix)
        return out.splitlines()

    def read(self, name: str) -> bytes:
        assert self.p.stdin and self.p.stdout
        self.p.stdin.write(f"{self.commit}:{name}\n".encode())
        self.p.stdin.flush()
        head = self.p.stdout.readline().split()
        if len(head) != 3:
            raise FileNotFoundError(name)
        body = self.p.stdout.read(int(head[2]))
        self.p.stdout.read(1)
        return body

    def close(self) -> None:
        self.p.communicate()


def raw_name(doc_name: str) -> str:
    """`history/20261226T0444Z.json` → 同一報的 Open-Meteo 原始檔。"""
    s = Path(doc_name).stem
    return f"history/raw/{s[:4]}-{s[4:6]}-{s[6:8]}/{s[9:]}-openmeteo.json"


@dataclass(frozen=True)
class Row:
    """一報、一個機場、一格。`diff`＝模擬的陣風 − 現在的陣風（節）。`model`／`site` 是
    （現在, votes, direct, hourly）四個等級；不比燈號時是 None。"""

    icao: str
    start: datetime
    run: datetime
    gust: float
    diff: float
    diff_hourly: float
    near: bool  # 格尾在 ICON 起報 `HOURLY_H` 小時以內
    sector: int | None
    icon_down: bool  # ICON 自己那一票的風變低
    model: tuple[str | None, ...] | None
    site: tuple[str | None, ...] | None

    @property
    def bucket(self) -> int | None:
        return cal.bucket_of((self.start - self.run).total_seconds() / 3600)


def slot_row(
    slot: dict,
    a: Airport,
    hours: Sequence[OmHour],
    sampled: Sequence[OmHour],
    hourly: Sequence[OmHour],
    run: datetime,
    hourly_until: datetime,
    votes: bool,
) -> Row | None:
    start, end = parse_time(slot["from"]), parse_time(slot["to"])
    entries = (slot.get("model") or {}).get("models") or []
    old = next((e for e in entries if e.get("id") == "icon"), None)
    if start is None or end is None or old is None:
        return None
    full, few, six = (
        assess.hourly_for_slot(h, start, end, a.runways) for h in (hours, sampled, hourly)
    )
    if full["gustKt"] is None or few["gustKt"] is None or full["gustKt"] != old.get("gustKt"):
        return None  # 沿用舊資料、或原始檔和那一報對不起來
    peak = max(
        (h for h in hours if start < h.valid <= end and h.gust_kt is not None),
        key=lambda h: h.gust_kt or 0,
    )
    official = slot.get("official")
    new = [assess.model_entry(ICON, {}, {}, x, {}, a.thresholds, official) for x in (few, six)]
    model = site = None
    want = (slot["model"].get("level"), (slot["model"].get("vote") or {}).get("total"))
    if votes and stored_vote(entries) == want:
        rows = by_todays_rules(entries, official, a)
        now = assess.model_vote(rows)[1]["level"]
        model = (now, revote(rows, None), *(revote(rows, e) for e in new))
        site = model if slot.get("basis") == "model" else (slot.get("level"),) * 4
    was = assess.gust_level(full["gustKt"], a.thresholds)
    return Row(
        icao=a.icao,
        start=start,
        run=run,
        gust=full["gustKt"],
        diff=round(few["gustKt"] - full["gustKt"], 1),
        diff_hourly=round((six["gustKt"] or 0) - full["gustKt"], 1),
        near=end <= hourly_until,
        sector=None if peak.wdir is None else round(peak.wdir / 45) % 8,
        icon_down=assess.rank(new[0]["levels"]["wind"])
        < assess.rank(
            assess.max_level([was, assess.crosswind_level(full["crosswindKt"], a.thresholds)])
        ),
        model=model,
        site=site,
    )


def wn3_hidden_vote(doc: dict) -> bool:
    """WeatherNext 3 在投票、但那一報沒有公開它的等級（HD43–HD48 之間）。"""
    return any(
        e.get("id") == "wn3" and "level" not in e and "levels" not in e
        for a in doc["airports"]
        for s in a["slots"]
        for e in (s.get("model") or {}).get("models") or []
    )


def rows_of(doc: dict, raw: dict, airports: dict[str, Airport]) -> Iterator[Row]:
    """一報的 `latest.json` 與 Open-Meteo 原始檔 → 每格一列。"""
    run = parse_time(doc["generatedAt"])
    icaos = [a["icao"] for a in doc["airports"]]
    icon_run = parse_time((doc.get("runs") or {}).get("icon"))
    if (
        run is None
        or icon_run is None
        or not raw.get("forecast")
        or len(raw["forecast"]) != len(icaos)
    ):
        return
    icon = openmeteo.parse_forecast(raw["forecast"], icaos, ("icon",))["icon"]
    votes = not wn3_hidden_vote(doc)
    until = icon_run + timedelta(hours=HOURLY_H)
    for d in doc["airports"]:
        a = airports.get(d["icao"])
        if a is None:
            continue
        hours = icon[a.icao]
        starts = [t for t in (parse_time(s["from"]) for s in d["slots"]) if t is not None]
        sampled, hourly = like_direct(hours, starts), like_direct(hours, starts, 1)
        for s in d["slots"]:
            row = slot_row(s, a, hours, sampled, hourly, run, until, votes)
            if row is not None:
                yield row


def truths(git: Git, airports: dict[str, Airport]) -> dict[tuple[str, datetime], wr.Truth]:
    """一格至少 `MIN_OBS` 筆實測的機場格。"""
    seen: dict[tuple[str, datetime], object] = {}
    names = git.names("history/observations/metar") + [
        n for n in git.names("history/events") if "/metar/" in n
    ]
    for name in names:
        for line in git.read(name).splitlines():
            r = json.loads(line)
            m = wr.metar_of(r)
            if m is not None and r.get("icao") in airports and r.get("source") != "cwa":
                seen[(r["icao"], m.observed)] = m
    by_slot: dict[tuple[str, datetime], list] = defaultdict(list)
    for (icao, t), m in seen.items():
        by_slot[(icao, wr.slot_start(t))].append(m)
    return {
        k: wr.truth_of(v, airports[k[0]].runways) for k, v in by_slot.items() if len(v) >= MIN_OBS
    }


# ---- 統計 ----


def pct(k: int, n: int) -> str:
    return "—" if not n else f"{k / n:.2%}"


def quantile(v: Sequence[float], q: float) -> float:
    s = sorted(v)
    return s[min(len(s) - 1, int(q * len(s)))]


def gust_stats(rows: Sequence[Row]) -> dict:
    """只算 `near` 的格；一格都沒有時只有 `slots: 0`。"""
    rows = [r for r in rows if r.near]
    if not rows:
        return {"slots": 0}
    d = [r.diff for r in rows]
    windy = [r.diff for r in rows if r.gust >= WINDY_KT]
    # 現在的陣風達模式層中／高門檻、模擬後掉到門檻下的格
    over = {kt: [r for r in rows if r.gust >= kt] for kt in (MEDIUM_KT, HIGH_KT)}
    fell = {kt: sum(r.gust + r.diff < kt for r in v) for kt, v in over.items()}
    return {
        "slots": len(d),
        "mean": round(statistics.fmean(d), 2),
        "p05": quantile(d, 0.05),
        "min": min(d),
        "under3": sum(x <= -3 for x in d),
        "under5": sum(x <= -5 for x in d),
        "windySlots": len(windy),
        "windyMean": round(statistics.fmean(windy), 2) if windy else None,
        "iconDown": sum(r.icon_down for r in rows),
        "overMedium": len(over[MEDIUM_KT]),
        "fellMedium": fell[MEDIUM_KT],
        "overHigh": len(over[HIGH_KT]),
        "fellHigh": fell[HIGH_KT],
    }


def light_stats(rows: Sequence[Row], which: str = "site") -> dict:
    """每種模擬的燈號變化：變高、變低幾格，與亮燈（中以上）的格數。"""
    levels = [v for r in rows if (v := getattr(r, which)) is not None]
    out: dict[str, object] = {
        "slots": len(levels),
        "lit": sum(assess.rank(v[0]) >= 1 for v in levels),
    }
    for i, kind in enumerate(KINDS, 1):
        moves = Counter((v[0], v[i]) for v in levels if v[0] != v[i])
        out[kind] = {
            "up": sum(n for (a, b), n in moves.items() if assess.rank(b) > assess.rank(a)),
            "down": sum(n for (a, b), n in moves.items() if assess.rank(b) < assess.rank(a)),
            "lit": sum(assess.rank(v[i]) >= 1 for v in levels),
            "moves": {f"{a}→{b}": n for (a, b), n in sorted(moves.items(), key=str)},
        }
    return out


def per_report(rows: Sequence[Row]) -> dict:
    """一報有幾個機場至少一格的網頁燈號變了（中位數、最多），與整段期間變過的機場數。"""
    out = {}
    lit = [r for r in rows if r.site is not None]
    for i, kind in enumerate(KINDS, 1):
        by_run: dict[datetime, set[str]] = {r.run: set() for r in lit}
        for r in lit:
            if r.site[i] != r.site[0]:  # type: ignore[index]
                by_run[r.run].add(r.icao)
        n = [len(v) for v in by_run.values()]
        out[kind] = {
            "median": statistics.median(n) if n else 0,
            "max": max(n, default=0),
            "ever": len(set().union(*by_run.values())) if by_run else 0,
        }
    return out


def truth_stats(rows: Sequence[Row], truth: dict[tuple[str, datetime], wr.Truth]) -> dict:
    """和實測比：陣風的偏差與平均絕對誤差；燈亮與實測達中的格；燈號變了的格哪一邊對。"""
    pairs = [
        (r, t) for r in rows if (t := truth.get((r.icao, r.start))) is not None and r.run < t.first
    ]
    out: dict[str, object] = {}
    for name, keep in (("all", 0.0), ("windy", WINDY_KT)):
        e = [
            (r.gust - t.gust, r.gust + r.diff - t.gust)
            for r, t in pairs
            if r.near and t.gust >= keep
        ]
        if e:
            out[name] = {
                "slots": len(e),
                "biasNow": round(statistics.fmean(a for a, _ in e), 2),
                "biasDirect": round(statistics.fmean(b for _, b in e), 2),
                "maeNow": round(statistics.fmean(abs(a) for a, _ in e), 2),
                "maeDirect": round(statistics.fmean(abs(b) for _, b in e), 2),
                "nearerNow": sum(abs(a) < abs(b) for a, b in e),
                "nearerDirect": sum(abs(b) < abs(a) for a, b in e),
            }
    # 模式層的等級（官方層蓋住的格也比，樣本才夠）
    lit = [(r, t) for r, t in pairs if r.model is not None]
    out["slots"] = len(lit)
    out["events"] = sum(t.level >= 1 for _, t in lit)
    out["eventSlots"] = len({(r.icao, r.start) for r, t in lit if t.level >= 1})
    for i, kind in enumerate(("now", *KINDS)):
        on = [t.level >= 1 for r, t in lit if assess.rank(r.model[i]) >= 1]
        out[kind] = {"lit": len(on), "right": sum(on)}
        if i:
            ch = [
                (r, assess.rank(r.model[i]) >= 1, t.level >= 1)
                for r, t in lit
                if (assess.rank(r.model[i]) >= 1) != (assess.rank(r.model[0]) >= 1)
            ]
            # 同一個機場時段會被好幾報預報到：每個時段照多數算一次
            by_slot: dict[tuple[str, datetime], int] = defaultdict(int)
            for r, new, real in ch:
                by_slot[(r.icao, r.start)] += 1 if new == real else -1
            out[kind] |= {
                "changed": len(ch),
                "changedSlots": len(by_slot),
                "slotsBetterNew": sum(n > 0 for n in by_slot.values()),
                "slotsBetterNow": sum(n < 0 for n in by_slot.values()),
                "days": len({t.date() for _, t in by_slot}),
                "betterNow": sum(new != real for _, new, real in ch),
                "betterNew": sum(new == real for _, new, real in ch),
            }
    return out


def grouped(rows: Sequence[Row], key: Callable[[Row], object]) -> dict[object, list[Row]]:
    out: dict[object, list[Row]] = defaultdict(list)
    for r in rows:
        k = key(r)
        if k is not None:
            out[k].append(r)
    return out


def categories(cells: dict[str, float]) -> dict[str, frozenset[str]]:
    far = frozenset(i for i, km in cells.items() if km > FAR_CELL_KM)
    return {
        "海島、填海": ISLANDS,
        "靠山": MOUNTAINS,
        "兩邊的格點推測不同": far,
        "其他": frozenset(cells) - ISLANDS - MOUNTAINS - far,
    }


def cell_km(raw: dict, icaos: Sequence[str], airports: dict[str, Airport]) -> dict[str, float]:
    """Open-Meteo 回應寫的格點座標離機場幾公里（`cells`）。"""
    out = {}
    for icao, loc in zip(icaos, raw["forecast"], strict=True):
        a = airports[icao]
        dx = (loc["longitude"] - a.lon) * cos(radians(a.lat))
        out[icao] = round(hypot(loc["latitude"] - a.lat, dx) * 111.19, 1)
    return out


# ---- 輸出 ----


def _gust_table(label: str, groups: Iterable[tuple[str, Sequence[Row]]]) -> list[str]:
    out = [
        f"| {label} | 格 | 平均差 | 最低 5% | 最大 | 低 3 節以上 | 低 5 節以上 | "
        f"陣風 ≥ {WINDY_KT:.0f} 節的格平均差 | ≥ {MEDIUM_KT:.0f} 節掉到門檻下 | "
        f"≥ {HIGH_KT:.0f} 節掉到門檻下 |",
        "| --- |" + " --- |" * 9,
    ]
    for name, rows in groups:
        s = gust_stats(rows)
        if not s["slots"]:
            continue
        windy = "—" if s["windyMean"] is None else f"{s['windyMean']:+.1f}（{s['windySlots']:,}）"
        out.append(
            f"| {name} | {s['slots']:,} | {s['mean']:+.2f} | {s['p05']:+.1f} | {s['min']:+.1f} | "
            f"{pct(s['under3'], s['slots'])} | {pct(s['under5'], s['slots'])} | {windy} | "
            f"{s['fellMedium']:,}／{s['overMedium']:,} | {s['fellHigh']:,}／{s['overHigh']:,} |"
        )
    return out


def _light_table(label: str, groups: Iterable[tuple[str, Sequence[Row]]]) -> list[str]:
    out = [
        f"| {label} | 格 | 現在亮燈 | 只拿掉兩票：變高／變低／亮燈 | "
        "`direct`：變高／變低／亮燈 | 陣風逐時：變高／變低／亮燈 |",
        "| --- |" + " --- |" * 5,
    ]
    for name, rows in groups:
        s = light_stats(rows)
        if not s["slots"]:
            continue
        cells = (f"{s[k]['up']}／{s[k]['down']}／{s[k]['lit']:,}" for k in KINDS)
        out.append(f"| {name} | {s['slots']:,} | {s['lit']:,} | " + " | ".join(cells) + " |")
    return out


def tables(
    rows: list[Row],
    truth: dict[tuple[str, datetime], wr.Truth],
    airports: dict[str, Airport],
    cells: dict[str, float],
    top: int = 20,
) -> tuple[list[str], dict]:
    names = {i: f"{a.iata} {a.name['zh-TW']}" for i, a in airports.items()}
    regions = grouped(rows, lambda r: airports[r.icao].region)
    cats = categories(cells)
    groupings = {
        "地區": [(REGIONS.get(str(k), str(k)), v) for k, v in regions.items()],
        "類別": [(k, [r for r in rows if r.icao in ids]) for k, ids in cats.items()],
        "月份": sorted((str(k), v) for k, v in grouped(rows, lambda r: f"{r.start:%Y-%m}").items()),
        "提前時間": [
            (cal.BUCKET_LABELS[k], v)  # type: ignore[index]
            for k, v in sorted(grouped(rows, lambda r: r.bucket).items(), key=lambda x: str(x[0]))
        ],
        "風向": [
            (SECTORS[k], v)  # type: ignore[index]
            for k, v in sorted(grouped(rows, lambda r: r.sector).items(), key=lambda x: str(x[0]))
        ],
    }
    by_airport = grouped(rows, lambda r: r.icao)
    stats = {str(i): gust_stats(v) | {"cellKm": cells.get(str(i))} for i, v in by_airport.items()}
    for i, v in by_airport.items():
        s = light_stats(v)
        changed = {k: s[k]["up"] + s[k]["down"] for k in KINDS}
        stats[str(i)] |= {"lightSlots": s["slots"], "lit": s["lit"], "changed": changed}
    order = sorted(
        (i for i in stats if stats[i]["slots"]), key=lambda i: (stats[i]["mean"], stats[i]["p05"])
    )
    out = ["### 陣風：只看兩個小時差多少（模擬）", ""]
    out += _gust_table("全部", [("全部", rows)]) + [""]
    for label, groups in groupings.items():
        out += _gust_table(label, groups) + [""]
    out += [
        f"### 陣風差最大的 {top} 個機場（照平均差）",
        "",
        "| 機場 | 類別 | 平均差 | 最低 5% | 最大 | 低 3 節以上 | "
        f"≥ {MEDIUM_KT:.0f} 節掉到門檻下 | Open-Meteo 的格點離機場 | 亮燈 | `direct` 改變的格 |",
        "| --- |" + " --- |" * 9,
    ]
    for i in order[:top]:
        s = stats[i]
        cat = "、".join(k for k, ids in cats.items() if i in ids and k != "其他") or "—"
        out.append(
            f"| {names[i]} | {cat} | {s['mean']:+.2f} | {s['p05']:+.1f} | {s['min']:+.1f} | "
            f"{pct(s['under3'], s['slots'])} | {s['fellMedium']}／{s['overMedium']} | "
            f"{s['cellKm']} km | {s['lit']:,} | "
            f"{s['changed']['direct']} |"
        )
    out += ["", "### 網頁燈號改變幾格", ""]
    pr = per_report(rows)
    kind_names = {"votes": "只拿掉兩票", "direct": "`direct`", "hourly": "陣風逐時"}
    for k, name in kind_names.items():
        x = pr[k]
        out.append(
            f"- {name}：一報有 {x['median']:g} 個機場（中位數；最多 {x['max']}）至少一格不一樣，"
            f"整段期間變過的有 {x['ever']} 個"
        )
    out.append("")
    out += _light_table("全部", [("全部", rows)]) + [""]
    for label, groups in groupings.items():
        out += _light_table(label, groups) + [""]
    ranked = sorted(stats, key=lambda i: -stats[i]["changed"]["direct"])[:top]
    out += [f"### 燈號改變最多的 {top} 個機場", ""]
    out += _light_table("機場", [(names[i], by_airport[i]) for i in ranked]) + [""]
    t = {
        "29W 期間（10 月）": truth_stats([r for r in rows if r.start < WINTER], truth),
        "北方機場（11/26 起）": truth_stats([r for r in rows if r.start >= WINTER], truth),
    }
    out += [
        "### 和實測比",
        "",
        f"陣風（實測 ≥ {WINDY_KT:.0f} 節的格；偏差＝預報 − 實測）：",
        "",
        "| 期間 | 格 | 現在：偏差／平均誤差 | 模擬 `direct`：偏差／平均誤差 | "
        "現在較近／`direct` 較近 |",
        "| --- |" + " --- |" * 4,
    ]
    for name, x in t.items():
        if g := x.get("windy"):
            out.append(
                f"| {name} | {g['slots']:,} | {g['biasNow']:+.2f}／{g['maeNow']:.2f} | "
                f"{g['biasDirect']:+.2f}／{g['maeDirect']:.2f} | "
                f"{g['nearerNow']:,}／{g['nearerDirect']:,} |"
            )
    out += [
        "",
        "模式層的燈（官方層蓋住的格也比）。「時段」＝同一個機場的同一格只算一次，好幾報不一致時照多數：",
        "",
        "| 期間 | 模擬 | 亮燈的格 | 其中實測達中 | 亮暗改變的格 | 時段（天） | "
        "變對的時段 | 變錯的時段 |",
        "| --- |" + " --- |" * 7,
    ]
    for name, x in t.items():
        for k, kind in ({"now": "現在"} | kind_names).items():
            y = x[k]
            tail = "— | — | — | —"
            if k != "now":
                tail = (
                    f"{y['changed']} | {y['changedSlots']}（{y['days']}） | "
                    f"{y['slotsBetterNew']} | {y['slotsBetterNow']}"
                )
            right = f"{y['right']:,}（{pct(y['right'], y['lit'])}）"
            out.append(f"| {name} | {kind} | {y['lit']:,} | {right} | {tail} |")
    out += [""] + [
        f"- {name}：有實測的 {x['slots']:,} 格，{x['events']:,} 格實測達中"
        f"（{x['eventSlots']} 個時段）"
        for name, x in t.items()
    ]
    doc = {
        "gust": gust_stats(rows),
        "lights": light_stats(rows),
        "perReport": pr,
        "lightsModelLayer": light_stats(rows, "model"),
        "truth": t,
        "truthByRegion": {str(k): truth_stats(v, truth) for k, v in regions.items()},
        "groups": {
            label: {k: {"gust": gust_stats(v), "lights": light_stats(v)} for k, v in groups if v}
            for label, groups in groupings.items()
        },
        "airports": {i: stats[i] for i in order},
    }
    return out, doc


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.direct_compare")
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--ref", default="origin/data")
    ap.add_argument("--airports", type=Path, default=ROOT / "airports.json")
    ap.add_argument("--from", dest="first", required=True, help="UTC 日期")
    ap.add_argument("--to", dest="last", required=True, help="UTC 日期（含）")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)
    airports = {a.icao: a for a in load_airports(args.airports)}
    git = Git(args.repo, args.ref)
    have = set(git.names("history/raw"))
    lo, hi = args.first.replace("-", ""), args.last.replace("-", "")
    docs = [
        n
        for n in git.names("history")
        if n.count("/") == 1 and n.startswith("history/20") and lo <= Path(n).stem[:8] <= hi
    ]
    rows: list[Row] = []
    used, lights, cells = 0, 0, {}
    for name in docs:
        if raw_name(name) not in have:
            continue
        doc, raw = json.loads(git.read(name)), json.loads(git.read(raw_name(name)))
        got = list(rows_of(doc, raw, airports))
        if not got:
            continue
        rows += got
        used += 1
        lights += any(r.model is not None for r in got)
        icaos = [a["icao"] for a in doc["airports"]]
        cells = cell_km(raw, icaos, airports) if set(icaos) <= set(airports) else cells
    truth = truths(git, airports)
    git.close()
    lines, out = tables(rows, truth, airports, cells)
    head = [
        f"`data` 分支 `{git.commit[:10]}`，{iso(rows[0].run)} 到 {iso(rows[-1].run)}：範圍內 "
        f"{len(docs)} 報，有 ICON 逐時原始檔的 {used} 報比陣風、其中 {lights} 報比燈號。",
        "",
    ]
    text = "\n".join([MARK, "", *head, *lines]) + "\n"
    if args.out:
        old = args.out.read_text("utf-8") if args.out.exists() else ""
        args.out.write_text(old.split(MARK)[0] + text, "utf-8")
    else:
        print(text)
    if args.json:
        meta = {"commit": git.commit, "reports": used, "lightReports": lights}
        args.json.write_text(
            json.dumps(meta | out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
