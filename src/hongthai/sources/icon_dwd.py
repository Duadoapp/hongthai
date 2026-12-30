"""DWD ICON global，從 DWD 開放資料伺服器直接下載（HD64；CC BY 4.0，© Deutscher Wetterdienst）。

**只在 `OPENMETEO_MODE=direct` 時用**（`config.openmeteo_mode`）；預設還是經 Open-Meteo
（`sources/openmeteo.py`）。輸出同一種 `OmHour`，`assess.hourly_for_slot` 不用分辨來源。

來源（2026-12-26 查；開發機的代理擋 `opendata.dwd.de`，只在 GitHub 的機器上試抓過，HD68。
清單頁是用網頁讀取工具開的，GRIB 的欄位照公開紀錄寫、測試檔是 eccodes 做的。切換前要多試抓幾次：
`python -m hongthai.sources.icon_dwd`）：
- 網址 `https://opendata.dwd.de/weather/nwp/v1/m/icon/p/<參數>/r/<YYYY-MM-DD>T<HH>%3A00/s/
  PT<時效 3 碼>H00M.grib2`。舊的 `/weather/nwp/icon/grib/<HH>/…grib2.bz2` 2026-11-30 後停了
- 一個檔一個欄位一個時效、整個地球，原生三角形網格（R3B07，2,949,120 格，約 13 公里），GRIB2 的
  CCSDS 壓縮（eccodes 2.50 的 wheel 解得開）。**沒有 `.idx`、不能只抓幾個點**，所以少抓欄位與時效
- 一天 4 報，00／12Z 到 180 小時、06／18Z 到 120 小時；0–78 小時逐時、之後每 3 小時，只有
  `VMAX_10M`（前 1 小時最大陣風）一路逐時。起報後約 2 小時 40 分開始上傳、3 小時 10–20 分出齊；
  只留最近 4 報
- 大小（2026-12-25 18Z 的清單）：`VMAX_10M` 約 4.12 MB、`U_10M`／`V_10M` 各約 3.91 MB、`TOT_PREC`
  1.8–2.9 MB、`SNOW_GSP`／`SNOW_CON` 各 0.4–0.65 MB、`WW` 約 3.5 MB、`CLAT`／`CLON` 各約 2.6 MB

一格（6 小時）抓什麼（`plan`）：
- 陣風 `VMAX_10M`：第 3、6 小時各一個（各是前 1 小時的最大值）。不抓中間那 4 個小時：全抓一報約
  500 MB。所以一格的最大陣風會比逐時的 Open-Meteo 低：平均約 0.9 節，尖峰剛好落在沒看的小時就低
  很多（HD69 用存檔模擬，`docs/surveys/2026-12-30-direct-compare.md`）
- 風 `U_10M`／`V_10M`：格的頭尾；第 3 小時的平均風與風向用頭尾兩個向量的平均
- 雨 `TOT_PREC`、雪 `SNOW_GSP`＋`SNOW_CON`：格的頭尾（都是從起報累積），相減是 6 小時的量，記在格尾
  那個小時。三個欄位缺一個，那一格的雨雪就都當沒有（只缺雪時型態會被誤當成雨）
- 天氣碼 `WW`（只用來認凍雨、凍毛毛雨）：11–3 月（`WW_MONTHS`），而且那一格有北緯 `WW_MIN_LAT` 度
  以北的機場雨量 ≥ `WW_MIN_RAIN_MM`、不是以雪為主時，才抓格尾那一個
- 沒有能見度（v1 沒有 `VIS`），和現在一樣不投霧
- 每格用「最新而且蓋得到格尾」的那一報：06／18Z 那報只到 120 小時，最後一格改用前一個 00／12Z
  （Open-Meteo 也是自動接前一報）。一格裡的檔都來自同一報，累積量才能相減

一報約 147–152 個檔、410–420 MB；冬天加 `WW` 最多約 490 MB（照上面的大小算的，沒有實測）。解碼一個檔
約 0.05 秒（2 核開發機，同樣格數的假資料）。`WORKERS` 條連線同時抓。時間快到（`budget_s` 扣掉
`RESERVE_S`）就不再送新的請求，再等 `GRACE_S` 秒，已經抓到的照用；排在前面的是陣風，再來風、雨雪、
天氣碼。一格的陣風檔缺一個，那一格就不投風（側風也不投）；陣風抓齊的格少於一半就整個失敗
（`incomplete`），由 `build.py` 沿用上一報。天氣碼沒抓到時凍雨會當成雨（和 Open-Meteo 沒有天氣碼時
一樣）。

最近格點用 `CLAT`／`CLON`（每報抓，兩個檔），檢查和其他檔的 `uuidOfHGrid` 一樣、最近的格心離機場
不到 `MAX_CELL_KM`。取最近的格心、不看是陸地還是海（Open-Meteo 會挑高度接近的陸地格），海邊機場的
數字會有差。
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import hypot
from pathlib import Path

import numpy as np
import requests

from .. import budget
from ..config import Airport, load_airports
from ..grib import GRIB_LOCK, wind_dir_from_uv
from ..timeutil import (
    SLOT_COUNT,
    SLOT_HOURS,
    floor_6h,
    hours_between,
    iso,
    parse_time,
    slot_bounds,
    utcnow,
)
from ..units import ms_to_kt
from . import SourceError, http_get
from .openmeteo import OmHour

log = logging.getLogger("hongthai")

BASE_URL = "https://opendata.dwd.de/weather/nwp/v1/m/icon/p"
ATTRIBUTION = "Deutscher Wetterdienst (DWD), ICON, CC BY 4.0"
GUST, U, V = "VMAX_10M", "U_10M", "V_10M"
PRECIP, SNOW_GSP, SNOW_CON = "TOT_PREC", "SNOW_GSP", "SNOW_CON"
RAIN_PARAMS = (PRECIP, SNOW_GSP, SNOW_CON)
WW = "WW"
CLAT, CLON = "CLAT", "CLON"
GUST_EVERY_H = 3
KEPT_RUNS = 4  # 伺服器留最近 4 報
WW_MONTHS = frozenset({11, 12, 1, 2, 3})
WW_MIN_LAT = 28.0
WW_MIN_RAIN_MM = 1.0  # 凍雨要 ≥ 1 mm 才會到高（`Thresholds.model_freezing_rain_high_mm6h`）
WORKERS = 8
WORST = 20  # 試抓的比對列出陣風差最大的幾個機場
TIMEOUT_S = 30
RESERVE_S = 25  # 預算剩這麼多就不再送新的請求，留給正在跑的收尾
GRACE_S = 15  # 不送新的請求之後，最多再等正在跑的這麼久；還沒回來的當沒抓到（HD69）
FILE_MAX_BYTES = 20_000_000
MAX_CELL_KM = 20.0
MISSING = 9999.0
EARTH_KM = 6371.0
_STEP_FILE = re.compile(r"PT(\d{3})H00M\.grib2")

Key = tuple[datetime, str, int]  # （起報, 參數, 時效）


class IconError(SourceError):
    pass


@dataclass
class IconData:
    run: datetime
    points: dict[str, list[OmHour]]
    tail_run: datetime | None = None  # 最後幾格用的前一報（06／18Z 起報時）
    bytes_downloaded: int = 0
    files: int = 0
    missing: dict[str, int] = field(default_factory=dict)  # 原因 → 檔數（`http_404`、`late`…）
    missing_files: list[str] = field(default_factory=list)  # 哪幾個（只給試抓印，不進 latest.json）
    # icao → 用的格心（緯度, 經度）；只給試抓印（HD69）
    cells: dict[str, tuple[float, float]] = field(default_factory=dict)


@dataclass(frozen=True)
class SlotPlan:
    """一格用哪一報，與格頭在那一報的時效。"""

    start: datetime
    run: datetime
    lead: int
    gust_every: int = GUST_EVERY_H

    @property
    def end_lead(self) -> int:
        return self.lead + SLOT_HOURS

    @property
    def gust_leads(self) -> range:
        return range(self.lead + self.gust_every, self.end_lead + 1, self.gust_every)


def max_lead(run: datetime) -> int:
    return 180 if run.hour % 12 == 0 else 120


def list_url(param: str, run: datetime) -> str:
    return f"{BASE_URL}/{param}/r/{run:%Y-%m-%dT%H}%3A00/s/"


def file_url(param: str, run: datetime, lead: int) -> str:
    return f"{list_url(param, run)}PT{lead:03d}H00M.grib2"


def usable_runs(now: datetime, slot0: datetime, session: requests.Session) -> list[datetime]:
    """最新一報出齊的，與它蓋不到最後一格時要接的那一報（新的在前）。「出齊」看 `VMAX_10M` 的清單
    有沒有需要的最後一個時效（檔案照時效順序上傳）。都沒有丟 `no_run`。

    某一報的清單讀不到（逾時、5xx）就看下一報（HD69）：接尾巴的清單壞掉只少最後一格，不能連已經
    找到的最新一報都不用。一份都讀不到時丟最後那個錯誤，不說成 `no_run`。"""
    out: list[datetime] = []
    failed: IconError | None = None
    latest = floor_6h(now)
    for i in range(KEPT_RUNS):
        run = latest - timedelta(hours=6 * i)
        need = int(hours_between(run, slot0)) + SLOT_COUNT * SLOT_HOURS
        last = min(need, max_lead(run))
        if out and last < need:
            continue  # 接尾巴的那一報要蓋得到最後一格
        try:
            r = http_get(
                list_url(GUST, run), session=session, ok_404=True, retries=2, error=IconError
            )
        except IconError as e:
            log.warning("DWD ICON %s 的清單讀不到（%s），看下一報", iso(run), e.code)
            failed = e
            continue
        steps = {int(x) for x in _STEP_FILE.findall(r.text)} if r.status_code == 200 else set()
        if last not in steps:
            continue
        out.append(run)
        if last == need:
            break
    if not out and failed is not None:
        raise failed
    if not out:
        raise IconError(f"DWD 最近 {KEPT_RUNS} 報都還沒出齊或找不到", "no_run")
    return out


def plan(runs: list[datetime], slot0: datetime, gust_every: int = GUST_EVERY_H) -> list[SlotPlan]:
    """每格用 `runs`（新的在前）裡第一個蓋得到格尾的；都蓋不到的格不排（那格 ICON 沒資料）。"""
    out = []
    for i in range(SLOT_COUNT):
        start = slot0 + timedelta(hours=i * SLOT_HOURS)
        for run in runs:
            lead = int(hours_between(run, start))
            if lead >= 0 and lead + SLOT_HOURS <= max_lead(run):
                out.append(SlotPlan(start, run, lead, gust_every))
                break
    return out


def wanted(slots: list[SlotPlan]) -> list[Key]:
    """要抓的檔（不含座標與天氣碼），照重要的順序：陣風、風、雨雪；同一類近的時段在前。時效 0 的
    累積量是 0，不抓。"""
    gust = [(s.run, GUST, h) for s in slots for h in s.gust_leads]
    wind = [(s.run, p, h) for s in slots for h in (s.lead, s.end_lead) for p in (U, V)]
    rain = [
        (s.run, p, h) for s in slots for h in (s.lead, s.end_lead) if h > 0 for p in RAIN_PARAMS
    ]
    return list(dict.fromkeys(gust + wind + rain))


@dataclass
class Decoded:
    grid: str  # `uuidOfHGrid`
    values: np.ndarray


def decode(
    body: bytes, index: np.ndarray | None = None, run: datetime | None = None, lead: int = 0
) -> Decoded:
    """一個 GRIB2 訊息 → 全部的值，或 `index` 那幾格的值（缺測是 nan）。給了 `run` 就檢查起報與
    有效時間，不對丟 `bad_time`。"""
    import eccodes

    if not (body.startswith(b"GRIB") and body.endswith(b"7777")):
        raise IconError("DWD 回應不是完整的 GRIB", "not_grib")
    budget.check_cancelled()
    with GRIB_LOCK:
        budget.check_cancelled()
        try:
            h = eccodes.codes_new_from_message(body)
        except eccodes.CodesInternalError as e:
            raise IconError("DWD 的 GRIB 讀不了", "bad_grib") from e
        try:
            if run is not None:
                valid = run + timedelta(hours=lead)
                want = [int(f"{t:%Y%m%d}") for t in (run, valid)]
                want += [t.hour * 100 for t in (run, valid)]
                keys = ("dataDate", "validityDate", "dataTime", "validityTime")
                if [eccodes.codes_get_long(h, k) for k in keys] != want:
                    raise IconError(f"DWD 的檔不是 {iso(run)} 的第 {lead} 小時", "bad_time")
            grid = str(eccodes.codes_get(h, "uuidOfHGrid"))
            if index is None:
                values = np.asarray(eccodes.codes_get_values(h), dtype=float)
            else:
                n = eccodes.codes_get_long(h, "numberOfDataPoints")
                if len(index) and int(index.max()) >= n:
                    raise IconError("DWD 的檔和座標檔不是同一個網格", "bad_grid")
                values = np.asarray(
                    eccodes.codes_get_double_elements(h, "values", [int(i) for i in index]),
                    dtype=float,
                )
        except eccodes.CodesInternalError as e:
            raise IconError("DWD 的 GRIB 解不開", "bad_grib") from e
        finally:
            eccodes.codes_release(h)
    return Decoded(grid, np.where(values >= MISSING, np.nan, values))


def nearest_cells(
    lat: np.ndarray, lon: np.ndarray, points: list[tuple[float, float]]
) -> np.ndarray:
    """每個點最近的格心在檔裡的位置。最近的超過 `MAX_CELL_KM` 丟 `bad_grid`（座標檔不對）。"""
    if len(lat) != len(lon) or not len(lat):
        raise IconError("DWD 的 CLAT、CLON 格數不一樣", "bad_grid")
    la, lo = np.radians(lat), np.radians(lon)
    xyz = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    out = []
    for plat, plon in points:
        a, b = np.radians(plat), np.radians(plon)
        p = np.array([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)])
        d2 = ((xyz - p[:, None]) ** 2).sum(axis=0)  # 弦長平方；小距離時比 acos 準
        i = int(np.nanargmin(d2))
        km = float(np.sqrt(d2[i])) * EARTH_KM
        if km > MAX_CELL_KM:
            raise IconError(f"最近的 ICON 格心離 ({plat}, {plon}) {km:.0f} 公里", "bad_grid")
        out.append(i)
    return np.array(out, dtype=int)


class Fetcher:
    """平行抓檔、解碼、只留機場那幾格。`values[(起報, 參數, 時效)]` 照機場的順序；抓不到的不在裡面，
    原因記進 `missing`。每條執行緒一個 `Session`。"""

    def __init__(self, deadline: float | None):
        self.deadline = deadline
        self.values: dict[Key, np.ndarray] = {}
        self.missing: Counter[str] = Counter()
        self.missing_files: list[str] = []
        self.bytes = 0
        self.files = 0
        self.grid = ""
        self.index = np.array([], dtype=int)
        self.cells: list[tuple[float, float]] = []
        self._ctx = budget.context()
        self._local = threading.local()

    def _session(self) -> requests.Session:
        if not hasattr(self._local, "session"):
            self._local.session = requests.Session()
        return self._local.session

    def body(self, key: Key) -> bytes:
        run, param, lead = key
        r = http_get(
            file_url(param, run, lead),
            session=self._session(),
            ok_404=True,
            retries=2,
            backoff=1,
            timeout=TIMEOUT_S,
            max_bytes=FILE_MAX_BYTES,
            error=IconError,
            deadline=None if self.deadline is None else self.deadline + GRACE_S,
        )
        if r.status_code != 200:
            raise IconError(f"DWD 沒有 {param} {iso(run)} +{lead}", f"http_{r.status_code}")
        return r.content

    def locate(self, run: datetime, points: list[tuple[float, float]]) -> None:
        """抓 `CLAT`／`CLON`、找每個機場的格；失敗整個來源就失敗。"""
        lat, lon = (self.body((run, p, 0)) for p in (CLAT, CLON))
        self.bytes += len(lat) + len(lon)
        self.files += 2
        a, b = decode(lat), decode(lon)
        if a.grid != b.grid:
            raise IconError("DWD 的 CLAT、CLON 不是同一個網格", "bad_grid")
        self.grid, self.index = a.grid, nearest_cells(a.values, b.values, points)
        self.cells = [(float(a.values[i]), float(b.values[i])) for i in self.index]

    def _job(self, key: Key) -> tuple[Key, np.ndarray | None, int, str | None]:
        budget.attach(self._ctx)
        if self.deadline is not None and time.monotonic() > self.deadline:
            return key, None, 0, "late"
        try:
            body = self.body(key)
            d = decode(body, self.index, key[0], key[2])
            if d.grid != self.grid:
                raise IconError(f"DWD 的 {key[1]} 和座標檔不是同一個網格", "bad_grid")
        except IconError as e:
            return key, None, 0, e.code
        return key, d.values, len(body), None

    def get(self, keys: Iterable[Key]) -> None:
        """抓 `keys`。最晚等到期限後 `GRACE_S` 秒：還沒回來的記 `late`、不等它們（HD69。以前會等到
        全部回來，一條卡住的連線就讓整個來源超過預算，已經抓到的也全部作廢）。"""
        ex = ThreadPoolExecutor(WORKERS, thread_name_prefix="icon")
        try:
            jobs = {ex.submit(self._job, key): key for key in keys}
            left = None
            if self.deadline is not None:
                left = max(0.0, self.deadline + GRACE_S - time.monotonic())
            done, _ = wait(jobs, timeout=left)
        finally:
            ex.shutdown(wait=False, cancel_futures=True)
        for job, key in jobs.items():
            _, values, size, error = job.result() if job in done else (key, None, 0, "late")
            if values is None:
                self.missing[error or "error"] += 1
                self.missing_files.append(f"{key[1]} {iso(key[0])} +{key[2]}: {error}")
                continue
            self.values[key] = values
            self.bytes += size
            self.files += 1

    def at(self, run: datetime, param: str, lead: int, i: int) -> float | None:
        """第 `i` 個機場的值；沒抓到或缺測是 None。"""
        vals = self.values.get((run, param, lead))
        return None if vals is None or np.isnan(vals[i]) else float(vals[i])


def _accum(f: Fetcher, s: SlotPlan, param: str, i: int) -> float | None:
    """從起報累積的欄位在這一格的量（格尾 − 格頭；壓縮的捨入誤差造成的負值當 0）。"""
    a = 0.0 if s.lead == 0 else f.at(s.run, param, s.lead, i)
    b = f.at(s.run, param, s.end_lead, i)
    return None if a is None or b is None else max(0.0, b - a)


def slot_rain(f: Fetcher, s: SlotPlan, i: int) -> tuple[float | None, float | None]:
    """（6 小時總降水, 其中的降雪水當量），mm；三個欄位缺一個就兩個都是 None。"""
    vals = [_accum(f, s, p, i) for p in RAIN_PARAMS]
    if any(v is None for v in vals):
        return None, None
    return vals[0], vals[1] + vals[2]  # type: ignore[operator]


def ww_keys(f: Fetcher, slots: list[SlotPlan], points: list[tuple[float, float]]) -> list[Key]:
    """可能有凍雨、要看天氣碼的格（模組說明）。"""
    north = [i for i, (lat, _) in enumerate(points) if lat >= WW_MIN_LAT]
    out = []
    for s in slots:
        if s.start.month not in WW_MONTHS:
            continue
        for i in north:
            rain, snow = slot_rain(f, s, i)
            if rain is None or snow is None:
                continue
            if rain >= WW_MIN_RAIN_MM and snow * 2 < rain:
                out.append((s.run, WW, s.end_lead))
                break
    return out


def slot_hours(f: Fetcher, s: SlotPlan, i: int) -> list[OmHour]:
    """一格、一個機場 → 第 3、6 小時的 `OmHour`。雨雪（6 小時的量）與天氣碼放在格尾那一個。

    陣風的檔缺一個，那一格的陣風就都當沒有（HD69，同雨雪）：剩下的那一個常常不是最大的，拿它投
    「低」會把缺檔變成一票沒事。"""
    ends = [(f.at(s.run, U, h, i), f.at(s.run, V, h, i)) for h in (s.lead, s.end_lead)]
    rain, snow = slot_rain(f, s, i)
    code = f.at(s.run, WW, s.end_lead, i)
    gusts = {h: f.at(s.run, GUST, h, i) for h in s.gust_leads}
    if None in gusts.values():
        gusts = dict.fromkeys(gusts)
    out = []
    for h in s.gust_leads:
        w = (h - s.lead) / SLOT_HOURS
        (u0, v0), (u1, v1) = ends
        if w == 1:
            u, v = u1, v1
        elif None in (u0, v0, u1, v1):
            u, v = None, None
        else:
            u, v = u0 + (u1 - u0) * w, v0 + (v1 - v0) * w  # type: ignore[operator]
        last = h == s.end_lead
        out.append(
            OmHour(
                valid=s.run + timedelta(hours=h),
                wind_kt=None if u is None or v is None else ms_to_kt(hypot(u, v)),
                wdir=wind_dir_from_uv(u, v),
                gust_kt=ms_to_kt(gusts[h]),
                precip_mm=rain if last else None,
                snow_mm=snow if last else None,
                vis_m=None,
                code=round(code) if last and code is not None else None,
            )
        )
    return out


def fetch(
    airports: list[Airport],
    now: datetime,
    slot0: datetime,
    budget_s: float | None = None,
    gust_every: int = GUST_EVERY_H,
) -> IconData:
    """最新出齊的一報、全部機場從 `slot0` 起 20 格。`budget_s` 是來源的時間預算（秒）；
    `gust_every` 是陣風每幾小時抓一個（正式的用預設；試抓用 1 看六個小時都抓的話差多少，HD69）。"""
    t0 = time.monotonic()
    f = Fetcher(None if budget_s is None else t0 + budget_s - RESERVE_S)
    points = [(a.lat, a.lon) for a in airports]
    with requests.Session() as session:
        runs = usable_runs(now, slot0, session)
    slots = plan(runs, slot0, gust_every)
    f.locate(runs[0], points)
    keys = wanted(slots)
    f.get(keys)
    whole = sum(all((s.run, GUST, h) in f.values for h in s.gust_leads) for s in slots)
    if whole * 2 < len(slots):
        raise IconError(f"ICON 的陣風 {len(slots)} 格只有 {whole} 格抓齊", "incomplete")
    f.get(ww_keys(f, slots, points))
    used = {s.run for s in slots}
    data = IconData(
        run=runs[0],
        points={
            a.icao: [h for s in slots for h in slot_hours(f, s, i)] for i, a in enumerate(airports)
        },
        tail_run=next((r for r in runs[1:] if r in used), None),
        bytes_downloaded=f.bytes,
        files=f.files,
        missing=dict(f.missing),
        missing_files=f.missing_files,
        cells={a.icao: c for a, c in zip(airports, f.cells, strict=True)},
    )
    log.info(
        "DWD ICON %s（尾巴 %s）：%d 個檔、%d bytes、%.1f 秒；沒抓到 %s",
        iso(data.run),
        iso(data.tail_run),
        data.files,
        data.bytes_downloaded,
        time.monotonic() - t0,
        data.missing or "無",
    )
    return data


# ---- 切換前的試抓 ----


def airport_rows(
    data: IconData, latest: dict, airports: list[Airport], now: datetime
) -> list[dict]:
    """一個機場一列（HD69）：每格的陣風（節）——`openMeteo` 是那份 `latest.json` 的、`direct` 是正式
    的取法（第 3、6 小時）、`hourly` 是抓到的全部小時（沒有逐時抓時和 `direct` 一樣）；沒有的是
    None。
    `cell` 是用的格心、`cellKm` 離機場幾公里。存下來之後可以和實測比。"""
    from ..assess import hourly_for_slot

    by_icao = {a.get("icao"): a for a in latest.get("airports") or []}
    out = []
    for a in airports:
        old = {s["from"]: s for s in (by_icao.get(a.icao) or {}).get("slots") or []}
        row: dict = {"icao": a.icao}
        if cell := data.cells.get(a.icao):
            dx = (cell[1] - a.lon) * np.cos(np.radians(a.lat))
            row["cell"] = [round(c, 4) for c in cell]
            row["cellKm"] = round(float(np.radians(hypot(cell[0] - a.lat, dx)) * EARTH_KM), 1)
        bounds, hours = slot_bounds(now), data.points[a.icao]
        row["openMeteo"] = []
        for start, _ in bounds:
            entries = ((old.get(iso(start)) or {}).get("model") or {}).get("models") or []
            e = next((x for x in entries if x.get("id") == "icon"), {})
            row["openMeteo"].append(e.get("gustKt"))
        for name, hs in (("direct", _sampled(hours)), ("hourly", hours)):
            row[name] = [hourly_for_slot(hs, s, e, a.runways)["gustKt"] for s, e in bounds]
        out.append(row)
    return out


def _diffs(rows: list[dict], name: str) -> dict:
    """`rows` 的 `name` − `openMeteo`：中位數、最大絕對值，與差最大的 `WORST` 個機場。"""
    by = {
        r["icao"]: [
            round(b - a, 1)
            for a, b in zip(r["openMeteo"], r[name], strict=True)
            if a is not None and b is not None
        ]
        for r in rows
    }
    diffs = [d for v in by.values() for d in v]
    if not diffs:
        return {"medianKt": None, "maxAbsKt": None, "worst": {}}
    worst = sorted((i for i in by if by[i]), key=lambda i: -float(np.mean(np.abs(by[i]))))[:WORST]
    return {
        "medianKt": round(float(np.median(diffs)), 1),
        "maxAbsKt": round(float(np.max(np.abs(diffs))), 1),
        "worst": {
            i: {
                "meanAbsKt": round(float(np.mean(np.abs(by[i]))), 1),
                "medianKt": round(float(np.median(by[i])), 1),
                "maxAbsKt": float(max(map(abs, by[i]))),
            }
            for i in worst
        },
    }


def _sampled(hours: list[OmHour]) -> list[OmHour]:
    """只留 `GUST_EVERY_H` 的倍數那幾個小時＝正式的 `direct` 會看到的。"""
    return [h for h in hours if h.valid.hour % GUST_EVERY_H == 0]


def compare(data: IconData, latest: dict, airports: list[Airport], now: datetime) -> dict:
    """和一份 `latest.json` 裡經 Open-Meteo 的 `icon` 比（同機場、同一格）：陣風差（直接下載
    − 那一份，節）的中位數與最大絕對值、雨量差的中位數、比了幾格。"""
    from ..assess import hourly_for_slot

    by_icao = {a.get("icao"): a for a in latest.get("airports") or []}
    gust, rain = [], []
    for a in airports:
        old = {s["from"]: s for s in (by_icao.get(a.icao) or {}).get("slots") or []}
        for start, end in slot_bounds(now):
            entries = ((old.get(iso(start)) or {}).get("model") or {}).get("models") or []
            e = next((x for x in entries if x.get("id") == "icon"), {})
            n = hourly_for_slot(_sampled(data.points[a.icao]), start, end, a.runways)
            for out, k in ((gust, "gustKt"), (rain, "rain6hMm")):
                if e.get(k) is not None and n[k] is not None:
                    out.append(n[k] - e[k])
    return {
        "latestRun": (latest.get("runs") or {}).get("icon"),
        "slots": len(gust),
        "gustDiffMedianKt": round(float(np.median(gust)), 1) if gust else None,
        "gustDiffMaxAbsKt": round(float(np.max(np.abs(gust))), 1) if gust else None,
        "rainDiffMedianMm": round(float(np.median(rain)), 1) if rain else None,
    }


def main(argv: list[str] | None = None, clock: Callable[[], datetime] = utcnow) -> int:
    """`python -m hongthai.sources.icon_dwd`：真的抓一報，印大小、秒數、沒抓到的檔；給 `--latest`
    就抓那份的 ICON 用的同一報（DWD 只留最近 4 報，沒有就用更早的，看 `compare.sameRun`）來比。
    不寫檔、不用金鑰、不連 Open-Meteo。GitHub 上用 `dwd-trial.yml` 跑（HD68；
    2027-01-13 以前每天一次，也可以手動）。"""
    ap = argparse.ArgumentParser(prog="python -m hongthai.sources.icon_dwd")
    ap.add_argument("--airports", type=Path, default=Path("airports.json"))
    ap.add_argument("--latest", type=Path, help="拿來比的 latest.json（預設設定出的那一份）")
    ap.add_argument(
        "--hourly-gust", action="store_true", help="陣風六個小時都抓（多約 80 個檔、330 MB）"
    )
    ap.add_argument("--rows", action="store_true", help="另外印每個機場每格的陣風，一個機場一行")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    airports, now = load_airports(args.airports), clock()
    latest = json.loads(args.latest.read_text(encoding="utf-8")) if args.latest else None
    om_run = parse_time(((latest or {}).get("runs") or {}).get("icon"))
    t0 = time.monotonic()
    try:
        data = fetch(
            airports,
            om_run or now,
            floor_6h(now),
            gust_every=1 if args.hourly_gust else GUST_EVERY_H,
        )
    except IconError as e:
        print(f"失敗（{e.code}）：{e}", file=sys.stderr)
        return 1
    out: dict[str, object] = {
        "run": iso(data.run),
        "tailRun": iso(data.tail_run),
        "files": data.files,
        "bytes": data.bytes_downloaded,
        "seconds": round(time.monotonic() - t0, 1),
        "missing": data.missing,
        "missingFiles": data.missing_files,
    }
    rows: list[dict] = []
    if latest is not None:
        out["compare"] = {"sameRun": data.run == om_run} | compare(data, latest, airports, now)
        rows = airport_rows(data, latest, airports, now)
        out["gustByAirport"] = {k: _diffs(rows, k) for k in ("direct", "hourly")}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if args.rows:
        for row in rows:
            print("ROW " + json.dumps(row, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
