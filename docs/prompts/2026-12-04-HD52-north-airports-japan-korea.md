# HD52：冬季北方機場第一批——北海道・東北・北陸 10 個、韓國 2 個（51 → 63）

模型：Opus，強度高。`latest.json` 既有欄位不改名、不改型別；地區與機場照 H9／HD3 的機制加，不另起一套。網頁是 Duado HW28（這支合併後開）；
第二批中國北方 10 個是 HD53（這支合併後才開，兩支都改 `airports.json`，不能同時跑）。

先讀：`docs/worklog/2026-12-04.md`（Shawn 的決定與主對話的提案）、`docs/prompts/2026-10-19-H9-41-airports.md`、`2026-10-19-HD3-ten-airports-ishigaki.md`
（加機場的做法與回報格式）、`2026-10-19-HD8-weather-types.md`（雪、霧的規則）、`2026-10-20-HD9-jma-snow-warning.md`（JMA 大雪警報與 `jmaArea`）、
`airports.json`、`src/hongthai/config.py`（`load_airports` 的檢查、`WN3_EXCLUDED_REGIONS`）、`sources/jma.py`、韓國氣象廳警報的接法（HD29，經 WMO SWIC，
只列出不改等級）、README「機場」「Open-Meteo 用量」「時間預算」。

## 1. 地區與機場（Shawn 2026-12-04 定案名單；地區分法是主對話提案、照建議）

**新地區 `japan-north`**，接在 `japan` 之後、`korea` 之前：

| 語言 | 名稱 |
| --- | --- |
| zh-TW／zh-HK | 北海道・東北・北陸 |
| zh-CN | 北海道・东北・北陆 |
| en | Hokkaido, Tohoku & Hokuriku |

- **現有的新千歲（RJCC／CTS）、仙台（RJSS／SDJ）從 `japan` 搬到 `japan-north`**（`region` 的值變、欄位不變）；`japan` 剩 6 個（鹿兒島、福岡、關西、中部、羽田、成田），名稱不改
- `japan-north` 共 12 個，順序由北到南：稚內、女滿別、旭川、釧路、新千歲、函館、青森、花卷、仙台、新潟、富山、小松

| 機場 | ICAO／IATA | zh-TW・zh-HK | zh-CN | en |
| --- | --- | --- | --- | --- |
| 稚內 | RJCW／WKJ | 稚內 | 稚内 | Wakkanai |
| 女滿別 | RJCM／MMB | 女滿別 | 女满别 | Memanbetsu |
| 旭川 | RJEC／AKJ | 旭川 | 旭川 | Asahikawa |
| 釧路 | RJCK／KUH | 釧路 | 钏路 | Kushiro |
| 函館 | RJCH／HKD | 函館 | 函馆 | Hakodate |
| 青森 | RJSA／AOJ | 青森 | 青森 | Aomori |
| 花卷 | RJSI／HNA | 花卷 | 花卷 | Hanamaki |
| 新潟 | RJSN／KIJ | 新潟 | 新潟 | Niigata |
| 富山 | RJNT／TOY | 富山 | 富山 | Toyama |
| 小松 | RJNK／KMQ | 小松 | 小松 | Komatsu |

**韓國（`korea`，接在現有 4 個之後）**：大邱 RKTN／TAE（大邱／大邱／Daegu）、清州 RKTU／CJJ（清州／清州／Cheongju）。
務安（MWX）**不加**：2024-12-29 事故後一直關閉、沒有重開日期（主對話 12/4 查證）；台灣直飛大邱（泰瑞航空）、清州（Aero K）冬季班表都有。

- ICAO／IATA、座標、時區（`Asia/Tokyo`、`Asia/Seoul`）逐一對 OurAirports 核對，和上表不一樣的在回報裡列出（以 OurAirports 為準）
- 跑道照 H9 的規則（`runwaySource: "ourairports"`；平行跑道併組、關閉的不算、短於最長跑道一半的不算、沒方位用跑道頭座標算）
- **`WN3_EXCLUDED_REGIONS` 一定要加 `japan-north`**（Google 條款：日本、南韓不能提供 WeatherNext 3；HD43）。加測試：`japan-north`、`korea` 的每個機場
  `wn3_allowed` 是 False、`latest.json` 沒有 wn3 那筆——這條漏了就是違反條款
- README 機場清單、ORCHESTRATOR「這個 repo 做什麼」、所有寫死「51 個」「九個地區」「日本 8 個」「15 個機場（WN3 排除）」的文件與測試改掉（先 grep）

## 2. 官方警報

