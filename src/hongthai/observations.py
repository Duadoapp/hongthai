"""北方機場的實測與停飛紀錄（HD66，2026-12-26 Shawn 同意）：只存檔給之後回顧用，不進
`latest.json`、不影響燈號。

北方 28 個機場（北海道・東北・北陸、韓國、華北・東北，`REGIONS`）自己沒有停飛資料，冬季回顧
（`report/winter-review-2026-12.md`）因此答不出「亮燈時真的取消幾成」。這裡存兩種東西，格式都和
事件保存（`events.py`）一樣，直接用它的函式：

- `history/observations/metar/<觀測的 UTC 日期>.jsonl`：每報抓過去 `METAR_HOURS` 小時的**全部**
  METAR／SPECI（`history/raw/` 只有每站最新一筆，每天四報、中間的壞天氣會漏）。同一站同一觀測時間
  只存一次。AviationWeather 每次最多回 400 筆，所以 `STATIONS_PER_CALL` 站一個請求。
  排程兩報之間最長 7 小時 20 分，9 小時讓晚到或少一報時大多還接得上
- `history/observations/flights/<表定時間的 UTC 日期>.jsonl`：從桃園、松山、高雄、香港、澳門與 TDX
  其他台灣機場**本來就抓了**的航班裡，挑對方機場是北方 28 個的，一班一行、狀態有變才再寫一行
  （`flights_log`）。不多送請求。只看得到這些機場往返北方的航班，不是北方機場的全部航班。
  `airport` 是資料來源那邊的機場，北方機場在 `peer`

缺口用 `python -m hongthai.events backfill-metar`（`events.yml` 手動的 `backfill-metar`）補：
AviationWeather 保留 30 天。
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from pathlib import Path

from . import events
from .config import Airport
from .sources import SourceError

log = logging.getLogger("hongthai")

REGIONS = ("japan-north", "korea", "north-china")
DIRNAME = "observations"
METAR_HOURS = 9
STATIONS_PER_CALL = 10  # 10 站 × 9 小時 × 每小時最多約 3 筆，離 400 筆還遠
KEEP_DAYS = 30  # AviationWeather 的資料庫保留幾天（補缺口最早只能到這裡）
# 澳門的對方機場是英文城市名，其他來源都是 IATA。照小寫開頭比對，長的（北京大興）排前面；
# 2026-10 的逐班紀錄看過北京、北京大興、濟州、首爾仁川、釜山，其他是照同樣寫法預先列的
CITY_IATA = (
    ("beijing-daxing", "PKX"),
    ("beijing", "PEK"),
    ("tianjin", "TSN"),
    ("shenyang", "SHE"),
    ("dalian", "DLC"),
    ("harbin", "HRB"),
    ("changchun", "CGQ"),
    ("yantai", "YNT"),
    ("qingdao", "TAO"),
    ("seoul-incheon", "ICN"),
    ("seoul-gimpo", "GMP"),
    ("busan", "PUS"),
    ("jeju", "CJU"),
    ("daegu", "TAE"),
    ("cheongju", "CJJ"),
    ("sapporo", "CTS"),
    ("sendai", "SDJ"),
)


def root(history: Path) -> Path:
    return history / DIRNAME


def airports_of(airports: Iterable[Airport]) -> list[Airport]:
    return [a for a in airports if a.region in REGIONS]


def peer_iata(peer: object) -> str | None:
    """逐班紀錄的 `peer`（IATA 或澳門的英文城市名）→ IATA；看不出來的回 None。"""
    if not isinstance(peer, str):
        return None
    p = peer.strip()
    if len(p) == 3 and p.isalpha():
        return p.upper()
    low = p.lower()
    return next((iata for city, iata in CITY_IATA if low.startswith(city)), None)


def store_flights(history: Path, rows: Iterable[dict], airports: Iterable[Airport]) -> int:
    """`flights_log` 的行裡挑對方機場是北方的寫檔，`peer` 一律換成 IATA。回傳寫了幾行。"""
    want = {a.iata for a in airports_of(airports)}
    keep = [{**r, "peer": p} for r in rows if (p := peer_iata(r.get("peer"))) in want]
    return events.store_flights(root(history), keep)


def fetch_metar(history: Path, airports: Iterable[Airport], now: datetime) -> int:
    """抓北方機場過去 `METAR_HOURS` 小時的全部 METAR 寫檔，回傳寫了幾行。一組站失敗不擋其他組；
    全部失敗才丟例外（給 `build._call` 記成失敗）。"""
    icaos = [a.icao for a in airports_of(airports)]
    n, last = 0, None
    groups = [icaos[i : i + STATIONS_PER_CALL] for i in range(0, len(icaos), STATIONS_PER_CALL)]
    failed = 0
    for g in groups:
        try:
            aw = events._aw_metars({"ids": ",".join(g), "hours": METAR_HOURS})
        except (SourceError, ValueError) as e:
            log.warning("北方機場 METAR %s… 失敗：%s", g[0], e)
            failed, last = failed + 1, e
            continue
        if len(aw) >= events.AW_MAX_ENTRIES:
            log.warning("北方機場 METAR %s… 回了 %d 筆，可能被截掉", g[0], len(aw))
        n += events.store_metars(root(history), events.metar_rows(aw, {}, g, now), now)
    if last is not None and failed == len(groups):
        raise last
    log.info("北方機場 METAR：新寫 %d 行", n)
    return n


def backfill_metar(
    history: Path,
    airports: Iterable[Airport],
    since: datetime,
    now: datetime,
    pause: Callable[[float], None] = time.sleep,
) -> dict[str, int | None]:
    """補過去的 METAR（最早 `KEEP_DAYS` 天前），一站一站往回抓；已有的不覆蓋。回傳每站補了幾行，
    失敗是 None。"""
    start = max(since, now - timedelta(days=KEEP_DAYS))
    out: dict[str, int | None] = {}
    for a in airports_of(airports):
        try:
            out[a.icao] = events.backfill_station(root(history), a.icao, start, now, now, pause)
        except (SourceError, ValueError) as e:
            log.warning("北方機場 %s 補 METAR 失敗：%s", a.icao, e)
            out[a.icao] = None
    return out
