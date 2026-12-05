# HD56：WeatherNext 3 即時數值的三道保險（R2 審查的發現）

模型：Opus，強度高。只動 `src/hongthai/config.py`（WN3 模式那段）、`src/hongthai/ai/prompt.py`、`src/hongthai/ai/parse.py`、`src/hongthai/ai/run.py`、
`.github/workflows/build.yml`（只加一步檢查）、對應的測試、README「資料來源與授權」裡講 WN3 模式的那幾句。
**不要碰** `airports.json`、`WN3_EXCLUDED_REGIONS`、`events.yml`、`longrange.yml`、`tools/push_data.sh`（HD53、HD57 同時在改）。

背景：Google 的條款不准公開 WeatherNext 3 的即時數值（有效時間 ≥ 現在−1 小時）。這類數值不能出現在 `latest.json`、`data` 分支、Pages、
Actions 日誌、artifact、PR 說明、測試資料。**測試資料一律用編的數字，不要從真的 WN3 輸出抄。**

先讀：`src/hongthai/config.py` 的 `WN3_MODES`／`wn3_mode`／`WN3_MODEL`、`src/hongthai/build.py` 開頭講 WN3 的那段說明與 `hide_wn3`、
`src/hongthai/ai/prompt.py` 的多模式綜合那段（`BLEND_SOURCE`、`wn3_numbers`）、`src/hongthai/ai/parse.py` 的 `check_wn3`、
`src/hongthai/ai/run.py` 記錯誤訊息的地方（`first_message`、`errorMessages`、`CONTENT_ERRORS`）。

## 1. `WN3_MODE=observe` 不能再讓數值公開

現在 `observe` 模式 `values_hidden` 是 False：repo 的 Variable 只要誤設成 `observe`，WN3 的數值就會進 `latest.json`、歷史快照、
data patch artifact 與 Pages。

- `observe` 從可用的模式拿掉：`WN3_MODE=observe` 當成不認得的值（照現在的規則退回預設 `vote`），並印一行警告說這個模式已經移除
- 程式裡只為 `observe` 存在的分支（`ai=wn3_mode() == "observe"`、`build.py`／`wn3report.py`／`assess.py` 裡的）一併拿掉或改寫；
  說明文字（docstring、README）跟著改。`vote`、`private`、`report-only` 的行為不能變
- 再加一道獨立的檢查（不依賴上面的設定）：`build.yml` 的 build job 在**上傳任何 artifact 之前**跑一支小檢查
  （放 `tools/`，Python 或 shell 都可以），掃這一報要公開的檔（`public/` 與 data worktree 這次新增或修改的 JSON）：
  `id` 是 `wn3` 的模式那筆只能有 `id`、`valuesHidden`、`level`（頂層 `models[]` 那筆照現在公開的鍵）；多了別的鍵就讓 job 失敗、
  **不上傳** artifact。錯誤訊息只印檔名與多出來的鍵名，不印值
- 測試：`observe` 退回 `vote`；檢查腳本遇到帶數值的 `wn3` 筆會失敗、正常的公開樣子會過

## 2. AI 拿到的「多模式綜合」那段不再有數字

現在那段給 AI 平均風、估算陣風、側風、6 小時雨量的數值，事後用 `check_wn3` 擋「那段獨有的整數」。漏洞：數值用 `:g` 印（會有小數），
而檢查會扣掉其他段落出現過的整數——WN3 是 23.4、別的模式剛好 23 時，AI 寫出「23.4」不會被擋。

- 那段改成**只給等級**：每格的整體等級與四個分項等級（風、雨、雪、霧），不放任何數值。那段開頭的規則文字跟著改
  （還是「只能影響整體判斷、不能說是哪個模式」；`src` 照舊寫 `multi`）
- `check_wn3` 的數字檢查沒有東西可擋了：拿掉 `wn3_numbers` 與數字那條，或留著但恆為空——選比較乾淨的做法，寫在 PR 說明。
  `multi` 代號沒給卻被用（`bad_format`）與 `check_wn3_names`（不能出現 WeatherNext／WN3 的名字）**照舊**
- HD47 的快取前綴：共用前綴會變一次（規則文字改了），之後照樣命中；在 PR 說明寫清楚
- 測試：那段的文字裡沒有任何數字（等級之外）；有 WN3 的機場與沒有的機場各一個案例

## 3. 公開的 AI 錯誤只留固定代碼

`run.py` 把各模型這一報第一則錯誤訊息（`e.message`）放進 `errorMessages`，會寫進公開的 `history/timing/`；日誌在非內容錯誤時印整個例外。
供應商回傳的診斷文字可能帶著提示的片段。

- 先確認 `errorMessages` 最後寫到哪些公開的檔；公開的檔只留錯誤代碼（`e.code`）與既有的固定分類，供應商或模型回傳的自由文字不放
- Actions 日誌：有多模式綜合那段的機場，任何錯誤都只印代碼與 `trace()`（現在只有 `CONTENT_ERRORS` 這樣做）
- `latest.json` 與 `timing/` 的欄位**只能加、不能改名**；`errorMessages` 欄位留著，值改成代碼或 null，寫在 PR 說明
- 測試：帶自由文字的供應商錯誤不會出現在輸出與 caplog

## 回報時要附

- 三項各自的前後對照、`observe` 相關刪了哪些程式、快取前綴的影響
- 和提示詞不一樣的地方；發現 R2 講得不對的地方直接說（附證據），不用硬改

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