- 日本 10 個：`warningSources: ["jma"]`、`jmaArea`（`office`＋市町村 `class20`＋`name`／`enName`），照 HD9 的做法從 JMA 的 area 定義查機場所在的市町村
  （女滿別在大空町、花卷在花卷市、稚內在稚內市…），逐一列在回報裡；大雪警報 → 中、大雪特別警報 → 高、暴風雪警報只列出（HD9 的規則不改）。
  暴風雪特別警報（代碼 32）HD9 時沒接、還在等 Shawn 決定（pending），這支不接
- 韓國 2 個：`warningSources: ["kma"]`，照現有 4 個韓國機場的接法（HD29：只列出、不改等級）；HD29 若是用行政區或多邊形對應，補上這兩個機場需要的對應資料

## 3. 每個來源都要確認放得下（逐項在回報寫實測或估算）

1. **TAF／METAR**：一次請求加到 63 站；哪幾個沒有 TAF（或只有部分時段）實測後寫進 README 那張表。沒有 TAF 的機場官方層怎麼退到模式層照現有規則
2. **Open-Meteo**：README 算過 51 個機場時 build 每報的權重約 505、一天約 2,346。63 個機場重算（HD53 之後 73 個也先估）：每日上限 10,000、**每分鐘 600**——
   一報的請求若集中在同一分鐘會不會超過 600？會的話照現有的節流方式分批（不要加新套件），並把算式更新到 README。`longrange.yml` 的用量一起重算
3. **GRIB（GFS／AIGFS／ECMWF／AIFS）**：NOMADS 備援框由機場座標算，北界會到稚內（約 45.4°N），確認一個框的檔案大小與下載時間；
   `BUDGET_S` 各來源的時間夠不夠、整個 build 會不會超過 45 分（現在約 6–8 分），不夠就調並寫明
4. **WeatherNext 2 系集／ICON／JMA（Open-Meteo）**：新機場都有資料嗎（JMA MSM 的範圍、ICON 全球）
5. **分享預覽圖**：63 張；Pages 的大小
6. **遠期關注、颱風暴風圈進入時間、航班統計**：新機場沒有航班資料來源（照舊標沒有）；其他自動涵蓋的確認一下
7. **雪的門檻**：HD8 的雪／結冰門檻不改。北海道的機場冬天幾乎天天下雪：用最近幾報的模式資料試算新機場會有多少格亮「中」以上，把結果寫在回報裡
   （**只回報，不調門檻**——要不要為雪國機場另訂門檻是 Shawn 的決定）

## 4. AI 評論的預算（Shawn：每月上限 US$30 不變）

- 現況（`tools.ai_cost` 11/12–12/3，51 個機場、一天 1 報）：Claude 249 次 US$22.94（約 US$31／月、每次 US$0.092）、Gemini 243 次 US$14.18
  （約 US$19／月、每次 US$0.077）；平均每天約 11 次。冬天北方機場常亮燈，不擋的話會超過
- **這支先把防線做好、數字用保守值**：`DAILY_CAP` 從 160 改成 **10**（每個模型每天；10 × US$0.092 × 30 ≈ US$28）。確認到上限時的行為：
  `ai/select.py` 的排序本來就是等級高的在前、同級看第一個達到那級的格早的在前——每天的名額要照這個順序給（不是照 `airports[]` 的順序先到先得），
  排不到的機場兩顆燈 `status: "error"`、`error: "daily_cap"`（網頁顯示資料不足）。颱風而且有高時一天 2 報：兩報共用當天的 10 次，晚上那報至少留幾次的做法你提案
- 最後的數字（上限 10 還是別的）Shawn 還沒定（pending）；做成 `ai/config.py` 一個常數，之後改一行就好

## 測試

- `load_airports`：63 個、10 個地區、順序檢查；CTS、SDJ 在 `japan-north`
- WN3：`japan-north`、`korea` 全部排除（見上）
- JMA：新機場的 `jmaArea` 對得到警報（用 HD9 的假電文改地區代碼）
- AI：到每日上限時照等級排序給名額、其餘 `daily_cap`
- 現有測試裡寫死機場數、地區數的更新

## 回報時要附

- 12 個機場的核對表（OurAirports 的 ICAO／IATA／座標／跑道、`jmaArea`、有沒有 TAF）
- 第 3 節七項的實測或估算、build 時間
- 雪的試算（各新機場最近幾報亮中以上的格數）
- 給網頁（HW28）的清單：新地區 id 與名稱、搬地區的兩個機場、有沒有新的 `warnings[].kind` 或新欄位
- 和提示詞不一樣的地方

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
