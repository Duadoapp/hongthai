"""AI 對決的設定集中在這裡：換模型、改上限只改這個檔。

金鑰只從環境變數讀（`ENV`），程式與測試裡不能出現任何金鑰。

固定兩家（`KEYS`）加一家可以開關的 OpenAI（`OPTIONAL_KEYS`，HD63，預設關）：這一報要用哪幾家一律問
`active_keys()`，不要直接用 `KEYS`。
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterable, Mapping

from ..config import MODELS as WEATHER_MODELS

log = logging.getLogger("hongthai")

# OpenAI 的模型字串出自官方 Python SDK 3.74.1 的 `ChatModel`（2026-12-22 查），等級對應 Claude
# Opus。要換便宜一級的 Sol 改成 `gpt-6.2-sol`（`PRICES` 已經有）
# Claude 2026-12-26 起是 Opus 5.6（HD69；12/21 出，價錢和 5.5 一樣）。換模型時 `PRICES` 加新的、
# 舊的留著；戰績每筆寫 `model`，統計照模型分開
MODELS = {
    "claude": "claude-opus-5-6",
    "gemini": "gemini-4-neon",
    "openai": "gpt-6.3-astra",
}
KEYS = ("claude", "gemini")  # 固定有的兩家；`latest.json` 的鍵名（模型換版不用改鍵名）
OPTIONAL_KEYS = ("openai",)  # 有開關的（HD63）：關著時輸出、戰績、次數檔都和沒有這一家時一樣
ALL_KEYS = (*KEYS, *OPTIONAL_KEYS)

# 每個模型要的環境變數；少任一個就 `no_api_key`、不呼叫
ENV = {
    "claude": ("ANTHROPIC_API_KEY",),
    "gemini": ("GOOGLE_SERVICE_ACCOUNT_JSON", "GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION"),
    "openai": ("OPENAI_API_KEY",),
}
# 有開關的那幾家的開關（repo 的 Variables，不是 secret）：設成 `1` 才開，沒設或其他值都是關
SWITCH_ENV = {"openai": "AI_OPENAI"}


def active_keys(env: Mapping[str, str] | None = None) -> tuple[str, ...]:
    """這一報要用的模型鍵：固定兩家，加上開關打開**而且**金鑰有值的（HD63）。開關開了卻沒有金鑰時
    當作關著、印一行警告（只印環境變數的名稱），不讓網頁多一顆永遠「資料不足」的燈。"""
    env = os.environ if env is None else env
    out = list(KEYS)
    for k in OPTIONAL_KEYS:
        if (env.get(SWITCH_ENV[k]) or "").strip() != "1":
            continue
        missing = [v for v in ENV[k] if not (env.get(v) or "").strip()]
        if missing:
            log.warning("%s=1 但沒有 %s，這一報不用 %s", SWITCH_ENV[k], "、".join(missing), k)
            continue
        out.append(k)
    return tuple(out)


def ordered(keys: Iterable[str]) -> tuple[str, ...]:
    """照固定的順序（Claude、Gemini、OpenAI）排，不認得的鍵拿掉。"""
    have = set(keys)
    return tuple(k for k in ALL_KEYS if k in have)


# 兩個模型的思考 token 都算在輸出上限裡（HD6）：四語短評本身約 600–900 token，其他留給思考
MAX_TOKENS = 3000
# Gemini 4 Neon（2026-11-19 起）思考 LOW 也常用掉 2,300–2,700 token，3000 會把四語
# 短評截斷（11/19 手動 build 11 次有 2 次）；Gemini 另給 6000（Claude 照舊 3000）
GEMINI_MAX_TOKENS = 6000
# OpenAI（HD63）：`max_completion_tokens` 含推理。還沒實跑，先照 Gemini 給 6000、推理強度 low
# （和另外兩家同一級）；第一次打開後看戰績的 `detail`（`length` 就是被截斷）再調
OPENAI_MAX_TOKENS = 6000
OPENAI_EFFORT = "low"
TEMPERATURE = 0.3  # 只有 Gemini 用：Claude Opus 5.5、5.6 不接受 temperature（送了回 400）
# Opus 5.5、5.6 的思考關不掉、算在 max_tokens 裡；用 low 留空間給四語短評（不送的話預設是 medium）
CLAUDE_EFFORT = "low"
# Gemini 4 只接受 `thinking_level`（送 `thinking_budget` 回 400），不支援 MINIMAL；LOW 是最低
GEMINI_THINKING_LEVEL = "LOW"
# 單次請求逾時，每個模型各自（HD23）：Argon 成功的請求實測 7–30 秒，45 秒夠；
# Gemini 4 Neon（2026-11-19 起）成功的請求 26–43 秒、45 秒時 4／11 次被切成 504 DEADLINE_EXCEEDED，
# 2026-11-20 產品負責人決定拉長到 90 秒試看看（AI 步驟整體預算照舊）
# OpenAI 還沒實跑，先照 Gemini 的 90 秒
TIMEOUT_S = {"claude": 60, "gemini": 90, "openai": 90}
# 只重試一次的錯誤（HD17）：閘道沒回應，不是模型回了壞東西、也不計費；同一個請求、不改內容。
# 400、`bad_format`、`bad_wording`、`refusal`、`timeout` 都不重試；429 另外看 `RETRY_429_WAIT_S`
RETRY_CODES = ("http_503", "http_504")
# 429（額度用完、RESOURCE_EXHAUSTED）等幾秒再重試一次，只有列在這裡的模型（2026-11-20 產品負責人
# 決定）：Gemini 4 Neon 3 條並行時 10 筆有 5 筆一回來就是 429；降回 2 條並行 20 個機場約 300 秒、
# 超過 240 秒預算，所以維持 3 條、改成等一下再送一次。快失敗、剩餘預算與每日上限的條件同 503／504
# OpenAI 同一套（HD63）；額度用完的 429（`QUOTA_TAG`）重試也沒用，不重試
RETRY_429_WAIT_S: dict[str, float] = {"gemini": 20.0, "openai": 20.0}
QUOTA_TAG = "quota"
# 2026-11-20 第二次手動 build：等 5 秒重試一次，8 筆 429 只救回 2 筆（4/10）。產品負責人決定改成
# 等 20 秒、最多重試 2 次；重試完還是失敗就改用 `ALT_MODEL` 評一次
RETRY_429_TIMES = 2
# HD60：這些錯代表請求在送進模型以前就被擋掉、沒有產生 token、確定不計費，不算進 `DAILY_CAP`
# （`run.Duel._refund`）。只放 429：Vertex 的價目頁寫只有 200 才收費，但 503／504、`timeout`、
# `network` 從我們這邊看不出模型到底有沒有跑（價目頁對逾時另有例外），一律照舊算一次
UNBILLED_CODES = ("http_429",)
# 主要模型重試完還是失敗（任何錯，`ALT_SKIP` 以外）時，同一個機場改用這個模型評一次（2026-11-20
# 產品負責人決定）：Gemini 4 Neon 容量緊，Argon 之前一直很穩。燈的 `model` 寫實際評的那個模型，
# 戰績 `detail` 的尾巴多 `:alt`；剩餘預算、每日上限的條件同 503／504 的重試。費用照實際評的模型算
# （HD69）。Argon 在 Gemini API（AI Studio）2026-12-15 停了，但我們走 Vertex：那邊的生命週期頁寫
# 「2027-10-13 或之後」才停（12/26 查），12/25 那報也真的評成功兩次，所以不換
# https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/model-versions
ALT_MODEL: dict[str, str] = {"gemini": "gemini-4-argon"}
# 換模型也沒用的錯：金鑰、權限、每日上限
ALT_SKIP = ("no_api_key", "http_401", "http_403", "daily_cap")
# 只有快失敗才重試（HD23）：第一次花不到這麼多秒就回 503／504 的多半是瞬間故障，重試便宜；
# 等了 15 秒以上才失敗的是閘道逾時，重試只會再卡一次（2026-10-20T13:43Z 三個 504 重試後
# 仍 504、各吃 114 秒），不重試、`detail` 標 `:slow`
RETRY_FAST_FAIL_S = 15
# 剩餘預算 ≥ 該模型逾時＋10 秒才重試（HD17 是固定 70 秒＝逾時 60＋10；HD23 改成每模型）
RETRY_MIN_LEFT_S = {k: t + 10 for k, t in TIMEOUT_S.items()}
# 剩餘預算 < 該模型逾時＋5 秒就不再送新請求、記 `timeout`（HD23；以前是不到 0.1 秒才不送）
SEND_MIN_LEFT_S = {k: t + 5 for k, t in TIMEOUT_S.items()}
# Gemini 備援區域（HD23，`gemini.locations`）：這一報在主要區域連續 `FALLBACK_AFTER` 次
# `FALLBACK_CODES`，之後的請求改用備援區域；備援回 `http_404`（模型不在該區）或連續
# `FALLBACK_GIVE_UP` 次失敗就不再用、退回主要區域
FALLBACK_AFTER = 3
# 2026-11-20 加 `http_429`：第三次手動 build Neon 與換用的 Argon 在主要區域全部 429（0/10），
# 區域端點的容量各自算，連續 3 次 429 就換備援區域試（照建議，未問）
FALLBACK_CODES = ("http_503", "http_504", "timeout", "http_429")
FALLBACK_GIVE_UP = 2
# 這些錯代表區域有回應、只是模型的回答不能用：不算區域失敗，連續次數歸零
CONTENT_ERRORS = ("bad_format", "bad_wording", "refusal")

# ---- token 單價（HD26，`ai/usage.py` 算估計費用）----
# 美元／百萬 token。HD69 起鍵是**模型 id**（以前是家的鍵名）：換掉的模型留著，舊戰績才算得出來。
# 每個模型一串 `(最後一天, 單價)`：依呼叫的 UTC 日期取第一個「最後一天」≥ 那天的，
# `None` 是之後一直用。單價查不到的寫 `None`，費用就是 `null`、不要猜。
# Claude 的 `input_tokens` 不含快取讀寫（另外三個數各自計價）、`output_tokens` 含思考；
# Gemini 的 `prompt_token_count` 含快取命中的部分（`cacheRead` 那段改用 `cacheRead` 單價）、
# 思考（`thoughts_token_count`）照 output 計價
_OPUS_5 = {"input": 4.0, "output": 20.0, "cacheWrite": 5.0, "cacheRead": 0.20}
PRICES: dict[str, list[tuple[str | None, dict[str, float | None]]]] = {
    # Claude API；cacheWrite 是 5 分鐘 TTL，1 小時是 8。5.6 和 5.5 同價：
    # https://platform.claude.com/docs/en/models/opus-5-6/overview（2026-12-26 查）
    # https://platform.claude.com/docs/en/build-with-claude/prompt-caching（2026-10-21 查）
    "claude-opus-5-5": [(None, _OPUS_5)],
    "claude-opus-5-6": [(None, _OPUS_5)],
    # Vertex AI Standard、global 端點；output 是 "response and reasoning"（思考算 output）。
    # 到 2026-11-30 是促銷價，12/1 起 4／20／0.20（比 Neon 貴）：
    # https://cloud.google.com/vertex-ai/generative-ai/pricing（2026-10-21、12-26 查）。
    # 隱含快取沒有寫入費與儲存費
    "gemini-4-argon": [
        ("2026-11-30", {"input": 2.0, "output": 10.0, "cacheRead": 0.10}),
        (None, {"input": 4.0, "output": 20.0, "cacheRead": 0.20}),
    ],
    # 2026-11-18 GA（global／us／eu）。官方公告的 API 價（9to5google、TestingCatalog
    # 2026-11-18；Vertex 價目頁 11 月與 12/26 都沒讀到這一列，之後對一次）
    "gemini-4-neon": [(None, {"input": 3.0, "output": 15.0, "cacheRead": 0.15})],
    # OpenAI Standard、輸入 272,000 token 以內（我們一次約 1.5–2 萬）；cacheWrite 是 30 分鐘的價
    # （12 小時加倍，我們沒指定時間）：
    # https://developers.openai.com/api/docs/pricing（2026-12-26 查）。
    # `prompt_tokens` 含快取命中與寫入的部分、`completion_tokens` 含推理。
    # Sol 還沒用，先填好給換的時候算
    "gpt-6.3-astra": [
        (None, {"input": 8.0, "output": 40.0, "cacheWrite": 10.0, "cacheRead": 0.40})
    ],
    "gpt-6.2-sol": [(None, {"input": 2.0, "output": 10.0, "cacheWrite": 2.5, "cacheRead": 0.10})],
}
# 沒寫 `model` 的戰績是哪個模型評的（HD69 起每筆送出的都寫 `model`，以前只有換 `ALT_MODEL` 時寫）：
# `(最後一天, 模型)`，取法同 `PRICES`。**這是舊紀錄的事實，換模型時不要改**
UNLABELED_MODELS: dict[str, tuple[tuple[str | None, str], ...]] = {
    "claude": ((None, "claude-opus-5-5"),),
    "gemini": (("2026-11-18", "gemini-4-argon"), (None, "gemini-4-neon")),
    "openai": ((None, "gpt-6.3-astra"),),
}

# ---- 哪幾報要評（HD50，Shawn 2026-11-11 00:51 定案；`ai/schedule.py`）----
# 用 UTC 小時代表 `build.SLOTS` 裡的時段（照 `build.slot_of` 算這一報屬於哪個時段，
# 排程晚到、手動按的也一樣）：`always` 每天都評（1＝01:05Z，台灣早上 09:05 那報）；
# `typhoonHigh` 只在「有颱風（`typhoons.json` 的 `storms` 有還沒結束的），而且有機場的
# 規則燈綜合等級是高」時評（13＝13:05Z，台灣 21:05 那報）。其他時段不評、沿用上一份。
# 改回一天四報：`{"always": (1, 8, 13, 20), "typhoonHigh": ()}`
SCHEDULE: dict[str, tuple[int, ...]] = {"always": (1,), "typhoonHigh": (13,)}
# 不評的那報沿用上一份 AI 燈的期限：上一份的 `evaluatedAt` 超過這麼多小時就不沿用（`off_schedule`）
CARRY_MAX_AGE_H = 26

MAX_AIRPORTS = 20  # 每報最多評幾個機場
# 每天（UTC）每個模型最多呼叫幾次；0 代表不限（HD11 開發期間）。HD47（2026-11-10）改成 160：平常一天
# 約 38 次、颱風時 4 報 × 20 個＝80 次，留重試、WN3 重生與手動 build 的空間；是 PAT 外洩時無限次觸發
# build 的最後防線（S1 的 L26）。到上限記 `daily_cap`、不呼叫。
# HD52（2026-12-04，機場 51 → 63、冬天北方機場常亮燈）：改成 **10**，管每月 US$30 的預算
# （11/12–12/3 Claude 每次約 US$0.092，10 × 0.092 × 30 ≈ US$28）。數字 Shawn 還沒定（pending），
# 之後改這一行就好。名額照 `select.qualifying` 的順序給（等級高、第一個達到那級的格早的在前），
# 排不到的機場記 `daily_cap`（`run.Duel`）；重試、WN3 重生、換模型只用排到的機場用剩的次數。
# HD60（2026-12-22）：只算可能計費的呼叫，被 429 擋掉的（`UNBILLED_CODES`）名額還給那個機場重試；
# 一天「可能計費的呼叫」還是最多這麼多次
DAILY_CAP = 10
# HD52：颱風而且有高時一天 2 報（`SCHEDULE` 的 `always` 與 `typhoonHigh`，同一個 UTC 日）。早上那報
# 有颱風（`schedule.has_typhoon`）時先留這麼多次給晚上那報（每個模型），早上最多用到
# `DAILY_CAP − EVENING_RESERVE`；沒颱風的日子晚上那報不會評，不留。
# 晚上那報（與手動 build）用剩下的全部
EVENING_RESERVE = 3
# 每個模型幾條並行。Gemini 4 條時撞過 429、降到 2（HD6）；HD12 升回 3 再觀察。2026-11-20 Neon 的 429
# 回來了，但降回 2 會超過預算，改成 429 等一下重試（`RETRY_429_WAIT_S`）、再不行換 Argon，維持 3 條
# HD60 看了 12/11–12/22 十二報的送出時間：429 和同時幾條無關，和「前 60 秒成功送出幾個」有關（3 個
# 以內 12/62、4 個以上 36/54），前三個一起送的幾乎不會撞；降成 2 條或拉開間隔都會讓排在後面的
# 機場超過預算、照模擬反而少評到，所以不改
PARALLEL = {"claude": 4, "gemini": 3, "openai": 3}
# 每報第一個機場先單獨評完再開線（HD26，把系統提示寫進快取；HD47 起共用前綴每一種各先評一個）。
# 只開 Claude：Gemini 4 隱含快取最小 4,096 token，SYSTEM＋規則燈說明（HD47 的共用前綴）約 3,800
# 還是不到，先評一個沒有好處、504 時還拖慢備援
# OpenAI 開：快取斷點自己放（`openai_api.py`），先評一個把共用前綴寫進快取
WARMUP = {"claude": True, "gemini": False, "openai": True}

LEVELS = ("low", "medium", "high")
LANGS = ("zh-TW", "zh-HK", "zh-CN", "en")
# 任一語超過就當格式不對。HD5 是四語都 400：第一次實跑成功的 en 有 318–400 字（關島剛好 400），
# 中文 127–192 字，en 被 400 擋掉的多半是 bad_format 的大宗；en 放寬到 800（HD6）
MAX_COMMENT_CHARS = {"zh-TW": 300, "zh-HK": 300, "zh-CN": 300, "en": 800}

# ---- 用字檢查（HD6，`parse.check_wording`）；之後要加詞只改這裡 ----

# 內部代號：四語都不能出現（大小寫不分、整字比對：前後不能是英文字母、數字或底線）；
# `EN_PLAIN_WORDS` 在 en 例外（HD17）
FORBIDDEN_TOKENS = (
    "p29Kt",
    "p49Kt",
    "p37Kt",
    "p10",
    "p15",
    "p25",
    "HRES",
    "GFS",
    "EC",
    "crosswindKt",
    "gustKt",
    "hresGustKt",
    "basis",
    "agreement",
    "slots",
    "latest.json",
    # HD8
    "ptype",
    "rain6hMm",
    "visibilityM",
    "ceilingFt",
    "causes",
    "p24hRain25",
    "p24hRain50",
    "APCP",
    "CSNOW",
    "CFRZR",
    # HD14：模式要用白話名（歐洲 AI 模式、美國 AI 模式）、估算陣風寫「估算陣風」
    "gustEstimated",
    "AIGFS",
    "AIFS",
    # HD16：德國模式、日本模式、Google 的 AI 系集
    "ICON",
    "GSM",
    "WeatherNext",
)
# 英文常用字（HD17）：en 不當代號擋（"strong wind causes…"、"on the basis of"、"models are in
# agreement"、"afternoon slots"）；中文三語照擋——中文短評裡出現這些英文字只會是抄欄位名
EN_PLAIN_WORDS = ("causes", "basis", "agreement", "slots")
# 可以在括號裡出現一次（「機場預報（TAF）」「airport forecast (TAF)」），沒括號或第二次以上算違規
ONCE_IN_PARENS = ("TAF", "METAR")
CHINESE_LANGS = ("zh-TW", "zh-HK", "zh-CN")
# 中文三語不能寫英文等級字：「（high）」「(high)」這類
EN_LEVEL_WORDS = ("high", "medium", "low")
# zh-HK 用書面語，不用粵語口語
CANTONESE = ("喺", "嘅", "咗", "嚟", "啱啱", "唔", "佢", "冇", "咁")
# zh-CN 不能有的繁體字；zh-TW、zh-HK 不能有的簡體字（抽查常見字）
TRADITIONAL_CHARS = ("颱", "風", "機", "場", "預", "報", "節", "側", "陣", "霧", "見")
SIMPLIFIED_CHARS = ("风", "机", "场", "预", "报", "节", "侧", "阵", "雾", "见")
# zh-CN 不能用的台灣用語（HD7）：机率 → 概率、资料 → 数据；zh-TW、zh-HK 照樣寫「機率」「資料」
ZH_CN_TAIWAN_TERMS = ("机率", "资料")
# 中文三語統一叫「停飛風險」：有一語寫「停飛／停飞」、另一處又寫「航班取消」就違規
SUSPEND_TERMS = ("停飛", "停飞")
CANCEL_TERMS = ("航班取消",)
# 英文統一 "disruption risk"
EN_RISK_FORBIDDEN = ("cancellation risk", "suspension risk")
# en 不能有中日文字（CJK 標點、假名、漢字、全形字）
CJK_RANGES = "\u3000-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef"
# HD43：WeatherNext 3 的名字（四語、不分大小寫，`parse.check_wn3_names`）：WeatherNext／
# Weather Next、WN3、它在 `prompt.MODEL_TEXT`／`SOURCE_NAMES` 的白話名（新一代 AI、
# next-generation AI）。違規不是一般的 `bad_wording`：重生（`run.py`）
WN3_NAME_PATTERNS = (
    r"weather\s*next",
    r"(?<![a-z0-9])wn\s*-?\s*3(?![0-9])",
    r"新一代\s*ai",
    r"next[-\s]*generation\s+ai",
)

# ---- 來源代號（HD40）----
# 每句短評的 `src`：精簡文字（`prompt.airport_text`）每一段前面的 `[代號]`。官方四個、給 AI 看的模式
# （`Model.ai`；`wn3` 一律不是，HD56 拿掉 `observe`）、多模式綜合（HD43 `vote`：WeatherNext 3 那段
# 的代號，不寫模式名；HD56 起只有等級）、投票、規則燈。網頁上標的名稱四語在 `SOURCE_NAMES`
OFFICIAL_SOURCES = ("taf", "metar", "warning", "confirmed")
DERIVED_SOURCES = ("vote", "rule")
MODEL_SOURCES = tuple(m.id for m in WEATHER_MODELS if m.ai)
BLEND_SOURCE = "multi"
# HD43：數值不公開的模式（WeatherNext 3）給 AI 時那段的代號；`vote` 模式才有
HIDDEN_MODELS = tuple(m.id for m in WEATHER_MODELS if m.values_hidden)
BLEND_SOURCES = (BLEND_SOURCE,) if HIDDEN_MODELS else ()
# 哪幾家拿得到多模式綜合那段（HD63）：10/28 的定案只寫 Claude、Gemini，OpenAI 先不給
# （待 Shawn 決定）
BLEND_KEYS = ("claude", "gemini")
SOURCES = (*OFFICIAL_SOURCES, *MODEL_SOURCES, *BLEND_SOURCES, *DERIVED_SOURCES)
_SOURCE_NAMES = {
    "taf": {
        "zh-TW": "機場預報",
        "zh-HK": "機場預報",
        "zh-CN": "机场预报",
        "en": "Airport forecast (TAF)",
    },
    "metar": {
        "zh-TW": "機場觀測",
        "zh-HK": "機場觀測",
        "zh-CN": "机场观测",
        "en": "Airport observation (METAR)",
    },
    "warning": {
        "zh-TW": "官方警報",
        "zh-HK": "官方警報",
        "zh-CN": "官方警报",
        "en": "Official warnings",
    },
    "confirmed": {
        "zh-TW": "已確認停飛",
        "zh-HK": "已確認停飛",
        "zh-CN": "已确认停飞",
        "en": "Confirmed closure",
    },
    "ifs": {"zh-TW": "歐洲模式", "zh-HK": "歐洲模式", "zh-CN": "欧洲模式", "en": "European model"},
    "gfs": {"zh-TW": "美國模式", "zh-HK": "美國模式", "zh-CN": "美国模式", "en": "US model"},
    "ifs-ens": {
        "zh-TW": "歐洲系集",
        "zh-HK": "歐洲系集",
        "zh-CN": "欧洲集合预报",
        "en": "European ensemble",
    },
    "aifs": {
        "zh-TW": "歐洲 AI 模式",
        "zh-HK": "歐洲 AI 模式",
        "zh-CN": "欧洲 AI 模式",
        "en": "European AI model",
    },
    "aigfs": {
        "zh-TW": "美國 AI 模式",
        "zh-HK": "美國 AI 模式",
        "zh-CN": "美国 AI 模式",
        "en": "US AI model",
    },
    "icon": {"zh-TW": "德國模式", "zh-HK": "德國模式", "zh-CN": "德国模式", "en": "German model"},
    "jma": {"zh-TW": "日本模式", "zh-HK": "日本模式", "zh-CN": "日本模式", "en": "Japanese model"},
    "wn2-ens": {
        "zh-TW": "Google 的 AI 系集",
        "zh-HK": "Google 的 AI 系集",
        "zh-CN": "Google 的 AI 集合预报",
        "en": "Google AI ensemble",
    },
    "wn3": {
        "zh-TW": "Google 的新一代 AI 系集",
        "zh-HK": "Google 的新一代 AI 系集",
        "zh-CN": "Google 的新一代 AI 集合预报",
        "en": "Google next-generation AI ensemble",
    },
    "multi": {  # HD43
        "zh-TW": "多模式綜合",
        "zh-HK": "多模式綜合",
        "zh-CN": "多模式综合",
        "en": "Multi-model blend",
    },
    "vote": {"zh-TW": "模式投票", "zh-HK": "模式投票", "zh-CN": "模式投票", "en": "Model vote"},
    "rule": {"zh-TW": "規則燈", "zh-HK": "規則燈", "zh-CN": "规则灯", "en": "Rule-based light"},
}
SOURCE_NAMES = {k: _SOURCE_NAMES[k] for k in SOURCES}

DISCLAIMER = {
    "zh-TW": "AI 評論僅供參考，以航空公司與機場公告為準",
    "zh-HK": "AI 評論僅供參考，以航空公司及機場公告為準",
    "zh-CN": "AI 评论仅供参考，以航空公司与机场公告为准",
    "en": "AI commentary is for reference only; follow airline and airport announcements.",
}

# 沒被選的機場兩顆 AI 燈的固定短評（不呼叫）
NO_RISK = {
    "zh-TW": "沒看到明顯風險",
    "zh-HK": "未見明顯風險",
    "zh-CN": "未见明显风险",
    "en": "No notable risk seen",
}
