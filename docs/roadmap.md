# HongTai 路線圖

做什麼、先做什麼看這份（2026-11-10 建立，比照 Duado 的 `docs/roadmap.md`）。**排序由 Shawn 決定**；主對話的排法先照建議做（可以反悔、不花錢、不對外的），
要 Shawn 決定的題目放 Duado repo `docs/pending.md` 的「HongTai」段。做完的從這裡拿掉，寫進當天日誌。

規則：**現在**是已經開工的；**下一個**輪到才寫提示詞；**之後**確定要做但還沒排；**點子箱**一行就好。

## 現在（2026-12-26）

| 代號 | 做什麼 | 模型 | 只動 |
| --- | --- | --- | --- |
| HD67 觀察 | 側風改用平均風（12/26 上線）：1/2 第三次比對，誤報少 18%、抓到的也少 6%，先維持；一月底冬季回顧一起定案 | — | `docs/worklog/2027-01-02.md` |
| （擬稿） | 颱風薔琵驗證頁與 FB 貼文：Shawn 逐句看稿中；定稿後開 HW27（`duado.app/hongthai/report/29w`） | — | — |

## 下一個

1. **切換到不靠 Open-Meteo 的來源**（HD64 做好了、預設不開）：切換日等 Shawn 決定（pending）；試抓成功（HD68，13.7 秒、沒缺檔）；比對過了，**先不要切**：先把陣風改成逐時、存 14 天逐機場的試抓（`docs/surveys/2026-12-30-direct-compare.md`）、改 Duado 網頁的出處
2. **改名「行雲」／Hsingyun＋搬到 `hsingyun.com`**（Duado spec 第 16 節「改名與獨立網域」；**Shawn 12/6 定案**，取代 HongTai／`hongtai.app`；網域他已經有）：
   開工條件（HD57～HD59 合併、發布穩定）已經滿足；開工前先問對外文字的清單（pending）；商標「行雲及圖」12/6 查過、沒有延展申請，2027/2/15 之後再查一次。順序：
   HW25（前置）→ Duado 總指揮加建置目標與轉送 → 改名、副標題（HW，編號到時再排）、canonical、sitemap、隱私頁 → HD48 分享圖上的名稱與網址 →
   `duado.app/hongthai/...` 301 → Search Console、送 sitemap
3. **回測之後的校準**：HD46 的報告 11/11 出來了；要不要調門檻在 pending（建議先不調，等下一個颱風；HD65 的模擬也支持先不調）

## 之後

- 一月底的第二次冬季回顧：同一個工具，加上 HD66 存的北方機場 METAR 與航班取消；TAF 陣風門檻、HD67 要不要留、北方大雪為什麼漏（稚內 12/26、1/1）那時再看
- WN3 內部檢視頁（`admin.duado.app`，Duado 總指揮；Shawn 要先建只讀服務帳號 `hongthai-wn3-reader`）
- 下一個影響範圍內機場的颱風：`events.json` 加一筆、照 29W 的流程保存與出報告
- 還沒排的來源：FNV3／WeatherNext Cyclones 路徑、日本機場警報（JMA bosai）、華南與馬尼拉

## 點子箱

- 「Sunhong Studio 出品」：公司成立後頁尾與關於頁才寫
- 等級從「風險」改叫「機率」：要回測校準站得住才談
