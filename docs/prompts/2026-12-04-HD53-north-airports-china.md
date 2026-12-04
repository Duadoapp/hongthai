# HD53：冬季北方機場第二批——中國北方 10 個（63 → 73）

模型：Opus，強度高。**HD52 合併後才開**（兩支都改 `airports.json`）。做法、檢查項目與回報格式全部比照 HD52（先讀
`docs/prompts/2026-12-04-HD52-north-airports-japan-korea.md` 與它的 PR 說明），這裡只寫不一樣的地方。

先讀：HD52 的提示詞與 PR、`docs/worklog/2026-12-04.md`、`airports.json` 裡 `east-china` 機場的 `warningSources: ["cma"]` 與 `cmaAreas`、
中國氣象局警報的接法（HD29：經 WMO SWIC，只列出、不改等級）。

## 1. 新地區 `north-china`，接在 `south-china-hkmo` 之後、`okinawa` 之前

| 語言 | 名稱 |
| --- | --- |
| zh-TW／zh-HK | 華北・東北 |
| zh-CN | 华北・东北 |
| en | North & Northeast China |

順序由北到南：

| 機場 | ICAO／IATA | zh-TW・zh-HK | zh-CN | en |
| --- | --- | --- | --- | --- |
| 哈爾濱 | ZYHB／HRB | 哈爾濱 | 哈尔滨 | Harbin |
| 長春 | ZYCC／CGQ | 長春 | 长春 | Changchun |
| 長白山 | ZYBS／NBS | 長白山 | 长白山 | Changbaishan |
| 瀋陽 | ZYTX／SHE | 瀋陽 | 沈阳 | Shenyang |
| 北京首都 | ZBAA／PEK | 北京首都 | 北京首都 | Beijing Capital |
| 北京大興 | ZBAD／PKX | 北京大興 | 北京大兴 | Beijing Daxing |
| 天津 | ZBTJ／TSN | 天津 | 天津 | Tianjin |
| 大連 | ZYTL／DLC | 大連 | 大连 | Dalian |
| 煙台 | ZSYT／YNT | 煙台 | 烟台 | Yantai |
| 青島 | ZSQD／TAO | 青島 | 青岛 | Qingdao |

- 長白山（吉林白山市撫松縣，滑雪）是 Shawn 12/4 21:33 補的；海拔約 880 公尺、單一跑道、班次少，TAF 很可能沒有——實測後照現有規則處理
- 時區 `Asia/Shanghai`；ICAO／IATA、座標、跑道對 OurAirports 核對——**青島是 2021 年啟用的膠東機場、煙台是蓬萊機場**，OurAirports 若還留著舊機場（流亭、萊山）的資料不要拿錯
- **WeatherNext 3**：中國大陸不在 Google 的限制國家清單，`north-china` **不**加進 `WN3_EXCLUDED_REGIONS`（和 `east-china` 一樣有 WN3）
- **官方警報**（教練轉達的說法是「沒有官方警報來源、只靠全球模型」，實際上 `east-china` 已經接了中國氣象局）：`warningSources: ["cma"]`、`cmaAreas`
  （機場所在區縣的行政區劃代碼，照 `east-china` 的做法查），暴雪、道路結冰、大霧、寒潮這些預警**只列出、不改等級**（HD29 的規則不改）。
  `cma_*` 的種類若缺冬天的（暴雪、道路結冰、寒潮）就補上、列給網頁（HW28／HW29 要加四語名稱）
- TAF／METAR：中國大陸的機場 AviationWeather 有 METAR、TAF 通常也有，實測後寫進 README；沒有的照現有規則退到模式層並標示
- Open-Meteo、GRIB 框（哈爾濱約 45.6°N、126.2°E）、時間預算、預覽圖、`longrange`：照 HD52 第 3 節逐項重算到 73 個
- 雪的試算同 HD52 第 3 節第 7 項（哈爾濱、長春、長白山、瀋陽）
- AI 每日上限照 HD52 做好的（不改數字）

## 測試、回報

同 HD52；另外附給網頁的清單（新地區、`cma_*` 新種類）。

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
