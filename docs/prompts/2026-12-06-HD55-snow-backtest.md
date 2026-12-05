# HD55：雪的回測報告——現有的雪燈號對實測（新千歲、仙台、韓國四個機場）

模型：Opus，強度高。**只新增** `tools/snow_report.py`、`tests/test_snow_report.py`、`report/snow-2026-12.md`／`.json`。
**不改 `assess.py`、門檻、`airports.json`、README、任何每報的輸出**（同時在跑的 HD52 會改 `airports.json`、`config.py`、`ai/`、README；HD54 改 `longrange.yml`）。

先讀：`docs/prompts/2026-10-19-HD8-weather-types.md`（雪／結冰的規則與門檻）、`2026-10-20-HD9-jma-snow-warning.md`、`assess.py` 開頭「新天氣種類」、
`tools/calibration_report.py`（HD46；讀快照、分桶、去重、Wilson 區間的寫法可以借，但不要改它）、`report/calibration-2026-11.md`。
`data` 分支用 `git fetch --depth 1 origin +refs/heads/data:refs/remotes/origin/data` 後 `git worktree add` 取出。

## 為什麼

Shawn 12/4 決定加 22 個北方機場，待決定的一題是「雪國機場要不要另訂雪的門檻」。現有機場裡冬天會下雪的是新千歲（RJCC）、仙台（RJSS）與韓國四個
（仁川、金浦、釜山、濟州）；從 10 月下旬到現在已經有一個多月的快照與 METAR。先用這些回答：**現在的雪燈號亮的時候，機場實測真的在下雪、下多大？**

## 報告內容（`python -m tools.snow_report --archive <data> --from 2026-10-20 --to <日期> --out … --json …`）

1. 資料盤點：期間、幾報、這六個機場各有多少格的 `causes` 含 `snow`、各等級幾格；JMA 大雪警報出現幾次
2. 實測：`history/` 裡存的 METAR（先確認存在哪、存了哪些站；沒有存的站照實寫，**不要另外連網抓**）每個 6 小時格有沒有雪的天氣現象
   （`SN`、`+SN`、`SHSN`、`RASN`、`BLSN`、`FZRA`、`FZDZ`…照 HD8 的清單）、最低能見度
3. 對照表：雪的等級（低／中／高）× 提前時間桶 → 格數、實測有雪的比例、實測有大雪（`+SN` 或能見度 < 1,000 公尺且有雪）的比例；附 Wilson 區間；
   同一（機場、格、桶）只取一報（照 HD46 的去重）
4. 分機場：新千歲單獨一節——亮「中」以上的格佔冬季全部格的比例（也就是「天天亮」的程度）
5. 航班：有航班統計的話（這六個機場大概沒有）對取消率；沒有就寫沒有
6. 限制寫在最前面（期間短、初冬、沒有航班取消資料、METAR 是點觀測）
7. **不下「門檻該改成多少」的結論**；最後列「值得 Shawn 看的現象」，每條附數字

## 測試

小的假 `history/`：雪的天氣現象判讀、等級與實測的對表、去重

## 回報時要附

- 報告的重點（五條以內）、最不可靠的地方、和提示詞不一樣的地方

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
