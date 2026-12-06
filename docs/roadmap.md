# HongTai 路線圖

做什麼、先做什麼看這份（2026-11-10 建立，比照 Duado 的 `docs/roadmap.md`）。**排序由 Shawn 決定**；主對話的排法先照建議做（可以反悔、不花錢、不對外的），
要 Shawn 決定的題目放 Duado repo `docs/pending.md` 的「HongTai」段。做完的從這裡拿掉，寫進當天日誌。

規則：**現在**是已經開工的；**下一個**輪到才寫提示詞；**之後**確定要做但還沒排；**點子箱**一行就好。

## 現在（2026-12-04）

| 代號 | 做什麼 | 模型 | 只動 |
| --- | --- | --- | --- |
| HD57 | 發布 job 驗證收集端的 patch（R2）：`base` 在歷史上、路徑與檔案類型清單、重跑不重複、衝突不整批丟 | Fable 5.2 高 | 三支 workflow 的 publish、`tools/` |
| HD58 | Open-Meteo 429：記診斷、預報與系集各自成敗、失敗的沿用上一報（R3） | Opus 高 | `sources/openmeteo.py`、`build.py`、測試 |
| HD59 | HD56 的補強：上傳前檢查驗值、`model: wn3`、`.jsonl`；日誌不印原始例外 | Opus 高 | `tools/check_wn3_public.py`、測試、`run.py`／`build.py` 的日誌 |
| HD53 | 北方機場第二批：中國北方 10 個（63 → 73，`north-china`） | Opus 高 | `airports.json`、`config.py`、README、測試 |
| （擬稿） | 颱風薔琵驗證頁與 FB 貼文：Shawn 逐句看稿中；定稿後開 HW27（`duado.app/hongthai/report/29w`） | — | — |

## 下一個

0. **冬季北方機場接續**（Shawn 12/4）：Duado HW28 網頁新地區（HD53 合併後開；含颱風地圖範圍北界 50.5）；北方機場「下雪的低能見度算成霧」怎麼處理（pending）
2. **改名 HongTai＋搬到 `hongtai.app`**（Duado spec 第 16 節「改名與獨立網域」）：**Shawn 11/11 決定先不買網域，往後排**。順序：
   HW25（前置）→ Duado 總指揮加建置目標與轉送 → 改名、副標題（HW，編號到時再排）、canonical、sitemap、隱私頁 → HD48 分享圖上的名稱與網址 →
   `duado.app/hongthai/...` 301 → Search Console、送 sitemap
3. **回測之後的校準**：HD46 的報告 11/11 出來了；要不要調門檻在 pending（主對話建議先不調，等下一個颱風）

## 之後

- WN3 內部檢視頁（`admin.duado.app`，Duado 總指揮；Shawn 要先建只讀服務帳號 `hongthai-wn3-reader`）
- 下一個影響範圍內機場的颱風：`events.json` 加一筆、照 29W 的流程保存與出報告
- 還沒排的來源：FNV3／WeatherNext Cyclones 路徑、日本機場警報（JMA bosai）、華南與馬尼拉

## 點子箱

- 「Sunhong Studio 出品」：公司成立後頁尾與關於頁才寫
- 等級從「風險」改叫「機率」：要回測校準站得住才談
