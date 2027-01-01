"""Open-Meteo（CC BY 4.0）的三個模式：DWD ICON global、JMA GSM、Google WeatherNext 2 系集（HD16）；
HD33b 加三個旁觀（不投票）的模式：ECCC GEM、Météo-France ARPEGE、CMA GRAPES（UK Met Office
是 CC BY-SA 4.0，ShareAlike 會牽動 `latest.json` 的授權，2026-10-25 Shawn 定案不放，只在 HD33a 的
報告比對）。

授權：免費 API 限非商業。商用方案、六個模式的標示及 WeatherNext 的限制見
`docs/reviews/2027-01-01-CX40.md`。未設定時仍走免費端點。

兩個請求，**每個請求一次帶全部機場的座標**（`latitude=…,…&longitude=…,…`；回應是 list，
照座標順序）：
- `FORECAST_URL`：`models=icon_global,jma_gsm`，逐時 10 米風、風向、陣風、雨量、降雪、能見度、
  天氣碼；每個變數名後面接 `_icon_global`／`_jma_gsm`
- `ENSEMBLE_URL`：`models=google_weathernext2_ensemble`、`temporal_resolution=native`（6 小時一個
  時間點），**只要 `wind_speed_10m`**（WN2 只投風的高、不算側風、不投雨，提示詞列的風向、雨量
  用不到，而且會讓這個請求超過每分鐘上限，見下面），64 個成員：成員 0 是不帶後綴的
  `wind_speed_10m`，其他是 `wind_speed_10m_member01`…`63`
- 預設不用金鑰；`User-Agent` 是 HongThai 與 repo 網址（`sources.USER_AGENT`）；逾時 60 秒、只有 429
  才可能重試一次（HD58，見下面）；兩個請求各自成功、各自失敗，失敗的那一半由 `build.py` 沿用上一報
  （HD58，見 docs/technical.md）。用同一個 `requests.Session`
  （兩個主機各一條連線，metadata 和資料共用）：雲端開發機 2026-10-20 連 Open-Meteo 時 TLS 建立偶爾
  逾時或被斷（4 次裡 2 次），少握手一次是一次

實測（2026-10-20 11:17Z，雲端開發機，51 個機場）：
- 預報 632,290 bytes、1.0 秒；系集（當時照提示詞抓 3 個變數）1,635,607 bytes、1.2 秒
- 單位照要的（`wind_speed_unit=kn`）；`snowfall` 是公分（Open-Meteo 文件：水當量毫米＝公分 ÷ 0.7）
- **JMA GSM 沒有陣風**（`wind_gusts_10m_jma_gsm` 全是 null，單位寫 `undefined`）→ `config.MODELS`
  的 `jma` 是 `gust_estimated`；**ICON global 也沒有能見度**（`visibility_icon_global` 全是 null，
  JMA 也沒有），所以霧的分母還是只有 GFS
- 逐時資料從當天 00Z 起 144 個小時（`forecast_days=6`），涵蓋 slot0 起 120 小時。ICON 06／18Z
  那報只到 120 小時，後面的小時 Open-Meteo 自動接前一報（00／12Z 到 180 小時）
- 系集 24 個時間點（00／06／12／18Z）

加權呼叫次數（Open-Meteo 文件 API 頁「equivalent to N calls」的公式，`weighted_calls`）：
`max(1, 變數數 × 模式數（系集是成員數）÷ 10 × max(1, 天數 ÷ 14)) × 座標數`。
免費版的上限（使用條款）：**每分鐘 600**、每小時 5,000、每日 10,000、每月 300,000。
預報 7 個變數 × 2 個模式、6 天 → 1.4 × 51 ＝ 71.4 次；系集 1 個變數 × 64 個成員 → 6.4 × 51 ＝
326.4 次；**一報 397.8**（< 每分鐘 600）、一天 4 報約 1,591 次（< 提示詞的每日 5,000，所以全部
機場都抓）。照提示詞抓系集 3 個變數的話系集一個請求就是 979.2 次，超過每分鐘 600。
`sources.openmeteo.calls` 記這一報的加權次數

HD33b 旁觀的三個模式（`OBSERVER_MODELS`，`config.MODELS` 是 `voting=False`）**併在預報那個
請求**（`models=` 多三個，請求數不變）：
- 模式名：`cmc_gem_gdps`（同 HD33a；`gem_global` 回的資料一模一樣）、`meteofrance_arpege_world`、
  `cma_grapes_global`；metadata 的路徑不同名（GEM 的 `cmc_gem_gdps` 停在 2026-05，要用
  `cmc_gem_gdps_15km`；ARPEGE 是 `meteofrance_arpege_world025`）
- 2026-10-25 00:08Z 開發機實抓（51 個機場、和 build 同一個請求）：預報 1,403,007 bytes、系集
  555,903 bytes，資料＋6 個 metadata 共 3.9 秒；三個都有陣風（`gustEstimated: false`）、雨量、降雪、
  天氣碼。GEM 144 小時全有；ARPEGE 一報只到起報後約 102 小時（後面的小時是 null，最後幾格這個
  模式沒有資料）；CMA 到起報後約 122 小時（10/24 18Z 那報到 10/29 20Z，最後一格沒有）。
  **CMA 有能見度**（`m`，照存 `visibilityM`；旁觀模式不判霧，`assess.model_entry`），GEM、ARPEGE
  沒有
- 變數照 ICON／JMA 的 7 個（同一個請求裡每個模式拿到的變數一樣，不能分開要）
- **三個出錯不連累 ICON、JMA 兩票**：某個旁觀模式的單位不對或整欄沒有 → 只丟掉那個模式
  （`OpenMeteoData.model_errors`，`sources.openmeteo.modelError`）；整個預報請求回 HTTP 400（模式名
  失效時 Open-Meteo 回 400）→ 只帶 ICON、JMA 再請求一次（只在出錯時才多一個請求）。三個一起或
  個別沒資料都只是那幾筆 `models[]` 是 null，不沿用舊資料（同 ICON／JMA）
- 加權呼叫次數：預報 7 個變數 × 5 個模式、6 天 → 3.5 × 51 ＝ 178.5 次（HD16 是 71.4），加系集
  326.4 → **一報 504.9**（< 每分鐘 600；一天 4 報約 2,020 次，< 每日 10,000）

HD52（63 個機場，2026-12-05）：預報 3.5 × 63 ＝ 220.5、系集 6.4 × 63 ＝ 403.2，**一報 623.7，超過
每分鐘 600**，所以兩個請求之間照 `Throttle` 等：系集在預報送出後 62 秒才送
（`sources.openmeteo.waitedS` 記等了幾秒），預算 90 → 150 秒。一天 4 報 2,494.8＋
遠期 403.2 ＝ **約 2,898**（< 每日 10,000、每小時 5,000）。HD53 之後 73 個機場：
預報 255.5＋系集 467.2 ＝ 722.7（一樣要等），一天 4 × 722.7＋遠期 467.2 ＝ 約 3,358；
單一請求最大的是系集 467.2，還在 600 以內（要到約 94 個機場才要把座標分批）。HD53（2026-12-06）
加中國北方 10 個、變成 73 個，就是這組數字，程式不用改

HD58（429 的診斷與部分成功，2026-12-06）：63 個機場之後 3 報有 2 報第一個請求就 429，R3 推測是
GitHub runner 共用出口 IP 的每日額度被別人用掉（回應 86 bytes，和 Open-Meteo 原始碼「Daily API
request limit exceeded」的 JSON 一樣長），但當時沒記 `reason`：
- 每次資料請求（含成功的）在 log 印一行：端點、第幾次、估的加權、HTTP 狀態、429 回應 JSON 的
  `reason`、額度相關的標頭（`Retry-After`、`X-RateLimit-*`、`RateLimit-*`，有回傳才印；`_attempt`）。
  公開的紀錄（`attempts`，`build.Timing` 的 `openmeteo` 那行）只放固定代碼：`reason` 歸成
  `minutely`／`hourly`／`daily`／`monthly`／`concurrent`／`unknown`（`limit_code`），不放回應原文
- 重試（`_retry_wait`）：每日、每小時、每月額度不重試（等了也沒用）；每分鐘、同時連線過多、讀不出
  `reason` 照 #202 等一下再試一次：有 `Retry-After` 就照它等，沒有就等 `RETRY_429_WAIT_S`。一次
  `fetch` 只重試一次；等完加上 `RETRY_RESERVE_S` 會超過來源的預算（`budget_s`）就不重試——
  `Retry-After` 超過預算時也是放棄，不改等 62 秒（伺服器說了那之前不收，62 秒後再送也是 429，
  還會吃掉另一半的時間）。重試前照 `Throttle.wait` 登記（#202 的重試沒登記，重試成功後系集可能
  馬上接著送、兩個加起來超過每分鐘 600）
- 預報、系集各自成功、各自失敗（`forecast_error`／`ensemble_error`）：兩個都失敗才丟
  `OpenMeteoError`（`code` 是預報的；`fields` 帶 `parts`）。系集前要等 `Throttle` 等到超過預算時
  不送（`budget`）、metadata 也一樣（`skipped`），免得整個來源被預算砍掉、連已經拿到的那一半都丟了

起報時間：資料的回應裡沒有。Open-Meteo 有 metadata API（`META_URLS`，文件「Model Updates」頁），
`last_run_initialisation_time` 是最近一報的起報時間（Unix 秒）。兩個資料請求**之後**才問（每個
模式一個約 600 bytes 的小請求、不算呼叫次數、逾時 5 秒，最多多花 15 秒，不會把 90 秒的預算吃掉）；
問不到的那個模式 `run` 是 None，不影響資料。HD33b 多三個；開始問旁觀模式的 metadata 時已經
超過 `META_DEADLINE_S` 秒就不問（`run` 是 None、`runError` 記 `skipped`），免得 metadata 把整個
來源拖過 90 秒的預算、連 ICON／JMA 的票都丟掉。文件說新的一報在 `last_run_availability_time` 之後約
10 分鐘內各台伺服器才會一致，所以剛好碰到換報的那幾分鐘，`runs.*` 可能和實際用到的資料差一報

遠期關注（HD42，`fetch_longrange`，給 `longrange.py`，**一天一次**、不進 `latest.json`）：
同一個系集 API、同一個模式與變數（只要 `wind_speed_10m`），但用 `start_date`／`end_date` 只抓
第 6–15 天（不帶 `forecast_days`）。2026-10-27 實抓：00Z 那報 11:27Z 才上 API（metadata 的
`last_run_availability_time`），資料到起報後 366 小時（`data_end_time` 11/11 06Z），所以第 15 天
那個窗的結尾（11/11 00Z）有值。加權呼叫次數：1 個變數 × 64 個成員 ÷ 10 × max(1, 11 天 ÷ 14)
＝ 6.4，× 51 個機場 ＝ **326.4**（HD52 起 63 個是 403.2、HD53 起 73 個是 467.2；`longrange_calls`；
`start_date`＝第 6 天、`end_date`＝第 15 天結束那個 00Z 的日期，共 11 天，沒超過 14 天）。
加上 build 每天 4 報 × 504.9 ＝ 2,019.6，**一天約 2,346**（< 每日 10,000，也 < HD16 提示詞的
每日 5,000）；單一請求 326.4 < 每分鐘 600，
排在 11:47Z、和 build（08:25Z、13:05Z）不同一分鐘
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import requests

from .. import budget
from ..config import Airport
from . import SourceError, http_get

log = logging.getLogger("hongthai")

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ENSEMBLE_URL = "https://ensemble-api.open-meteo.com/v1/ensemble"
# 每個模式最近一報的起報時間（`last_run_initialisation_time`）
META_URLS = {
    "icon": "https://api.open-meteo.com/data/dwd_icon/static/meta.json",
    "jma": "https://api.open-meteo.com/data/jma_gsm/static/meta.json",
    "wn2-ens": "https://ensemble-api.open-meteo.com/data/google_weathernext2_ensemble/static/meta.json",
    # HD33b：旁觀的三個
    "gem": "https://api.open-meteo.com/data/cmc_gem_gdps_15km/static/meta.json",
    "arpege": "https://api.open-meteo.com/data/meteofrance_arpege_world025/static/meta.json",
    "cma": "https://api.open-meteo.com/data/cma_grapes_global/static/meta.json",
}
# `config.MODELS` 的 id → Open-Meteo 預報 API 的模式名（變數名的後綴）
FORECAST_MODELS = {
    "icon": "icon_global",
    "jma": "jma_gsm",
    # HD33b：旁觀（不投票），同一個請求
    "gem": "cmc_gem_gdps",  # 同 HD33a；`gem_global` 回的資料一樣（2026-10-25 實測）
    "arpege": "meteofrance_arpege_world",
    "cma": "cma_grapes_global",
}
# HD33b：這幾個出錯只丟掉自己，不連累 ICON、JMA（見開頭）
OBSERVER_MODELS = ("gem", "arpege", "cma")
CORE_FORECAST_MODELS = tuple(m for m in FORECAST_MODELS if m not in OBSERVER_MODELS)
FORECAST_VARS = (
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "precipitation",
    "snowfall",
    "visibility",
    "weather_code",
)
ENSEMBLE_MODEL = "google_weathernext2_ensemble"
ENSEMBLE_ID = "wn2-ens"
ENSEMBLE_MEMBERS = 64
# 只要風速：多一個變數一報就多 326.4 次（見開頭「加權呼叫次數」）
ENSEMBLE_VARS = ("wind_speed_10m",)
FORECAST_DAYS = 6
TIMEOUT_S = 60
META_TIMEOUT_S = 5
DISABLED = "disabled"  # HD64：`OPENMETEO_MODE` 不是 `openmeteo` 時的錯誤碼（沒有連線）
# HD33b：超過就不再問旁觀模式的 metadata。HD52 起不算等每分鐘上限的時間（`Throttle.waited`）
META_DEADLINE_S = 60
# HD52：免費版每分鐘 600 加權次。一報的兩個資料請求加起來超過時，第二個等到第一個送出後
# `MINUTE_WINDOW_S` 秒才送（多 2 秒餘裕，不知道 Open-Meteo 是固定分鐘還是滑動 60 秒，照滑動算、
# 兩種都不會超過）。63 個機場：預報 220.5＋系集 403.2＝623.7 > 600，要等約 1 分鐘；HD53 的
# 73 個：255.5＋467.2＝722.7，一樣等一次
MINUTE_LIMIT = 600
MINUTE_WINDOW_S = 62
RETRY_429_WAIT_S = MINUTE_WINDOW_S  # 資料請求回 429 時等多久再試一次（`_get_data`）
# HD58：等完再送一次（或送系集、問 metadata）之後還要留給請求本身的秒數；等完加上這個會超過來源的
# 預算就不等（`_fits`）。實測一個資料請求 1–2 秒、三個主要模式的 metadata 各 1 秒內
RETRY_RESERVE_S = 10
# HD58：429 的 `reason` → 固定代碼（`limit_code`）。Open-Meteo 原始碼的字串：
# 「Minutely／Hourly／Daily／Monthly API request limit exceeded…」「Too many concurrent requests」
LIMIT_CODES = (
    ("concurrent", "concurrent"),
    ("minutely", "minutely"),
    ("hourly", "hourly"),
    ("daily", "daily"),
    ("monthly", "monthly"),
)
NO_RETRY_LIMITS = frozenset({"hourly", "daily", "monthly"})  # 等 62 秒也不會恢復
# 記下來的額度標頭（小寫比對；實際名稱照收到的記）
RATE_HEADER = re.compile(r"^(retry-after|x-ratelimit-.*|ratelimit(-.*)?)$", re.IGNORECASE)
RATE_HEADER_MAX = 64  # 標頭值最多留幾個字
ENDPOINT_LABELS = {"forecast": "預報", "ensemble": "系集"}
SNOW_CM_PER_MM = 0.7  # Open-Meteo：降雪公分 ÷ 0.7 ＝ 水當量毫米
NO_PRECIP_MM = 0.1  # 6 小時總降水小於這個 → `none`（同 AIFS）
# WMO 天氣碼（Open-Meteo 的 `weather_code`）
FREEZING_RAIN_CODES = frozenset({66, 67})
FREEZING_DRIZZLE_CODES = frozenset({56, 57})
_MEMBER = re.compile(r"^wind_speed_10m(?:_member(\d+))?$")


class OpenMeteoError(SourceError):
    """`fields`（HD58）：兩個資料請求都失敗時帶 `parts`，`build._call` 併進 `sources.openmeteo`。"""

    fields: dict[str, object] | None = None


# 三種 API 的路徑不同，metadata 跟著對應的主機走。只從程式內的固定網址選設定名稱。
_BASE_VARS = {
    "api.open-meteo.com": "OPENMETEO_FORECAST_BASE_URL",
    "ensemble-api.open-meteo.com": "OPENMETEO_ENSEMBLE_BASE_URL",
    "previous-runs-api.open-meteo.com": "OPENMETEO_PREVIOUS_RUNS_BASE_URL",
}


def configured_request(
    url: str, params: dict[str, object] | None = None
) -> tuple[str, dict[str, object] | None]:
    """沒有設定就保留原請求。金鑰只送到對應的官方客戶端點，設定錯誤時不退回免費服務。"""
    original = urlsplit(url)
    name = _BASE_VARS[original.netloc]
    key = os.getenv("OPENMETEO_API_KEY", "").strip()
    base = os.getenv(name, "").strip().rstrip("/")
    customer = f"https://customer-{original.netloc}"
    if key:
        if base and base != customer:
            raise OpenMeteoError(f"{name} 與客戶端點不符", "configuration")
        return customer + original.path, {**(params or {}), "apikey": key}
    if not base:
        return url, params
    # 自架的相容服務只能指定 HTTPS 來源，禁止在網址內夾帶帳密、查詢參數或路徑。
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?", base) or base == customer:
        raise OpenMeteoError(f"{name} 無效或缺少金鑰", "configuration")
    return base + original.path, params


@dataclass
class OmHour:
    """ICON／JMA 的一個小時。`wind_kt`、`wdir`、`vis_m` 是當下的值；`gust_kt`（前一小時最大陣風）、
    `precip_mm`、`snow_mm`（降雪水當量）、`code`（天氣碼）是「前一小時」的（Open-Meteo 的定義）。"""

    valid: datetime
    wind_kt: float | None
    wdir: float | None
    gust_kt: float | None
    precip_mm: float | None
    snow_mm: float | None
    vis_m: float | None
    code: int | None


@dataclass
class EnsStep:
    """WeatherNext 2 系集的一個 6 小時整時間點：每個成員的 10 米平均風（節），成員 0 在最前面。"""

    valid: datetime
    winds: tuple[float | None, ...]


@dataclass
class OpenMeteoData:
    runs: dict[str, datetime | None]  # `META_URLS` 的 id（含 HD33b 的三個）→ 起報時間
    hourly: dict[str, dict[str, list[OmHour]]]  # `FORECAST_MODELS` 的 id → icao → 逐時（丟掉是 {}）
    ensemble: dict[str, list[EnsStep]]  # icao → 6 小時一個時間點
    raw: dict[str, object]  # {"forecast": 回應, "ensemble": 回應}
    bytes_downloaded: int = 0
    calls: float = 0.0  # 這一報的加權呼叫次數
    members: int = 0  # 系集實際的成員數
    meta_errors: dict[str, str] = field(default_factory=dict)
    # HD33b：丟掉的旁觀模式 → 原因（`bad_units`、`missing`、`http_400`）
    model_errors: dict[str, str] = field(default_factory=dict)
    waited_s: float = 0.0  # HD52：為了每分鐘上限等了幾秒（`sources.openmeteo.waitedS`）
    # HD58：失敗的那一半的錯誤碼（`http_429`、`timeout`……；成功是 None）。失敗的那一半
    # `hourly` 各模式是 {}／`ensemble` 是 {}、`runs` 是 None、`raw` 那一份是 None
    forecast_error: str | None = None
    ensemble_error: str | None = None
    attempts: list[dict] = field(default_factory=list)  # 每次資料請求（`_attempt` 的公開欄位）
    limit: str | None = None  # 最後一次 429 的 `reason` 代碼（`limit_code`）

    @property
    def ok(self) -> bool:
        return self.forecast_error is None and self.ensemble_error is None

    @property
    def parts(self) -> dict[str, bool]:
        """`sources.openmeteo.parts`（HD58）：哪一半是這一報自己抓到的。"""
        return {"forecast": self.forecast_error is None, "ensemble": self.ensemble_error is None}


def weighted_calls(n_vars: int, n_models: int, days: float, n_locations: int) -> float:
    """Open-Meteo 文件 API 頁的公式（`equivalent to N calls`）：系集的 `n_models` 是成員數。"""
    per = n_vars * max(n_models, 1) / 10
    return round(max(1.0, max(per, days / 14 * per)) * n_locations, 1)


def forecast_calls(n_locations: int, n_models: int = len(FORECAST_MODELS)) -> float:
    return weighted_calls(len(FORECAST_VARS), n_models, FORECAST_DAYS, n_locations)


def ensemble_calls(n_locations: int) -> float:
    return weighted_calls(len(ENSEMBLE_VARS), ENSEMBLE_MEMBERS, FORECAST_DAYS, n_locations)


class Throttle:
    """每分鐘加權次數的節流（HD52）：送一個請求前呼叫 `wait(加權次數)`，前 `window` 秒內已經送出的
    加上這個會超過 `limit` 就睡到最早那個滿 `window` 秒再送。單一請求本身就超過 `limit` 時沒辦法，
    照送（73 個機場最大的是系集 467.2；要超過 600 得到約 94 個機場，那時要把座標分批）。
    `waited` 是累計睡了幾秒。`clock`、`sleep` 給測試換。"""

    def __init__(
        self,
        limit: float = MINUTE_LIMIT,
        window: float = MINUTE_WINDOW_S,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.limit, self.window, self.clock, self.sleep = limit, window, clock, sleep
        self.sent: list[tuple[float, float]] = []  # (送出時間, 加權次數)
        self.waited = 0.0

    def pause(self, weight: float) -> float:
        """現在送 `weight` 要先等幾秒（不睡、不登記；HD58 用來判斷等完會不會超過預算）。"""
        now = self.clock()
        sent = [(t, w) for t, w in self.sent if now - t < self.window]
        total, until = sum(w for _, w in sent), now
        while sent and total + weight > self.limit:
            t, w = sent.pop(0)
            total -= w
            until = t + self.window
        return max(0.0, until - now)

    def wait(self, weight: float) -> None:
        while True:
            now = self.clock()
            self.sent = [(t, w) for t, w in self.sent if now - t < self.window]
            if not self.sent or sum(w for _, w in self.sent) + weight <= self.limit:
                break
            pause = self.sent[0][0] + self.window - now
            log.info(
                "Open-Meteo 每分鐘上限 %s：等 %.0f 秒再送（%.1f 次）", self.limit, pause, weight
            )
            self.sleep(pause)
            self.waited += pause
        self.sent.append((self.clock(), weight))


def _coords(points: list[tuple[float, float]]) -> dict[str, str]:
    return {
        "latitude": ",".join(f"{lat:g}" for lat, _ in points),
        "longitude": ",".join(f"{lon:g}" for _, lon in points),
    }


def forecast_params(
    points: list[tuple[float, float]], models: tuple[str, ...] = tuple(FORECAST_MODELS)
) -> dict[str, object]:
    return {
        **_coords(points),
        "models": ",".join(FORECAST_MODELS[m] for m in models),
        "hourly": ",".join(FORECAST_VARS),
        "forecast_days": FORECAST_DAYS,
        "wind_speed_unit": "kn",
        "timezone": "UTC",
    }


def ensemble_params(points: list[tuple[float, float]]) -> dict[str, object]:
    return {
        **_coords(points),
        "models": ENSEMBLE_MODEL,
        "hourly": ",".join(ENSEMBLE_VARS),
        "forecast_days": FORECAST_DAYS,
        "temporal_resolution": "native",
        "wind_speed_unit": "kn",
        "timezone": "UTC",
    }


def _num(v: object) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) else None


def _times(hourly: dict) -> list[datetime]:
    try:
        return [datetime.fromisoformat(t).replace(tzinfo=UTC) for t in hourly["time"]]
    except (KeyError, TypeError, ValueError) as e:
        raise OpenMeteoError("Open-Meteo 回應的 hourly.time 不對", "bad_format") from e


def _locations(doc: object, n: int, label: str) -> list[dict]:
    """多座標的回應是 list；一個座標時是單一物件。個數要和座標一樣。"""
    if isinstance(doc, dict) and doc.get("error"):
        reason = "API 錯誤" if os.getenv("OPENMETEO_API_KEY", "").strip() else doc.get("reason")
        raise OpenMeteoError(f"Open-Meteo {label}：{reason}", "api_error")
    locs = [doc] if isinstance(doc, dict) else doc
    if not isinstance(locs, list) or len(locs) != n or not all(isinstance(x, dict) for x in locs):
        raise OpenMeteoError(f"Open-Meteo {label} 回應的地點數不是 {n}", "bad_format")
    return locs


def _check_units(loc: dict, key: str, label: str) -> None:
    unit = (loc.get("hourly_units") or {}).get(key)
    if unit != "kn":
        raise OpenMeteoError(f"Open-Meteo {label} 的 {key} 單位是 {unit!r}，不是 kn", "bad_units")


def _series(hourly: dict, key: str, n: int) -> list[float | None]:
    vals = hourly.get(key)
    if not isinstance(vals, list):
        return [None] * n
    return [_num(v) for v in vals[:n]] + [None] * max(0, n - len(vals))


def parse_forecast(
    doc: object,
    icaos: list[str],
    models: tuple[str, ...] = tuple(FORECAST_MODELS),
    errors: dict[str, str] | None = None,
) -> dict[str, dict[str, list[OmHour]]]:
    """預報 API 的回應 → `{模式 id: {icao: 逐時}}`（`models` 是請求裡帶的模式）。ICON、JMA 單位不對
    丟 `OpenMeteoError`；旁觀模式（`OBSERVER_MODELS`，HD33b）單位不對或整欄沒有只丟掉那個模式
    （`{}`，原因記進 `errors`）。"""
    locs = _locations(doc, len(icaos), "預報")
    out: dict[str, dict[str, list[OmHour]]] = {mid: {} for mid in FORECAST_MODELS}
    dropped: dict[str, str] = {}
    for icao, loc in zip(icaos, locs, strict=True):
        hourly = loc.get("hourly") or {}
        times = _times(hourly)
        n = len(times)
        for mid in models:
            if mid in dropped:
                continue
            suffix = FORECAST_MODELS[mid]
            key = f"wind_speed_10m_{suffix}"
            if mid in OBSERVER_MODELS:
                if not isinstance(hourly.get(key), list):
                    dropped[mid] = "missing"
                    continue
                try:
                    _check_units(loc, key, "預報")
                except OpenMeteoError as e:
                    dropped[mid] = e.code
                    continue
            else:
                _check_units(loc, key, "預報")
            col = {v: _series(hourly, f"{v}_{suffix}", n) for v in FORECAST_VARS}
            rows = []
            for i, t in enumerate(times):
                snow_cm = col["snowfall"][i]
                code = col["weather_code"][i]
                rows.append(
                    OmHour(
                        valid=t,
                        wind_kt=col["wind_speed_10m"][i],
                        wdir=col["wind_direction_10m"][i],
                        gust_kt=col["wind_gusts_10m"][i],
                        precip_mm=col["precipitation"][i],
                        snow_mm=None if snow_cm is None else snow_cm / SNOW_CM_PER_MM,
                        vis_m=col["visibility"][i],
                        code=None if code is None else int(code),
                    )
                )
            out[mid][icao] = rows
    for mid, code in dropped.items():
        log.warning("Open-Meteo 預報的 %s 不能用（%s），這一報沒有這個模式", mid, code)
        out[mid] = {}
    if errors is not None:
        errors.update(dropped)
    return out


def _member_keys(hourly: dict) -> list[str]:
    """`wind_speed_10m`（成員 0）、`wind_speed_10m_member01`…，照成員編號排。"""
    found = []
    for k in hourly:
        m = _MEMBER.match(k)
        if m:
            found.append((int(m.group(1) or 0), k))
    return [k for _, k in sorted(found)]


def parse_ensemble(doc: object, icaos: list[str]) -> tuple[dict[str, list[EnsStep]], int]:
    """系集 API 的回應 → `{icao: 時間點}` 與成員數（各地點取最多的）。"""
    locs = _locations(doc, len(icaos), "系集")
    out: dict[str, list[EnsStep]] = {}
    members = 0
    for icao, loc in zip(icaos, locs, strict=True):
        hourly = loc.get("hourly") or {}
        times = _times(hourly)
        keys = _member_keys(hourly)
        if not keys:
            raise OpenMeteoError("Open-Meteo 系集回應沒有 wind_speed_10m 的成員", "bad_format")
        _check_units(loc, keys[0], "系集")
        cols = [_series(hourly, k, len(times)) for k in keys]
        members = max(members, len(keys))
        out[icao] = [EnsStep(t, tuple(c[i] for c in cols)) for i, t in enumerate(times)]
    return out, members


def _meta_run(mid: str, session: requests.Session | None = None) -> datetime:
    url, params = configured_request(META_URLS[mid])
    r = http_get(
        url, params=params, session=session, retries=1, timeout=META_TIMEOUT_S, error=OpenMeteoError
    )
    try:
        return datetime.fromtimestamp(int(r.json()["last_run_initialisation_time"]), UTC)
    except (ValueError, KeyError, TypeError) as e:
        raise OpenMeteoError(f"Open-Meteo {mid} 的 metadata 不對", "bad_meta") from e


def _get_json(
    url: str, params: dict[str, object], label: str, session: requests.Session | None = None
) -> tuple[object, int]:
    url, query = configured_request(url, params)
    r = http_get(
        url, session=session, params=query, retries=1, timeout=TIMEOUT_S, error=OpenMeteoError
    )
    try:
        return r.json(), len(r.content)
    except ValueError as e:
        raise OpenMeteoError(f"Open-Meteo {label} 回傳不是 JSON", "bad_json") from e


def limit_code(reason: object) -> str:
    """429 回應的 `reason` → 固定代碼（`LIMIT_CODES`）；讀不出來是 `unknown`。"""
    text = reason.lower() if isinstance(reason, str) else ""
    return next((code for key, code in LIMIT_CODES if key in text), "unknown")


def _reason(body: str | None) -> str | None:
    """429 回應的 JSON（`{"error": true, "reason": "..."}`）裡的 `reason`；不是 JSON 是 None。"""
    try:
        doc = json.loads(body or "")
    except ValueError:
        return None
    reason = doc.get("reason") if isinstance(doc, dict) else None
    return reason if isinstance(reason, str) else None


def _rate_headers(headers: object) -> dict[str, str]:
    """額度相關的標頭（`RATE_HEADER`），名稱照收到的、值最多 `RATE_HEADER_MAX` 個字。"""
    if not hasattr(headers, "items"):
        return {}
    return {
        str(k): str(v)[:RATE_HEADER_MAX]
        for k, v in headers.items()  # type: ignore[union-attr]
        if RATE_HEADER.match(str(k))
    }


def _retry_after(headers: dict[str, str]) -> float | None:
    """`Retry-After`：秒數或 HTTP 日期 → 秒（不會是負的）；沒有或看不懂是 None。"""
    v = next((v for k, v in headers.items() if k.lower() == "retry-after"), None)
    if v is None:
        return None
    try:
        secs = float(v)
    except ValueError:
        pass
    else:
        # `inf`、`1e999`、`nan` 當看不懂（不然會睡無限久、`timing` 寫出不合法的 JSON）
        return max(0.0, secs) if math.isfinite(secs) else None
    try:
        when = parsedate_to_datetime(v)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())


def _attempt(
    endpoint: str,
    n: int,
    weight: float,
    status: int | None,
    headers: object = None,
    body: str | None = None,
    error: str | None = None,
) -> dict:
    """一次資料請求 → 公開的紀錄，並印一行 log（HD58；429 的 `reason` 原文只進 log）。

    公開的紀錄（`build.Timing` 的 `attempts`）：`endpoint`（`forecast`／`ensemble`）、`try`、
    `weight`、`status`（HTTP 狀態，逾時或連不上是 None）、`error`（錯誤碼，成功是 None）、`reason`
    （只有 429 才有，`limit_code` 的代碼）、`retryAfter`（秒）、`rateLimit`（額度標頭，有回傳
    才有）。原文只進 log。"""
    rate = _rate_headers(headers)
    reason = _reason(body) if status == 429 else None
    rec: dict[str, object] = {
        "endpoint": endpoint,
        "try": n,
        "weight": weight,
        "status": status,
        "error": error,
        "reason": limit_code(reason) if status == 429 else None,
        "retryAfter": _retry_after(rate),
    }
    # 客戶端點可能在錯誤或標頭回顯請求。只保留分類及解析後的重試秒數。
    if os.getenv("OPENMETEO_API_KEY", "").strip():
        reason, rate = None, {}
    if rate:
        rec["rateLimit"] = rate
    (log.info if error is None else log.warning)(
        "Open-Meteo %s 第 %d 次：加權 %.1f、HTTP %s%s、reason %r（%s）、額度標頭 %s",
        ENDPOINT_LABELS[endpoint],
        n,
        weight,
        status if status is not None else "—",
        f"（{error}）" if error else "",
        reason,
        rec["reason"] or "—",
        rate or "無",
    )
    return rec


def _fits(deadline: float | None, wait: float) -> bool:
    """等 `wait` 秒之後還留得下 `RETRY_RESERVE_S` 秒給請求本身（`deadline` 是 None 就不管）。"""
    return deadline is None or time.monotonic() + wait + RETRY_RESERVE_S <= deadline


def _retry_wait(rec: dict, deadline: float | None) -> float | None:
    """429 之後等幾秒再試；不重試是 None（每日、每小時、每月額度；等完會超過預算）。"""
    label = ENDPOINT_LABELS[rec["endpoint"]]
    if rec["reason"] in NO_RETRY_LIMITS:
        log.warning("Open-Meteo %s 是 %s 額度用完，不等、不重試", label, rec["reason"])
        return None
    after = rec["retryAfter"]
    wait = float(RETRY_429_WAIT_S) if after is None else after
    if not _fits(deadline, wait):
        log.warning(
            "Open-Meteo %s 回 429，要等 %.0f 秒（%s）會超過來源的預算，不重試",
            label,
            wait,
            "Retry-After" if after is not None else "預設",
        )
        return None
    return wait


def _get_data(
    url: str,
    params: dict[str, object],
    endpoint: str,
    weight: float,
    session: requests.Session,
    throttle: Throttle,
    retry: list[bool],
    attempts: list[dict],
    deadline: float | None = None,
) -> tuple[object, int]:
    """資料請求（送之前要先 `throttle.wait(weight)`）。每次嘗試記進 `attempts`（HD58，`_attempt`）。
    回 HTTP 429（GitHub runner 的共用 IP 被別人用到上限，2026-12-05 遇到）時照 `_retry_wait` 決定等
    多久再試一次；一次 `fetch` 只重試一次（`retry` 是共用的旗標），再 429 照丟。等的秒數算進
    `throttle.waited`；重試送出前 `throttle.wait(weight)` 登記（HD58）。"""
    label = ENDPOINT_LABELS[endpoint]
    url, query = configured_request(url, params)
    n = 1
    while True:
        try:
            r = http_get(
                url,
                session=session,
                params=query,
                retries=1,
                timeout=TIMEOUT_S,
                error=OpenMeteoError,
            )
        except OpenMeteoError as e:
            rec = _attempt(endpoint, n, weight, e.status, e.headers, e.body, e.code)
            attempts.append(rec)
            if e.code == "http_429":
                budget.note(limit=rec["reason"])
            if e.code != "http_429" or retry[0]:
                raise
            wait = _retry_wait(rec, deadline)
            if wait is None:
                raise
            retry[0] = True
            log.warning("Open-Meteo %s 回 429，等 %.0f 秒再試一次", label, wait)
            throttle.sleep(wait)
            throttle.waited += wait
            throttle.wait(weight)  # HD58：重試也登記，下一個請求才會照每分鐘上限等
            n += 1
            continue
        rec = _attempt(
            endpoint, n, weight, getattr(r, "status_code", 200), getattr(r, "headers", None)
        )
        attempts.append(rec)
        try:
            return r.json(), len(r.content)
        except ValueError as e:
            raise OpenMeteoError(f"Open-Meteo {label} 回傳不是 JSON", "bad_json") from e


def fetch(
    airports: list[Airport], throttle: Throttle | None = None, budget_s: float | None = None
) -> OpenMeteoData:
    """抓全部機場的 ICON、JMA GSM、HD33b 的三個旁觀模式與 WeatherNext 2 系集。HD58：預報、系集各自
    成功、各自失敗（失敗的那一半記在 `forecast_error`／`ensemble_error`），兩個都失敗才丟
    `OpenMeteoError`。預報請求回 HTTP 400 時先只帶 ICON、JMA 再試一次（旁觀模式的名字失效不連累
    兩票，HD33b）；metadata 問不到只是那個模式的 `run` 是 None。`budget_s` 是
    `build.BUDGET_S["openmeteo"]`（HD58：等 429、等每分鐘上限、問 metadata 前先看會不會超過，
    None 是不管）。"""
    t0 = time.monotonic()
    deadline = None if budget_s is None else t0 + budget_s
    icaos = [a.icao for a in airports]
    points = [(a.lat, a.lon) for a in airports]
    model_errors: dict[str, str] = {}
    throttle = throttle or Throttle()
    retried = [False]  # 這次 fetch 已經因為 429 重試過了沒有
    attempts: list[dict] = []
    budget.note(attempts=attempts)  # HD58：逾時被放棄也記得到（`build.Timing`）
    hourly: dict[str, dict[str, list[OmHour]]] = {mid: {} for mid in FORECAST_MODELS}
    ensemble: dict[str, list[EnsStep]] = {}
    fc: object = None
    ens: object = None
    fc_size = ens_size = members = 0
    fc_error: OpenMeteoError | None = None
    ens_error: OpenMeteoError | None = None
    models = tuple(FORECAST_MODELS)

    def get(url: str, params: dict[str, object], endpoint: str, weight: float):
        return _get_data(
            url, params, endpoint, weight, session, throttle, retried, attempts, deadline
        )

    with requests.Session() as session:
        try:
            try:
                weight = forecast_calls(len(points), len(models))
                throttle.wait(weight)
                fc, fc_size = get(FORECAST_URL, forecast_params(points), "forecast", weight)
            except OpenMeteoError as e:
                if e.code != "http_400":
                    raise
                log.warning("Open-Meteo 預報帶旁觀模式回 400，只帶 ICON、JMA 再試一次")
                models = CORE_FORECAST_MODELS
                model_errors.update(dict.fromkeys(OBSERVER_MODELS, "http_400"))
                weight = forecast_calls(len(points), len(models))
                throttle.wait(weight)
                fc, fc_size = get(FORECAST_URL, forecast_params(points, models), "forecast", weight)
            hourly = parse_forecast(fc, icaos, models, model_errors)
        except OpenMeteoError as e:
            log.warning(
                "Open-Meteo 預報失敗（%s）：%s；這一報 ICON 等五個模式沒有新資料", e.code, e
            )
            fc_error, fc, fc_size = e, None, 0
            hourly, model_errors = {mid: {} for mid in FORECAST_MODELS}, {}
        try:
            weight = ensemble_calls(len(points))
            pause = throttle.pause(weight)
            if not _fits(deadline, pause):
                raise OpenMeteoError(
                    f"Open-Meteo 系集要等 {pause:.0f} 秒才能送，會超過來源的預算", "budget"
                )
            throttle.wait(weight)  # HD52：和預報同一分鐘會超過 600 就等
            ens, ens_size = get(ENSEMBLE_URL, ensemble_params(points), "ensemble", weight)
            ensemble, members = parse_ensemble(ens, icaos)
        except OpenMeteoError as e:
            log.warning("Open-Meteo 系集失敗（%s）：%s；這一報 WeatherNext 2 沒有新資料", e.code, e)
            ens_error, ens, ens_size, ensemble, members = e, None, 0, {}, 0
        limit = next((a["reason"] for a in reversed(attempts) if a["status"] == 429), None)
        if fc_error is not None and ens_error is not None:
            err = OpenMeteoError(str(fc_error), fc_error.code)
            err.fields = {"parts": {"forecast": False, "ensemble": False}}
            raise err from fc_error
        wanted = [
            *(mid for mid in models if fc_error is None),
            *((ENSEMBLE_ID,) if ens_error is None else ()),
        ]
        runs: dict[str, datetime | None] = dict.fromkeys(META_URLS)
        meta_errors: dict[str, str] = {}
        for mid in (m for m in META_URLS if m in wanted):
            active = time.monotonic() - t0 - throttle.waited
            late = mid in OBSERVER_MODELS and active > META_DEADLINE_S
            # HD58：剩不到一個 metadata 的逾時就不問，免得整個來源被預算砍掉
            short = deadline is not None and time.monotonic() + META_TIMEOUT_S > deadline
            if late or short:
                meta_errors[mid] = "skipped"
                continue
            try:
                runs[mid] = _meta_run(mid, session)
            except OpenMeteoError as e:
                log.warning("Open-Meteo %s 的起報時間問不到：%s", mid, e)
                meta_errors[mid] = e.code
    calls = round(
        (forecast_calls(len(points), len(models)) if fc_error is None else 0)
        + (ensemble_calls(len(points)) if ens_error is None else 0),
        1,
    )
    log.info(
        "Open-Meteo：預報 %d bytes、系集 %d bytes（%d 個成員）、加權 %.1f 次，%.1f 秒；起報 %s；"
        "丟掉的模式 %s；失敗的 %s",
        fc_size,
        ens_size,
        members,
        calls,
        time.monotonic() - t0,
        {k: v.isoformat() if v else None for k, v in runs.items()},
        model_errors or "無",
        {k: e.code for k, e in (("forecast", fc_error), ("ensemble", ens_error)) if e} or "無",
    )
    return OpenMeteoData(
        waited_s=round(throttle.waited, 1),
        runs=runs,
        hourly=hourly,
        ensemble=ensemble,
        raw={"forecast": fc, "ensemble": ens},
        bytes_downloaded=fc_size + ens_size,
        calls=calls,
        members=members,
        meta_errors=meta_errors,
        model_errors=model_errors,
        forecast_error=fc_error.code if fc_error else None,
        ensemble_error=ens_error.code if ens_error else None,
        attempts=attempts,
        limit=limit,
    )


# ---- 遠期關注（HD42）----


@dataclass
class LongRangeEnsemble:
    run: datetime | None  # metadata 的起報時間；問不到是 None
    ensemble: dict[str, list[EnsStep]]  # icao → 6 小時一個時間點
    members: int
    bytes_downloaded: int = 0
    calls: float = 0.0
    meta_error: str | None = None


def longrange_days(start: date, end: date) -> int:
    return (end - start).days + 1


def longrange_calls(n_locations: int, start: date, end: date) -> float:
    return weighted_calls(
        len(ENSEMBLE_VARS), ENSEMBLE_MEMBERS, longrange_days(start, end), n_locations
    )


def longrange_params(
    points: list[tuple[float, float]], start: date, end: date
) -> dict[str, object]:
    return {
        **_coords(points),
        "models": ENSEMBLE_MODEL,
        "hourly": ",".join(ENSEMBLE_VARS),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "temporal_resolution": "native",
        "wind_speed_unit": "kn",
        "timezone": "UTC",
    }


def fetch_longrange(airports: list[Airport], start: date, end: date) -> LongRangeEnsemble:
    """HD42：WeatherNext 2 系集 `start`～`end`（UTC 日期，含頭尾）的 10 米風，全部機場一個請求。
    資料請求失敗丟 `OpenMeteoError`；metadata 問不到只是 `run` 是 None。"""
    t0 = time.monotonic()
    icaos = [a.icao for a in airports]
    points = [(a.lat, a.lon) for a in airports]
    with requests.Session() as session:
        doc, size = _get_json(
            ENSEMBLE_URL, longrange_params(points, start, end), "遠期系集", session
        )
        ensemble, members = parse_ensemble(doc, icaos)
        run, meta_error = None, None
        try:
            run = _meta_run(ENSEMBLE_ID, session)
        except OpenMeteoError as e:
            log.warning("Open-Meteo WN2 系集的起報時間問不到：%s", e)
            meta_error = e.code
    calls = longrange_calls(len(points), start, end)
    log.info(
        "Open-Meteo 遠期系集 %s～%s：%d bytes（%d 個成員）、加權 %.1f 次，%.1f 秒；起報 %s",
        start,
        end,
        size,
        members,
        calls,
        time.monotonic() - t0,
        run,
    )
    return LongRangeEnsemble(run, ensemble, members, size, calls, meta_error)


# ---- 一格（6 小時）的換算；`assess` 用 ----


def rain_sum(hours: list[OmHour]) -> float | None:
    """格內逐時雨量加總（前一小時的量，所以是 (from, to] 的小時）；全部沒有回 None。"""
    vals = [h.precip_mm for h in hours if h.precip_mm is not None]
    return sum(vals) if vals else None


def slot_ptype(hours: list[OmHour]) -> str | None:
    """格內的降水型態：總降水 < 0.1 mm → `none`；有凍雨碼（66、67）→ `freezing_rain`、凍毛毛雨碼
    （56、57）→ `freezing_drizzle`；降雪水當量 > 0 且 ≥ 總降水的一半 → `snow`；其他 `rain`。
    沒有雨量回 None。"""
    rain = rain_sum(hours)
    if rain is None:
        return None
    if rain < NO_PRECIP_MM:
        return "none"
    codes = {h.code for h in hours}
    if codes & FREEZING_RAIN_CODES:
        return "freezing_rain"
    if codes & FREEZING_DRIZZLE_CODES:
        return "freezing_drizzle"
    snow = sum(h.snow_mm for h in hours if h.snow_mm is not None)
    if snow > 0 and snow * 2 >= rain:
        return "snow"
    return "rain"


def member_winds(steps: list[EnsStep]) -> list[float]:
    """每個成員在這些時間點裡最大的 10 米平均風（沒有值的成員跳過）。"""
    n = max((len(s.winds) for s in steps), default=0)
    out = []
    for i in range(n):
        vals = [s.winds[i] for s in steps if i < len(s.winds) and s.winds[i] is not None]
        if vals:
            out.append(max(vals))  # type: ignore[type-var]
    return out
