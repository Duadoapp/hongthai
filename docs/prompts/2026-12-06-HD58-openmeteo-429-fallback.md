# HD58：Open-Meteo 回 429 時的診斷、部分成功與沿用上一報

模型：Opus，強度高。只動 `src/hongthai/sources/openmeteo.py`、`src/hongthai/sources/__init__.py`（只為了讓 HTTP 錯誤帶出回應內容與標頭）、
`src/hongthai/build.py`（Open-Meteo 的沿用與 timing 欄位）、對應的測試、README 講 Open-Meteo 失敗行為的那一段。
**不要碰** `airports.json`、`src/hongthai/config.py`、`src/hongthai/ai/`、`.github/workflows/`、`tools/`（HD53、HD56、HD57 同時在改；`build.py` 和 HD56 衝突時我來解）。
`longrange.py` 的遠期系集這次不改。

先讀：`docs/worklog/2026-12-06.md`（04:25 那報與 R3 的紀錄）、`src/hongthai/sources/openmeteo.py`（`fetch`、`_get_data`、`Throttle`）、
`src/hongthai/sources/__init__.py` 的 `http_get`、`src/hongthai/build.py` 裡 ecmwf／aifs「沿用上一份的模式資料」的那段與 timing 的寫法、README 的對應段落。

## 背景

63 個機場之後，3 報裡有 2 報 Open-Meteo 的第一個請求就回 429，其中一報等 62 秒重試還是 429。Codex 的唯讀調查（R3）：我們算的加權沒錯
（預報 220.5、系集 403.2，遠低於每日 10,000），最可能是 GitHub runner 的共用出口 IP 被別人用掉 Open-Meteo 的**每日**額度
（429 回應 86 bytes，和 Open-Meteo 原始碼「Daily API request limit exceeded」的 JSON 一樣長）；但我們沒記 `reason`，無法確認。
現在預報或系集任一個失敗，整個來源就丟掉，而且不像 ecmwf／aifs 會沿用上一報。

## 1. 記下 429 的診斷

- HTTP 錯誤時保留回應內容（上限幾百 bytes）與標頭，讓 `openmeteo.py` 拿得到：JSON 的 `reason`、`Retry-After`、
  `X-RateLimit-Limit`／`Remaining`／`Reset`／`Window`／`Cost`（有回傳才記；實際的標頭名稱以收到的為準）
- 每次嘗試在 Actions 日誌印一行：端點（預報／系集）、第幾次、估的加權、HTTP 狀態、`reason`、上面的標頭
- `timing` 的 `openmeteo` 那筆**加**欄位（只能加、不能改名）：例如 `attempts: [{endpoint, try, status, reason, retryAfter}]` 與 `limit`
  （把 `reason` 歸成 `minutely`／`hourly`／`daily`／`concurrent`／`unknown` 的固定代碼；公開的檔不放回應原文）
- `OpenMeteoError` 的 `code` 照舊是 `http_429`（別的地方在用）

## 2. 依診斷決定重試

- `reason` 是每日或每小時額度：**不等 62 秒重試**（等了也沒用），直接走第 4 點的沿用
- 每分鐘或同時連線過多、或讀不出 `reason`：照 #202 等一下再試一次；有 `Retry-After` 而且不超過來源剩下的預算就照它等，否則照現在的 62 秒
- 重試送出的時間要登記進 `Throttle`（現在 #202 的重試沒登記，重試成功後系集可能馬上接著送、兩個加起來超過每分鐘 600）

## 3. 預報與系集各自成功、各自失敗

- 現在任一個失敗整個來源就是 None。改成兩個端點各自回報：預報成功、系集失敗時，ICON／JMA／GEM／ARPEGE／GRAPES 的票照算，只有 WN2 系集走沿用；反過來也一樣
- `sources.openmeteo` 的 `ok` 要兩個都成功才是 true（公開欄位的意義不變）；另外**加**欄位表示哪一半成功（例如 `parts: {forecast: true, ensemble: false}`）

## 4. 失敗的那一半沿用上一報

- 比照 ecmwf／aifs 現有的「沿用上一份的模式資料」：同機場、同有效時段，從上一份 `latest.json`（或它現在讀的那個來源）拿 Open-Meteo 各模式的值，
  保留各模式原本的起報時間（`runs`），重算投票。期限照既有的規則（查 ecmwf 那段用多久；沒有明確期限就 24 小時），過期就不沿用
- 標記照 ecmwf 的做法（`reusedFrom` 或現有的欄位名，先看它怎麼寫的再比照）；`sources.openmeteo.ok` 照實是 false、`error` 照實
- 新機場或上一報沒有的時段沒有值可沿用：照沒資料處理，不要造值
- 注意：ICON 等模式的格子是 Open-Meteo 的資料，和 WeatherNext 3 無關；這支不要碰任何 `wn3` 的東西

## 測試

- 429（每日）→ 不重試、沿用上一報；429（每分鐘）→ 等、重試一次、成功；`Retry-After` 超過預算 → 照 62 秒或放棄（寫清楚選哪個）
- 預報成功＋系集 429、預報 429＋系集成功，各一個案例，投票結果對
- 沿用過期、新機場沒有上一報
- `Throttle` 有登記重試
- 測試裡等待一律 patch 掉，不要真的 sleep

## 回報時要附

- 一報失敗時前後對照（哪些模式有票）、`timing` 新欄位的樣子、README 改的句子
- 合併後我要看什麼才知道診斷有記到（下一次 429 時 `timing` 的哪個欄位）
- 和提示詞不一樣的地方

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
