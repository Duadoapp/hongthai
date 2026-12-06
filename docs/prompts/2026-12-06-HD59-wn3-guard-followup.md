# HD59：HD56 的補強（兩份審查留下的漏檢）

模型：Opus，強度高。只動 `tools/check_wn3_public.py`、`tests/test_check_wn3_public.py`、`src/hongthai/ai/run.py`（只改日誌印什麼）、
`src/hongthai/build.py`（只改 AI 外層例外的日誌與 `Timing` 的說明文字）、對應測試。
**不要碰** `.github/workflows/`、`tools/` 其他檔、`src/hongthai/sources/`、`airports.json`、`src/hongthai/config.py`（HD53、HD57、HD58 同時在改；
`build.py`、`run.py` 衝突時我來解）。`latest.json` 與 `timing/` 的欄位只能加、不能改名。

先讀：`docs/prompts/2026-12-06-HD56-wn3-public-guards.md`、PR #208 的說明（`gh api repos/Duadoapp/hongthai/pulls/208 --jq .body`）、
`tools/check_wn3_public.py`、`src/hongthai/wn3report.py`（事件檔的形狀與 `mode`／`license`／`attribution`）、`src/hongthai/tracks.py` 寫 WN3 路徑的地方。

背景鐵律不變：WeatherNext 3 的即時數值（有效時間 ≥ 現在−1 小時）不能出現在任何公開的地方；**測試資料用編的數字**。
HD56 的上傳前檢查是最後一道保險，兩份獨立審查（Opus、Codex）都指出它只認一種形狀。

## 1. 檢查腳本補漏

- **合法鍵的值也要驗**：`id` 是 `wn3` 的那筆，`valuesHidden` 只能是 `true`、`level` 只能是等級字串或 null（現在 `level` 有驗的話確認並補測試）；
  頂層 `models[]` 那筆每個允許的鍵都訂出可接受的型別（字串、布林、名稱的四語 dict…），**不接受數字、list、巢狀到名稱以外的 dict**
- **`id` 比對不分大小寫**，也擋「用 `wn3` 當鍵的 dict」這種形狀（例如 `{"wn3": {...}}` 裡面有數字）——先確認現在公開的檔有沒有合法地用 `wn3` 當鍵
  （`runs`、`sources` 等；有的話列進允許的樣子，值的型別照實訂）
- **`model` 是 `wn3` 的資料**（事件檔、路徑檔）：允許的只有「已過時效」的那種。照 `wn3report.py` 實際寫的欄位判斷——即時版的標記
  （`mode` 是 `vote`／`private`、授權不是 CC BY、署名是即時版那句）一出現就失敗；另外能從檔裡的時間判斷時（起報＋最長預報時效、或每列的有效時間），
  有效時間晚於「現在−1 小時」的也失敗。「現在」可以用參數傳入，方便測試
- **`.jsonl` 也掃**（`--changed` 的新增與修改）：逐行當 JSON 走同一套規則；讀不了的行算失敗（先確認現有的 `.jsonl` 每行都是 JSON）
- 錯誤訊息照舊只印檔名、行號與鍵名，不印值
- **不能誤擋**：用 `data` 分支現在的全部檔案跑一次要全過
  （`git fetch --depth 1 origin +refs/heads/data:refs/remotes/origin/data` 後 `git archive origin/data | tar -x -C <暫存目錄>`；HD56 版本 3,521 個 JSON 全過），
  結果寫在 PR 說明。Pages 每次會重帶最近 7 天的歷史快照、build 失敗時會改發布上一份 `latest.json`，誤擋等於整站停更

## 2. Actions 日誌不印原始例外

- `ai/run.py` 備援 client 初始化失敗、`build.py` AI 外層的例外：現在可能把供應商的原始例外文字印進公開的 Actions 日誌。改成只印例外的類別名稱與固定代碼
- `build.py` 的 `Timing` 說明還寫「`errorMessages` 是第一則錯誤的訊息」，改成現在的行為（代碼）

## 3. 測試

- 合法鍵裡放數字、放數字字串、放巢狀 dict → 失敗；`id` 大寫 → 失敗；`model: wn3` 即時版標記 → 失敗、已過時效的 → 通過；
  `.jsonl` 裡一行有 WN3 數值 → 失敗
- 正常的公開樣子（`latest.json`、機場頁 3 小時格、歷史快照、事件檔各一個小樣本，自己造）→ 通過

## 不用做的（判斷過了）

- 沿用的舊 AI 短評：HD56 之前的短評本來就公開過、每天早上那報會重評，不另外處理
- `data.patch` 裡被刪掉的舊內容與上下文：都是 `data` 分支上已經公開的內容，不是新的外洩
- `timing/` 既有的非代碼 `errorMessages`（12 月 5 筆，都是 Gemini 的 `RESOURCE_EXHAUSTED` 制式訊息）：不改歷史

## 回報時要附

- 每一條新規則「原本會過、現在會擋」的例子；`data` 全分支掃描的結果；和提示詞不一樣的地方

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
