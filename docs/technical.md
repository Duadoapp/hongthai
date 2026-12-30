# HongThai 技術說明

> 這份是資料管線的完整技術文件（原本在 README 裡，2026-12-14 搬到這裡）。專案簡介、怎麼跑、怎麼參與見 [README](../README.md)。

台灣、華東、華南・港澳、華北・東北、沖繩、日本、北海道・東北・北陸、韓國、越南、菲律賓、關島・帛琉十一個地區 73 個機場（下面「機場」）未來 5 天的
**停飛風險**等級：強風（含分跑道的側風），第五階段（HD8）起加大雨／雷雨、大雪／結冰、濃霧／低雲。
每天四次抓氣象資料，輸出一份 `latest.json`，用 GitHub Pages 發布：

<https://duadoapp.github.io/hongthai/latest.json>

給 [duado.app/hongthai/](https://duado.app/hongthai/) 的網頁讀（網頁在 Duado 那邊，不在這個 repo）。
JSON 格式是和網頁的契約，見下面「輸出」；欄位名稱與型別不能改，要加欄位可以。

> **免責**：這是用公開氣象資料自動算的參考資訊，預報有誤差。航班是否停飛以航空公司與機場公告為準，
> 依此做的任何決定由使用者自行負責。

## 機場

第三階段（H9，2026-10-19）起 41 個、分六個地區，HD3 再加三個地區十個機場（51 個、九個地區）；HD52（2026-12-05，
冬季北方機場第一批）新開 `japan-north`「北海道・東北・北陸」（接在 `japan` 之後、`korea` 之前；新千歲、仙台從
`japan` 搬過來）、加十個日本機場與韓國大邱、清州（63 個、十個地區）；HD53（2026-12-06，第二批）新開
`north-china`「華北・東北」（接在 `south-china-hkmo` 之後、`okinawa` 之前）十個機場，共 **73 個、十一個地區**。
名單是 Shawn 指定的（台灣有定期直飛；冬季北方機場是 Shawn 12/4 定的，不一定都有直飛），ICAO／IATA 逐一對過
OurAirports（H9 的 41 個是 2026-10-18 的資料、HD3 的 10 個是 2026-10-18 18Z 下載的、HD52 的 12 個是 2026-12-05
下載的、HD53 的 10 個是 2026-12-05 23Z 下載的，73 個都一致；青島是 2021 年啟用的膠東機場、煙台是蓬萊機場，
OurAirports 的 ZSQD／ZSYT 已經是新機場的座標）。務安（MWX）不加：
2024-12-29 事故後一直關閉、沒有重開日期。`latest.json` 的 `regions` 與 `airports[]` 照下表的順序：

| 地區 id | 地區 | 機場 |
| --- | --- | --- |
| `taiwan` | 台灣 | 桃園 RCTP/TPE、松山 RCSS/TSA、高雄 RCKH/KHH、台中 RCMQ/RMQ、台南 RCNN/TNN、花蓮 RCYU/HUN、台東 RCFN/TTT、澎湖 RCQC/MZG、金門 RCBS/KNH、馬祖南竿 RCFG/LZN |
| `east-china` | 華東 | 上海浦東 ZSPD/PVG、上海虹橋 ZSSS/SHA、杭州 ZSHC/HGH、寧波 ZSNB/NGB、溫州 ZSWZ/WNZ、福州 ZSFZ/FOC、廈門 ZSAM/XMN、泉州 ZSQZ/JJN |
| `south-china-hkmo` | 華南・港澳 | 潮汕 ZGOW/SWA、深圳 ZGSZ/SZX、廣州 ZGGG/CAN、香港 VHHH/HKG、澳門 VMMC/MFM、珠海 ZGSD/ZUH、海口 ZJHK/HAK、三亞 ZJSY/SYX |
| `north-china` | 華北・東北 | 哈爾濱 ZYHB/HRB、長春 ZYCC/CGQ、長白山 ZYBS/NBS、瀋陽 ZYTX/SHE、北京首都 ZBAA/PEK、北京大興 ZBAD/PKX、天津 ZBTJ/TSN、大連 ZYTL/DLC、煙台 ZSYT/YNT、青島 ZSQD/TAO（由北到南） |
| `okinawa` | 沖繩 | 那霸 ROAH/OKA、石垣 ROIG/ISG、宮古 ROMY/MMY |
| `japan` | 日本 | 鹿兒島 RJFK/KOJ、福岡 RJFF/FUK、關西 RJBB/KIX、中部 RJGG/NGO、羽田 RJTT/HND、成田 RJAA/NRT |
| `japan-north` | 北海道・東北・北陸 | 稚內 RJCW/WKJ、女滿別 RJCM/MMB、旭川 RJEC/AKJ、釧路 RJCK/KUH、新千歲 RJCC/CTS、函館 RJCH/HKD、青森 RJSA/AOJ、花卷 RJSI/HNA、仙台 RJSS/SDJ、新潟 RJSN/KIJ、富山 RJNT/TOY、小松 RJNK/KMQ（由北到南） |
| `korea` | 韓國 | 濟州 RKPC/CJU、釜山 RKPK/PUS、仁川 RKSI/ICN、金浦 RKSS/GMP、大邱 RKTN/TAE、清州 RKTU/CJJ |
| `vietnam` | 越南 | 河內 VVNB/HAN、胡志明 VVTS/SGN、峴港 VVDN/DAD、芽莊（金蘭）VVCR/CXR、富國島 VVPQ/PQC |
| `philippines` | 菲律賓 | 馬尼拉 RPLL/MNL、宿霧 RPVM/CEB、克拉克 RPLC/CRK |
| `guam-palau` | 關島・帛琉 | 關島 PGUM/GUM、帛琉 PTRO/ROR |

- 73 個都用全球資料：ECMWF、GFS、TAF／METAR（有的話）、跑道側風
- 官方警報：台灣十個看中央氣象署、香港看天文台、澳門看 SMG、關島看美國國家氣象局（NWS，HD3）、日本 6 個、
  北海道・東北・北陸 12 個與沖繩 3 個看日本氣象廳（JMA，HD9 大雪警報；HD27 起暴風、大雨警報只列出）；HD29 起中國大陸 14 個（HD53 起 24 個）、韓國 6 個（HD52 起）、
  菲律賓 3 個經 WMO SWIC 看中國氣象局、韓國氣象廳、PAGASA（**只列出、不升級**）；越南 5 個、帛琉還沒接（越南 SWIC
  沒有、帛琉 NWS 查不到，見下面「資料來源與授權」），`airports[].official.warnings` 是 `false`、`warnings` 是 `[]`
- **沒有 TAF 的機場**（2026-10-18 實測 AviationWeather）：花蓮 RCYU、金門 RCBS、馬祖 RCFG、溫州 ZSWZ、
  泉州 ZSQZ、珠海 ZGSD、宮古 ROMY。這幾個 `taf: null`，官方層只剩 METAR 與警報：METAR 在 3 小時內時
  **第一格由 METAR 單獨撐起**（HD13，`official.kind: "metar"`），之後 0–30 小時沒有警報的格以模式為準。
  AviationWeather 只有宮古有 METAR；**金門、馬祖用中央氣象署局屬站觀測（`O-A0003-001`，金門 467110、
  馬祖 467990）當 METAR**（HD13，`metar.source: "cwa"`）；花蓮、溫州、泉州、珠海四個 METAR 也沒有
  （`metar: null`）。HD3 加的十個（越南、菲律賓、關島、帛琉）2026-10-18 18Z 一次請求 51 站實測都有 TAF 與 METAR。
  HD52 加的十二個（2026-12-05 17Z 一次請求 63 站實測，再用 `date` 往回查 12/4 20Z–12/5 08Z）：**稚內 RJCW 沒有 TAF**
  （查過的時間都沒有），METAR 只在機場開放時間（約 23:30–09:00Z，日本時間 08:30–18:00）有，晚上那幾報 METAR
  超過 3 小時就不算、第一格也撐不起來，只剩 JMA 警報與模式層；其他十一個都有 30 小時的 TAF（日本 6 小時一報、
  大邱與清州也是 30 小時）與 METAR。
  HD53 加的十個（2026-12-05 23Z 實測；長白山、煙台的 TAF 再用 `date` 往回查 11/30–12/5 七個時間、METAR 往回查 7 天）：**長白山 ZYBS、煙台 ZSYT
  TAF 與 METAR 都沒有**（長白山不在 AviationWeather 的站表；煙台在站表裡但座標還是舊的萊山機場、只標 METAR，
  實際上一筆都沒有），這兩個 `taf`／`metar` 都是 `null`，官方層只剩中國氣象局預警（只列出），等級看模式層；
  其他八個都有 TAF（北京首都、大興、天津 30 小時，其他 24 小時）與 METAR（北京兩個、天津、大連、瀋陽每半小時，
  哈爾濱、長春、青島每小時）
- 航班取消／延誤統計（`cancellations.py`）只有桃園、松山、高雄、香港、澳門五個機場有來源

## 怎麼算

時間軸從「現在往前取整到 00／06／12／18Z」起，每格 6 小時、共 20 格（120 小時）。

風速一律用**節**（HD2，2026-10-19 起；1 m/s = 1.943844 節）：等級規則、log、之後的 AI 短評與預覽圖都用節，
模式陣風解析完就換算成節。`latest.json` 既有的 m/s 欄位（`hresGustMs`、`gustMs`）照出，另加節的欄位。

| 層 | 資料 | 規則（初版，保守，之後用實際紀錄校準） |
| --- | --- | --- |
| 模式（0–120 小時） | ECMWF HRES（IFS）10 米陣風與 10 米風（風只抓 6 小時整的時間點）、GFS 地面陣風與 10 米風、ECMWF 系集「10 米陣風 ≥ 10／15／25 m/s（≈ 19.4／29.2／48.6 節）機率」、ECMWF AIFS Single 與 NOAA AIGFS 的 10 米風（HD14）；Open-Meteo 的 DWD ICON（陣風）、JMA GSM（10 米風）、Google WeatherNext 2 系集 64 個成員的 10 米風（HD16）；HD33b 加 ECCC GEM、Météo-France ARPEGE、CMA GRAPES 三個**旁觀（不投票）**模式（Open-Meteo；UK Met Office 是 CC BY-SA 4.0，不放） | **八個模式投票**（HD14、HD16，下面「多模式投票」）：每個模式各自判——陣風（AIFS、AIGFS、JMA GSM、WeatherNext 2 用平均風 × 機場的係數估算）≥ 48 節高、≥ 37 節中；兩個系集只投高（IFS 系集陣風 ≥ 49 節機率 ≥ 30%、WeatherNext 2 估算陣風 ≥ 48 節的成員 ≥ 30% 投高、否則投低）。某一級的票（認為 ≥ 這一級的模式數）達到有資料模式數的一半就成立，取成立的最高 |
| 官方（0–30 小時） | TAF、METAR、香港天文台與澳門地球物理氣象局（SMG）熱帶氣旋信號、中央氣象署颱風警報、美國國家氣象局（NWS）關島的颱風／熱帶風暴警報與守視、日本氣象廳（JMA）日本與沖繩的大雪警報（HD9）與暴風、大雨警報（HD27）、中央氣象署陸上強風特報（HD27）、經 WMO SWIC 的中國氣象局、韓國氣象廳、PAGASA 警報（HD29） | 天文台／SMG 8 號以上 → 高、3 號 → 中；氣象署陸上颱風警報且機場在警戒區 → 高、海上警報（或陸上但不在警戒區）→ 中；NWS Typhoon Warning、Tropical Storm Warning → 高，Typhoon Watch、Tropical Storm Watch → 中；JMA 大雪特別警報、暴風雪特別警報（HD16）→ 高、大雪警報 → 中、暴風雪警報低（只列出），算 `snow`；日本氣象廳暴風、大雨警報與氣象署陸上強風特報只列出（low，HD27）；中國氣象局、韓國氣象廳、PAGASA 的警報只列出（low，HD29）；TAF 陣風 ≥ 48 節（或平均風 ≥ 35 節）→ 高、陣風 ≥ 37 節 → 中；TAF **只算產出時間之後還有效的時段**（HD7，見下面）；**沒有 TAF 的機場第一格可由 METAR（含氣象署觀測）單獨撐起**（HD13，見下面） |
| 側風（官方、模式各自） | TAF 各時段與 METAR 的風向風速；HRES、GFS、ICON 的 10 米風向配各自的陣風；AIFS、AIGFS、JMA GSM 的 10 米風向配平均風（HD67 以前配估算陣風）（WeatherNext 2 系集不算側風） | 含陣風側風 ≥ 33 節 → 高、≥ 27 節 → 中；和上面的陣風規則**取較高的等級**（模式層是每個模式各自取較高，再投票） |

- 門檻依據：陣風（TAF 與模式同一套）是桃園機場空橋規則——最大瞬間風速 37 節（蒲福 8 級）啟動空橋防護、
  48 節（10 級）空橋停用、55 節以上全部綁死；側風是窄體客機常見作業限制——737-800 濕跑道起飛約 27 節、
  乾跑道約 33 節。所有機場先用同一套，之後找到個別機場的作業標準再在 `airports.json` 覆寫
- NWS 的對等級（Shawn 2026-10-19 定案）：Warning 是確定會有（Tropical Storm Warning＝36 小時內持續
  34–63 節，等同天文台 8 號、也超過 TAF 平均風 ≥ 35 節＝高的規則），Watch 是可能會有
- 系集：ECMWF 開放資料的機率產品只有 ≥ 10／15／25 m/s，沒有 37 節的，所以系集只投「高」那一輪
  （`p49Kt` ≥ 30% 投高、否則投低；判中時不算分母，HD14）。`p29Kt` 只輸出、不進規則；
  `p37Kt` 一律 `null`（之後另一支 HD 用 GEFS 系集成員自己算）

- 側風分量＝含陣風的風速（有陣風用陣風，沒有用平均風）× |sin(風向 − 跑道方位)|，每條跑道兩個方向取小的，
  再取所有跑道裡**最小**的（還有一條能用就不算停飛）；風向可變（VRB）或沒有風向時側風＝風速本身
- HRES 的 10 米風只抓 00／06／12／18Z 的時間點（H10，減少下載量），每個陣風區間配**結束時間往後最近**
  的那個時間點的風向
- 0–30 小時以官方為準；官方與模式不同級標 `gap: true`
- 已經過去的 TAF 時段不算（HD7，2026-10-19）：TAF 的主時段、TEMPO、BECMG、PROB 都只算結束時間在產出時間
  之後的（跨過產出時間的照算），所以只影響第一格（現在所在的那格）。第一格的 TAF 時段全部已經過去時當作
  沒有 TAF：有警報就是「只有警報」的官方層（METAR 側風照算），沒有警報就退回模式
- 沒有 TAF 的機場（HD13，2026-10-19）：機場完全沒有 TAF（不是 HD7 那種「TAF 全部過去」）、METAR 在 3 小時內、
  而且風、能見度、雲幕、天氣至少有一樣 → **第一格**的官方層由 METAR 組成（`kind: "metar"`；`windKt`／`gustKt`／
  `crosswindKt`／`wx` 都從 METAR 來，風照 TAF 的陣風規則），警報照舊疊上去；之後的格照舊。用到的是金門、
  馬祖（氣象署觀測）與宮古；有 TAF 的機場完全不受影響
- `agreement`：HRES 與 GFS 的陣風落在同一級＝`agree`（HD14 起還是只看這兩個）
- `confirmed.json` 人工填的已確認停飛時段 → 該格 `level: "confirmed"`
- 門檻在 `airports.json`，細節（時間格怎麼對、警報套幾小時）寫在 `src/hongthai/assess.py` 開頭

### 多模式投票（HD14、HD16）

Shawn 2026-10-19 定案。模式層從「HRES、GFS 取較高（加系集撐高）」改成**投票**，官方層（TAF、METAR、警報）
照舊優先、`gap` 照舊（官方層等級和投票結果不同）：

- **八票**（`config.MODELS`，輸出順序）：`ifs`（ECMWF HRES）、`gfs`（NOAA GFS）、`ifs-ens`（ECMWF 系集）、
  `aifs`（ECMWF AIFS Single，AI 模式）、`aigfs`（NOAA AIGFS，AI 模式），HD16（2026-10-21 上線）加 `icon`
  （DWD ICON global）、`jma`（JMA GSM）、`wn2-ens`（Google WeatherNext 2 系集），後三個經 Open-Meteo
  （`src/hongthai/sources/openmeteo.py`）。每個模式一票、權重相同
- 每一類（`wind`、`rain`、`snow`、`fog`）各自投：某等級 L 的票＝這一類等級 ≥ L 的模式數，**票數 × 2 ≥
  分母就成立**，從高往低看，取成立的最高。分母＝這一格這一類**有資料**的模式；只有 1 個模式有資料就它決定
  （2 票裡 1 票也成立，和 HD14 以前兩個模式取較高一致）。四類的結果再取最高＝`model.level`
- **系集只投「高」**：`p49Kt` ≥ 30% 投高、否則投低；**判「中」時不算分母**（不然它永遠投低、把中的票拉下來）。
  所以系集單獨撐不起高（IFS 低、GFS 低、系集高 → 1 × 2 < 3 → 低）
- **WeatherNext 2 系集也只投「高」**（HD16，比照 IFS 系集）：64 個成員各自取格頭尾兩個時間點大的 10 米風 ×
  機場的 G＝估算陣風，≥ 48 節（`modelHighGustKt`）的成員比例（`models[].p49Kt`）≥ 30%（`ecP49High`）投高、
  否則投低，判中時不算分母；不投雨、雪、霧。那筆的 `windKt`／`gustKt` 是成員的中位數（估算）
- **沒有陣風的模式**（AIFS、AIGFS、HD16 起 JMA GSM）：10 米平均風 × **機場的係數 G**（HD18，下一段）估算
  陣風，標 `gustEstimated: true`，門檻同陣風。**側風用平均風算**（HD67，2026-12-26 Shawn 同意；
  `config.MEAN_CROSSWIND_MODELS`＝`aifs`、`aigfs`、`jma`，清空就改回用估算陣風；WeatherNext 3 照舊用估算陣風）：
  冬季回顧裡大連這種只有一個跑道方向的機場，側風乘了 G 之後常常假的達標。網頁與 AI 短評寫「估算陣風」。ICON 有自己
  的陣風（Open-Meteo 的「前一小時最大陣風」，一格取 6 個小時裡最大的）
- 雨：IFS（6 小時雨量，或系集 24 小時雨量 ≥ 50 mm 機率 ≥ 30%，就是 `model.ec.rain`）、GFS、AIFS、AIGFS、
  ICON、JMA GSM（逐時雨量加總，HD16）投；兩個系集不投雨
- 雪：**只有有降水型態的模式投**——IFS（`ptype`）、GFS（類別降水）、AIFS（6 小時降雪 ≥ 6 小時總降水的一半
  → `snow`，否則 `rain`，< 0.1 mm → `none`）、ICON 與 JMA GSM（HD16：格內有凍雨天氣碼 66／67 →
  `freezing_rain`、凍毛毛雨 56／57 → `freezing_drizzle`；否則降雪水當量（公分 ÷ 0.7）≥ 總降水的一半 → `snow`；
  其他同 AIFS）；AIGFS 沒有型態、不投（雪的分母不算它）。不用 2 米溫度猜型態
- 霧：只有 GFS 有能見度，**霧的分母永遠是 1**（GFS 說了算，最高到中，HD10）。Open-Meteo 的 ICON global、
  JMA GSM 能見度 2026-10-20 實抓全是 `null`（提示詞以為 ICON 有），所以 HD16 沒有改變霧的分母；哪天有值了
  會自動投（最高到中）。**旁觀模式不判霧**（HD33b，2026-10-25 主對話定案）：CMA GRAPES 有能見度，但旁觀模式的
  `levels.fog` 一律 `null`，能見度只照存 `visibilityM`
- **旁觀模式**（HD16，`Model.voting=False`）：照樣抓、照樣寫進 `models[]`（含 `levels`、`level`）與路徑檔，
  但**不算進任何一類的分母、不投票**（`vote.total` 不含它）；頂層 `models[].voting` 讓網頁標「旁觀，不投票」。
  HD16 的三票都投票，這個開關給 HD15 的 WeatherNext 3 與之後的新模式（先旁觀、累積紀錄再改成投票）
- **HD33b 的三個旁觀模式**（`voting=False`）：`gem`（ECCC GEM）、`arpege`（Météo-France ARPEGE）、`cma`
  （CMA GRAPES），經 Open-Meteo，**併在 ICON／JMA 那個預報請求**（請求數不變）。接在 `wn2-ens` 後面（第 9–11
  筆），數字與 `levels` 同 ICON（逐時，陣風取格內「前一小時最大陣風」的最大、雨量加總、型態看降雪與天氣碼）；
  三個都有自己的陣風（`gustEstimated: false`）；CMA 有能見度、GEM 和 ARPEGE 沒有。**旁觀模式不判霧**：等級只算風（陣風、側風）、雨、雪，
  和「模式的濃霧只看 GFS 能見度」一致；CMA 的能見度照存 `visibilityM`，不進 `levels`、`level`、`causes`（2026-10-25
  主對話定案）。**UK Met Office 不放**：它在 Open-Meteo 是
  **CC BY-SA 4.0**，ShareAlike 要求衍生資料用相同授權再發布，放進 `latest.json` 會牽動整份的授權（2026-10-25
  Shawn 定案），只在 HD33a 的 29W 報告比對（`data` 分支的回補檔）。**分母、票數、
  `level`、`vote.*`、`causes` 一律不變**；給 AI 的文字也不放它們（`Model.ai=False`，維持 8 個模式）。用 29W
  回補（HD33a）比過準確度後再決定投票或加權，**不照解析度加權**。某個模式單位不對或整欄沒有只丟掉它（那幾筆
  全 `null`、`sources.openmeteo.modelError`）；模式名失效（整個預報請求回 400）時只帶 ICON、JMA 再請求一次，
  兩票照投。不沿用舊資料（同 ICON／JMA）
- **WeatherNext 3**（HD15，`wn3`，`src/hongthai/sources/wn3.py`）：Google 的即時資料條款不准公開未修改的
  數字（下面「資料來源與授權」），多模式綜合成的衍生等級可以（附出處＋實驗性聲明，2026-10-28 Google 第三封回信）。
  `WN3_MODE` 預設 **`vote`（HD43，2026-10-28 Shawn 定案）**：WN3 **投一票**、只算進綜合燈號——
  - 每報照 `private` 抓最新的主報、整份（含數值與等級）寫進私人 bucket（`observe/<起報>.json`，內部檢視頁讀這份），
    另外把逐時數字存 `points/<起報>.json`；同一報之後的 build 從 `points/` 讀、不再查 BigQuery；最新一報還查不到時
    用私人 bucket 裡前一報的（`sources.wn3.stored: "previous"`、`latestError`）
  - 接在 HD33b 的三個旁觀模式後面（第 12 筆）；數字是逐時的 64 成員**中位數（p50）**10 米風，沒有陣風 → 同 JMA
    GSM 用平均風 × G 估算；雨量照投（HD49 起 Zarr 也讀逐時雨量，同其他有雨量、沒有降水型態的模式的門檻：
    6 小時 ≥ 60 mm 高、≥ 30 mm 中；讀不到時只投風，`sources.wn3.rain: false`）；沒有降水型態（不投雪）與能見度
    （不投霧）
  - **日本、南韓的 27 個機場**（`airports.json` 的 `region` 是 `okinawa`、`japan`、`japan-north`、`korea`，
    `config.WN3_EXCLUDED_REGIONS`；HD52 加 `japan-north` 與韓國兩個，以前 15 個）投票與 AI 都**不含** WN3，`models[]` 也沒有它那筆
  - `latest.json`、機場頁、`data` 分支、Pages、分享圖都**沒有** WN3 的數值與分項等級：每格 `models[]` 那筆只有
    `{"id": "wn3", "valuesHidden": true, "level": "low"|"medium"|"high"|null}`——**HD48（2026-11-11 Shawn 定案）起
    公開它自己的整體等級**（`level`，就是它投票用的那個：風、雨、雪、霧四類取最高，不另外算），分項 `levels`、數字、
    `run` 照舊不公開；`model.vote` 的票數照實算（含 WN3，推得出它投了什麼可以接受，門檻照舊公開）。build 記憶體裡
    那筆是完整的（投票、模式沿用的重算、3 小時格、AI 都用），寫出去之前才換掉（`build.hide_wn3`、
    `assess.public_slots`）。`WN3_PUBLIC_LEVEL=0`（repo Variable）關掉：那筆回到只有 `{"id", "valuesHidden"}`、
    頂層沒有 `levelPublic`，和 HD43 一樣
  - AI 拿得到 WN3 的等級（「多模式綜合」那段，`ai/prompt.py`；HD56 起只有等級、沒有數值），不准歸因（程式檢查＋重生，下面「AI 對決」）
  - 起報超過 121 小時（任何讀法下都是 CC BY 4.0）照舊每天搬進 `data` 分支的 `history/wn3/`
  `WN3_VOTING=0`：照樣藏值、只旁觀。`private`（HD15b）：只寫私人 bucket、`latest.json` 只有 `sources.wn3` 的
  中繼資料、不投票。`report-only`：只在事件期間抓 5 天前那一報寫 `history/events/<id>/wn3/` 與路徑檔。`observe`
  （**公開數值**）HD56 拿掉了：`WN3_MODE=observe` 當不認得的值、退回 `vote` 並印一行警告；`build.yml` 上傳 artifact
  之前另外跑 `tools/check_wn3_public.py`（公開的檔裡 `wn3` 那筆多了 `id`／`valuesHidden`／`level` 以外的鍵就失敗、
  不上傳）。HD15c 的 R2 旁觀等級 HD43 拿掉了。三個開關都是環境變數
  （Actions 的 repo Variables `WN3_MODE`、`WN3_VOTING`、`WN3_PUBLIC_LEVEL`），預設值在 `src/hongthai/config.py`；**repo Variable
  `WN3_MODE` 要沒設或設 `vote`**
- **不靠 Open-Meteo 的開關**（HD64，2026-12-26，**預設不切換**）：環境變數 `OPENMETEO_MODE`（三支 workflow 都讀同名的 repo
  Variable；沒設或不認得＝`openmeteo`）——
  - `openmeteo`：照舊，六個模式經 Open-Meteo
  - `direct`：完全不連 Open-Meteo。ICON 從 DWD 開放資料伺服器直接下載（`src/hongthai/sources/icon_dwd.py`），照樣投票；JMA GSM、
    WeatherNext 2 系集與三個旁觀模式從 `config.MODELS` 拿掉（不在 `models[]`、不算分母）。抓不到或超過預算時沿用上一份
    DWD 的 ICON（24 小時內），再久就少這一票；**不會自動退回 Open-Meteo**。缺檔只影響用到它的格：一格六個陣風檔缺一個，那格
    ICON 就不投風；陣風抓齊的格不到一半算整個失敗（HD69）
  - `off`：完全不連 Open-Meteo，六個都拿掉

  `direct`、`off` 時遠期關注的 WN2 系集不抓、`events backfill-openmeteo` 直接結束。分母的變化、用舊資料重算的燈號差別、各模式的授權
  與切換步驟在 [`docs/surveys/2026-12-26-openmeteo-exit.md`](surveys/2026-12-26-openmeteo-exit.md)；切換前的比對與結論在
  [`docs/surveys/2026-12-30-direct-compare.md`](surveys/2026-12-30-direct-compare.md)
- **Open-Meteo 失敗或逾時**（HD58 起）：預報（ICON、JMA GSM、三個旁觀模式）與系集（WeatherNext 2）兩個請求
  **各自成功、各自失敗**——預報成功、系集失敗時 ICON 等照這一報的票，只有 WN2 不是新的；反過來也一樣。失敗的那一半
  **沿用上一報**（同 `ecmwf` 的規則：同機場、同一格的 `models[]` 那幾筆，各模式的起報時間 `runs.<id>` 各自判斷
  24 小時，過期、新機場、上一報沒有的格照沒資料處理——那幾筆全 `null`、不算分母）。`sources.openmeteo.ok` 兩半都
  成功才是 `true`，否則 `false`＋`error`（失敗那一半的錯誤碼）；`parts` 記哪一半是這一報自己抓到的，沿用時多
  `reusedFrom`／`reusedParts`。429 時照回應的 `reason` 決定重試：每日、每小時、每月額度不等、直接沿用；每分鐘、
  同時連線過多或讀不出原因等 62 秒（有 `Retry-After` 就照它，等完會超過來源的預算就不等）再試一次。HD58 以前
  不沿用（怕把 24 小時前的 WeatherNext 2 當今天的票；63 個機場之後 3 報有 2 報 429，改成沿用、照 24 小時期限）
- `causes`：依據是模式層時用**投票後**各類的等級排（同級 `wind`、`snow`、`rain`、`fog`）
- `model.vote`：`total`（風那一類的分母，含系集、不含旁觀模式）、`high`（投高的數）、`medium`（等級 ≥ 中的數，
  不含兩個系集，同判中的規則）、`mediumTotal`（判中的分母，不含兩個系集與旁觀模式，HD24）、`low`（投低的數）、
  `level`（四類投票結果取最高，全無資料 `null`）、`thin`（風的分母 < 2）
- `model.ec`／`model.gfs`／`model.agreement` 欄位與值都不變（`ec.rain`、`gfs.fog` 等還是各自的等級）

### 估算陣風的係數（HD18、HD19）

Shawn 2026-10-20 定案，取代 HD14 的固定 1.4（`src/hongthai/gustfactor.py`）。拿 AIFS／AIGFS 去比同一格的
HRES 陣風不公平（颱風路線不同時同一格本來就差很多；GFS 自己的陣風也只有 IFS 的 0.76，IFS 陣風偏高、不能當
標準答案），所以改成**同一個模式自己的陣風 ÷ 平均風**：

- 定義：G＝陣風 ÷ 10 米平均風。IFS 用 HRES `10fg`（該格的 `hresGustKt`）÷ **格結束步長**的 √(u10²+v10²)；
  GFS 用 `GUST`（該格的 `gustKt`）÷ **同一時間點**（格內陣風最大那一點）的 10 米風速。同一模式、同一機場、
  同一格自己比自己，一格一個比例（兩位小數）
- **每個機場一個 G**：最近 **30 天**（`GUST_FACTOR_WINDOW_DAYS`）、每報每格的比例取**中位數**——**HD19 起
  只用 IFS 的樣本**（`gustfactor.G_SOURCE`；HD18 是 IFS 與 GFS 合在一起）；只收平均風 **≥ 10 節**的格
  （`GUST_FACTOR_MIN_WIND_KT`）；中位數夾在 **1.2～2.0**（`GUST_FACTOR_RANGE`，夾中位數、不夾樣本）
- **樣本不足的順序**（`gustFactorBasis`）：機場的 IFS 合格樣本 ≥ 40（`GUST_FACTOR_MIN_SAMPLES`）→
  `airport30d`；不然全部機場合併的 30 天 IFS 中位數（≥ 40）→ `all30d`；再不然這一報 IFS 的全體中位數（所有
  機場、所有格）→ `run`；這一報一個 ≥ 10 節的 IFS 格都沒有 → 固定 1.4（`GUST_FACTOR_DEFAULT`）→ `default`。**首報**（30 天窗裡
  只有這一報，例如 `history/gustfactor/` 還沒有）一律 `run`——那時「30 天」就是這一報，標 `airport30d`／
  `all30d` 會誤導
- `ecmwf`／`gfs` 失敗、沿用舊資料的那一報不寫新樣本（那個模式寫 `[]`），G 照 30 天窗算；AIFS／AIGFS 沿用
  舊數字時，用抄來的 `windKt` × **這一報**的 G 重算估算陣風，不沿用舊 G；側風是平均風的（HD67 起）不用換，還是估算陣風的舊報除以那一報的 G
- **IFS 與 GFS 定義不同**：`10fg` 是時段內最大陣風（0–90 小時是前 1 小時、之後前 3／6 小時），`GUST` 是
  時間點的陣風。HD18 先合在一起取中位數；首報 IFS 中位數約 1.65、GFS 約 1.27，**HD19（Shawn 2026-10-20 定案）
  起只用 IFS**——每格看的是 6 小時內最大陣風，和 `10fg` 一致，颱風季不想讓 AI 模式再偏低一個月。**GFS 樣本
  照存**（`history/gustfactor/<YYYY-MM>.jsonl` 格式不變），報表照樣 IFS、GFS **分開印**，30 天後用
  `tools/gust_factor_report.py`（下面「怎麼跑」）一起檢討、對 METAR 驗證；AI 模式仍系統性偏低再加第二層修正
- `history/gustfactor/latest.json` 多 `"source": "ifs"`（G 用哪個模式的樣本；之後改回合併或改 GFS 改
  `G_SOURCE`，網頁不用動）；`n` 是 IFS 的樣本數（和門檻 40 比的是它），`nIfs`、`nGfs` 照寫（`nGfs` 只是備查）

### 新天氣種類（第五階段，HD8）

Shawn 2026-10-19 定案、**先求能跑**，門檻累積一個月紀錄再調。三類：`rain`（大雨＋雷雨）、`snow`（大雪＋
結冰）、`fog`（濃霧＋低雲幕）；颱風帶來的雨歸 `wind`（就是上面的規則）。**燈號還是一種「停飛風險」等級**：
每一層的等級＝風（陣風、側風、風的警報）與三類取最高，不是一種天氣一顆燈；種類只用在每格的 `causes`、
預覽圖小字與 AI 短評。原則：**貼近實際會停飛的情況，只會延誤的不升級、只寫進依據**。單位：雨量毫米、
能見度公尺、雲底呎、溫度 °C。

官方層（TAF 各時段與 METAR；只算 HD7 的「還有效且重疊」的時段；METAR 只進第一格、觀測 3 小時內，而且
該格要有 TAF，或由 METAR 撐起（HD13）——只有警報的格 `wx` 是 `null`）。每個時段各自判（雷雨和能見度要在同一個時段），一格取最高：

| 類 | 高 | 中 | 不升級（低） |
| --- | --- | --- | --- |
| `rain` | 冰雹：現象含 `GR`（TSGR、+TSGR、GR、SHGR） | `+TSRA`（`+TS` 開頭且含 RA）；或含 `TS` 且能見度 ≤ 1600 公尺 | TS、TSRA、SHRA、+SHRA |
| `snow` | `FZRA`、`FZDZ`、`PL`（任何強度）；`+SN`、`+SHSN` | `SN`／`SHSN`（不是 `-`／`+`）且能見度 ≤ 1600 公尺 | -SN；SN 但能見度 > 1600；FZFG 不走這裡 |
| `fog` | 能見度 < 400 公尺或雲底 ≤ 100 呎 | 能見度 < 1000 公尺或雲底 ≤ 200 呎 | 其他（任何原因的低能見度都算，FG／BR／FZFG／HZ／SN 都一樣；沒報不算） |

模式層（每格）：

| 類 | 高 | 中 | 資料 |
| --- | --- | --- | --- |
| `rain` | 6 小時雨量 ≥ 60 mm | ≥ 30 mm；IFS 另外看 EC 系集「24 小時雨量 ≥ 50 mm」機率 ≥ 30%（`p24hRain50`，24 小時窗取包住這格的最小值，同 `p49Kt`） | ECMWF `tp`（6 小時差）、`tpg50`；GFS `APCP` 6 小時那桶；HD14 起 AIFS `tp`（6 小時差）、AIGFS `APCP` |
| `snow` | 降水型態是雪（`snow`／`wet_snow`／`rain_snow`）且 6 小時水當量 ≥ 10 mm；凍雨類（`freezing_rain`／`freezing_drizzle`／`ice_pellets`）且 ≥ 1 mm | 雪且 ≥ 5 mm | ECMWF `ptype`、GFS 類別降水、AIFS 降雪比例（HD14）；各模式各自算（小雪不升級，和官方層一致） |
| `fog` | **沒有**（模式層的霧只到中，HD10） | GFS 能見度 < 1000 公尺（< 400 公尺也只是中）；**北方三個地區還要同一格的官方層也判霧**（HD61，見下面） | **只有 GFS**（ECMWF 開放資料沒有能見度）；到高要官方層（TAF／METAR）真的報霧或低雲幕 |

- 一格的雨量、降水型態是「格結束時間」那個時間點的（EC 是 `tp` 的差、GFS 是前 6 小時那桶）；GFS 能見度
  取格頭尾兩個時間點的最小值。`model.agreement` **還是只看陣風**（值域不變）
- HD14 起每個模式各自判出三類的等級，模式層的結果是投票（上面「多模式投票」）；表裡的門檻不變

官方警報（新）：

| 來源 | 種類（`kind`） | 等級 |
| --- | --- | --- |
| 香港天文台 | 黑色暴雨警告信號 `rainstorm_black` | 中 |
| 香港天文台 | 紅色暴雨警告信號 `rainstorm_red`、雷暴警告 `thunderstorm` | 低：**只列出、不升級**（黃雨不列） |
| 中央氣象署 | 天氣特報「大豪雨」「超大豪雨」且機場的縣市在範圍 `cwa_heavy_rain` | 中（大雨、豪雨特報不算） |
| 中央氣象署 | 天氣特報「濃霧」且機場的縣市在範圍 `cwa_dense_fog`（HD13，台灣十個機場都適用） | 中 |
| 日本氣象廳 | 機場所在市町村的大雪警報 `jma_heavy_snow`（HD9，日本 6 個＋北海道・東北・北陸 12 個（HD52）＋沖繩 3 個） | 中 |
| 日本氣象廳 | 大雪特別警報 `jma_heavy_snow_emergency`、暴風雪特別警報 `jma_snowstorm_emergency`（HD16） | 高 |
| 日本氣象廳 | 暴風雪警報 `jma_snowstorm` | 低：**只列出、不升級**（大雪注意報、風雪注意報不列） |
| 日本氣象廳 | 暴風警報 `jma_storm`、暴風特別警報 `jma_storm_emergency`（HD27） | 低：**只列出、不升級**（強風注意報不列） |
| 日本氣象廳 | 大雨警報 `jma_heavy_rain`、大雨危険警報 `jma_heavy_rain_danger`、大雨特別警報 `jma_heavy_rain_emergency`（HD27） | 低：**只列出、不升級**（大雨注意報不列） |
| 中央氣象署 | 天氣特報「陸上強風」且機場的縣市在範圍 `cwa_strong_wind`（HD27，台灣十個機場都適用） | 低：**只列出、不升級** |
| 中國氣象局（經 WMO SWIC） | 颱風 紅／橙／黃／藍 `cma_typhoon_<顏色>`、大風 紅／橙／黃 `cma_gale_<顏色>`、暴雨 紅／橙 `cma_rainstorm_<顏色>`、大霧 紅／橙 `cma_fog_<顏色>`（HD29，中國大陸 14 個機場，機場所在的縣、地市、省在範圍）；HD53 加冬天三種：暴雪 紅／橙／黃 `cma_blizzard_<顏色>`、道路結冰（含吉林、黑龍江的「道路冰雪」）紅／橙／黃 `cma_road_icing_<顏色>`、寒潮 紅／橙／黃 `cma_cold_wave_<顏色>`（中國大陸 24 個機場） | 低：**只列出、不升級**（大風、暴雪、道路結冰、寒潮的藍色，暴雨與大霧的黃藍色不列） |
| 韓國氣象廳（經 WMO SWIC） | 颱風警報／注意報 `kma_typhoon_warning`／`_advisory`、強風警報／注意報 `kma_strong_wind_warning`／`_advisory`、豪雨警報 `kma_heavy_rain_warning`、大雪警報 `kma_heavy_snow_warning`（HD29，韓國 4 個機場，CAP 多邊形加 5 公里） | 低：**只列出、不升級**（豪雨、大雪注意報與風浪等不列） |
| PAGASA（經 WMO SWIC） | 熱帶氣旋風球 1–5 號 `pagasa_tcws_<n>`、豪雨紅色警報 `pagasa_rainfall_red`（HD29，菲律賓 3 個機場，機場所在的省碼） | 低：**只列出、不升級** |

- 前三列與 JMA 大雨三種算 `rain`、濃霧特報算 `fog`、JMA 雪的四種算 `snow`，其他（颱風、熱帶氣旋信號、
  JMA 暴風兩種、陸上強風特報）算 `wind`；HD29 的中國暴雨、韓國豪雨、PAGASA 豪雨紅色算 `rain`，中國大霧算
  `fog`，韓國大雪算 `snow`，颱風、大風、強風、風球算 `wind`。**低的警報不會自己撐起官方層**：一格沒有
  TAF、只有低的警報時 `official` 是 `null`、退回模式；有 TAF 或有中以上的警報時照舊，
  `official.warnings[]` 列全部（含低的）。天文台 1 號信號也是低，HD8 起一樣照這條
- JMA HD9 只接雪；暴風雪特別警報（代碼 `32`）HD16 起接（Shawn 2026-10-20 19:04，和大雪特別警報同級）。
  **HD27（Shawn 2026-10-22，颱風 29W）起暴風（`05`、`35`）、大雨（`03`、危険警報 `43`、`33`）警報與氣象署
  陸上強風特報只列出（low）**：29W 驗證期間不能動到等級，所以任何一格的 `level` 都不會因為這幾種改變；
  升級與否 29W 報告後再談。注意報、波浪、高潮、洪水、土砂災害不接。澳門、越南這階段不加警報
- **HD29（Shawn 2026-10-22 02:21，颱風 29W）起中國氣象局、韓國氣象廳、PAGASA 的警報經 WMO SWIC 接入，
  全部只列出（low）**，理由和 HD27 一樣（29W 驗證期凍結）；等級 29W 報告後再定。細節（篩選、對機場、同一類取
  最新那則、解除與降級怎麼處理）在 `src/hongthai/sources/swic.py` 開頭。**SWIC 沒有警報不代表官方沒發**
  （SWIC 使用須知：可能是警報沒有 CAP 格式或 feed 抓不到），網頁文字要寫清楚

`causes`（每格，主因在前）：從決定 `level` 的那一層（`basis` 是 `official` 看官方層、`model` 看模式層；
`confirmed` 看被它蓋掉的那一層——有官方層就是官方層）把等級 ≥ 中的種類列出：`wind`（陣風、側風或風的
警報）、`rain`、`snow`、`fog`。**等級高的在前，同級照 `wind`、`snow`、`fog`、`rain` 的固定順序**，第一個
就是主因；都低是 `[]`，`unknown` 是 `[]`。**依據是模式層時同級改成 `wind`、`snow`、`rain`、`fog`**（HD10：
模式層的霧只來自 GFS 能見度，模式的低能見度常是大雨造成的，主因寫雨）；官方層照原本的順序。`gap` 的定義不變
（官方與模式的 `level` 不同）。

#### 已知的保守假設與待校準的參數

都是初版，等有停飛紀錄回測後再調。HD2（2026-10-19）起的數字：

- **三類（雨、雪、霧）的門檻先照 2026-10-19 定案上線，累積一個月紀錄再調**（HD8，上面「新天氣種類」）
- **霧的模式層只有 GFS**（ECMWF 開放資料沒有能見度）。GFS 的能見度在大雨時也會掉得很低（2026-10-19 00Z
  那報花蓮 10/23 6 小時雨量 174 mm、能見度約 80 公尺），所以大雨格常常同時是 `fog`
- **模式層的霧只到中（HD10，2026-10-19 定案）**：GFS 能見度不準、又只有一個模式沒有對照（06:56Z 那報釜山
  10/20 12Z、18Z 只靠 GFS 能見度 308 公尺、幾乎沒雨就判高），所以 GFS 能見度 < 400 公尺也只是中；到高要官方層
  真的報霧或低雲幕。依據是模式層時同級的 `rain` 排在 `fog` 前面
- **北方三個地區模式層的霧要官方也判霧才到中（HD61，2026-12-22，Shawn 授權照建議做）**：北海道・東北・北陸、韓國、
  華北・東北（28 個機場；`config.MODEL_FOG_NEEDS_OFFICIAL_REGIONS`，單一機場可在 `airports.json` 的 `thresholds` 用
  `modelFogNeedsOfficial` 覆寫）。GFS 能見度 < 1000 公尺時，同一格的官方層（TAF 或第一格 METAR 的 `wx.fog`；警報不算）
  也 ≥ 中才算中，不然是低；`visibilityM` 照寫。所以 30 小時以外、和沒有 TAF 的機場（稚內、長白山、煙台），模式的霧
  撐不起燈；0–30 小時照舊以 TAF 為準、等級不變（只有 `gap` 少一些）。回測（`tools/fog_north_report.py`，10/20–12/22、
  279 報）：
  - 中以上的格 4,185 → 1,617（−61%）；5 天燈是中以上的比例 38% → 18%（12/6 起：北海道・東北・北陸 60% → 24%、
    韓國 29% → 5%、華北・東北 25% → 11%）
  - 30 小時以外只因模式霧亮過的 379 格，後來官方（TAF、METAR）的霧或雪也達中的只有 31 格（8%；全部格的比例是 2%）
  - METAR 實測 < 1,000 公尺的 5 格，改之前、改之後都亮過（一格大約一筆觀測，樣本很少）
  - **代價是提早知道的機會**：官方後來達中的 64 格，30 小時以前就亮過的從 32 格變 3 格，要等 TAF 涵蓋到才亮。只留下雪
    造成的低能見度（27 格）、加雪量門檻（20 格）、只看 72 小時內（29 格）都試過，準的比例仍只有 7–10%，沒有比較好的分法
  - 北方機場沒有停飛紀錄，**沒辦法直接回答有沒有漏掉真的取消**；累積一個冬天後用同一個工具再看
- **金門 RCBS、馬祖 RCFG 沒有 TAF**（AviationWeather 沒有這兩站）。HD13 起霧的官方依據是氣象署局屬站觀測
  （第一格）與濃霧特報（中，前 12 小時的格）；之後的格還是只有 GFS 模式層（最高到中）。飛航服務總臺 AOAWS 有
  兩站的 METAR／SPECI，但是非正式介面，不接
- **氣象署觀測的能見度是「描述」字串**（公里，資料標準說明文件只給 `>30` 一個例子），`<1` 這種記 950 公尺
  （霧最多到中，要數字才看得出 < 400 公尺的高），區間取下限；局屬站不是機場跑道旁的觀測，和機場 METAR
  可能有落差。欄位名照文件寫，**合併後第一報要對一次** `history/raw/<日期>/<時間>-cwa-obs.json`
- AviationWeather 的能見度是法定英里，換回公尺是 × 1609 後換算到 50 公尺（公制 TAF 的 `1000`、`0400`、
  `1600`、`0800`、`1500`、`8000` 換得回原值）

- 陣風（模式與 TAF 同一套）：≥ 48 節高、≥ 37 節中；TAF 平均風 ≥ 35 節高
- **估算陣風係數**（HD14 固定 1.4，HD18 起每個機場 30 天的陣風÷平均風中位數，夾 1.2–2.0）：
  `10fg` 與 `GUST` 定義不同，HD18 先合併，**HD19 起只用 IFS**、GFS 樣本照存，**30 天後用
  `tools/gust_factor_report.py` 檢討**
- **模式層投票 ≥ 一半就成立**（HD14）：2 票 1 票、3 票 2 票、4 票 2 票、5 票 3 票、8 票 4 票（HD16）；系集
  只投高（判中時不算分母），所以系集單獨撐不起高（HD14 以前 `p49Kt` ≥ 30% 就是高）；霧的分母永遠是 1（只有 GFS）
- **WeatherNext 2 的授權不確定**（HD16）：Open-Meteo 免費版只限非商業；Open-Meteo 的 WeatherNext 頁沒列 Google
  額外限制，但 Google 對即時 WeatherNext 資料另有實驗條款，Open-Meteo 拿這份資料的授權來源查不到。HongThai、
  Duado 目前沒收費、沒廣告，先照 Open-Meteo 的 CC BY 4.0 用（下面「資料來源與授權」）
- **Open-Meteo 的起報時間**（HD16）：資料回應裡沒有，`runs.icon`／`runs.jma`／`runs.wn2-ens` 是抓完資料後問
  metadata API 的「最近一報」（`last_run_initialisation_time`）；剛好碰到換報的那幾分鐘可能和實際用到的資料差
  一報，問不到是 `null`（`sources.openmeteo.runError`）。ICON 06／18Z 那報只到 120 小時，最後幾格 Open-Meteo
  自動接前一報；JMA GSM 的逐時值是 Open-Meteo 從 3／6 小時內插的
- **WeatherNext 3 核准前每報 `ok: false`**（HD15）：allowlist（2026-10-20 19:04 送出、5–7 個工作天）沒下來前，
  BigQuery 與 GCS 都會拒絕（`sources.wn3.error` 是 `http_403`，沒設服務帳號是 `no_credentials`），這是預期的；
  `report-only` 只在 5 天前那一報落在事件期間時才跑，其他時候 `sources` 沒有 `wn3`。`vote`（預設，HD43）、
  `private`（HD15b）每報都跑：私人 bucket 查不了或寫不進去是 `gcs_http_<狀態碼>`，整報照出（`vote` 時這一報
  沒有 WN3 那票）
- **WeatherNext 3 的 BigQuery 掃描量未知**（HD15）：文件只說表依 `init_time`「每日」分割、沒寫叢集欄位。一天
  一個分割有 24 報（4 個主報 360 小時、20 個中間報 48 小時），**沒有叢集時一個 `forecast` 欄位一天約 124 GB**
  （648 萬格 × 2,400 個時間 × 8 bytes），我們選 7 個欄位加 `hours` 就近 1 TB。所以每個查詢都設
  `maximum_bytes_billed` 8 GB（超過 BigQuery 直接拒絕、不收錢，退到 GCS Zarr），並先 dry run 記
  `sources.wn3.estimateBytes`。**核准後第一報要看這兩個數字**：若表依 `geography` 叢集，實際計費會小很多
- **WeatherNext 3 用 p50 不用平均**（HD15）：每個時間點每個格點 64 個成員的中位數，比平均不會把颱風最強的
  成員抹平得那麼厲害；平均與 p90 另存（`windKtP90`），報告可以比
- **WeatherNext 2 一天只有兩報**（Open-Meteo 只處理 00／12Z，00Z 那報約 11Z 才上 API），所以 01:05Z、08:25Z
  兩報用的是前一天 12Z、13:05Z／20:25Z 用的是當天 00Z
- 系集：陣風 ≥ 25 m/s（≈ 48.6 節，`p49Kt`）機率 ≥ 30% 投高；中級不用系集（沒有 37 節的機率）
- 側風：含陣風側風 ≥ 33 節高、≥ 27 節中；用陣風（不是平均風）算側風；沒有風向時側風＝風速本身
- 跑道方位用真北；所有跑道取最小側風（假設最好的那條都能用，沒算跑道關閉、長度、機型限制）；
  HD3 補上石垣之後所有機場（HD53 起 73 個）都有跑道方位（沒有跑道方位的機場側風是 `null`，只看陣風）
- 中國機場的 TAF／METAR 風速是 `MPS`，AviationWeather 解碼成節時乘 2（實際 1.94），比實際高約 3%，偏保守
- 系集機率是 24 小時窗，6 小時格取包住它的窗的最小值；目前生效的警報只套到「現在 + 12 小時」以前開始的格
- **HD7 之前的第一格可能偏高**：2026-10-19 HD7 合併前，第一格的官方層把產出前就結束的 TAF 時段（例如
  關島 03:57Z 那報 02–03Z 的 TEMPO 陣風 46 節）也算進去。只影響第一格的 `official` 與 `level`；
  `history/*.json` 既有的檔案不重算、不改，回看戰績（`history/ai/`、`history/cancellations/`）時 `run` 在
  HD7 合併之前（第一份套用 HD7 的 `generatedAt` 是 2026-10-19T05:25:00Z）的，第一格要打折看

### 機場頁的 3 小時時間軸（HD35）

Shawn 2026-10-23、2026-10-25 00:35 定案（Duado spec 第 16 節「颱風期間功能擴充計畫」的「時間軸」）：機場頁
**0–72 小時每 3 小時一格**（24 格），72–120 小時維持 6 小時一格（8 格）；列表頁與 `latest.json` 維持 6 小時、
**完全不變**。每個機場另外發一個檔 `airports/<iata 小寫>.json`（下面「輸出」），網頁進機場頁才載入，載不到就
退回 `latest.json` 的 6 小時。每 1 小時要內插一半以上的模式，不做。

- **怎麼算**：同一套 `assess.assess_slots` 用 3 小時窗（`assess.three_hour_bounds`，從 6 小時格的開頭
  `floor_6h(現在)` 起）再跑一次，再用 `latest.json` 包住它的那個 6 小時格合併（`assess.merge_3h`）；投票、門檻、
  官方層、`gap`、`causes` 都是 6 小時的規則（`assess.rescore`，模式沿用也是用它），不另寫一份
- **陣風、平均風、側風**：有 3 小時資料的模式各自取 3 小時窗內的最大值（窗的定義同 6 小時：HRES 陣風取結束
  時間落在 (from, to] 的區間，0–90 小時的 `10fg` 是「前 1 小時」最大陣風、每 3 小時一筆，所以一格就是結束在
  `to` 那一筆；ICON 取 (from, to] 的小時）。風向照現在的做法：HRES 配區間結束時間往後最近的 6 小時步長
- **只有 6 小時資料的模式**：同一個 6 小時的值（`latest.json` 那格的那一筆，整筆）放進兩個 3 小時格，那筆
  `sixHourly: true`（網頁寫「6 小時資料」）。哪些模式有 3 小時資料是 `config.Model.three_hourly`，以實際資料為準
  （2026-10-24 查）：

  | 模式 | 0–72 小時的時間解析度 | `sixHourly` |
  | --- | --- | --- |
  | `ifs`（HRES） | 陣風每 3 小時（`10fg`，前 1 小時最大）；10 米風、雨量只抓 6 小時整的步長（H10） | `false`（雨量照下面用 6 小時） |
  | `gfs` | 只抓 6 小時整的步長（`gfs.STEP_H`；GFS 本身有 3 小時，但要多抓一倍） | `true` |
  | `ifs-ens` | 24 小時窗的機率、每 12 小時一個窗 | `true`（窗的邊界是 12 小時的倍數，兩個 3 小時格本來就一樣） |
  | `aifs`、`aigfs` | 每 6 小時一個步長 | `true` |
  | `icon` | Open-Meteo 逐時，ICON global 0–78 小時原生 1 小時 | `false` |
  | `jma` | Open-Meteo 逐時，但雨量是每 6 小時一個值平均攤到 6 個小時、風是內插的（metadata `jma_gsm` 的 `temporal_resolution_seconds` 21600） | `true` |
  | `wn2-ens` | Open-Meteo `temporal_resolution=native`，每 6 小時 | `true` |
  | `wn3`（`vote` 才有，寫出去之前藏起來） | 風只讀 6 小時整的步長（`wn3.STEP_H`）；雨量逐時（HD49），但整筆照 6 小時格放 | `true` |
  | `gem`、`arpege`（HD33b 旁觀） | Open-Meteo 逐時，原生 1 小時（metadata `cmc_gem_gdps_15km`、`meteofrance_arpege_world025` 的 `temporal_resolution_seconds` 3600；ARPEGE 約 102 小時後沒有） | `false` |
  | `cma`（HD33b 旁觀） | Open-Meteo 逐時，原生 3 小時（metadata `cma_grapes_global` 10800；3 小時格各有一個原生值） | `false` |

  `three_hourly` 的模式這一報沒抓到（失敗、沿用舊資料，`sources.<名稱>.ok` 是 false）時也整筆用 6 小時格的、
  標 `sixHourly: true`（`build.native_3h`）；GFS 不是 3 小時，所以 `model.gfs` 整個用 6 小時格的
- **雨**：門檻是 6 小時累積，所以每個模式的 `rain6hMm`、`ptype`（IFS 還有 `temp2mC` 與系集機率）都用包住它的
  6 小時格的（兩格一樣），雨、雪的等級與 `causes` 照算；系集機率（24 小時窗）同現在取包住的窗
- **官方層（0–30 小時）**：TAF 依時段切到 3 小時格（和格重疊、`now` 之後還有效的時段，同 HD7）；警報同 6 小時
  （同一個時刻有效就算，開始時間早於「現在 + 12 小時」的格）；METAR 只算進 `now` 所在的那個 3 小時格（第一格）；
  官方層只到開始時間早於「現在 + 30 小時」的格，所以 3 小時格的官方層可能比 6 小時格早半格結束
- **AI 不變**：還是讀 `latest.json` 的 6 小時格
- **一致性**：每個 6 小時格對應的兩個 3 小時格，等級取最高（`unknown` < 低 < 中 < 高 < 已確認）和 6 小時格不同時
  記 log（`assess.level_mismatches`，不改任何一邊；耗時紀錄的 `mismatches` 是格數）。可能不同的原因：
  - 窗不同：6 小時格每個模式取 6 小時的最大值再投票，3 小時格是各自那 3 小時的最大值再投票。例如 IFS 在前 3 小時
    到中、ICON 在後 3 小時到中，6 小時格兩票、3 小時格各一票，3 小時格可能兩格都不成立
  - 投票分母不同：某個模式在 6 小時窗有資料、在某個 3 小時窗沒有（例如缺一個步長），那格的分母少一個
  - 官方層的界線：官方層（開始時間早於現在 + 30 小時）與警報（早於現在 + 12 小時）用格的開始時間判斷，6 小時格
    後半的 3 小時格可能已經過了界線、改由模式層決定；METAR 的側風只進第一個 3 小時格
  - build 晚跑（現在已經在第一個 6 小時格的後半）時，第一個 3 小時格整個在過去：TAF 只算現在之後還有效的時段、
    沒有 TAF 的機場 METAR 只撐現在所在的格，所以那格常常沒有官方層、改由模式層決定。四個排定時間（01:05、08:25、
    13:05、20:25Z）都在第一個 3 小時格裡，晚 35 分鐘以上的 08:25／20:25 那報才會碰到（2026-10-24 17:02Z 本機實跑
    的 2 格不一致——宮古、濟州的 12–15Z——都是這個）
- **失敗**：某個機場的檔產生失敗只 log、不發那個檔（網頁退回 6 小時）；整步失敗也一樣，都不影響
  `latest.json`、不讓 build 失敗。整個流程失敗改發布上一份 `latest.json` 時不發任何機場檔
- **耗時**：純計算、不下載，不走來源的預算執行緒（`BUDGET_S` 不變、總和不變）；`history/timing/` 記一行
  `source: "airports3h"`

## 怎麼跑

需要 Python 3.12 以上。`eccodes` 的 pip 套件已附函式庫；Linux 也可以先裝 `libeccodes-dev`。

```sh
pip install ".[dev]"
python -m hongthai.build            # 產生 public/latest.json 與 data/（歷史紀錄）
pytest -q && ruff check . && ruff format --check .
```

### 相依套件（lock 檔，S1 M5）

Actions 不再從 PyPI 拉「符合下限的最新版」，一律照 repo 裡**帶 hash 的 lock 檔**裝（`pip install --require-hashes -r …`），
不裝專案本身（程式從 `src/` 跑，workflow 的 `PYTHONPATH: src`）。任何一個套件的檔案內容和 lock 檔記的 sha256 不同，pip 就停下來、
那次排程失敗（不會在持有金鑰的環境裡跑到被換掉的套件）。本機開發照上面 `pip install ".[dev]"` 也可以。

| lock 檔 | 由什麼產生 | 誰用 |
| --- | --- | --- |
| `requirements.txt` | `pyproject.toml` 的 `dependencies` | `build.yml`、`longrange.yml`、`events.yml` 的 backfill-tracks |
| `requirements-dev.txt` | 同上＋`dev`（pytest、ruff） | `ci.yml` |
| `requirements-events.txt` | `requirements-events.in`（requests、google-auth；`-c requirements.txt` 版本一致） | `events.yml` 每小時那次 |

`tests/test_lockfile.py`（不連網）檢查三份 lock 檔都滿足 `pyproject.toml`／`.in` 的版本條件、每個套件都有 hash、
`requirements-events.txt` 的版本和 `requirements.txt` 一樣；pyproject 改了下限或加了套件卻沒重產，CI 會紅。

**怎麼更新 lock 檔**（加套件、改下限、要手動升版時；要在 **Linux、Python 3.12** 跑，和 Actions 的 runner 一樣，
Windows 產生的平台條件會不同——交給雲端對話做即可）：

```sh
pip install pip-tools
pip-compile --generate-hashes --strip-extras --upgrade --output-file=requirements.txt pyproject.toml
pip-compile --generate-hashes --strip-extras --upgrade --extra dev --output-file=requirements-dev.txt pyproject.toml
pip-compile --generate-hashes --strip-extras --upgrade --output-file=requirements-events.txt requirements-events.in
```

- 順序要照上面（`requirements-events.in` 讀 `requirements.txt`）；只想加一個套件、其他不升，拿掉 `--upgrade`
- 第一行要抓所有套件每個平台的 hash，第一次約 5 分鐘
- 升版的 PR 合併前，在 Actions 頁面手動跑一次 build（Run workflow、trigger 選 manual）確認 `latest.json` 正常

**Dependabot**（`.github/dependabot.yml`，每週一 10:17 台灣時間）：Python 套件與 GitHub Actions 各開**一支**合併的 PR
（標題開頭 `build(deps)`／`ci(deps)`），作者是 `dependabot[bot]`。

- Actions 那支（改 `uses:` 後面的 commit SHA 與版本註解）：CI 綠了照一般 PR 審。major 版本升級（例如 `v6` → `v7`）先看
  該 action 的 release notes 有沒有不相容的改動，有疑慮就留著，下次排程一起看
- Python 那支：CI 綠了照一般 PR 審，合併前照上面手動跑一次 build。CI 紅了多半是 `test_lockfile.py`（只改了其中一份 lock 檔，
  或 `requirements-events.txt` 和 `requirements.txt` 版本不同）：請雲端對話在**同一支 PR 的分支**照上面三行重產、push，綠了再審
- 不想要的升版：在 PR 留言 `@dependabot ignore this dependency`（或 `ignore this major version`），Dependabot 會關掉那支 PR、之後不再提
- Dependabot 的 PR 不會自動合併；排程的 build／events／longrange 一律用 `main` 上的 lock 檔，沒合併的 PR 不影響資料管線

估算陣風係數的驗證報表（HD18，30 天後用；純標準輸出、不改檔案）：

```sh
git worktree add ../hongthai-data data          # data 分支的 checkout
python tools/gust_factor_report.py ../hongthai-data            # 最近 30 天
python tools/gust_factor_report.py ../hongthai-data --days 7
```

印兩段：(1) 每份 `history/<時間>.json` 第一格（`generatedAt` 所在的格）IFS、GFS、AIFS、AIGFS 的 `gustKt`
對同一份 METAR（有陣風用陣風、沒有用平均風；只算觀測 3 小時內、METAR 平均風 ≥ 10 節的），每個模式的樣本數、
偏差中位數（模式 − METAR，節）、平均比值；(2) `history/gustfactor/` 每個機場 IFS、GFS 各自的中位數、合併
中位數與樣本數，最後一行全部機場合併（G 目前只用 IFS，HD19；GFS 與合併是對照）。

冬季回顧（HD65；純讀、不連網、不改燈號）：`tools/winter_review.py` 拿北方 28 個機場的燈號對機場 METAR 實測（它們沒有
停飛紀錄），列出漏掉與誤報、模擬幾種門檻、統計每報的來源失敗與 AI 評了幾個機場。`--out` 只換報告裡標記那行以後的表，
前面人寫的結論留著：

```sh
python -m tools.winter_review --archive ../hongthai-data --from 2026-12-06 --to 2026-12-26 \
  --split 2026-12-22T20:00Z --compare 2026-10-18 2026-11-10 \
  --out report/winter-review-2026-12.md --json report/winter-review-2026-12.json
```

切換到 `direct` 之前的比對（HD69；純讀、不連網，直接從 git 讀 `data` 分支、不用 checkout，約 2 分鐘）：`tools/direct_compare.py`
用每報存的 Open-Meteo 原始檔模擬 `direct` 的陣風取法，照現在的規則重投，列出陣風差、燈號改變幾格、和實測比。`--out` 同上，只換標記以後的表：

```sh
python -m tools.direct_compare --ref origin/data --from 2026-10-20 --to 2026-12-30 \
  --out docs/surveys/2026-12-30-direct-compare.md
```

回測校準報告（HD46，`tools/calibration_report.py`；純讀、只用標準函式庫，不改 `assess.py`、門檻、每報的輸出）：
「說高／中／低的時候，實際上各有多少比例真的大量取消或延誤」。

```sh
git fetch --depth 1 origin +refs/heads/data:refs/remotes/origin/data
git worktree add ../hongthai-data origin/data
python -m tools.calibration_report --archive ../hongthai-data --from 2026-10-18 --to 2026-11-10 \
  --out report/calibration-2026-11.md --json report/calibration-2026-11.json
```

- 讀 `history/<時間>.json`（`--from`／`--to` 是 `generatedAt` 的 UTC 日期，含兩端）、`history/cancellations/`（桃園、
  松山、高雄、香港、澳門）、事件保存的 TDX 逐班紀錄（其他台灣機場，只有事件期間）、`history/ai/`（快照沒有 `ai` 時）；
  不讀私人 bucket。沒有航班資料的機場列在盤點、不算
- 事件六種並列：一格（UTC 6 小時，依表定）取消率 ≥ 10%／25%／50%、（取消＋延誤）÷ 表定 ≥ 10%／25%／50%；表定少於
  `--min-flights`（預設 10）班的格不進主要的表，另附 4 班的對照
- 提前時間分 0–24／…／96–120 小時；同一個（機場、格、提前時間段）只取提前時間最靠近那段中間的一報（去重）；
  比例附 Wilson 95% 區間。報告開頭寫資料截止時間、`data` 分支與工具的 commit，做法細節在工具開頭的 docstring
- 這次的結果：`report/calibration-2026-11.md`（與 `.json`）

中央氣象署的資料需要授權碼，從環境變數 `CWA_API_KEY` 讀；沒設定時氣象署標
`sources.cwa.ok=false, error="no_api_key"`，其他照出。**不要把授權碼寫進程式或 repo。**

AI 對決（HD5，下面「AI 對決」）的金鑰也只從環境變數讀：

| 環境變數 | 內容 |
| --- | --- |
| `ANTHROPIC_API_KEY` | Claude Console「HongThai」Workspace 的金鑰 |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | GCP 服務帳號金鑰 **JSON 整份原文**（不是 base64；程式 `json.loads` 後直接用，不寫到磁碟） |
| `GOOGLE_CLOUD_PROJECT` | GCP 專案 ID |
| `GOOGLE_CLOUD_LOCATION` | `global`（Gemini 4 Neon 只開 global、us、eu；2026-11-18（含）以前是 Argon） |
| `GOOGLE_CLOUD_LOCATION_FALLBACK` | 選填（HD23）：Gemini 備援區域，沒設是 `us`、空字串＝關掉；`build.yml` 目前沒帶，用預設 |
| `OPENAI_API_KEY` | 選填（HD63）：第三家 OpenAI 的金鑰；放 `sources` environment 的 secret，只有它不會打開 |
| `AI_OPENAI` | 選填（HD63）：repo 的 Variable（不是 secret），`1` 才開 OpenAI；沒設或其他值是關 |

少任一個時那個模型記 `error: "no_api_key"`、不呼叫，另一個照跑；本機沒設就是兩個都 `no_api_key`，
其他照出。

整個流程約 4–5 分鐘（2026-10-18 實測 262 秒：ECMWF HRES 約 113 MB／90 秒、系集約 10 MB、GFS 兩個框
共 42 個 1–2 KB 的小檔約 110 秒、航班快照五個機場約 20 秒），下載大小與耗時印在 log，
也寫進 `data` 分支的 `history/timing/`（見下面「輸出」）。

H9（41 個機場）之後：
- ECMWF、GFS（AWS）都是全球檔抓點，下載量不變，只多解析幾個點。GRIB 取點改成所有點一次取
  （`grib.read_points` 向量化的 nearest）：GFS 一個步長的全球檔取 41 點約 0.2 秒（逐點取要 4.7 秒，
  21 個步長就是 100 秒），結果和逐點取一模一樣
- TAF、METAR 各一個請求帶 41 個 ICAO（網址不到 300 字元）
- GFS 的 NOMADS 備援改成一個框涵蓋全部機場（每個步長一個約 64 KB 的檔），見 `sources/gfs.py` 開頭
- 2026-10-18 17:26Z 本機實跑 41 個機場（沒設 `CWA_API_KEY`）：ecmwf 75.6 秒（AWS，92 MB）、gfs 24.7 秒
  （AWS，45 MB）、taf 0.6 秒、hko 4.3 秒、smg 16.9 秒、flights 36.4 秒，全部 158.7 秒；`latest.json` 515 KB

HD3（51 個機場）之後：
- TAF、METAR 各一個請求帶 51 個 ICAO（`ids` 254 字元）；NWS 一個請求（關島 `GUZ001`），約 12 KB
- GFS 的 NOMADS 備援框自動變大成北緯 6.37–43.77°、東經 102.99–145.80°（帛琉到新千歲、富國島到關島），
  2026-10-18 實測 12Z f120 一檔 113 KB（H9 約 64 KB），21 個步長約 2.4 MB，51 個機場都解析得到
- 2026-10-18 18:01Z 本機實跑 51 個機場（沒設 `CWA_API_KEY`）：ecmwf 89.1 秒（ECMWF 入口，93 MB）、gfs 26.0 秒
  （AWS，45 MB）、taf 3.3 秒、hko 4.1 秒、smg 25.9 秒、nws 0.6 秒、flights 70.9 秒，全部 219.9 秒；
  `latest.json` 642 KB（H9 是 515 KB）

HD52（63 個機場，2026-12-05 雲端開發機實測）之後：
- TAF、METAR 各一個請求帶 63 個 ICAO（網址 371 字元，0.5 秒）；沒有 TAF 的 8 個：RCYU、RCBS、RCFG、ZSWZ、
  ZSQZ、ZGSD、ROMY、RJCW（稚內只有 METAR，而且只有約 23:30–09:00Z 有）
- GFS 的 NOMADS 備援框自動變大成北緯 6.37–46.40°（北到稚內），12Z f120 一檔 271 KB（51 個機場的框 254 KB）、
  f000 184 KB，每個步長約 0.9 秒；63 個機場都解析得到（`tests/fixtures/gfs_all63_f120.grb2`）
- 颱風檔的範圍（`typhoons.BOUNDS`）北界 47.8 → 50.5（機場最北 45.4 再加 5°）
- JMA 21 個 office 各一個請求（HD9 是 11 個）共 15.2 秒；KMA 走 SWIC 多邊形（加 5 公里），大邱、清州不用另外設定
- 本機實跑（沒設 `CWA_API_KEY`、沒有 AI／WN3 金鑰）：ecmwf 133.4 秒（102 MB）、gfs 44.3 秒（AWS，79 MB）、aifs
  50.0、aigfs 29.8、taf 1.3、hko 4.2、smg 4.9、nws 0.4、jma 15.2、swic 6.4、flights 20.6、airports3h 0.8
  （63 個檔共 7.9 MB）、og 3.7（63 張共 897 KB），全部 316.9 秒；`latest.json` 4,862 KB。Open-Meteo 從開發機
  連回 `http_429`（共用出口），沒量到

HD53（73 個機場，2026-12-05 23:52Z 雲端開發機實測）之後：
- TAF、METAR 各一個請求帶 73 個 ICAO（`ids` 364 字元，3.8 秒）；沒有 TAF 的 10 個：HD52 的 8 個再加長白山 ZYBS、
  煙台 ZSYT（這兩個 METAR 也沒有）
- GFS 的 NOMADS 備援框自動變成北緯 6.37–46.62°（北到哈爾濱），12Z f120 一檔 269 KB、f000 181 KB，每個步長約
  0.6 秒；`gfs_all63_f120.grb2`（北界 46.40）也涵蓋 73 個機場，測試照用
- 颱風檔的範圍（`typhoons.BOUNDS`）北界 50.5 → 50.7（哈爾濱 45.62 再加 5°）
- SWIC 清單＋CAP 原文 12.7 秒（1.8 MB；北方冬天警報多，HD52 是 6.4 秒），`BUDGET_S["swic"]` 45 秒還夠
- 本機實跑（沒設 `CWA_API_KEY`、沒有 AI／WN3 金鑰、`--ai off`）：ecmwf 192.9 秒（AWS 回 503、改走 ECMWF 入口，
  100 MB）、gfs 46.1（AWS，79 MB）、aifs 53.7、aigfs 32.2、taf 3.8、hko 4.7、smg 6.5、nws 0.4、jma 13.9、
  swic 12.7、flights 26.6、airports3h 0.8（73 個檔共 9.1 MB）、og 3.6（73 張共 1,033 KB），全部 462.1 秒；
  `latest.json` 5,620 KB。Open-Meteo 從開發機一樣回 `http_429`，沒量到；`BUDGET_S` 不用改（總和 2060 秒）

H10（2026-10-18）之後：
- ECMWF HRES 一報約 82 MB（原本約 112 MB）：陣風每個步長只有一個參數（0–90 小時 `10fg`、93–144 小時
  `10fg3`、150 小時以後 `10fg`），全部步長都抓；`10u`／`10v` 只抓 6 小時整的步長，分兩個請求下載。
  ECMWF 入口實測 0.5–1.4 MB/s，所以預算放寬到 300 秒
- GFS 改從 AWS 開放資料鏡像（`noaa-gfs-bdp-pds`）抓：每個步長先讀 `.idx`，用 HTTP `Range` 只抓
  `GUST`、`UGRD`、`VGRD` 三筆（全球 0.25°，每個步長約 2.5 MB、21 個步長共約 50 MB）；AWS 失敗才退回
  NOMADS GRIB filter（2026-10-18 12:42Z 起 NOMADS 對 Actions 回 403）。從哪裡抓的記在 `sources.gfs.mirror`

#### 時間預算與逾時（H7）

每個來源在自己的執行緒裡跑，有各自的時間預算（秒，`src/hongthai/build.py` 開頭的 `BUDGET_S`）：

| 來源 | 預算 | 2026-10-18 實測 |
| --- | --- | --- |
| ecmwf（HRES＋系集，含鏡像切換） | 300 | 約 90–240（入口速度不穩；H10 前 HRES 約 112 MB，之後約 82 MB）＋10 |
| gfs（AWS 鏡像，NOMADS 備援） | 180 | 約 110（NOMADS）|
| aifs（ECMWF AIFS Single，HD14；鏡像同 ecmwf） | 180 | 55（2026-10-20，66 MB，從 ECMWF 入口；AWS 回 503） |
| aigfs（NOAA AIGFS，HD14；只有 AWS） | 120 | 38（2026-10-20，51 MB） |
| openmeteo（ICON、JMA GSM、WeatherNext 2 系集，HD16；HD33b 的三個旁觀模式併在預報那個請求；兩個請求、各 60 秒逾時、不重試。HD52：63 個機場一報 623.7 次加權超過每分鐘 600，第二個請求前照 `openmeteo.Throttle` 等滿約 62 秒，所以 90 → 150） | 150 | 約 2–3（2026-10-20 雲端開發機，預報 632 KB／1.0 秒、系集 3 個變數時 1.6 MB／1.2 秒；只抓風速約 560 KB）。HD33b 後（2026-10-25 00:08Z 實抓）預報 1.4 MB、系集 0.56 MB，連 6 個 metadata 共 3.9 秒；旁觀模式的 metadata 在 60 秒後就不問（`runError` 記 `skipped`） |
| icon（DWD ICON 直接下載，HD64；只在 `OPENMETEO_MODE=direct`，那時沒有 openmeteo 那一列。約 227–252 個檔、8 條連線、不沿用 Open-Meteo 的舊資料；預算剩 25 秒就不再送新的請求，再等正在跑的 15 秒，還沒回來的記 `late` 放棄，已經抓到的照用，HD69） | 180 | 16.8（2026-12-30 在 GitHub 試抓，陣風逐時：242 個檔、793 MB；HD69 以前只看兩個小時的陣風，167 個檔、480 MB、13.7 秒）。平常約 740–750 MB、冬天最多約 820 MB |
| wn3（Google WeatherNext 3，HD15；BigQuery 一個查詢，失敗退 GCS Zarr；事件期間加讀海平面氣壓。HD15b `private`：私人 bucket 查兩次、寫一次，同一報已經有就不查 BigQuery；排在算完 G 之後。HD43 `vote`：同 `private`，再寫一個逐時檔 `points/`（51 個機場約 2 MB）；同一報已經有就讀它（30 秒逾時）不查 BigQuery。HD49：Zarr 多讀逐時雨量，最多 90 秒，超過只放棄雨量） | 210 | 還沒核准、沒實測（核准前幾秒就 `http_403`） |
| taf（含 METAR） | 45 | 幾秒 |
| hko、smg | 各 30 | 幾秒 |
| cwa | 45 | 幾秒 |
| nws（HD3，關島） | 30 | 不到 1 秒 |
| jma（HD9，日本與沖繩 11 個 office 各一個請求；HD52 起 21 個） | 45 | 8.6（2026-10-20，每個 0.5–1.0 秒、3–35 KB）；HD52 21 個 15.2（2026-12-05） |
| cwaTyphoon（HD34，氣象署 `W-C0034-005` 一個請求） | 15 | 還沒有授權碼實測 |
| jmaTyphoon（HD34，JMA targetTc＋每顆兩個請求） | 20 | 約 3（2026-10-25 雲端開發機，兩顆共 5 個請求，每個 0.4–0.9 秒） |
| flights（抓＋統計＋寫檔） | 120 | 約 20 |
| tdx（HD38，台灣十個機場一次請求：token＋資料，傳輸約 104 KB（解壓縮後約 1.7 MB）；沒設金鑰或本月到 1,700 次就不請求） | 45 | 還沒實測（事件保存那邊每小時一次） |
| ai（AI 對決，HD5；兩個模型平行，每報最多 20 個機場） | 240（HD12；原 180） | 約 111–117，HD11 後第一報 178（單次請求逾時 60 秒） |
| og（分享預覽圖 73 張，HD1／HD52／HD53；`publish()` 之後） | 60 | 約 3–6（HD52 63 張 3.7 秒、897 KB；HD53 73 張 3.6 秒、1,033 KB） |
| tracks（颱風路徑，HD21；只在事件期間、四個模式抓完之後） | 150 | 約 5–10（ECMWF 路徑產品約 1.3 MB＋解析三個模式的氣壓場；2026-10-20 雲端開發機） |
| airports3h（機場頁的 3 小時格，HD35；純計算，**不走預算執行緒、不在 `BUDGET_S`**） | — | 0.6（2026-10-24 17:02Z 雲端開發機，51 個機場；51 個檔共 5.02 MB）；HD52 63 個 0.8 秒、7.9 MB；HD53 73 個 0.8 秒、9.1 MB |

- 超過預算就記 `sources.<名稱> = {"ok": false, "error": "timeout", "seconds": <預算>}`，不等它、
  繼續下一個來源。被放棄的執行緒在背景跑到下一個請求或解析前就自己結束（不再解析 GRIB；
  GRIB 解析有全域鎖），程式結束時不等它
- 總和 1785 秒（29.75 分鐘；HD3 加 nws 30 秒、HD1 加 og 60 秒、HD5 加 ai 180 秒、HD12 ai 再加 60 秒、HD14 加
  aifs 180＋aigfs 120 秒、HD21 加 tracks 150 秒、HD9 加 jma 45 秒、HD16 加 openmeteo 90 秒、HD15 加 wn3 120 秒；
  HD29 加 swic 45 秒、HD38 加 tdx 45 秒、HD34 加 cwaTyphoon 15＋jmaTyphoon 20 秒，總和 1910 秒，約 31.8 分鐘；
  HD49 wn3 再加 90 秒（逐時雨量），總和 2000 秒，約 33.3 分鐘；HD52 openmeteo 再加 60 秒（每分鐘限流排隊），
  總和 2105 秒，約 35.1 分鐘；HD64 的 icon 180 秒和 openmeteo 不會同時跑，`direct` 時總和 2135 秒），
  Actions「產生 latest.json」那一步上限 45 分鐘、整個 job 55 分鐘（2026-10-25 前 32／42：HD38＋HD34 後總和 1,910 秒逼近 32 分鐘，Shawn 同意放寬；HD15 前 30／40、HD16 前 28／38、HD21 前
  25／35、HD14 前是 20／30、HD12 前 18／28、HD5 前 15／25）。HD21 事件期間 gfs、aigfs、aifs
  多抓的海平面氣壓（每個步長約 1.0／1.0／0.5 MB，三個共約 52 MB）算在它們自己的預算裡
- ECMWF：重試最多 3 次、每次間隔 10 秒、不照伺服器的 Retry-After（`ecmwf-opendata` 預設是每 120 秒
  重試 500 次，2026-10-18 build #4 就是從頭 429 到被砍）。找最新一報先問 ECMWF 入口（失敗才問 AWS），
  下載先試 AWS 鏡像，那一報還沒同步到或失敗換 Google 鏡像，再失敗才回 ECMWF 入口（HD62，2026-12-22：12/15–12/22 AWS
  常回 503、入口一份 65 MB 要 100–470 秒，`ecmwf` 31 報有 22 報、`aifs` 有 17 報超過預算；Google 實測 67 MB 5.5 秒）；實際從哪裡下載記在
  `sources.ecmwf.mirror`。從 AWS 下載不重試：S3 不收多段 range、一報要一百多個請求，2026-10-18
  實測約三成回 `503 Slow Down`，重試會把預算耗光，所以第一個 503 就換下一個
- `ecmwf`、`gfs`、`aifs`、`aigfs`（HD14）失敗（逾時、429 用盡、403、格式錯……）時沿用「最近一份有該模式資料」
  的結果同一機場、同一格的 `model.ec`／`model.gfs`（AIFS、AIGFS 是 `model.models[]` 同 `id` 那筆的數字），
  等級與投票照常算。哪一份（H10 起往前找）：`--archive` 的
  `history/<時間>.json` 由新到舊，第一份 `sources.<名稱>.ok` 是 `true`（自己也在沿用的不算）而且
  `runs.ecmwf`／`runs.gfs`／`runs.aifs`／`runs.aigfs` 離現在 24 小時內的；archive 裡找不到才退回上一份 `latest.json`（先找
  `--archive`，沒有就從 Pages 抓）。`sources.<名稱>.ok` 仍是 `false`，另加 `reusedFrom`（那一份的
  `generatedAt`），`runs` 是那一份的（舊預報的真實時次）。模式時次離現在超過 24 小時就不沿用
  （系集與 HRES 各自算），照缺資料處理。TAF、METAR、警報不沿用。HD18：`models[]` 的 `windKt` 一起抄，
  AIFS／AIGFS 的估算陣風用抄來的 `windKt` × 這一報的係數重算。**Open-Meteo（HD16）HD58 起也沿用**，預報與系集
  兩半各自找（`sources.openmeteo.ok` 是 `true` 或 `parts.<那一半>` 是 `true` 的那一份才算；`runs.icon`／
  `runs.wn2-ens` 判斷 24 小時），`models[]` 同 `id` 那筆的數字照抄、各模式各自判斷期限；JMA GSM、WN2 的估算陣風
  用這一報的係數重算，WN2 的成員比例 `p49Kt` 照抄（上面「多模式投票」）。別的模式沿用、重組 `models[]` 時，
  Open-Meteo 那幾筆用這一報自己的數字。WeatherNext 3（HD15）不沿用

### 檔案

- `airports.json`（H9 起是 `{"regions": [...], "airports": [...]}`）：
  - `regions[]`：`id`、`name`（四語），照顯示順序
  - `airports[]`：照 `regions` 的順序、地區內照顯示順序（讀的時候會檢查，順序不對、ICAO 重複、`region` 不在
    `regions` 裡、`tz` 不是 IANA 時區、跑道方位不在 0–360 都會報錯）。每個機場：ICAO、IATA、`tz`、`region`、
    四語名稱（短名、不加「機場」）、座標（機場參考點；現有五個沿用，H9 的 36 個與 HD3 的 10 個取
    OurAirports）、跑道、看哪些官方警報、氣象署警戒區關鍵字、NWS zone、JMA 區域、氣象署局屬站站號（`cwaStation`，
    HD13：金門、馬祖沒有 METAR 時用這站的觀測）、門檻
  - `runways[].headings`：跑道兩個方向的**真北**方位（度）。提示詞寫的是磁方位，但 METAR／TAF 與模式的風向
    都是真北，用磁方位會差 3–5°，所以算側風用真北；磁方位（只有 AIP 的五個）記在 `runways[].magnetic` 備查
    （下面「跑道方位」）。`runways: []` 的機場側風是 `null`
  - `runwaySource`：跑道方位從哪裡來，`"aip"`（現有五個）、`"ourairports"`或 `"computed"`
    （石垣、HD53 的長白山與煙台，用 OpenStreetMap 跑道兩端座標算）；只在這裡，不進 `latest.json`
  - `warningSources`：`cwa`（台灣十個機場）、`hko`（香港）、`smg`（澳門）、`nws`（關島，HD3）、`jma`（日本 6 個、
    北海道・東北・北陸 12 個（HD52）與沖繩 3 個，HD9）、`cma`（中國大陸 14 個，HD29；HD53 起 24 個）、`kma`（韓國 6 個，HD29；HD52 加大邱、清州）、`pagasa`（菲律賓 3 個，HD29）；
    越南 5 個與帛琉是 `[]`。HD29 起照抄進 `latest.json` 的 `airports[].warningSources`
  - `cmaAreas`：看中國氣象局預警的機場要有（HD29），機場所在的縣級代碼（GB/T 2260 前 6 碼；CAP 的 CPEAS 12 碼
    前 6 碼相同，或是它的地市 `xxxx00`、省 `xx0000` 就算涵蓋）。照 HD28 調查報告第 2.3 節：浦東 `310115`、
    虹橋 `310105`＋`310112`（長寧、閔行）、杭州 蕭山 `330109`、寧波 海曙 `330203`、溫州 龍灣 `330303`、
    福州 長樂 `350112`、廈門 湖里 `350206`、泉州 晉江 `350582`、潮汕 `445203`＋`445202`（揭東、榕城；機場在
    揭陽空港經濟區，兩區都列）、深圳 寶安 `440306`、廣州 `440111`＋`440114`（白雲、花都）、珠海 金灣 `440404`、
    海口 美蘭 `460108`、三亞 天涯 `460204`。HD53（2026-12-05，用 SWIC 實際發布台的代碼核對：九台、撫松、蓬萊、膠州
    都有區縣級氣象台在發）：哈爾濱 道里 `230102`、長春 九台 `220113`、長白山 撫松 `220621`、瀋陽 渾南 `210112`、
    北京首都 `110113`＋`110105`（順義、朝陽；首都機場街道屬朝陽）、北京大興 `110115`＋`131003`（北京大興區、
    河北廊坊廣陽區；機場跨京冀，兩邊都列）、天津 東麗 `120110`、大連 甘井子 `210211`、煙台 蓬萊 `370614`
    （2020 年蓬萊市改區，舊的 `370684` 不用）、青島 膠州 `370281`（膠東機場；舊的流亭在城陽區 `370214`）。
    代碼要是 6 碼數字，不對讀的時候會報錯
  - `psgcAreas`：看 PAGASA 警報的機場要有（HD29），PSGC 9 碼（CAP 的 `SAME` 相同才算，所以省、區域、市都列）：
    馬尼拉 `137600000`（馬尼拉大都會第 4 區）＋`137604000`（帕拉納克）＋`137605000`（帕賽）＋`130000000`（NCR）、
    宿霧 `072226000`（拉普拉普市）＋`072200000`（宿霧省）＋`070000000`（中米沙鄢）、克拉克 `035409000`
    （馬巴拉卡特市）＋`035400000`（邦板牙省）＋`030000000`（中呂宋）。韓國看 CAP 的多邊形，用機場座標，不用另外設
  - `nwsZone`：看 NWS 警報的機場要有（HD3），NWS 的 zone 代碼，關島 `GUZ001`（`/points/13.485,144.7973`
    的 `forecastZone`）。`warningSources` 有 `nws` 但沒有 `nwsZone`（或格式不是 `GUZ001` 這種）讀的時候會報錯
  - `jmaArea`：看 JMA 警報的機場要有（HD9），`{"office", "class20", "name", "enName"}`：機場所在市町村在 JMA
    `area.json` 的代碼（`class20s`，7 碼）、它往上的都道府縣氣象台（`offices`，6 碼，警報 JSON 一個 office
    一個檔），以及那個市町村的日文名與 `enName`（警報文字用，每報不抓 `area.json`）。2026-10-20 查的：
    新千歲 千歳市 `016000`／`0122400`、仙台 名取市 `040000`／`0420700`、成田 成田市 `120000`／`1221100`、
    羽田 大田区 `130000`／`1311100`、中部 常滑市 `230000`／`2321600`、關西 泉佐野市 `270000`／`2721300`
    （人工島跨泉佐野市、田尻町、泉南市，航廈地址在泉佐野市；三個都在同一個 class15「泉州」）、福岡 福岡市
    `400000`／`4013000`、鹿兒島 霧島市 `460100`／`4621800`、那霸 那覇市 `471000`／`4720100`、宮古
    宮古島市 `473000`／`4721400`、石垣 石垣市 `474000`／`4720700`（11 個機場剛好 11 個 office）。
    `warningSources` 有 `jma` 但沒有 `jmaArea`、代碼位數不對或沒有 `name` 讀的時候會報錯
  - `cwaAreas`：氣象署警戒區關鍵字，每個台灣機場一組：桃園、松山「北部」「桃園」「臺北」「台北」「新北」；
    高雄「南部」「高雄」；台中「中部」「臺中」「台中」；台南「南部」「臺南」「台南」；花蓮「東部」「花蓮」；
    台東「東部」「臺東」「台東」；澎湖「澎湖」；金門「金門」；馬祖「馬祖」「連江」。對過 `W-C0034-001` 的
    用語：`areaDesc` 是「臺中市」「臺南市」「花蓮縣」「臺東縣」「澎湖縣」「金門縣」「連江縣」，警戒區文字寫
    「馬祖」，都比得到
  - `thresholds`：每個機場可覆寫的門檻，**省略就用預設**（目前 73 個都省略）。HD2 起全部用節；預設值在
    `src/hongthai/config.py` 的 `Thresholds`：
    `modelMediumGustKt`（37）、`modelHighGustKt`（48）、`tafMediumGustKt`（37）、`tafHighGustKt`（48）、
    `tafHighWindKt`（35）、`crosswindMediumKt`（27）、`crosswindHighKt`（33）、`ecP49High`（0.3，系集陣風
    ≥ 25 m/s 的機率）。HD2 以前的 m/s 鍵（`modelHighGustMs` 等）不再接受，讀到會報錯
- `confirmed.json`：人工填的已確認停飛時段，例如
  `[{"airport": "VHHH", "from": "2026-10-20T00:00:00Z", "to": "2026-10-20T12:00:00Z", "note": {"zh-TW": "機管局公告…", "en": "…"}}]`
- `events.json`：要完整保存、之後驗證的天氣事件（HD20，下面「事件保存」）
- `src/hongthai/sources/`：各資料來源（每個 `fetch()` 回 dataclass，失敗丟自己的例外）
- `src/hongthai/assess.py`：判讀（純函式）
- `src/hongthai/gustfactor.py`：估算陣風的係數（HD18，上面「估算陣風的係數」）；30 天後的驗證報表
  `tools/gust_factor_report.py`
- `src/hongthai/build.py`：組 JSON、寫檔、失敗處理
- `src/hongthai/longrange.py`：遠期關注（HD42，`.github/workflows/longrange.yml` 每天一次；美國系集 GEFS 在
  `src/hongthai/sources/gefs.py`；下面「遠期關注」）
- `src/hongthai/events.py`：事件保存（HD20）：每報快照、一次性搬運、每小時 METAR、颱風現報與逐班航班紀錄
  （HD31，逐班轉換在 `src/hongthai/flights_log.py`；HD32 起多 TDX 台灣機場，`src/hongthai/sources/tdx.py`）
  （`.github/workflows/events.yml`）；推 `data` 分支用
  `tools/push_data.sh`（`build.yml`、`events.yml` 的 publish job 都用）
- `cloudflare/trigger/`：Cloudflare 排程 Worker（HD25，上面「排程」），自己一份 `package.json` 與 lock，
  不動 repo 根目錄；`npm test` 測 cron → workflow 的對照（CI 只在 `cloudflare/` 有變動時跑）
- `src/hongthai/tracks.py`：颱風路徑抽取（HD21）：ECMWF 路徑產品（BUFR）與從海平面氣壓找中心
  （下面「事件保存」）；HD15 起找中心吃任何規則經緯網格（`grid_field`）
- `src/hongthai/wn3report.py`：WeatherNext 3 的事件檔與補報（HD15，下面「事件保存」）、隱形旁觀（HD15b）、
  投票用的逐時檔與讀回（HD43 `observe_vote`）
- `src/hongthai/wn3private.py`：WeatherNext 3 的私人 bucket 與超過 121 小時的搬家（HD15b；只用 requests、google-auth）
- `src/hongthai/typhoons.py`：颱風地圖 `typhoons.json`（HD34，下面「颱風地圖」）；兩個官方來源的抓取與解析在
  `src/hongthai/sources/typhoon.py`；「幾點進暴風圈」的推算在 `src/hongthai/stormentry.py`（HD41，下面「進暴風圈時間」）
- `tools/report_29w.py`：颱風 29W 的驗證報告（HD22，下面「事件保存」）
- `tools/direct_compare.py`：切換到 `direct` 之前的比對（HD69，上面「怎麼跑」）
- `tools/calibration_report.py`：回測校準報告（HD46，燈號等級對實際取消／延誤；上面「怎麼跑」）
- `tools/ai_cost.py`：AI 對決的 token 用量、快取命中率與估計費用（HD26，下面「AI 對決」）
- `src/hongthai/og.py`：分享預覽圖（HD1，下面「分享預覽圖」）；字型子集在 `assets/fonts/`，
  重做腳本 `tools/make_font_subset.py`
- `src/hongthai/ai/`：AI 對決（HD5，下面「AI 對決」）；模型字串、免責四語、上限都在 `ai/config.py`

### 輸出

- `latest.json` 與 `history/<YYYYMMDDTHHMM>Z.json` 的 JSON 不縮排（HD14 起，檔案約 1.9 MB；HD18 後約 2.2 MB、
  HD16 後約 3.0 MB）；原始快照 `history/raw/` 照舊縮排（Open-Meteo 那份例外，不縮排）
- GitHub Pages（`public/`）：`latest.json`、`history/<YYYYMMDDTHHMM>Z.json`（歷次結果，**只放最近 7 天**：
  H9 起一份約 515 KB、HD3 起約 642 KB（2026-10-18 實測），`publish()` 只複製檔名時間（＝`generatedAt`）在 7 天內的，Pages 上更舊的刪掉；
  `data` 分支照舊全部保留）；每個機場一張分享預覽圖 `og/<iata 小寫>.png`（HD1，下面「分享預覽圖」，
  每報重畫、不進 `data` 分支）；每個機場一個機場頁的 3 小時時間軸 `airports/<iata 小寫>.json`（HD35，上面
  「機場頁的 3 小時時間軸」、格式在下面；只放這一報、不進 `history/`、不進 `data` 分支，事件保存的快照照舊只存
  `latest.json`）；颱風地圖 `typhoons.json`（HD34，只放最新一份，下面「颱風地圖」）；遠期關注 `longrange.json`（HD42，只放
  最新一份，`longrange.yml` 每天寫進 `data` 分支、下一次 build 複製過來；下面「遠期關注」）
- `data` 分支（Actions 自動推）：同樣的結果（全部，不限 7 天），加上原始快照
  `history/raw/<日期>/<HHMM>Z-{taf,metar,hko,cwa,smg,nws,jma,swic,openmeteo}.json`（SMG 是 `{"c": XML, "e": XML}`；NWS 是
  `/alerts/active` 的原始回應，HD3 起；JMA 是 `{office 代碼: 警報 JSON}`，HD9 起；SWIC 是
  `{"wmoAll": 中韓菲三國的清單摘錄, "caps": {url: CAP 原文}, "capErrors": {url: 原因}}`，HD29 起；Open-Meteo 是
  `{"forecast": 預報回應, "ensemble": 系集回應}`，HD16 起，**不縮排**、一份約 1.2 MB（zlib 後約 190 KB）；氣象署天氣特報 `W-C0033-001` 是另一個檔 `<HHMM>Z-cwa-hazards.json`，
  HD8 起，`-cwa.json` 照舊是颱風警報；金門、馬祖的局屬站觀測 `O-A0003-001` 是 `<HHMM>Z-cwa-obs.json`，HD13 起；
  颱風地圖的氣象署路徑 `W-C0034-005` 是 `<HHMM>Z-cwa-typhoon.json`、日本氣象廳是 `<HHMM>Z-jma-typhoon.json`，HD34 起；
  根目錄另有最新一份 `typhoons.json`）與航班的
  取消／延誤統計 `history/cancellations/<日期>.json`（之後回測「風險等級 vs 實際停飛」用；
  原始航班資料不存）、狀態對照表沒列的字串 `history/cancellations/unknown-statuses.json`、
  每次 build 的耗時紀錄 `history/timing/<YYYY-MM>.jsonl`，以及 AI 對決的戰績
  `history/ai/<YYYY-MM-DD>.json` 與每日用掉的名額 `history/ai/calls-<YYYY-MM-DD>.json`（HD5；每日上限 HD52 起每個模型
  10 次、HD60 起不含被 429 擋掉的；下面
  「AI 對決」），估算陣風係數的樣本 `history/gustfactor/<YYYY-MM>.jsonl` 與這一報的係數
  `history/gustfactor/latest.json`（HD18，格式在下面），事件保存 `history/events/<id>/`（HD20，每報快照、
  每小時 METAR、颱風現報；HD21 起多各模式每一報的颱風路徑 `history/events/<id>/tracks/`；HD31 起多每小時逐班
  航班紀錄 `history/events/<id>/flights/`；下面「事件保存」）。這些都不進 GitHub Pages、不進 `latest.json`

`history/gustfactor/<YYYY-MM>.jsonl`（HD18）：一行一報一機場，IFS、GFS 分開記，只存合格（平均風 ≥ 10 節）
的比例、兩位小數、照格的順序，沒有的寫 `[]`（模式失敗、沿用舊資料的那一報也是 `[]`）；月份是 `run`
（＝那次的 `generatedAt`）的 UTC 月份：

```json
{"run": "2026-10-20T08:25:00Z", "icao": "RCTP", "ifs": [1.45, 1.52], "gfs": [1.31]}
```

`history/gustfactor/latest.json`：這一報算出的係數。`all` 是 30 天窗全部機場合併、`run` 是只算這一報
（`g` 是夾過的中位數，沒樣本時 `null`）；`airports.<icao>.n` 是那個機場 30 天的樣本數、`g`／`basis` 是實際
用的係數與依據：

```json
{"generatedAt": "2026-10-20T08:25:00Z",
 "window": {"from": "2026-09-20T08:25:00Z", "to": "2026-10-20T08:25:00Z"},
 "all": {"g": 1.47, "n": 1234, "nIfs": 640, "nGfs": 594},
 "run": {"g": 1.45, "n": 412, "nIfs": 210, "nGfs": 202},
 "airports": {"RCTP": {"g": 1.52, "n": 88, "nIfs": 44, "nGfs": 44, "basis": "airport30d"}}}
```

`history/timing/<YYYY-MM>.jsonl`：一行一筆 JSON，每個來源一跑完就 append（不等全部結束），所以
「產生 latest.json」被 Actions 砍掉時已經寫的行也會推上去。`run` 和那次的 `generatedAt` 相同：

```json
{"run": "2026-10-18T09:28:00Z", "source": "start", "ok": true, "seconds": 0, "commit": "a59b42d"}
{"run": "2026-10-18T09:28:00Z", "source": "ecmwf", "ok": false, "error": "timeout", "seconds": 240.0, "bytes": 0, "mirror": "aws"}
{"run": "2026-10-18T09:28:00Z", "source": "gfs", "ok": true, "error": null, "seconds": 108.3, "bytes": 61234, "mirror": "nomads"}
{"run": "2026-10-18T09:28:00Z", "source": "ai", "ok": true, "error": null, "seconds": 41.7, "bytes": 0, "calls": {"claude": 12, "gemini": 12}}
{"run": "2026-10-18T09:28:00Z", "source": "done", "ok": true, "seconds": 371.2}
```

- `source`：`start`、`ecmwf`、`gfs`、`taf`、`hko`、`cwa`、`smg`、`nws`（HD3 起）、`jma`（HD9 起）、`flights`、`ai`（HD5 起，
  AI 對決；`bytes` 是 0、`calls` 是這一報每個模型送出幾次；HD60 起多 `counted`——其中算進每日上限的（不含被 429
  擋掉的），AI 步驟整個壞掉時是 `null`；HD26 起多 `usage`——兩家這一報的 token 合計，鍵同
  戰績的 `usage` 再加 `calls`（有回應的次數），都沒數字的鍵是 `null`——與估計費用 `costUsd`
  `{"claude": 美元, "gemini": 美元}`，算不出來是 `null`；HD30 起多 `errorMessages`
  `{"claude": 字串或 null, "gemini": 字串或 null}`——各模型這一報**第一則** HTTP、逾時、網路錯誤的**代碼**（HD56
  前是訊息原文；同一報 20 個都一樣也只記一則；沒有這類錯誤是 `null`，AI 步驟整個壞掉時整欄是 `null`）；見「AI 對決」）、`og`（HD1 起，分享預覽圖；改發布上一份時
  也有）、`airports3h`（HD35，機場頁的 3 小時格；在 `flights` 之後、`ai` 之前；多 `files`（發了幾個機場檔）與
  `mismatches`（3 小時與 6 小時等級不一致的格數），`bytes` 是全部機場檔不縮排的總大小，有機場算不出來時
  `ok: false`、`error` 是那幾個 IATA 用 `,` 接，整步壞掉是 `*`）、`done`（照執行順序）
- `error`：和 `sources.<名稱>.error` 同一套代碼，成功是 `null`（`og` 有幾張畫不出來時是
  `"<IATA>:<例外類別>"`，多個用 `,` 接）；`bytes`：下載量（逾時的是到那時為止，
  ecmwf 只算下載完的檔；`og` 是畫出來的圖的總大小）；
  `mirror`：ecmwf 與 gfs 有（gfs 是 H10 起），實際下載（逾時或失敗時是最後在試）的 source，
  還沒開始是 `null`；ecmwf 是 `aws`／`ecmwf`／`google`，gfs 是 `aws`／`nomads`
- `start` 的 `commit` 是 `GITHUB_SHA` 前 7 碼（本機跑是 `null`）；`done` 的 `ok` 是這次有沒有產出新的
  `latest.json`。**沒有 `done` 那行就表示那次被砍了**

`history/cancellations/<日期>.json`：日期是格的 UTC 日期，一天一個檔，內容是陣列、依 `airport`、`from`
排序（兩個空白縮排）。每個元素是一個機場的一個 UTC 6 小時格（和 `latest.json` 一樣對齊 00／06／12／18Z）：

```json
{
  "airport": "RCTP",
  "from": "2026-10-18T06:00:00Z",
  "to": "2026-10-18T12:00:00Z",
  "asOf": "2026-10-18T13:05:00Z",
  "dep": { "total": 118, "cancelled": 2, "delayed": 7, "diverted": 0, "other": 0 },
  "arr": { "total": 121, "cancelled": 1, "delayed": 9, "diverted": 1, "other": 0 }
}
```

- 依**表定**時間歸格（當地時間用 `airports.json` 的 `tz` 轉 UTC）；出發、抵達分開；不含貨機；
  共掛班號與重複的列只算一班
- `cancelled`：狀態是取消；`delayed`：狀態是延誤，或預計／實際時間比表定晚 60 分鐘以上（取消的不重複算）；
  `diverted`：狀態是轉降（HD38 起；之前算 `other`，舊列沒有這個鍵）；
  `other`：看不懂的狀態（仍算進 `total`，log 印出字串，並記進 `unknown-statuses.json`）。四者互斥，
  其餘是正常或還沒有狀態（HD38 起台灣來源的「加班」、`預計HH:MM到站` 是正常，後者的時間拿來算延誤）
- 只有原本的五個來源（桃園、松山、高雄、香港、澳門）；TDX 的七個機場（HD38）不寫這裡，只進 `latest.json`
- `asOf`：算出這筆的跑次時間
- 合併：每次 build 把算出來的格合併進對應日期的檔（一次可能動到兩三個日期）。同 `airport`＋`from`
  已有紀錄時新的覆蓋舊的，但新的 `dep.total + arr.total` 比舊的少就留舊的（來源換日後看不到前一天的班機，
  不能把昨天的統計洗成 0）；沒有的就加
- 各機場的狀態用語對照表、共掛怎麼認、沒有日期的時間怎麼補，寫在 `src/hongthai/cancellations.py` 開頭

`history/observations/`（HD66，2026-12-26 起；`observations.py`）：北方 28 個機場（`japan-north`、`korea`、`north-china`）的
實測與停飛紀錄，只存檔給回顧用，不進 `latest.json`、不影響燈號：

- `metar/<觀測的 UTC 日期>.jsonl`：每報抓過去 9 小時的**全部** METAR／SPECI（格式同事件保存的 `metar/`；同一站同一
  觀測時間只存一次）。長白山、煙台沒有 METAR，不會有行。缺口用 `events.yml` 手動的 `backfill-metar` 補（最早 30 天前）
- `flights/<表定時間的 UTC 日期>.jsonl`：桃園、松山、高雄、香港、澳門與 TDX 其他台灣機場的航班裡，對方機場（`peer`，
  一律換成 IATA）是北方 28 個的，一班一行、狀態有變才再寫一行（格式同事件保存的 `flights/`）。沒有多送請求；
  **只看得到這些機場往返北方的航班，不是北方機場的全部航班**
- 耗時紀錄多一個 `source: "northMetar"`；失敗不影響整報、也不寫進 `sources`

`history/cancellations/unknown-statuses.json`（H10）：每次 build 把各機場對照表沒列的狀態字串合併進來，
讓主對話看得到要補哪些用語。只存狀態字串與次數，不存班號、時間、航點：

```json
{ "VMMC": { "SOME STATUS": { "count": 3, "firstSeen": "2026-10-18T14:33:00Z", "lastSeen": "2026-10-18T20:25:00Z" } } }
```

- `count`：累計每次 build 看到幾班（同一班在多次 build 都看到會重複算）；`firstSeen`／`lastSeen`：
  第一次與最近一次看到的 build 時間。這次都看得懂也會建出檔（`{}`）

`latest.json` 範例（時間一律 UTC ISO 8601 加 `Z`）：

```json
{
  "schema": 1,
  "generatedAt": "2026-10-18T08:10:00Z",
  "runs": { "ecmwf": "2026-10-18T00:00:00Z", "ecmwfEns": "2026-10-18T00:00:00Z", "gfs": "2026-10-18T00:00:00Z", "aifs": "2026-10-18T00:00:00Z", "aigfs": "2026-10-17T18:00:00Z" },
  "sources": { "ecmwf": { "ok": true }, "gfs": { "ok": true }, "taf": { "ok": true }, "hko": { "ok": true }, "cwa": { "ok": false, "error": "no_api_key" }, "ai": { "ok": true, "seconds": 41.7, "calls": { "claude": 12, "gemini": 12 }, "errors": { "gemini": "bad_format" } } },
  "ai": {
    "disclaimer": { "zh-TW": "AI 評論僅供參考，以航空公司與機場公告為準", "zh-HK": "AI 評論僅供參考，以航空公司及機場公告為準", "zh-CN": "AI 评论仅供参考，以航空公司与机场公告为准", "en": "AI commentary is for reference only; follow airline and airport announcements." },
    "models": { "claude": "claude-opus-5-6", "gemini": "gemini-4-neon" }
  },
  "regions": [
    { "id": "taiwan", "name": { "zh-TW": "台灣", "zh-HK": "台灣", "zh-CN": "台湾", "en": "Taiwan" } },
    { "id": "east-china", "name": { "zh-TW": "華東", "zh-HK": "華東", "zh-CN": "华东", "en": "East China" } }
  ],
  "airports": [
    {
      "icao": "RCTP", "iata": "TPE", "tz": "Asia/Taipei",
      "name": { "zh-TW": "桃園", "zh-HK": "桃園", "zh-CN": "桃园", "en": "Taoyuan" },
      "region": "taiwan",
      "official": { "warnings": true },
      "warnings": [ { "source": "cwa", "kind": "typhoon_land", "level": "high", "text": { "zh-TW": "…", "zh-HK": "…", "zh-CN": "…", "en": "…" }, "issuedAt": "…" } ],
      "metar": { "observedAt": "…", "windDirDeg": 40, "windKt": 28, "gustKt": 41, "raw": "…" },
      "taf": { "issuedAt": "…", "validFrom": "…", "validTo": "…", "raw": "…" },
      "slots": [
        {
          "from": "2026-10-18T06:00:00Z", "to": "2026-10-18T12:00:00Z",
          "level": "medium", "basis": "official",
          "official": { "windKt": 25, "gustKt": 38, "kind": "tempo", "level": "medium", "crosswindKt": 21.4, "warnings": [] },
          "model": { "ec": { "p10": 0.92, "p15": 0.55, "p25": 0.08, "p29Kt": 0.55, "p37Kt": null, "p49Kt": 0.08, "hresGustMs": 19.4, "hresGustKt": 37.7, "crosswindKt": 26.1 }, "gfs": { "gustMs": 19.6, "gustKt": 38.1, "crosswindKt": 12.3 }, "level": "medium", "agreement": "agree" },
          "gap": false,
          "flights": { "total": 118, "cancelled": 2, "delayed": 7, "diverted": 0, "few": false, "source": "taoyuan-airport", "asOf": "2026-10-18T08:10:00Z", "dep": { "total": 60, "cancelled": 1, "delayed": 3, "diverted": 0 }, "arr": { "total": 58, "cancelled": 1, "delayed": 4, "diverted": 0 } }
        }
      ],
      "flightSources": [ "taoyuan-airport" ],
      "confirmed": [ { "from": "…", "to": "…", "note": { "zh-TW": "…", "en": "…" } } ],
      "ai": {
        "evaluatedAt": "2026-10-18T08:10:00Z",
        "claude": { "status": "ok", "level": "medium", "comment": { "zh-TW": "…", "zh-HK": "…", "zh-CN": "…", "en": "…" }, "model": "claude-opus-5-6",
                    "sentences": { "zh-TW": [ { "text": "…", "src": ["vote"] }, { "text": "…", "src": ["taf", "ifs"] } ], "zh-HK": [ … ], "zh-CN": [ … ], "en": [ … ] } },
        "gemini": { "status": "error", "level": null, "comment": null, "model": "gemini-4-neon", "error": "bad_format", "sentences": null }
      }
    }
  ]
}
```

`airports/<iata 小寫>.json`（HD35，機場頁的 3 小時時間軸；不縮排）：

```json
{
  "schema": 1,
  "generatedAt": "2026-10-25T08:25:00Z",
  "icao": "RCTP", "iata": "TPE",
  "slots3h": [
    { "from": "2026-10-25T06:00:00Z", "to": "2026-10-25T09:00:00Z", "level": "medium", "basis": "official", "causes": ["wind"], "official": { "…": "…" },
      "model": { "ec": { "…": "…" }, "gfs": { "…": "…" }, "level": "medium", "agreement": "agree", "vote": { "…": "…" },
        "models": [ { "id": "ifs", "gustKt": 41.2, "…": "…", "sixHourly": false }, { "id": "gfs", "…": "…", "sixHourly": true } ] },
      "gap": false }
  ],
  "slots6h": [ { "from": "2026-10-28T06:00:00Z", "to": "2026-10-28T12:00:00Z", "…": "…" } ]
}
```

- `schema`：這個檔自己的版本（`build.AIRPORT_SCHEMA`，規則同 `latest.json`：只加欄位不升）；`generatedAt` 和同一報的
  `latest.json` 一樣（網頁可以用它確認兩個檔是同一報）
- `slots3h`：0–72 小時、每 3 小時一格、24 格（第一格從 `latest.json` 第一格的 `from` 開始）；每格的欄位**和
  `latest.json` 的 `slots[]` 同一套**（`from`、`to`、`level`、`basis`、`causes`、`official`、`model`、`gap`），
  `model.models[]` 每筆多 `sixHourly`（布林；`true` 是那筆用包住它的 6 小時格的值，規則在上面）
- `slots6h`：72–120 小時那 8 格，直接是 `latest.json` 那個機場 `slots[12:]` 的內容（沒有 `sixHourly`）
- 最後一個 3 小時格的 `to` ＝ `slots6h` 第一格的 `from`
- 大小（2026-10-24 17:02Z 雲端開發機實跑，8 個模式）：一個檔 96.8–99.6 KB（最大是濟州），51 個檔共
  5,019,288 bytes（約 4.8 MB；`latest.json` 同一報 3.08 MB）；gzip 後一個約 4.4 KB、全部約 190 KB（GitHub Pages
  有壓縮）。`models[]` 一筆約 285 bytes，每多一個模式一個檔多約 9 KB（32 格）；HD33b 的三個旁觀模式進來後
  約 127 KB。**目標：每個檔約 127 KB（壓縮後約 5 KB）可以接受**（Shawn 2026-10-25；提示詞原本是 ≤ 120 KB）

第二階段（2026-10-18）加的欄位（規格 16 節已補；網頁之後顯示在依據區，現在忽略也不會壞）：

- `slots[].official.crosswindKt`、`slots[].model.ec.crosswindKt`、`slots[].model.gfs.crosswindKt`：
  含陣風、所有跑道裡最小的側風分量（節，一位小數）；沒有風向時＝風速本身；沒資料或機場沒設跑道是 `null`
- `airports[]` 多三個機場（RCSS、RCKH、VMMC）；`warnings[].source` 多 `"smg"`（澳門信號，`kind: "tc_signal"`）
- `sources.smg`

第三階段（H9，2026-10-19）加的欄位（契約，要和 Duado spec 第 16 節一致；既有欄位不改）：

- 頂層 `regions`：陣列，照顯示順序，每個 `{ "id", "name": { "zh-TW", "zh-HK", "zh-CN", "en" } }`。六個：
  `taiwan` 台灣、`east-china` 華東、`south-china-hkmo` 華南・港澳、`okinawa` 沖繩、`japan` 日本、
  `korea` 韓國（HD3 加三個，見下面）
- `airports[].region`：地區 id；`airports[]` 照 `regions` 的順序排，同一地區的機場連在一起
- `airports[].official`：物件，目前只有 `{ "warnings": true|false }`——這個機場有沒有接官方警報來源
  （`airports.json` 的 `warningSources` 非空）。`false` 的機場網頁顯示「官方警報：尚未提供」，`warnings`
  一定是 `[]`。和每格的 `slots[].official`（官方層的判讀）是不同層
- `airports[]` 從 5 個變 41 個；沒有 TAF／METAR 的機場 `taf`／`metar` 是 `null`（見上面「機場」）

HD3（2026-10-19）加的（只加值、不加欄位，既有欄位不改名、不改型別；要進 Duado spec 第 16 節）：

- `regions` 加三個（接在 `korea` 之後，共九個）：`vietnam` 越南、`philippines` 菲律賓（zh-CN「菲律宾」）、
  `guam-palau` 關島・帛琉（zh-CN「关岛・帕劳」，en「Guam & Palau」）
- `airports[]` 從 41 個變 51 個（見上面「機場」）；關島 `official.warnings` 是 `true`，越南、菲律賓、帛琉是 `false`
- `warnings[].source` 多 `"nws"`（美國國家氣象局關島分處），`kind` 是 `typhoon_warning`／`typhoon_watch`／
  `ts_warning`／`ts_watch`，`code` 是 NWS 的 `event`（例如 `Typhoon Warning`），`detail` 是 NWS 的
  `NWSheadline`（例如 `TYPHOON WARNING REMAINS IN EFFECT`），`text.en` 是 NWS 的 `headline`、中文三語是固定
  句型（「颱風警報生效中（美國國家氣象局）」；zh-HK 用「警告」「戒備」），`issuedAt` 是那一則的 `sent`
  （NWS 每次更新都重發，所以是最近一次更新的時間）；`slots[].official.warnings` 裡是同一個 `kind`
- `sources.nws`

HD53（2026-12-06，中國北方機場；只加值，`schema` 維持 `1`，既有欄位不改名、不改型別；要進 Duado spec 第 16 節）：

- `regions` 加一個 `north-china`（接在 `south-china-hkmo` 之後、`okinawa` 之前，共十一個）：zh-TW／zh-HK「華北・東北」、
  zh-CN「华北・东北」、en「North & Northeast China」
- `airports[]` 從 63 個變 73 個：`north-china` 十個（哈爾濱、長春、長白山、瀋陽、北京首都、北京大興、天津、大連、
  煙台、青島），都是 `warningSources: ["cma"]`、`official.warnings: true`；長白山、煙台 `taf`／`metar` 是 `null`
- `warnings[]`：`source: "cma"` 多三種 `kind`（**`level` 一樣是 `"low"`，只列出**）：`cma_blizzard_<red|orange|yellow>`
  （暴雪）、`cma_road_icing_<red|orange|yellow>`（道路結冰；吉林、黑龍江發的「道路冰雪」也歸這類，`code` 是
  `Road ice and snow`）、`cma_cold_wave_<red|orange|yellow>`（寒潮）；`code` 分別是 `Blizzard`、`Icy Road`、
  `cold wave`。`text`／`detail` 和其他 `cma_*` 一樣（簡中原文與轉換）；暴雪、道路結冰在 `official.levels` 算 `snow`、
  寒潮算 `wind`（都是 low，不影響等級與 `causes`）
- WeatherNext 3：中國大陸不在 Google 的限制清單，`north-china` 和華東一樣有 wn3 那筆
- `typhoons.json` 的 `bounds` 北界 50.5 → 50.7（哈爾濱 45.62 再加 5°；網頁 HW15 用同一組）

HD52（2026-12-05，北日本與韓國機場；只加值，`schema` 維持 `1`，既有欄位不改名、不改型別；要進 Duado spec 第 16 節）：

- `regions` 加一個 `japan-north`（接在 `japan` 之後、`korea` 之前，共十個）：zh-TW／zh-HK「北海道・東北・北陸」、
  zh-CN「北海道・东北・北陆」、en「Hokkaido, Tohoku & Hokuriku」
- `airports[]` 從 51 個變 63 個：新千歲 RJCC、仙台 RJSS 從 `japan` 移到 `japan-north`（`region` 的值變了），
  `japan-north` 新加十個（稚內、女滿別、旭川、釧路、函館、青森、花卷、新潟、富山、小松），`korea` 加大邱 RKTN、
  清州 RKTU；新的都是 `official.warnings: true`
- `warnings[]`：沒有新 `kind`（JMA 照 HD9／HD16，KMA 照 HD29）
- `OPENMETEO_MODE` 是 `direct`／`off` 時（HD64；預設不會出現）：`sources.openmeteo` 是
  `{"ok": false, "error": "disabled", "seconds": 0.0}`；`runs` 的鍵照舊，拿掉的模式是 `null`；頂層 `models` 與每格 `models[]` 沒有拿掉的模式。
  `direct` 多 `sources.icon`：`ok`、`seconds`、`bytes`、`files`（檔數）、`attribution`（出處，網頁要標），有才有的 `tailRun`（最後一格接的
  前一報）、`missing`（沒抓到的檔：原因 → 檔數）；失敗時 `error`，沿用上一報時 `reusedFrom`。`longrange.json` 的 `sources.wn2Ens.error` 是
  `disabled`、每格的 `wn2Ens` 是 `null`。`history/timing/` 的 `icon` 那行多 `files`、`missing`
- `sources.openmeteo.waitedS`：第二個請求前為了每分鐘 600 次等了幾秒（只有等過才有）

HD58（2026-12-06，Open-Meteo 429 的部分成功與沿用；只加值，`schema` 維持 `1`，既有欄位不改名、不改型別、意義不變）：

- `sources.openmeteo.parts`：`{"forecast": 布林, "ensemble": 布林}`，哪一半是這一報自己抓到的（預報＝ICON、JMA GSM、
  三個旁觀模式；系集＝WeatherNext 2）。`ok` 照舊兩半都成功才是 `true`；只有一半成功時 `ok: false`、`error` 是失敗
  那一半的錯誤碼、`calls` 只算成功的那一半
- 失敗的那一半沿用上一報時：`sources.openmeteo.reusedParts`（`{"forecast"|"ensemble": 那一份的 generatedAt}`）、
  `reusedFrom`（同 `ecmwf`，兩半來自不同份時是舊的那份）；`runs.<id>` 與 `models[].run` 是那一份的起報時間
- `history/timing/` 的 `openmeteo` 那行（不進 `latest.json`）多 `parts`、`attempts`（每次資料請求一筆：`endpoint`、
  `try`、`weight`、`status`、`error`、`reason`（429 的原因代碼 `minutely`／`hourly`／`daily`／`monthly`／`concurrent`／
  `unknown`，不放回應原文）、`retryAfter`、有額度標頭才有 `rateLimit`）、`limit`（最後一次 429 的原因代碼）
- `ai.<模型>.airports.<ICAO>` 的 `error` 多一個值 `"daily_cap"`（DAILY_CAP 10，見「AI 對決」）

HD5（2026-10-19，AI 對決「三顆燈」，第四階段）加的欄位（照 Duado spec 第 16 節；既有欄位不改名、不改型別）：

- 頂層 `ai`：`{ "disclaimer": { 四語 }, "models": { "claude": "claude-opus-5-6", "gemini": "gemini-4-neon" } }`。
  免責四語是固定字串（`ai/config.py` 的 `DISCLAIMER`）；`models` 是平常用的模型，鍵名
  `claude`／`gemini` 換模型版本也不改。**每顆燈的 `model` 是實際評的模型**，2026-11-20 起 Gemini 換模型
  （`ALT_MODEL`）時是 `gemini-4-argon`、和頂層不同；網頁照燈上的 `model` 顯示名稱，沒有才用頂層
- `airports[].ai`：`{ "evaluatedAt", "claude": <燈>, "gemini": <燈> }`，每個機場都有
  - HD63 起**可能**多 `"openai": <燈>`（形狀一樣）：只有打開 OpenAI、而且評過第一次以後才有，頂層 `ai.models`、
    `sources.ai.calls` 也跟著多一個鍵。沒有這個鍵＝沒啟用（網頁照舊兩家），和 `status: "error"` 不同
  - `evaluatedAt`：這一報的時間（＝`generatedAt`）；兩顆燈都是 `error` 時 `null`（`skipped` 也填時間）。
    HD50 起不評的那報沿用上一份，這裡是**原本評估的時間**（見下面 `ai.schedule`）
  - `<燈>`：`{ "status", "level", "comment", "model", "sentences" }`，`error` 時多 `"error"`（`sentences` 是 HD40 加的，見下一段）
    - `status: "ok"`：`level` 是 `low`／`medium`／`high`，`comment` 是四語短評（以 zh-TW 為準、其他三語是
      忠實翻譯，中文每語最多 300 字、en 最多 800 字；HD5 是四語都 400，HD6 放寬）
    - `status: "skipped"`（沒被選、不呼叫）：`level: "low"`，`comment` 固定四語「沒看到明顯風險」
      （zh-HK「未見明顯風險」、zh-CN「未见明显风险」、en「No notable risk seen」）
    - `status: "error"`：`level: null`、`comment: null`，`error` 是代碼：`no_api_key`（沒設金鑰）、`timeout`
      （單次請求逾時——Claude 60、Gemini 90 秒（HD23 是 45，2026-11-20 起 90）——、整個 AI 步驟 240 秒到了，或剩下的預算不夠送一次）、`bad_format`（回應不是規定的 JSON、等級不對、四語有缺、
      超過字數上限、被 `max_tokens` 截斷）、`http_<碼>`（API 回錯誤，例如 `http_429`；`http_504` 是 Vertex
      閘道逾時；`http_503`／`http_504` 快回的重試一次仍失敗、或等了 15 秒以上才回的才記，其他碼不重試，HD17、HD23）、`network`、
      `daily_cap`（那個模型今天（UTC）已經呼叫到每日上限，或這一報排不到名額——HD52 起上限 10 次、名額照等級排序給；HD47 到 HD52 是 160 次；HD11 到 HD47 之間不限、不會出現）；**規格以外多三個**：`run_cap`（符合條件但排在這一報前 20 個
      之後，沒評；不寫「沒看到明顯風險」，因為可能是中級）、`refusal`（模型拒答或被安全過濾擋下）、
      `bad_wording`（HD6：格式對但短評用字違規，見「AI 對決」的「用字規則與檢查」）；HD50 再多兩個（不評的那報，
      見「AI 對決」的「哪幾報評」）：`off_schedule`（這一報不評，上一份沒有可以沿用的：沒有上一份、那個機場上一份沒有 `ai`、
      上一份的 `evaluatedAt` 是 `null` 或超過 26 小時）、`stale`（上一份那顆是「沒看到明顯風險」或等級比這一報的規則燈低，
      而這一報規則燈已經是中以上）。網頁對不認得的代碼一律顯示「資料不足」
    - `sentences`（HD40，2026-10-27；只加欄位，其他欄位不改）：`status: "ok"` 時是四語逐句短評與每句的來源代號
      `{ "zh-TW": [ { "text": "…", "src": ["taf", "ifs"] }, … ], "zh-HK": […], "zh-CN": […], "en": […] }`——四語句數一樣、
      同一個位置的 `src` 一樣（代號與順序都一樣），`src` 至少一個、都在 `ai/config.py` 的 `SOURCES` 裡；`comment` 照舊，
      就是同一語的 `text` 依序接起來（中文直接接、en 用一個空白隔開），不是模型另寫的一份。`skipped`、`error` 是 `null`。
      網頁把 `src` 轉成上標（Duado HW20）；代號與四語名稱（`ai/config.py` 的 `SOURCE_NAMES`）：

      | 代號 | 內容（精簡文字裡的哪一段） | zh-TW | zh-HK | zh-CN | en |
      | --- | --- | --- | --- | --- | --- |
      | `taf` | TAF 原文、每格官方層的機場預報數字 | 機場預報 | 機場預報 | 机场预报 | Airport forecast (TAF) |
      | `metar` | METAR、沒有 TAF 的機場第一格官方層 | 機場觀測 | 機場觀測 | 机场观测 | Airport observation (METAR) |
      | `warning` | 生效中的官方警報、每格套用的警報 | 官方警報 | 官方警報 | 官方警报 | Official warnings |
      | `confirmed` | 已確認停飛 | 已確認停飛 | 已確認停飛 | 已确认停飞 | Confirmed closure |
      | `ifs` | 歐洲模式那一行 | 歐洲模式 | 歐洲模式 | 欧洲模式 | European model |
      | `gfs` | 美國模式那一行 | 美國模式 | 美國模式 | 美国模式 | US model |
      | `ifs-ens` | 歐洲系集那一行、每格的 `p29Kt`／`p49Kt`／`p24hRain50` | 歐洲系集 | 歐洲系集 | 欧洲集合预报 | European ensemble |
      | `aifs` | 歐洲 AI 模式那一行 | 歐洲 AI 模式 | 歐洲 AI 模式 | 欧洲 AI 模式 | European AI model |
      | `aigfs` | 美國 AI 模式那一行 | 美國 AI 模式 | 美國 AI 模式 | 美国 AI 模式 | US AI model |
      | `icon` | 德國模式那一行 | 德國模式 | 德國模式 | 德国模式 | German model |
      | `jma` | 日本模式那一行 | 日本模式 | 日本模式 | 日本模式 | Japanese model |
      | `wn2-ens` | Google 的 AI 系集那一行 | Google 的 AI 系集 | Google 的 AI 系集 | Google 的 AI 集合预报 | Google AI ensemble |
      | `multi` | 「多模式綜合」那一段（HD43 `vote`：WN3，日韓以外的機場才有） | 多模式綜合 | 多模式綜合 | 多模式综合 | Multi-model blend |
      | `vote` | 每格模式層的等級、投票結果、歐洲與美國模式是否一致 | 模式投票 | 模式投票 | 模式投票 | Model vote |
      | `rule` | 每格的等級、依據、`causes`、落差，與規則燈門檻說明 | 規則燈 | 規則燈 | 规则灯 | Rule-based light |

      模式代號就是 `models[].id`，只有給 AI 看的模式（`Model.ai`）才有；`wn3` 一律不是代號（HD56 拿掉
      `observe` 之前，那個模式時多 `wn3`）。HD33b 的三個旁觀模式不給 AI，沒有代號。
      `multi`（HD43）只在 `WN3_MODE=vote` 時有；`vote` 時 `wn3` 不是代號（不寫模式名）
- `sources.ai`：`{ "ok": <兩個模型至少一個有成功>, "seconds", "calls": { "claude": n, "gemini": n },
  "errors": { "<模型>": "<代碼>" }, "geminiLocation" }`；`calls` 是這一報的呼叫次數，`errors` 只列有失敗的模型（那個模型
  最多的代碼，`run_cap` 不算），沒有就不出現。`geminiLocation`（字串，HD23）是這一報 Gemini 最後送出的請求用的
  Vertex 區域（`global`，切到備援時是 `us` 之類），Gemini 一次都沒送（沒金鑰、沒有要評的機場）時不出現；燈的欄位不動。這一報沒有要評的機場、金鑰也都在時 `ok: true`。
  `ok: false` 時照其他來源的慣例多一個 `error`（`"claude:no_api_key,gemini:no_api_key"` 這種）。
  HD43：這一報有機場拿到「多模式綜合」那段時多 `wn3Retries`、`wn3Dropped`（`{"claude": n, "gemini": n}`，
  因 WN3 違規重生的次數、其中拿掉那段重生的次數；只有次數，不記違規內容）
- HD50（2026-11-11，只加欄位）：頂層 `ai` 多 `schedule`：`{ "evaluated": true|false, "reason", "nextSlot" }`。
  `reason`：`morning`（早上 09:05 那報，01:05Z 時段）、`typhoon_high`（21:05 那報、有颱風而且有高）、`off_schedule`
  （其他時段）、`forced`（手動 build 選 `ai: on`）、`disabled`（手動 build 選 `ai: off`）；`nextSlot` 是這一報的時段之後
  下一個照平常規則會評的時段（ISO，現在就是下一個 01:05Z）。不評的那報 `sources.ai` 是
  `{ "ok": true, "seconds", "calls": { "claude": 0, "gemini": 0 }, "skipped": "off_schedule" }`（`ai: off` 是
  `"skipped": "disabled"`），沒有 `errors`、`geminiLocation`；評的那報 `sources.ai` 和之前一樣、沒有 `skipped`

HD8（2026-10-19，第五階段新天氣種類；欄位名定案，Shawn 轉給 Duado 寫進 spec 第 16 節；`schema` 維持 `1`，
既有欄位不改名、不改型別、不拿掉）：

- `slots[].causes`：字串陣列，`wind`／`rain`／`snow`／`fog` 裡等級 ≥ 中的，主因在前（規則見上面「新天氣
  種類」）；都低或 `unknown` 是 `[]`
- `slots[].official.wx`：有 TAF 的格是物件，只有警報的格是 `null`：
  `{"phenomena": ["+TSRA", "BR"], "visibilityM": 800, "ceilingFt": 200, "rain": "medium", "snow": "low", "fog": "medium"}`
  - `phenomena`：該格有效時段（含第一格的 METAR）所有天氣現象，去重、照出現順序
  - `visibilityM`：最小能見度（公尺，`9999`＝10 公里以上）；`ceilingFt`：最低雲幕（BKN／OVC 或垂直能見度，
    呎）；沒報是 `null`
  - `rain`／`snow`／`fog`：官方層三類的等級，永遠是字串（`low`／`medium`／`high`）
  - `official.level` 是風與三類取最高；`official.kind` 照舊是風的時段種類
- `slots[].model.ec` 多：`rain6hMm`（6 小時雨量 mm，一位小數或 `null`）、`ptype`（降水型態：`none`／`rain`／
  `freezing_rain`／`snow`／`wet_snow`／`rain_snow`／`ice_pellets`／`freezing_drizzle`，其他代碼 `other`；
  沒資料 `null`）、`p24hRain25`／`p24hRain50`（系集 24 小時雨量 ≥ 25／50 mm 的機率，0–1 或 `null`，同 `p10`）、
  `temp2mC`（2 米溫度 °C，一位小數或 `null`，只是參考、不進規則）、`rain`／`snow`（EC 自己的等級字串或 `null`）
- `slots[].model.gfs` 多：`rain6hMm`、`ptype`（同上的值域）、`visibilityM`（整數公尺或 `null`）、
  `rain`／`snow`／`fog`（GFS 自己的等級字串或 `null`）
- `model.level` 是風與三類取最高；`model.agreement` 還是只看陣風
- `airports[].warnings[]`／`slots[].official.warnings`：`kind` 多 `rainstorm_black`、`rainstorm_red`、
  `thunderstorm`（`source: "hko"`，`code` 是 `WRAINB`／`WRAINR`／`WTS`；文字是天文台三語，zh-TW＝zh-HK）、
  `cwa_heavy_rain`（`source: "cwa"`，`detail` 是特報字樣「大豪雨」／「超大豪雨」；四語是固定句型
  「中央氣象署大豪雨特報，金門在特報範圍」）
- `airports[].taf`、`airports[].metar` 各多 `visibilityM`（整數公尺或 `null`）、`wx`（字串陣列）、`ceilingFt`
  （整數呎或 `null`）；METAR 是觀測值，TAF 是主時段的（涵蓋現在的那個主時段，沒有就第一個還沒結束的）
- `sources.cwa.heavyRainOk: false`＋`heavyRainError`：天氣特報那個請求失敗時才有（颱風警報照常，`ok`
  不受影響）
- 大小：2026-10-19 用 `data` 分支 05:25Z 的快照＋06:20Z 抓的模式實測，`latest.json`（不含 AI 欄位）從
  640 KB 變 1,019 KB（多約 380 KB，`indent=1` 每個新鍵一行）；gzip 後 45 KB（Pages 回應是壓縮過的）

HD13（2026-10-19，金門、馬祖的霧；`schema` 維持 `1`，既有欄位不改名、不改型別）：

- `airports[].metar` 多 `source: "cwa"`：金門、馬祖 AviationWeather 沒有 METAR，改用氣象署局屬站觀測
  （`O-A0003-001`）填同樣的欄位（`windKt`／`gustKt` 由 m/s 換成節，`visibilityM` 由公里描述換算，`wx` 是
  對到的 METAR 代碼，`ceilingFt` 永遠 `null`，`raw` 是 `CWA 467110 2026-10-19T12:00Z 能見度 0.5 km 陰有霧
  風 090° 3 m/s`）。AviationWeather 的 METAR **沒有** `source` 這個鍵
- `slots[].official.kind` 多一個值 `metar`（值域：`main`／`tempo`／`prob30`／`prob40`／`warning`／`metar`）：
  沒有 TAF 的機場第一格由 METAR 撐起（上面「怎麼算」）；這種格的 `wx` 是物件（只有 METAR 一筆）
- `airports[].warnings[]`／`slots[].official.warnings`：`kind` 多 `cwa_dense_fog`（`source: "cwa"`、`level:
  "medium"`、`detail: "濃霧"`；四語「中央氣象署濃霧特報，金門在特報範圍」／zh-CN「中央气象署浓雾特报，金门在
  特报范围」／en「CWA dense fog advisory; Kinmen is in the advisory area」），算 `fog`
- `sources.cwa.obsOk: false`＋`obsError`：局屬站觀測那個請求失敗時才有（颱風警報、特報照常）
- 大小：兩個機場的 `metar` 從 `null` 變物件、第一格多一個官方層，`latest.json` 多約 1–2 KB

HD9（2026-10-20，JMA 大雪警報；只加值，`schema` 維持 `1`，既有欄位不改名、不改型別）：

- 日本 8 個（新千歲、仙台、成田、羽田、中部、關西、福岡、鹿兒島）與沖繩 3 個（那霸、宮古、石垣）的
  `official.warnings` 從 `false` 變 `true`（沖繩實務上不會有大雪警報，接了網頁才不用寫「尚未提供」）
- `airports[].warnings[]`／`slots[].official.warnings`：`source` 多 `"jma"`，`kind` 多 `jma_heavy_snow`（中）、
  `jma_heavy_snow_emergency`（高）、`jma_snowstorm`（低，只列出），都算 `snow`；`code` 是 JMA 的警報種類代碼
  （`06`、`36`、`02`），沒有 `detail`；四語「日本氣象廳大雪警報（千歳市）」／zh-CN「日本气象厅大雪警报（千歳市）」
  ／en「JMA heavy snow warning (Chitose)」（特別警報「大雪特別警報」／`heavy snow emergency warning`，
  暴風雪「暴風雪警報」／`snowstorm warning`；市町村名用 JMA 的日文漢字原樣、en 用 `enName` 去掉 City／Town），
  `issuedAt` 是那一報的 `reportDatetime`
- `sources.jma`（`ok`、`seconds`；失敗時 `error`，其他來源不受影響）

HD27（2026-10-22，JMA 暴風、大雨警報＋氣象署陸上強風特報；只加值，`schema` 維持 `1`，既有欄位不改名、
不改型別、不加欄位）：

- `airports[].warnings[]`／`slots[].official.warnings`：`kind` 多六種，**全部 `level: "low"`（只列出、不升級）**——
  - `source: "jma"`：`jma_storm`（暴風警報，`code` `05`）、`jma_storm_emergency`（暴風特別警報，`35`），算 `wind`；
    `jma_heavy_rain`（大雨警報，`03`）、`jma_heavy_rain_danger`（大雨危険警報，`43`）、`jma_heavy_rain_emergency`
    （大雨特別警報，`33`），算 `rain`。四語照 HD9：「日本氣象廳暴風警報（那覇市）」／zh-CN「日本气象厅暴风警报
    （那覇市）」／en「JMA storm warning (Naha)」（`storm emergency warning`、`heavy rain warning`、
    `heavy rain danger warning`（中文「大雨危險警報」）、`heavy rain emergency warning`）
  - `source: "cwa"`：`cwa_strong_wind`（陸上強風特報），`detail: "陸上強風"`，算 `wind`；四語「中央氣象署陸上強風特報
    （高雄市）」／zh-CN「中央气象署陆上强风特报（高雄市）」／en「CWA land strong wind advisory (Kaohsiung)」，
    括號裡是對到的縣市（桃園、松山是「桃園市、臺北市、新北市」／en `Taoyuan, Taipei, New Taipei`）；`issuedAt` 是
    特報的 `startTime`
- 低的警報不撐起官方層：只有這幾種的格 `official` 照舊是 `null`；有 TAF 或有中以上的警報時才出現在
  `slots[].official.warnings`。`airports[].warnings[]` 照樣列出

HD29（2026-10-22，中國氣象局、韓國氣象廳、PAGASA 經 WMO SWIC；`schema` 維持 `1`，只加值與一個新欄位
`airports[].warningSources`，既有欄位不改名、不改型別）：

- `airports[].warningSources`（新）：字串陣列，這個機場接了哪些官方警報來源，照 `airports.json` 的
  `warningSources`：`cwa`、`hko`、`smg`、`nws`、`jma`、`cma`、`kma`、`pagasa`；沒接是 `[]`（越南 5 個、帛琉）。
  網頁（Duado HW12）原本用 ICAO 前兩碼推，之後改讀這個欄位（Duado HW13）
- 中國大陸 14 個、韓國 4 個、菲律賓 3 個機場的 `official.warnings` 從 `false` 變 `true`
- `airports[].warnings[]`／`slots[].official.warnings`：`source` 多三個值，**`level` 全部 `"low"`（只列出、
  不升級）**，任何一格的 `level`、`causes` 都不會因為這幾種改變：
  - `source: "cma"`（中國氣象局）：`kind` `cma_typhoon_<red|orange|yellow|blue>`、`cma_gale_<red|orange|yellow>`、
    `cma_rainstorm_<red|orange>`、`cma_fog_<red|orange>`（HD53 加 `cma_blizzard_`／`cma_road_icing_`／`cma_cold_wave_`
    `<red|orange|yellow>`，見上面）；`code` 是 CAP 英文的 `event`（`gale`、`Rainstorm`、
    `Dense fog`…），`detail` 是簡中原文 headline（「温州市气象台发布大风黄色预警[Ⅲ级/较重]」）；`text` 的 zh-CN
    是原文、zh-TW 是 OpenCC `s2twp` 轉的（「釋出」改回「發布」）、zh-HK 是 `s2hk` 轉的，結尾「（中國氣象局，
    經 WMO SWIC）」，en 是 CAP 的英文 headline 加 `(CMA via WMO SWIC)`
  - `source: "kma"`（韓國氣象廳）：`kind` `kma_typhoon_warning`、`kma_typhoon_advisory`、`kma_strong_wind_warning`、
    `kma_strong_wind_advisory`、`kma_heavy_rain_warning`、`kma_heavy_snow_warning`；`code` 是 CAP 的 `event`
    （例如 `StrongWind Advisory Change`），`detail` 是英文 headline；中文三語「韓國氣象廳強風注意報（濟州，經
    WMO SWIC）」（zh-CN「韩国气象厅强风注意报（济州，经 WMO SWIC）」，括號裡是機場名稱），en 是英文 headline 加
    `(KMA via WMO SWIC)`
  - `source: "pagasa"`（菲律賓 PAGASA）：`kind` `pagasa_tcws_1`…`pagasa_tcws_5`（熱帶氣旋風球號數）、
    `pagasa_rainfall_red`（豪雨紅色警報）；`code` 是 CAP 的 `event`（`Tropical Cyclone Warning`），`detail` 是
    英文 headline；中文三語「菲律賓 PAGASA 熱帶氣旋 2 號風球（馬尼拉，經 WMO SWIC）」（zh-CN「菲律宾 PAGASA 热带
    气旋 2 号风球（马尼拉，经 WMO SWIC）」、豪雨紅色「豪雨紅色警報」／zh-HK「暴雨紅色警告」／zh-CN「暴雨红色警报」），
    en 是英文 headline 加 `(PAGASA via WMO SWIC)`
  - `issuedAt` 是 CAP 的 `sent`。中國暴雨、韓國豪雨、PAGASA 豪雨紅色算 `rain`，中國大霧算 `fog`，韓國大雪算
    `snow`，其他算 `wind`
- `sources.swic`：`ok`、`seconds`、`caps`（這一報抓了幾則 CAP 原文）；有幾則 CAP 抓不到時多 `capErrors`
  （則數，那幾則跳過、其他照列）。失敗時 `ok: false`＋`error`，其他來源與整報照出
- 網頁的「依據」要寫「中國氣象局（經 WMO SWIC）」這類，並註明 **SWIC 沒有警報不代表官方沒發**

HD14（2026-10-20，多模式投票；欄位定案，Shawn 轉給 Duado；`schema` 維持 `1`。**`model.ec`、`model.gfs`、
`model.agreement` 不改名、不改型別、不拿掉，值也照舊算**；`model.level` 改由投票決定）：

- 頂層 `models`：`[{"id": "ifs", "name": {四語}}, …]`，照 `config.MODELS` 的順序（`ifs`、`gfs`、`ifs-ens`、
  `aifs`、`aigfs`；HD16 加 `icon`、`jma`、`wn2-ens`，之後 `wn3`）。四語名：歐洲中期預報中心 IFS／ECMWF IFS、美國 GFS／NOAA GFS、
  歐洲系集／ECMWF ensemble、歐洲 AI 模式 AIFS／ECMWF AIFS、美國 AI 模式 AIGFS／NOAA AIGFS（zh-HK 同 zh-TW、
  zh-CN 簡體）。每格不放名稱，用 `id` 對
- `slots[].model.models[]`：照頂層 `models` 的順序、每個模式一筆，**該模式這一報沒資料時也出現**（數字、
  `levels`、`level` 全是 `null`）：
  `{"id": "aifs", "run": "2026-10-19T12:00:00Z", "gustKt": 31.2, "gustEstimated": true, "crosswindKt": 18.4,
  "rain6hMm": 3.1, "ptype": "rain", "visibilityM": null, "levels": {"wind": "low", "rain": "low", "snow": "low",
  "fog": null}, "level": "low"}`
  - `run`：那個模式的時次（ISO 或 `null`；`ifs` 同 `runs.ecmwf`、`ifs-ens` 同 `runs.ecmwfEns`）
  - `gustKt`：陣風（節，一位小數）；`gustEstimated`：`true`＝用 10 米平均風 × 係數估算（AIFS、AIGFS；
    HD18 起係數是每個機場自己的，見下面 HD18），
    `false`＝模式自己的陣風（IFS、GFS），`gustKt` 是 `null` 時也是 `null`。網頁要寫「估算陣風」
  - `crosswindKt`（節，含陣風或估算陣風）、`rain6hMm`（mm）、`ptype`（值域同 `model.ec.ptype`；AIGFS 永遠
    `null`）、`visibilityM`（只有 GFS）
  - `levels`：這個模式四類各自的等級（`low`／`medium`／`high`／`null`＝這個模式這一類沒資料、不投）；
    `level`：四類取最高
  - `ifs-ens`（系集）那筆數字全是 `null`，只有 `levels.wind`（`p49Kt` ≥ 30% `high`、否則 `low`）
- `slots[].model.vote`：`{"total": 5, "high": 2, "medium": 3, "low": 1, "level": "high", "thin": false}`。
  票數都是「風」那一類的：`total` 分母（有風的資料的模式數，含系集）、`high` 投高的數、`medium` 等級 ≥ 中
  的數（**不含系集**，同判中的規則）、`low` 投低的數；`level` 是四類投票結果取最高（全無資料 `null`，
  ＝`model.level`）；`thin`：風的分母 < 2
- 頂層 `runs.aifs`、`runs.aigfs`（ISO 或 `null`）；`sources.aifs`、`sources.aigfs`（`ok`、`seconds`、`bytes`、
  `mirror`、失敗時 `error`、沿用時 `reusedFrom`，同 `ecmwf`／`gfs`）。`aifs.mirror` 是 `"aws"`／`"ecmwf"`／
  `"google"`，`aigfs.mirror` 永遠是 `"aws"`
- 大小：用 `data` 分支 `history/20261019T2349Z.json` 加 2026-10-20 01:1xZ 抓的 AIFS（18Z）、AIGFS（12Z）重算，
  `latest.json` 從 1,091 KB 變 **3,276 KB**（多約 2.2 MB，`indent=1` 每個鍵一行、每格 5 筆 × 約 17 行）；
  gzip 後 68 KB → 154 KB（Pages 回應是壓縮過的）。提示詞估的是多 400–500 KB，實際多很多

HD18（2026-10-20，估算陣風的係數改成每個機場自己算；`schema` 維持 `1`，**既有欄位不改名、不改型別**）——
`slots[].model.models[]` 每筆多三個鍵：

- `windKt`：10 米平均風（節，一位小數；沒資料 `null`）。`ifs`＝格結束步長的 `10u`／`10v`（和風向同一個
  時間點）、`gfs`＝格內陣風最大那一點的、`aifs`／`aigfs`＝估算陣風用的那個（格頭尾兩點大的）、`ifs-ens` 永遠
  `null`
- `gustFactor`：估算陣風用的係數（兩位小數，1.2–2.0；保底 1.4）；`gustFactorBasis`：`"airport30d"`（這個機場
  30 天）、`"all30d"`（全部機場 30 天）、`"run"`（這一報全體）、`"default"`（固定 1.4）。只有估算陣風、而且
  `gustKt` 有值的那幾筆（`aifs`、`aigfs`）有，其他是 `null`。`gustKt`＝`windKt` × `gustFactor`（一位小數）
- `crosswindBasis`（HD67）：只有 `aifs`、`aigfs`、`jma` 那三筆有這個鍵；`"mean"`＝那筆的 `crosswindKt` 是用平均風算的，沒有側風是 `null`。沒有這個鍵的舊報是用估算陣風算的
- 大小：2026-10-20 雲端開發機實際跑一報（模式全是 18Z，51 個機場）：`latest.json`（不縮排）2,148 KB，拿掉這
  三個鍵是 1,868 KB，**多約 280 KB**（gzip 後 104 → 118 KB）。提示詞估 100–150 KB；每格 5 筆 × 三個鍵約
  55 bytes × 20 格 × 51 個機場就是 280 KB

HD16（2026-10-20，Open-Meteo 三票、旁觀開關、暴風雪特別警報；`schema` 維持 `1`，**只加值，既有欄位不改名、
不改型別**；要經 Shawn 轉給 Duado 總指揮）：

- 頂層 `models[]` 多三筆（照順序接在 `aigfs` 後面）：`icon` 德國 ICON／德國 ICON／德国 ICON／DWD ICON、`jma`
  日本 GSM／JMA GSM、`wn2-ens` Google WeatherNext 2 系集／Google WeatherNext 2 ensemble；**每筆多 `voting`**
  （布林；`false` 是旁觀模式，網頁標「旁觀，不投票」。目前八筆都是 `true`）
- `slots[].model.models[]` 每格 8 筆，每筆多 `p49Kt`：只有 `wn2-ens` 那筆有值（64 個成員裡估算陣風 ≥ 48 節的
  比例，0–1、兩位小數），其他筆一律 `null`（IFS 系集的機率照舊在 `model.ec.p49Kt`）。
  - `icon`：`gustKt` 是自己的陣風（`gustEstimated: false`）、`windKt` 是同一小時的平均風；有雨量、型態，沒有
    能見度（Open-Meteo 給 `null`）
  - `jma`：估算陣風（`gustEstimated: true`、`gustFactor`／`gustFactorBasis`）；有雨量、型態，沒有能見度
  - `wn2-ens`：`windKt`／`gustKt` 是成員中位數的平均風與估算陣風（`gustEstimated: true`、有 `gustFactor`）、
    `crosswindKt`／`rain6hMm`／`ptype`／`visibilityM` 永遠 `null`；`levels.wind` 只有 `high`／`low`，其他三類
    `null`
  - Open-Meteo 失敗那一報三筆的數字、`levels`、`level` 全是 `null`（HD58 起失敗的那一半沿用上一報，見上面）
- `slots[].model.vote`：`total` 最多 8（旁觀模式不算）
- 頂層 `runs.icon`、`runs.jma`、`runs.wn2-ens`（ISO 或 `null`；Open-Meteo metadata 的最近一報）
- `sources.openmeteo`：`ok`、`seconds`、`bytes`、`calls`（這一報的加權呼叫次數，51 個機場 397.8）；失敗時
  `error`（`timeout`、`http_429`、`network`、`bad_format`……），沒有 `reusedFrom`（HD58 起有）；metadata 問不到時多
  `runError`（例如 `"wn2-ens:timeout"`，資料照用）
- `warnings[].kind` 多 `jma_snowstorm_emergency`（高、算 `snow`，`code` `32`）；四語「日本氣象廳暴風雪特別警報
  （千歳市）」／「日本气象厅暴风雪特别警报（千歳市）」／「JMA snowstorm emergency warning (Chitose)」
- 資料來源頁要標「Open-Meteo（CC BY 4.0）・DWD ICON・JMA・Google WeatherNext 2」（下面「資料來源與授權」）
- 大小：用 Pages 上 2026-10-20 05:55Z 那報加 11:17Z 抓的 Open-Meteo 重算，`latest.json`（不縮排）2,214 KB →
  **3,023 KB（多約 790 KB）**；gzip 後 142 → 174 KB。每格多 3 筆（各約 240 bytes）× 1,020 格，加上既有 5 筆
  多 `p49Kt`

HD24（2026-10-20，投票分母；`schema` 維持 `1`，**只加兩個欄位，票數與規則不變、既有欄位不改名、不改型別**）：

- `slots[].model.vote.mediumTotal`（整數，接在 `medium` 後面）：判「中」時的分母＝風有等級、在投票（`voting`）、
  **不是**只投高（`votesOnlyHigh`）的模式數。`total` 含兩個系集、`medium` 不含，網頁要寫「N 個模式中 M 個認為
  中以上」時用 `medium`／`mediumTotal`（例如 8 票都有資料時 `total` 8、`mediumTotal` 6）；兩個系集都沒資料時
  ＝`total`；沒有任何模式有資料時 0
- 頂層 `models[]` 每筆多 `votesOnlyHigh`（布林；`Model.votes_only_high`）：`true` 的模式只投高或低、判中時不算
  分母，目前是 `ifs-ens`、`wn2-ens`，其他 `false`。`slots[].model.models[]` 不加
- 大小：Pages 上 2026-10-20 15:04Z 那報重算，`latest.json`（不縮排）3,178 KB → 3,195 KB（**多約 16 KB**，
  1,020 格 × `"mediumTotal":6,`）

HD33b（2026-10-25，Open-Meteo 的三個旁觀模式；`schema` 維持 `1`，**只加值與一個新欄位，票數、等級、既有欄位
不改名、不改型別**；要經 Shawn 轉給 Duado 總指揮）：

- 頂層 `models[]` 多三筆（照順序接在 `wn2-ens` 後面，`voting: false`、`votesOnlyHigh: false`）：`gem` 加拿大模式／
  加拿大模式／加拿大模式／Canada GEM、`arpege` 法國模式／法國模式／法国模式／Météo-France ARPEGE、`cma` 中國模式／
  中國模式／中国模式／CMA GRAPES。網頁照 `models[]` 動態列、已會標「旁觀，不投票」（HW6），不用改程式。
  **沒有 UKMO**（CC BY-SA 4.0，見上面「多模式投票」）
- `slots[].model.models[]` 每格 11 筆：三筆的欄位同 `icon`（`gustKt` 是自己的陣風、`gustEstimated: false`、
  `windKt` 同一小時的平均風、有雨量與型態、`p49Kt` 是 `null`；`visibilityM` 只有 `cma` 有值）；`levels`、`level` 照算（`levels.fog` 永遠 `null`，旁觀不判霧），
  但 `vote`、`model.level`、`level`、`causes`、`gap` 和沒有它們時一模一樣。沒資料的那一報（或那幾格，例如
  ARPEGE 一報只到起報後約 102 小時、CMA 約 122 小時，最後幾格）數字與等級全 `null`
- 頂層 `runs.gem`、`runs.arpege`、`runs.cma`（ISO 或 `null`；Open-Meteo metadata 的最近一報）
- `sources.openmeteo`：`calls` 51 個機場 504.9（HD16 是 397.8）；新欄位 `modelError`（只有出錯時才有，例如
  `"cma:bad_units"`、`"gem:missing"`，三個都 `http_400` 時是模式名失效、已經只帶 ICON、JMA 重抓）；`runError`
  多認得三個 id 與 `skipped`
- 大小：用 `data` 分支 2026-10-24 13:06Z 那報加三筆（照 ICON 那筆的長度）重算，`latest.json`（不縮排）
  3,118 KB → **3,980 KB（多約 861 KB）**；gzip 後 166 → 184 KB（2026-10-25 Shawn：可以接受）
- 資料來源頁要標「Open-Meteo（CC BY 4.0）・DWD ICON・JMA・Google WeatherNext 2・ECCC・Météo-France・CMA」
  （下面「資料來源與授權」）

HD38（2026-10-25，航班取消、延誤數上網頁；`schema` 維持 `1`，**只加欄位，既有欄位不改名、不改型別**；網頁是
Duado HW14）：

- `slots[].flights`（新，物件）：這格（依**表定**時間歸格，和 `history/cancellations/` 同一套，
  `cancellations.py`）的航班統計，**出發＋抵達合計**：
  - `total`（表定班數，不含貨機，共掛算一班）、`cancelled`、`delayed`（狀態延誤，或預計／實際比表定晚
    60 分鐘以上）、`diverted`（轉降，不算取消）：整數；對照表沒列的狀態只算在 `total`，不另列
  - `few`：布林，`total` 少於 4 班（`cancellations.FEW_FLIGHTS`，HD37 報告工具的「班次少」同一個門檻）。
    規則照判，只是標出來（網頁加小字「這段時間班次少，一兩班取消比例就很高」）
  - `source`：這格用哪個來源（同 `flightSources`）；`asOf`：統計的時間（這一報的 `generatedAt`；原本五個
    來源照 `history/cancellations/` 的合併規則留了舊列時是那一報的時間）
  - `dep`、`arr`：出發、抵達各自的 `total`／`cancelled`／`delayed`／`diverted`（`few`、`source`、`asOf`
    只在外層）
  - **沒有航班資料的機場、那格沒有任何班機的格都不寫這個鍵**（不寫 `total: 0`，免得和「沒有資料」混在一起）。
    已經過去、但還在 `slots` 裡的那格（現在那格）照算
  - 原本五個來源：這一報統計和 `history/cancellations/` 已有的同一格照存檔的規則合併（新的班數比舊的少就留
    舊的），網頁看到的和存檔一致
- `airports[].flightSources`（新，字串陣列）：這一報航班統計用的來源，`taoyuan-airport`（桃園機場）、`tsa`
  （松山機場）、`kia`（高雄機場）、`hongkongairport`（香港機場管理局）、`aacm`（澳門民航局）、`tdx`（交通部
  運輸資料流通服務平臺，台中、台南、花蓮、台東、澎湖、金門、馬祖南竿）；和逐班紀錄的 `source` 同一套。這一報
  抓不到或算不出來、或沒有航班來源的機場是 `[]`
- `sources.tdx`（新）：`{"ok", "seconds", "calls", "monthCalls"}`；`calls` 是這一報送出的 TDX 資料請求數、
  `monthCalls` 是含這一報的本月合計（build＋事件保存，下面「TDX 用量」）；`error` 多 `not_configured`（沒設
  金鑰）、`monthly_limit`（本月到 1,700 次，不請求）；有機場沒回或算不出來時 `statsError`（`"<機場>:<訊息>"`）
- 分類新增（`cancellations.py`，台灣三個來源與 TDX；新存的資料才套）：開頭「加班」→ 正常；開頭「轉降」→
  `diverted`（`history/cancellations/` 的 `dep`／`arr` 多 `diverted`，HD38 以前的列沒有，當 0）；
  `預計HH:MM到站`／`離站`／`出發`（可帶月日）→ 正常、時間當預計時間算延誤。逐班紀錄的 `class` 多
  `diverted`
- 不寫 `history/cancellations/` 的只有 TDX 的七個機場（每 6 小時的統計在 `history/<時間>.json` 的
  `slots[].flights` 裡；HD37 報告工具的停飛實測照舊讀事件保存的逐班紀錄）
- 3 小時格：同一批航班另外依表定歸 3 小時格（`cancellations.slot_stats(..., hours=3)`、`build.slot_flights`），
  給 HD35 的每機場檔 `slots3h[].flights`（同欄位）
- 大小：`data` 分支 2026-10-24 13:06Z 那報的 `latest.json`（不縮排）加上 17:07Z 實抓的五個來源與事件逐班紀錄
  重建的 TDX 七個機場，3,194 KB → 3,205 KB（**多約 11 KB**；有航班的格 41 格，每格約 260 bytes）

規格以外加的欄位與值（網頁可以忽略）：

- HD2（2026-10-19）加的節欄位（要進 Duado spec 第 16 節；舊欄位全部照出、型別不變）：
  - `slots[].model.ec.hresGustKt`、`slots[].model.gfs.gustKt`：模式陣風（節，一位小數）；
    `hresGustMs`／`gustMs` 照舊是 m/s
  - `slots[].model.ec.p29Kt`、`p37Kt`、`p49Kt`：系集「陣風 ≥ 29／37／49 節」的機率（0–1）。實際對應的
    門檻：`p29Kt` 就是 `p15`（≥ 15 m/s ≈ 29.2 節）、`p49Kt` 就是 `p25`（≥ 25 m/s ≈ 48.6 節）；
    `p37Kt` 目前沒有來源（ECMWF 開放資料沒有 ≥ 19 m/s 的機率），一律 `null`，保留給之後用 GEFS 系集成員
    自己算

- `runs.ecmwfEns`：系集機率那一報（只有 00／12Z 有，可能比 HRES 早一報）
- `sources.<名稱>.seconds`、`bytes`；`sources.ecmwf.ensembleOk`／`ensembleError`（只有系集失敗時）；
  `sources.flights`
- `sources.<名稱>.error` 多一個值 `"timeout"`：超過時間預算被放棄（這時 `seconds` 是預算）
- `sources.<名稱>.error` 多一個值 `"too_large"`（HD44）：`http_get` 的單一回應超過上限（`max_bytes`，算解壓縮後的
  大小；有 `Content-Length` 而且已經超過就不讀），關掉連線、**不重試**；log 印網址（超過 200 字截斷）、上限與已讀
  bytes，已讀的照算進 `bytes`。預設上限 `sources.MAX_BYTES`，GRIB 下載（GFS、AIGFS、GEFS 的 `Range`、NOMADS
  GRIB filter）另外傳比較大的上限；數字與實測見 `sources/__init__.py`
- `sources.ecmwf.mirror`：HRES 實際從哪裡下載，`"aws"`／`"ecmwf"`／`"google"`
- `sources.gfs.mirror`（H10）：GFS 最後從哪裡下載，`"aws"`（AWS 開放資料鏡像）／`"nomads"`
- `sources.ecmwf.reusedFrom`、`sources.gfs.reusedFrom`：這次失敗、模式資料沿用之前的結果時，抄的
  那一份的 `generatedAt`（`ok` 仍是 `false`，網頁照樣顯示「這次沒讀到」）
- `sources.cwaTyphoon`、`sources.jmaTyphoon`（HD34，每報都有）：颱風地圖的兩個官方來源（下面「颱風地圖」），
  `{"ok", "seconds", "storms"}`（`storms` 是這報那個來源有幾顆，含範圍外）；JMA 某一顆抓不到時多
  `tcErrors`（`"TC2637:http_500"`，那顆跳過）。失敗時 `error`，`latest.json` 其他內容不受影響；路徑本身不進
  `latest.json`
- `sources.tracks`（HD21）：颱風路徑抽取，**只在 `events.json` 有事件在期間內時才有**：
  `{"ok", "seconds", "bytes"}`；有模式抽不出來時 `ok: false`、`error: "partial"`（其他模式照寫），超時
  `error: "timeout"`。路徑本身不進 `latest.json`（在 `data` 分支，下面「事件保存」）
- `sources.flights.statsError`：航班取消／延誤統計算不出來或寫檔失敗時才有，`"<機場>:<訊息>"`
  （多個用 `; ` 接）；不影響 `latest.json` 其他內容
- `warnings[].code`（天文台／SMG 信號代碼，例如 `TC8NE`、`TC3`）、`warnings[].detail`（氣象署警戒區原文、
  SMG 的說明原文）
- `official.warnings`（這格套用了哪些警報）；只有警報、沒有 TAF 的格 `official.kind` 是 `"warning"`
  （HD8 起只有中以上的警報才會撐起這種格）
- 官方與模式都沒資料的格：`level: "unknown"`、`basis: "none"`、`model.level: null`；
  `agreement` 在少一個模式時是 `null`
- TAF 沒涵蓋、也沒有警報的 0–30 小時格：`official: null`、`basis: "model"`

## 颱風地圖（HD34）

Shawn 2026-10-23、2026-10-25 定案：**只轉載官方路徑與暴風圈，HongThai 不自己算任何路徑**——台灣附近用
中央氣象署開放資料、境外用日本氣象廳（WMO 西北太平洋區域專責氣象中心），都標出處。~~台灣與境外機場都不算「幾點進暴風圈」~~
→ **2026-10-27 改（HD41）**：51 個機場都依官方暴風圈預報推算進入／離開時間（`entries`，下面「進暴風圈時間」），
**不是官方發布**。網頁（Duado HW15）只在範圍內有颱風時出現：列表頁最上面一張、機場頁一張小圖。
程式在 `src/hongthai/sources/typhoon.py`（抓取、解析）、`src/hongthai/typhoons.py`（選哪一份、範圍、輸出）與
`src/hongthai/stormentry.py`（進暴風圈時間）。

- 每報抓（`build.py` 的來源 `cwaTyphoon`、`jmaTyphoon`，各自的時間預算 15、20 秒，失敗互不影響）：
  - 氣象署 `GET https://opendata.cwa.gov.tw/api/v1/rest/datastore/W-C0034-005`（「颱風消息與警報-熱帶氣旋
    路徑」，`CWA_API_KEY`）：西北太平洋與南海所有活動中的熱帶氣旋，過去與現在的定位（`AnalysisData.Fix`）、
    預報點（`ForecastData.Fix`）、七級／十級風暴風半徑、70% 機率圈半徑（公里）。HD34 照
    [資料說明](https://opendata.cwa.gov.tw/opendatadoc/MFC/W-C0034-005.pdf)的 XML 欄位猜的鍵名全對不上
    （每顆都解析不到位置），HD34b 照 2026-10-25 13:06Z 實抓的回應改成實際的鍵名（`DateTime`、
    `CoordinateLatitude`／`CoordinateLongitude`、`InitialTime`＋`ForecastHour`、`Circle15ms`、
    `Radius70PercentProbability`，`sources/typhoon.py` 開頭）。原始回應存 `history/raw/<日期>/<HHMM>Z-cwa-typhoon.json`
  - 日本氣象廳 `https://www.jma.go.jp/bosai/typhoon/data/targetTc.json` → 每顆
    `…/<代號>/specifications.json`（實況、預報點、予報円、暴風警戒域、強風域、暴風域，公里與海浬）與
    `…/<代號>/forecast.json`（過去路徑與 JMA 畫圖用的幾何）。2026-10-25 00:45 JST 實抓：targetTc 211 bytes，
    每顆兩個檔各 2–4 KB；原始回應存 `history/raw/<日期>/<HHMM>Z-jma-typhoon.json`
- **選哪一份**（Shawn 2026-10-25 定案）：**以颱風為單位、中途不換**。氣象署那份的過去路徑或目前位置曾經落在
  「台灣附近」（北緯 18–30、東經 112–130，`typhoons.TAIWAN_NEAR`，和地圖框分開）的，這顆整個生命期都用氣象署；
  從頭到尾沒進過的用**日本氣象廳（WMO 西北太平洋區域專責氣象中心）**。沒用的那份記在 `others`（不畫兩條）
  - 每顆選到的來源記在 `storms[].source`（另有 `sourceId` 是來源自己的代號），下一報讀上一份 `typhoons.json`：
    **上一報已經是 `cwa` 的一律維持 `cwa`，不切回 `jma`**（反過來 `jma` → `cwa` 會發生：颱風這一報才進台灣附近）
  - 上一份是 `cwa`、這一報氣象署沒有這顆時：氣象署整個失敗，或成功但沒列這顆而日本氣象廳還有 → 沿用上一份那筆
    （`stale` 照這一報的時間重算、記 `reusedFrom`，`others` 換成這一報日本氣象廳的）；氣象署成功、兩邊都沒有了
    → 颱風結束，拿掉；氣象署回來了就用這一報的
  - 只有一邊有：只有日本氣象廳（例如氣象署失敗、上一份也不是 `cwa`）就用日本氣象廳；只有氣象署、從沒進過台灣
    附近就用氣象署（有官方資料就畫）
  - 同一顆的判斷（HD34b 改）：**不比編號**——氣象署的颱風編號（`CwaTyNo`）是氣象署自己的、和國際編號不同號
    （2026-10-25 薔琵氣象署 29、國際 2630；HD34 當成同號，把氣象署煙花配給了日本氣象廳薔琵）。兩邊都有英文名就比
    名稱（不分大小寫、忽略連字號）；有一邊沒有（熱帶性低氣壓）就看目前位置相距 300 公里內、定位時間相差 6 小時內。
    上一份的同一顆：兩邊都有英文名時只比英文名；有一邊沒有才用 `id`、`sourceId` 或 `others` 的代號認
- **範圍**：目前位置或任一預報點落在地圖框（全部機場的經緯度外擴 5 度，往外取到 0.1 度：北緯 2.3–50.5（HD52 加稚內，以前 47.8）、
  東經 98.9–149.8，`typhoons.BOUNDS`，`typhoons.json` 的 `bounds`）內才算；範圍外的只在 `outOfRange` 記編號
- **減弱或結束的拿掉**（HD34c，Shawn 2026-10-26 定案，`typhoons.ended_reason`）：任一來源說這顆已經減弱或結束，
  整顆從 `storms` 拿掉（不畫、不列圖例），記在 `ended`（`{"id", "source", "reason"}`，範圍內外都記）；
  **不沿用上一份那筆**（上一份是 `cwa` 也一樣），之後另一邊又重新發報（再增強）就照一般規則回來。原因碼：
  - `jma_low`：日本氣象廳 `specifications.json` title 的 `category.en` 是 `LOW`（温帯低気圧，最後一報）。
    `targetTc` 之後還會留著它：TC2636（薔琵）2026-10-25 21:45 JST 標 `LOW`，到 10-26 08:26Z 還在、13:06Z 才不列
  - `cwa_td`：氣象署命名過的颱風（有 `CwaTyNo`）最新定位的 `MaxWindSpeed` 低於 17.2 m/s（氣象署輕度颱風的下限，
    `typhoons.CWA_TY_MIN_MS`）＝減弱為熱帶性低氣壓。從沒命名過的熱帶性低氣壓（只有 `CwaTdNo`）照舊顯示
  - `jma_td`（HD34d，Shawn 2026-10-26 23:43）：日本氣象廳那顆**命名過**（有國際編號 `typhoonNumber`）、title 的
    `category.en` 是 `TD`（台風から変わった熱帯低気圧），**而且沒有任何預報點**（只剩實況＝最後一報）。還有預報點的
    TD（日本氣象廳還在追，預期再發展）與沒命名過的 TD 照舊顯示
- **名稱**（HD34c、HD34d）：中文名先查颱風名稱對照表 `typhoon_names.json`（`data` 分支那份優先，沒有才用 `airports.json`
  旁邊的 repo 那份；查不到時當報抓三個機關的官方名單更新，下面「颱風名稱對照表」）
- **原文照轉載**（`storms`；`entries` 是另外推算的，下面「進暴風圈時間」）：不平滑、不內插、不延伸；數值與單位照原文（氣象署只有公里，JMA 公里與海浬都是原文，**沒有
  換算**）。唯一的相加是氣象署預報點的時間＝`InitialTime`＋`ForecastHour`（原文兩個欄位）。`issuedAt` 超過 12 小時就
  `stale: true`
- 失敗只 log：兩個來源都失敗時沿用上一份的 `storms`（`stale` 重算、記 `reusedFrom`），沒有上一份就是沒有颱風；
  組不出來時 `data` 那份不動、Pages 照發上一份；整個 build 失敗改發布上一份時 `typhoons.json` 也一起發布

`typhoons.json`（GitHub Pages，和 `latest.json` 同一層，只放最新一份；`data` 分支根目錄同一份），沒有颱風時
`active: false`、`storms: []`（下面是 2026-10-25 13:06Z 那報實抓的資料在 HD34b 跑出來的，`tests/test_typhoons.py`；
HD34c 起那報日本氣象廳的薔琵已是 `LOW`，會從 `storms` 移到 `ended`，名稱照對照表）：

```json
{
 "schema": 1, "generatedAt": "2026-10-25T13:06:00Z", "active": true,
 "bounds": {"south": 2.3, "north": 50.5, "west": 98.9, "east": 149.8},
 "sources": {"cwa": {"ok": true}, "jma": {"ok": true}},
 "storms": [
  {
   "id": "2630",
   "name": {"zh-TW": "薔琵", "zh-HK": "薔琵", "zh-CN": "Champi", "en": "Champi"},
   "source": "cwa", "sourceId": "ty29", "issuedAt": "2026-10-25T06:00:00Z",
   "url": "https://www.cwa.gov.tw/V8/C/P/Typhoon/TY_NEWS.html", "stale": false,
   "others": [{"source": "jma", "id": "TC2636", "issuedAt": "2026-10-25T12:45:00Z",
               "url": "https://www.jma.go.jp/bosai/map.html#contents=typhoon"}],
   "past": […, {"time": "2026-10-25T00:00:00Z", "lat": 29, "lon": 124.7},
            {"time": "2026-10-25T06:00:00Z", "lat": 30.1, "lon": 125.4}],
   "now": {"time": "2026-10-25T06:00:00Z", "lat": 30.1, "lon": 125.4,
           "radius15": [{"dir": "all", "km": 150}], "radius25": []},
   "forecast": [{"time": "2026-10-25T12:00:00Z", "leadHours": 6, "lat": 30.6, "lon": 126.5,
                 "probabilityRadius": {"km": 40}, "radius15": [{"dir": "all", "km": 150}],
                 "radius25": [], "stormWarning": []}, …]
  },
  {"id": "2631", "source": "jma", "sourceId": "TC2637", …,
   "others": [{"source": "cwa", "id": "ty30", "issuedAt": "2026-10-25T06:00:00Z", …}], …}
 ],
 "outOfRange": [],
 "ended": [],
 "entries": [{"iata": "GUM", "icao": "PGUM", "stormId": "2631", "source": "jma", "circle": "jma_storm_warning",
              "enterAt": "2026-10-30T01:00:00Z", "exitAt": null, "now": false,
              "issuedAt": "2026-10-25T10:10:00Z", "method": "linear_hourly"}]
}
```

- `id`（網頁拿來當鍵）：國際編號（`2630`，只有日本氣象廳的 `typhoonNumber` 有，用氣象署那份時也拿配到的日本氣象廳
  那份的）；這一報沒有國際編號但上一份同一顆是國際編號就沿用；都沒有（熱帶性低氣壓）是 `cwa-td33`（氣象署熱帶性
  低氣壓編號）或 `jma-TC2638`（JMA 代號），氣象署那份沒配到日本氣象廳的颱風是 `cwa-ty29`
- `name`：zh-TW／zh-HK／zh-CN 都是 對照表（各欄只用各自機關的）→ 氣象署這一報給的中文名（用日本氣象廳那份時借
  配到的氣象署那份的）→ 英文名（HD34d 起 zh-CN 也借氣象署的譯名；HD34c 時 zh-CN 是 對照表 → 英文名），en 一律
  來源的英文名；英文名都沒有（熱帶性低氣壓）就用 `TD33`／JMA 代號、不查表。對照表查不到的先當報更新對照表
  （下面「颱風名稱對照表」的「自動更新」），還是沒有才退回；沿用上一份的那筆也照對照表重算中文名
- `ended[]`：這一報說已經減弱或結束而拿掉的（見上面），`reason` 是 `jma_low`／`jma_td`／`cwa_td`，`source` 是說的
  那一邊
- `source` 與 `url`：`cwa` 是氣象署颱風消息頁、`jma` 是日本氣象廳颱風資訊頁（網頁出處連這裡）；`sourceId`：
  那個來源自己的代號（氣象署 `ty29`／`td33`，`CwaTyNo`／`CwaTdNo`、JMA `TC2636`）；`issuedAt`：
  JMA 是發布時間，氣象署資料沒有發布時間，用最新定位時間（預報的 `InitialTime`）
- `past[]`：過去路徑（原文的點，最後一點通常就是 `now`）。氣象署每點有 `time`；JMA 的 `time` 是 null，
  另有 `stage`（`preTyphoon`＝熱帶低氣壓階段、`typhoon`）
- `now`／`forecast[]`：`radius15`／`radius25` 是七級（15 m/s）／十級（25 m/s）風暴風半徑（JMA 的強風域／
  暴風域），每筆 `{"dir", "km"[, "nm"][, "area"]}`，`dir` 是 `all` 或八方位（JMA 依方位給不同半徑，`area` 是
  原文 `東`、`南西`、`全域`）；氣象署的點有四象限半徑（`QuadrantRadii`，實抓只有定位點有）時另有
  `radius15Quadrants`／`radius25Quadrants`（HD41，`[{"dir": "NE"|"SE"|"SW"|"NW", "km"}]`，`radius15`／`radius25`
  照舊只放整圈）；`forecast[]` 另有 `leadHours`、`probabilityRadius`（70% 機率圈，JMA 的予報円）、
  `stormWarning`（JMA 預報點的**暴風警戒域**，格式同 `radius25`；氣象署是 `[]`）。JMA 的點另有 `category`
  （`TD`／`TS`／`STS`／`TY`／`LOW`，`LOW` 是溫帶低氣壓）與 `jmaShapes`（JMA `forecast.json` 那一點的
  `galeWarningArea`（偏心圓：`center` [緯, 經]、`radius` 公尺）、`stormWarningArea`、`probabilityCircle`，
  照原樣）
- `stale`：`issuedAt` 超過 12 小時；`reusedFrom`：沿用上一份時那份的 `generatedAt`——兩個來源都失敗時在最上層，
  上一份是 `cwa`、這一報氣象署沒有這顆時在那一顆（連續沿用時是第一次沿用的那份）
- `sources.cwa`／`jma`：這報兩個來源有沒有抓到（`error` 同 `latest.json` 的 `sources.cwaTyphoon`／`jmaTyphoon`）

### 進暴風圈時間（HD41）

Shawn 2026-10-27 16:52、18:34 定案（氣象署 10/27 書面回覆後，`docs/worklog/2026-10-27.md`）：**51 個機場都做**，
依那顆颱風選用來源的**官方暴風圈預報推算**進入與離開的時間，放在 `typhoons.json` 的 `entries`。
**這是 HongThai 依官方暴風圈預報推算的，不是官方發布**；氣象署回覆第 1 點（延伸詮釋可能涉及預報）所以推算方法
刻意單純、可說明，不加任何自己的預測。網頁（Duado HW21）的句子寫明「依<來源>官方暴風圈預報推算」，境外機場
（日本氣象廳那份）加註「非日本氣象廳發布」（例如「依日本氣象廳暴風警戒域預報推算（非日本氣象廳發布）」），
旁邊附標語「以上言論僅提供學術討論之用，氣象預報應以氣象署為準」。程式在 `src/hongthai/stormentry.py`。

- **來源**：和颱風地圖同一份（`storms[].source`，以颱風為單位、中途不換：台灣附近照氣象署、其他照日本氣象廳）；
  `stale`（資料超過 12 小時）的不算，`ended` 的本來就不在 `storms`。兩個來源都失敗、沿用上一份 `storms` 時照
  沿用的那筆算（`stale` 了就不算）
- **圈**（`circle`）：
  - 氣象署：`cwa_r15`（七級風暴風半徑 `Circle15ms`，15 m/s）、`cwa_r25`（十級風 `Circle25ms`，25 m/s），
    實況點與預報點同一種圈；**不用** 70% 機率圈
  - 日本氣象廳：`jma_storm_warning`（預報點的**暴風警戒域**＝暴風域 25 m/s 可能到達的範圍，原文已含預報誤差；
    起點是實況點的暴風域，和 JMA 自己 `forecast.json` 的 `stormWarningArea` 一樣從實況暴風域接到各預報點的
    暴風警戒域）、`jma_storm`（實況點的暴風域）、`jma_gale`（實況點的強風域，15 m/s）。預報點沒有暴風域與
    強風域，所以 `jma_storm`／`jma_gale` 只看實況（只會有 `now`，不算進入時間）
- **半徑**：原文有公里用公里，只有海浬的乘 1.852。方位：氣象署實況點的四象限半徑（`radius15Quadrants`／
  `radius25Quadrants`）有就照機場在中心的哪個象限（`NE` 0–90 度…）用那個半徑，沒有（預報點、上一份沿用的
  那筆）用整圈；日本氣象廳兩個相對的方位（`北`／`南`、`南西`／`北東`）是**偏心圓**（氣象廳的定義：直徑兩端
  分別在兩個方位的距離上），圓心往大的那邊移（大－小）÷2、半徑（大＋小）÷2——2026-10-25～27 實抓的 9 報煙花
  強風域，這樣算的圓心和 JMA `forecast.json` 的 `galeWarningArea` 都差 1 公里內（半徑差約 2 公里：JMA 用
  海浬算、這裡照原文的公里）；`全域` 是整圈，其他看不懂的組合用最大的那個當整圈
- **時間**：實況點＋預報點（官方的點）照時間排，取**第一段連續都有這種圈的點**（中間有一點沒有這種圈就到前一點
  為止）。相鄰兩點之間，**圓心經緯度與每個方位的半徑照時間線性內插**，每個 UTC 整點檢查機場（`airports.json`
  的座標）在不在圈內，距離用大圓距離。第一個在圈內的整點＝`enterAt`、之後第一個不在圈內的整點＝`exitAt`；
  到最後一點還在圈內就沒有 `exitAt`。**不外插**：最後一個點之後、第一個點之前都不算
- **實況點就在圈內** → `now: true`、`enterAt: null`（實況是那份官方資料的定位時間，不是 `generatedAt`；
  氣象署的實況通常比 `generatedAt` 早幾個小時）
- **欄位**（每筆，同一個機場、同一顆、同一種圈一筆；沒有進入的不寫；沒有颱風是 `[]`）：
  `{"iata", "icao", "stormId", "source": "cwa"|"jma", "circle", "enterAt", "exitAt", "now", "issuedAt", "method"}`——
  `stormId` 是 `storms[].id`；`enterAt`／`exitAt` 是 UTC 整點（ISO，可能是 null）；`issuedAt` 是那份官方資料的
  發布時間（`storms[].issuedAt`）；`method` 目前只有 `linear_hourly`（上面的方法）。照 `storms`、`airports.json`、
  圈的順序排
- 實跑（`tests/test_stormentry.py` 的 `test_real_1306z`）：2026-10-25 13:06Z 那報，日本氣象廳煙花（TC2637）117 小時
  那點的暴風警戒域（北緯 17.6、東經 147.4、650 公里）蓋到關島，`GUM` `jma_storm_warning` 10-30 01Z 進入、預報範圍
  結束還在圈內；薔琵那報日本氣象廳已是 `LOW`（拿掉）。同一報氣象署那份的薔琵單獨算（日本氣象廳當作失敗）：七級風
  在 10-26 00Z（18 小時那點，150 公里）蓋到鹿兒島，24 小時那點沒有七級風（變性為溫帶氣旋）→ 沒有離開時間

### 颱風名稱對照表（HD34c）

`typhoon_names.json`（`airports.json` 旁邊，build 用 `--airports` 那個檔的同一個目錄；讀不了只 log、名稱照來源給的）：
西北太平洋及南海的 **140 個名字**（WMO 颱風委員會的固定輪替，照第 1 組到第 5 組、每組 28 個的順序），每筆
`{"en", "zh-TW", "zh-HK", "zh-CN"}`。**三個中文欄一律照各機關的官方名單原樣抄，不自己翻、不用二手來源**；
`sources` 記每一欄的機關、頁面標題、網址與抓取時間（UTC）：

| 欄位 | 機關 | 網址（2026-10-26 抓） |
| --- | --- | --- |
| `zh-TW` | 中央氣象署「表2-1 西北太平洋及南海颱風中文譯名及國際命名對照表(2026年6月更新)」 | <https://www.cwa.gov.tw/V8/C/K/Encyclopedia/typhoon/typhoon-07.txt> |
| `zh-HK` | 香港天文台「2026年起生效的西北太平洋及南海熱帶氣旋名字」 | <https://www.hko.gov.hk/tc/informtc/sound/tcname2026e.html> |
| `en` | 香港天文台英文版（同一份名單） | <https://www.hko.gov.hk/en/informtc/sound/tcname2026e.html> |
| `zh-CN` | 中國氣象局國家氣象中心（中央氣象台）「台风命名_西北太平洋」（自 2026 年 6 月 8 日起執行） | <https://www.nmc.cn/publish/typhoon/typhoon-name/index.html> |

- 比對英文名照 `typhoons._name_key`（不分大小寫、忽略非英數字：氣象署 `IN-FA`、天文台 `In-fa`、氣象署表 `In-Fa` 都一樣）；
  三份名單的英文名在這個比法下 140 個完全一致
- 三個機關譯名不同的照各自的（例如 Damrey：氣象署「丹瑞」、天文台「達維」、中國氣象局「达维」）
- 某個機關的頁面抓不到時那一欄先放空字串（`tests/test_typhoons.py` 的 `EMPTY_OK` 列出；目前沒有），名稱退回下一順位
- WMO 颱風委員會之後再除名替補：下面的自動更新會寫進 `data` 分支那份；repo 這份要更新時重新從三個機關的現行版抄，
  更新 `sources` 的抓取時間（比 `data` 分支那份新就改用 repo 的）

**自動更新**（HD34d，Shawn 2026-10-26 23:43，`typhoons.refresh_names`、`sources/tcnames.py`）：

- 平常照對照表對，**不連外**。先讀 `data` 分支根目錄的 `typhoon_names.json`（自動更新寫的），沒有才讀 repo 的；
  repo 那份 `sources` 的 `fetchedAt` 比較新時（之後有人改了 repo 的表）用 repo 的（`typhoons.read_names`）
- `storms`（範圍內、這一報來源給的）或 `ended` 裡有英文名在表裡查不到：**當報**抓三個機關的官方名單（同上表四頁；
  天文台網址有年份，**先試當年、404 再試前一年**），解析成同一個格式（`typhoons.merge_names`）：每格的英文名照三份
  的多數，三個中文欄**各自只用自己機關的**，那個機關這一格的英文名不同（還沒換新名字）就空著，不互相補、不翻譯
- 新抓到的名單寫進 `data` 分支那份（`sources` 的 `fetchedAt` 更新），這一報就用新表重組。抓取失敗或解析出來的表
  不合理（不是 140 筆、英文名空白或重複、某一欄空白超過 14 格）**名單不換**，只記 log
- 同一個名字同一天（UTC）只抓一次：抓過的記在那份的 `refreshTried`（`{"date", "names": [比對用的英文名]}`；抓取
  失敗也記，`names`／`sources` 照舊）
- 時間：不另外算進 `BUDGET_S`；三個網站（天文台中英文兩頁）平行抓、各逾時 15 秒、不重試，最壞約 30 秒（天文台當年
  404 再抓前一年）。2026-10-26 實抓四頁約 3.5 秒
- log 一行：英文名、`id`、結果（`refreshed`＝表裡有了／`still_missing`＝抓到了但還是沒有，或今天抓過了／
  `fetch_failed`＝抓取失敗或不合理，括號是原因碼），不印預報數值
- 抓了還是沒有、或抓不到：**三種中文都先借氣象署當報的譯名**（用日本氣象廳那份時借配到的氣象署那份的），再沒有用
  英文名；en 一律英文名

## 遠期關注（HD42）

Shawn 2026-10-27 21:28–21:37 定案（`docs/worklog/2026-10-27.md`）：第 6–15 天單一模式的陣風與時間基本上是雜訊，所以
**只看系集的成員同意比例**，三套分開列、不合併、不給等級。**不進 `latest.json`、不給 AI、不參與 AI 評論與投票**，
0–5 天的燈號照舊。網頁（Duado HW22）在任一套 49 節比例 ≥ 20% 那天才顯示；**資料端每天每個機場都存**，之後對照準不準。

- 程式：`src/hongthai/longrange.py`（`python -m hongthai.longrange --archive data`），GEFS 在
  `src/hongthai/sources/gefs.py`，歐洲系集與 WN2 是 `sources/ecmwf.py`、`sources/openmeteo.py` 的 `fetch_longrange`
- 排程：`.github/workflows/longrange.yml`，**每天 11:47Z 一次**（可手動 Run workflow）。不進 build（預算已經
  1,910 秒）；GitHub 自己的 cron 就好，Cloudflare Worker 不用改。時間依實測的出齊時間（UTC）：GEFS 00Z 31 個成員的
  f360 約 06:20、ECMWF 系集機率到 360 小時約 08:01、**WN2 00Z 上 Open-Meteo 約 11:00–11:30**（metadata 的
  `last_run_availability_time`：10/20 11:02、10/27 11:27），所以排在 WN2 之後約 20 分鐘
- 發布：`longrange.yml` **不部署 Pages**（Pages 一次部署就換掉整個站，這裡沒有 `latest.json`、`og/`、`airports/`），
  只寫 `data` 分支；**下一次 build 的 `publish` 原樣複製到 Pages**（同 `typhoons.json`），正常是 13:05Z 那次。
  GitHub 排程晚到 13:05Z 之後就等 20:25Z 那次
- `data` 分支：`longrange.json`（最新一份）與 `history/longrange/<基準日>.json`（每天一份，同一天再跑覆寫）

### 三套怎麼算

| 套 | 成員 | 資料 | 陣風 | 範圍與步長（2026-10-27 查） |
| --- | --- | --- | --- | --- |
| 歐洲系集 `ifsEns`（ECMWF ENS） | 51 | 開放資料現成的系集機率 `10fgg15`（≥ 15 m/s）、`10fgg25`（≥ 25 m/s），機場最近格點（同 `latest.json` 的 `p29Kt`／`p49Kt`） | 有 | 0.25°；機率產品到 **360 小時**、每 12 小時一個 24 小時窗（0–240 小時在 `…-240h-enfo-ep`，`228-252`…`336-360` 在 `…-360h-enfo-ep`）；只有 00／12Z。10 個窗兩個參數約 8.4 MB |
| 美國系集 `gefs`（NOAA GEFS，新來源） | 31（控制 `gec00`＋擾動 `gep01`…`gep30`） | AWS `noaa-gefs-pds` 的 `pgrb2bp5`（b 檔）`GUST:surface`，`.idx` 分段下載 | **有**（b 檔第 30 筆；a 檔 `pgrb2ap5` 沒有陣風、只有 10 米風；0.25° 的 `pgrb2sp25` 有陣風但只到 240 小時） | **0.5°**；每個時次到 **384 小時**（00Z 延長到 840），240 小時以前每 3 小時、以後每 6 小時一個檔；這裡一律只抓 6 小時整的（41 個步長 × 31 ＝ 1,271 個檔，約 222 MB） |
| Google WN2 系集 `wn2Ens`（經 Open-Meteo） | 64 | 系集 API、同 build 的模式代號，只要 `wind_speed_10m`，`start_date`／`end_date` 只抓第 6–15 天 | **沒有** → 10 米風 × 機場的 G（`estimated: true`） | 0.25°；6 小時一點，00Z 那報到起報後 366 小時；約 0.86 MB |

- **窗**：三套用同一組 UTC 24 小時窗，對齊歐洲系集機率產品 00Z 起報的提前 120–144、144–168…336–360 小時，也就是
  **第 6–15 天的 00Z–24Z**（`windows[].day` 6–15）。基準日是「現在減 8 小時」那天的 00Z（11:47Z 跑就是當天；半夜手動跑
  是前一天，那時當天 00Z 的系集還沒出）。網頁怎麼標日期由 HW22 決定，資料端每窗給 `from`／`to`（UTC）
- **起報**：每套各自找最新出齊的一報、`runs` 各自記。歐洲系集：最新出到 360 小時的 00／12Z（窗換成那一報的步長，
  換不過去的窗是 null）；GEFS：從基準日 00Z 往回每 6 小時找，`gec00` 與 `gep30` 的最後所需步長都在才算出齊；
  WN2：Open-Meteo 當下最新的一報（起報時間問 metadata）
- **GEFS 與 WN2 的比例**：每個成員每個窗取窗內（**含頭尾**，所以是 00、06、12、18、24Z 五個時間點）的最大值，
  取一位小數後數達門檻的成員比例。GEFS 的 `GUST` 是瞬時值（同 GFS）；WN2 是 10 米平均風 × G（同
  `assess.ensemble_for_slot`）。沒有值的成員不算分母（`members` 是有值的成員數）。GEFS 的 b 檔萬一沒有 `GUST`，
  那個檔改抓 a 檔的 10 米風 × G、`estimated: true`
- **門檻**：三套一律用歐洲系集機率產品的 **25 m/s（48.6 節，`p49`）與 15 m/s（29.2 節，`p29`）**，三欄比的是同一件事
- **G**：`data` 分支 `history/gustfactor/latest.json`（build 每報算的 G，上面「估算陣風的係數」）；沒有那個檔或那個
  機場時用 1.4。這一份用的 G 記在 `gustFactor`
- **下載方式**：GEFS 每個檔先只抓 `.idx` 前 8 KB（`Range`，約 120 行；`GUST` 是第 30 筆），找不到 `GUST` 的下一筆才
  抓整個 `.idx`（約 38 KB；1,271 個檔差約 43 MB），再一個 `Range` 抓 `GUST`（約 175 KB）；16 條執行緒平行抓，
  每個成員的步長接成一個檔再解析。單一檔失敗（重試 3 次後）只是那個成員那個時間點沒值；超過一成抓不到整套失敗
- **實測（2026-10-27 15:14Z，雲端開發機，今天 00Z）**：歐洲系集 8,417,484 bytes、12.3 秒（AWS 鏡像回 503 Slow Down
  後改從 ECMWF 入口）；GEFS 222,109,466 bytes、1,271 個檔、75.1 秒；WN2 858,138 bytes、1.4 秒；整個 90 秒。
  每天下載約 231 MB

### 失敗與沿用

- 每套在自己的時間預算內跑（`longrange.BUDGET_S`：歐洲系集 300、GEFS 900、WN2 120 秒），失敗或超時**那套 `null`、
  其他照出**（`sources.<套>` 記 `ok: false` 與原因）
- **三套都失敗、或整個流程出例外 → 沿用上一份**（`data` 分支的 `longrange.json`，沒有就從 Pages 抓），內容不動，加
  `stale: true`、`staleAt`（這次失敗的時間）、`staleErrors`（這次各套的錯誤碼），寫回 `data` 分支（不寫 `history/`）、
  workflow 標紅；連上一份都沒有就什麼都不寫。網頁看到 `stale: true` 要另外標示（HW22）

### Open-Meteo 用量

WN2 這一個請求（HD53 起 73 個機場）：1 個變數 × 64 個成員 ÷ 10 × max(1, 11 天 ÷ 14) ＝ 6.4，× 73 ＝
**467.2 次加權**（51 個機場時 326.4、HD52 63 個時 403.2；`start_date`＝第 6 天、`end_date`＝第 15 天結束那個 00Z 的日期，共 11 天，
沒超過 14 天；用 `forecast_days=15` 抓整段會是 500.6）。加上 build 每天 4 報 × 722.7 ＝ 2,890.8，**一天約 3,358 次**
（51 個機場時 2,346、63 個時 2,898；< 每日 10,000，也 < HD16 提示詞的每日 5,000）；單一請求 467.2 < 每分鐘 600，和 build
（08:25Z、13:05Z）不在同一分鐘。
`sources.wn2Ens.calls` 記這一次的加權次數

### `longrange.json` 格式

不縮排、約 118 KB。比例 0–1、兩位小數；那套失敗、這一報沒涵蓋那個窗、或沒有任何成員有值時是 `null`。51 個機場都寫。

```json
{
  "schema": 1,
  "generatedAt": "2026-10-27T11:47:00Z",
  "stale": false,
  "base": "2026-10-27",
  "runs": {"ifsEns": "2026-10-27T00:00:00Z", "gefs": "2026-10-27T00:00:00Z", "wn2Ens": "2026-10-27T00:00:00Z"},
  "sources": {
    "ifsEns": {"ok": true, "error": null, "seconds": 12.3, "bytes": 8417484, "mirror": "ecmwf"},
    "gefs": {"ok": true, "error": null, "seconds": 75.1, "bytes": 222109466, "files": 1271, "missing": 0, "estimated": false},
    "wn2Ens": {"ok": true, "error": null, "seconds": 1.4, "bytes": 858138, "calls": 326.4, "metaError": null}
  },
  "thresholds": {"p29Kt": 29.2, "p49Kt": 48.6, "p29Ms": 15, "p49Ms": 25},
  "gustFactor": {"generatedAt": "2026-10-27T08:26:00Z", "airports": {"RCTP": 2.0, "…": 1.65}},
  "windows": [{"day": 6, "from": "2026-11-01T00:00:00Z", "to": "2026-11-02T00:00:00Z"}, "… 共 10 個"],
  "airports": {
    "RCMQ": [
      {
        "from": "2026-11-08T00:00:00Z", "to": "2026-11-09T00:00:00Z",
        "ifsEns": {"p29": 0.53, "p49": 0.04, "members": 51},
        "gefs": {"p29": 0.16, "p49": 0.0, "members": 31, "estimated": false},
        "wn2Ens": {"p29": 0.67, "p49": 0.2, "members": 64, "estimated": true}
      },
      "… 每個機場 10 筆，照 windows 的順序"
    ]
  }
}
```

沿用上一份時多 `"stale": true`、`"staleAt"`、`"staleErrors": {"ifsEns": "http_503", …}`（整個流程出例外時是
`{"all": "<例外>"}`）。Duado 網頁經同網域轉送（`functions/hongthai/`）讀的話，要加一支 `longrange.json` 的轉送
（同 `typhoons.json.ts`）。

## 事件保存（HD20）

颱風 29W（CHAMPI，薔琵）的 AI 模式與物理模式路線分歧很大，Shawn 2026-10-20 定案拿這顆完整驗證：期間內
每一報、每小時的機場觀測與颱風位置都永久存在 `data` 分支的 `history/events/<id>/`，颱風過後用報告工具
（HD22）算誤差。驗證報告出來前規則凍結（`docs/ORCHESTRATOR.md`「29W 驗證期凍結」）。

- **`events.json`**（repo 根目錄）：一個事件一筆；`from`／`to` 是**台灣日期**（含兩端）。之後其他颱風
  加一筆就好：

  ```json
  {"events": [{"id": "29W", "name": "CHAMPI（薔琵）", "from": "2026-10-19", "to": "2026-10-28",
    "airports": ["RCTP", "…26 個"], "jma": {"tcId": "TC2636"}, "jtwc": {"id": "wp2926"}}]}
  ```

  `jma.tcId` 是 JMA bosai 的颱風代號（29W 是 `TC2636`，號數是 2630；`targetTc.json` 查得到），
  `jtwc.id` 是 JTWC 警報的檔名（`wp2926`）。29W 的 26 個機場：台灣全部 10 個、那霸、宮古、石垣、鹿兒島、
  福岡、福州、廈門、浦東、虹橋、香港、澳門（2026-10-20 加，有航班資料）、關西、中部、羽田、成田、仙台
- **每報快照**：`build.py` 寫完 `history/<時間>.json` 後，`generatedAt` 在期間內就原樣再存一份
  `history/events/<id>/<YYYYMMDDTHHMM>Z.json`（同一份內容，git 裡是同一個 blob、不多佔空間）。
  期間開始時已經過去的報，在 Actions 手動跑 `events` workflow、勾 `backfill` 搬一次（已存在的跳過；
  本機是 `python -m hongthai.events backfill --archive data`）
- **每小時**（`.github/workflows/events.yml`，每小時 07 分；期間外 `python -m hongthai.events hourly`
  印一行就結束）：四件事分開 try，失敗只記 log
  1. 機場觀測 `metar/<YYYY-MM-DD>.jsonl`（觀測時間的 UTC 日期）：AviationWeather 一次請求全部站、
     `hours=6`（半小時一報的機場兩筆都拿到、排程晚了也補得回來；HD25 從 3 改 6）；金門、馬祖用氣象署
     `O-A0003-001`（HD13，`CWA_API_KEY`）。一站一筆觀測一行，同一站同一 `observedAt` 已經有就不寫：

     ```json
     {"t": "2026-10-20T06:07:00Z", "icao": "RJFF", "observedAt": "2026-10-20T05:00:00Z",
      "windDirDeg": 210, "windKt": 12, "gustKt": 22, "visibilityM": 9999, "wx": [],
      "raw": "METAR RJFF 200500Z 21012G22KT …", "source": "aviationweather", "type": "METAR"}
     ```

     `t` 是抓的時間；`source` 是 `aviationweather` 或 `cwa`；`type` 是 `METAR`／`SPECI`（氣象署的是 `null`）

     **補缺口**（HD25）：Actions 手動跑 `events` workflow、勾 `backfill-metar`（本機
     `python -m hongthai.events backfill-metar --archive data --from 2026-10-19T00:00Z`）：AviationWeather 的站
     一站一站、每次 72 小時（`date`＋`hours`）往回抓，期間內缺的觀測補進同一個檔（同一個去重鍵、已有的不覆蓋），
     補進來的行多 `"backfill": "aviationweather"`，最後印每站每天（UTC）有觀測的小時數「補之前→之後」。
     AviationWeather 保留 30 天、`hours` 沒有上限但每次最多回 400 筆（2026-10-21 文件＋實測），所以要分站分段。
     金門、馬祖是氣象署局屬站觀測（`O-A0003-001` 只有現在），補不到，只記 log
  2. JMA 現報 `position/jma-<YYYY-MM-DD>.jsonl`：`https://www.jma.go.jp/bosai/typhoon/data/targetTc.json`
     確認颱風還在，再讀 `…/data/<tcId>/specifications.json`（實況＋各預報點；非正式介面）
  3. JTWC 現報 `position/jtwc-<YYYY-MM-DD>.jsonl`：`https://www.metoc.navy.mil/jtwc/products/<id>.tcw`
     （文字警報，`T000 159N 1356E 130` 這種行＋本文的陣風與中心氣壓）；原文另存
     `position/raw/jtwc-<YYYYMMDDTHHMM>Z.txt`（有新的一報或解析不出來時才存）
  4. 逐班航班紀錄 `flights/<YYYY-MM-DD>.jsonl`（HD31，10/23 起；日期是**表定時間**的 UTC 日期）：抓桃園、
     松山、高雄、香港、澳門五個航班來源（`sources/flights.py`，和 build 的取消統計同樣的請求；事件的
     `airports` 有的機場才寫），逐班一行。解析、共掛合成一班、分類、沒有日期的時間、高雄換日全部沿用
     `cancellations.py`（`src/hongthai/flights_log.py`）。原始回應不存；看不出方向或表定時間的筆數記 log：

     ```json
     {"t": "2026-10-23T00:07:00Z", "airport": "RCTP", "dir": "dep", "flight": "CI162",
      "codeshares": ["KE5694", "DL7719"], "peer": "ICN", "schedUtc": "2026-10-23T07:30:00Z",
      "estUtc": "2026-10-23T08:25:00Z", "actUtc": null, "status": "時間更改SCHEDULE CHANGE",
      "class": "normal", "source": "taoyuan-airport"}
     ```

     - `flight` 是營運班號、`codeshares` 是掛名班號（桃園、松山的共掛是分開的列，掛名列併進同方向、同表定
       時間、同航點裡前面最近的營運列；香港是 `flight` 陣列的第二個以後；高雄、澳門沒有）；`peer` 是對方機場
       （台灣三個、香港是 IATA，香港多個用 `/` 接；澳門是英文地名原文）
     - `estUtc`／`actUtc`：取消統計算延誤用的那個時間；狀態表示已起飛／已降落（桃園「出發」「已到」、松山
       「已飛」「已到」、高雄「離站」「抵達」、香港 `Dep`／`At gate`／`Landed`、澳門 `TOOK OFF AT`／`LANDED AT`／
       「著陸」「起飛」）放 `actUtc`，其他放 `estUtc`；沒有就是 `null`
     - `class`：`cancelled`／`diverted`（轉降，HD38 起；之前是 `other`）／`delayed`（狀態延誤，或預計／實際比表定晚
       60 分鐘以上）／`other`（對照表沒列的狀態）／`normal`，和 `history/cancellations/` 的統計同一套。HD38 起台灣
       來源與 TDX 的「加班」是 `normal`、`預計HH:MM到站／離站` 是 `normal`（狀態裡的時間放 `estUtc`，晚 60 分鐘以上
       是 `delayed`）；分類改了的班機在 HD38 上線後第一次抓到時會多寫一行（狀態沒變、`class`／`estUtc` 變了），
       之前的行不改寫
     - `source`：`taoyuan-airport`／`tsa`／`kia`／`hongkongairport`／`aacm`；HD32 起多 `tdx`（下面）
     - **只在有變化時寫**：同一個 `source`＋`airport`＋`dir`＋`flight`＋`schedUtc`，`status`、`class`、`estUtc`、
       `actUtc` 任一個和檔裡最後一行不同才寫，第一次看到也寫（`t` 不同不算；`source` HD32 起算在鍵裡）
     - **香港的舊副本**（2026-10-24 修正）：`past?date=` 每天的回應都帶前後一天還沒結束的幾班，同一班在昨天、
       今天兩個回應各一份，兩份的更新時間（組的 `lastUpdatedTime`）不同、舊的狀態落後；逐班紀錄只留較新那組的
       那份（`flights_log.hkg_freshest`）。修正前（10-23 16:46Z～修正上線）的香港行裡有同一班在兩個狀態之間
       來回跳的（例如 `Dep 23:20` → `Gate Closed` → `Dep 23:20`），用的時候以 `actUtc` 有值、`t` 最晚的為準。
       取消統計（`history/cancellations/`）照舊留最嚴重的分類，不受影響

     **TDX 台灣機場**（HD32，`src/hongthai/sources/tdx.py`，逐班轉換 `flights_log.tdx_rows`）：同一個檔另外存
     [TDX 運輸資料流通服務平臺](https://tdx.transportdata.tw/)的航空即時航班，`airports.json` 地區 `taiwan` 的十個
     機場（桃園、松山、高雄、台中、台南、花蓮、台東、澎湖、金門、馬祖南竿；事件的 `airports` 有的才寫），
     `source: "tdx"`。桃園、松山、高雄和原本的來源各存各的（不合併、不去重），之後比對兩邊一致性
     - 認證：OAuth2 client credentials，`POST https://tdx.transportdata.tw/auth/realms/TDXConnect/protocol/openid-connect/token`
       （`grant_type=client_credentials`、`client_id`、`client_secret`）→ `access_token`（效期 24 小時），一次執行取一次、
       記在記憶體。金鑰從環境變數 `TDX_CLIENT_ID`、`TDX_CLIENT_SECRET` 讀（Actions secrets，下面「發布設定」），
       不寫進檔案、log 不印；**沒設就整件事跳過**（log 一行「TDX 未設定」），其他照跑；token 或請求失敗只記 log
     - 端點：`GET https://tdx.transportdata.tw/api/basic/v2/Air/FIDS/Airport?$filter=AirportID eq 'TPE' or …&$top=10&$format=JSON`
       （基礎服務「公共運輸-航空」v2「取得機場的即時航班資料」，一次拿全部要的機場的出發與抵達），
       `Accept-Encoding: gzip`。事件期間**每小時 2 個請求**（token＋資料）；HD38 起 build 每一報也各 2 個（下面
       「TDX 用量」）
     - 頻率限制（2026-10-23 讀 TDX 訂閱收費頁與 swagger 說明，原文）：基礎會員「TWD 0 元/月| 虛擬點數：3 點/月|
       存取頻率：5 次/分/金鑰」；「計次：1,500次/1點」「計量：150MB/1點」，次數與資料量**合併計算**；超過頻率
       「API將回傳錯誤訊息(error code) 429」；點數用到 105% 當月停用（這句 2026-10-25 沒再找到原文）

     **TDX 用量**（HD38 改寫；Shawn 2026-10-25 看【會員中心 > 資料服務 > 使用統計】實測）：
     - 計費：**照壓縮後的傳輸量計**。10/24 一天呼叫 17 次、資料量 1,764.611 KB、點數 0 → 每次約 **104 KB**
       （解壓縮後約 1.68 MB；回應有要求 gzip）。一般會員每月免費 3 點、每金鑰每分鐘 5 次；1 點＝150 MB 或
       1,500 次 → 每月約 **4,400 次**（兩種換算在這個用量下差不多；就算次數與資料量相加計算，2,000 次也只約
       1.33＋1.39 ≈ 2.7 點，還在 3 點內）
     - 誰在抓：**平常（沒有颱風事件）build 每一報抓一次**（一天 4 報，一個月約 124 次，約 13 MB）；
       **颱風事件期間**事件保存照舊每小時一次（`events.py`，一天 24 次），build 那 4 次照抓（沒有改成讀逐班
       紀錄）。整個月都是事件期間也只約 870 次（約 0.6 點）
     - 計數：每次真的送出資料請求（`Air/FIDS/Airport`；**token 請求不算**；失敗重試的那次也算）就在 `data`
       分支 `history/tdx/calls-<YYYY-MM>.jsonl`（UTC 月份）追加一行，build 和 events 都讀這個檔的行數計數
       （`tdx.month_calls`）：

       ```json
       {"t": "2026-10-25T08:25:41Z", "caller": "build", "bytes": 104611}
       ```

       `caller` 是 `build`／`events`；`bytes` 是回應的 `Content-Length`（壓縮後的傳輸量；沒有這個標頭時是解壓
       縮後的長度），請求失敗是 `null`。build 和 events 可能同時往同一個檔追加，所以同目錄放
       `.gitattributes`（`*.jsonl merge=union`，第一次寫時自動建），`tools/push_data.sh` 的 rebase 兩邊的行
       都留下、不衝突。兩邊同時在跑時各自讀到的是自己取出時的檔，可能少算幾次
     - 上限（`sources/tdx.py`；Shawn 2026-10-25 定案＝免費額度的一半）：**每月 2,000 次**（`MONTHLY_CALL_LIMIT`，
       build＋events 合計）。快到上限時**先停平常每報的**：build 到 **1,700 次**（`BUILD_CALL_LIMIT`）就不抓，
       `sources.tdx` 是 `{"ok": false, "error": "monthly_limit"}`；事件期間的每小時存檔到 2,000 次才停（log
       一行「TDX 本月已用 … 次，這小時跳過」，那小時的 `tdx` 是失敗）
     - 超過時的處理：build 停了以後當月剩下的報，台灣其他 7 個機場沒有航班數（網頁什麼都不顯示，`flightSources`
       是 `[]`），其他照出；events 停了以後逐班紀錄只剩原本五個來源。下個月 1 日（UTC）起換新的檔，自動恢復
       （`sources.tdx.monthCalls` 看得到本月用了幾次）。萬一已經被停用，`sources.tdx` 是 token 或資料請求的錯誤代碼，
       一樣不影響整報
     - 欄位對照：`FlightNumber` 不含航空公司代碼，`flight` 是 `AirlineID`＋`FlightNumber`；`peer` 是對方機場 IATA
       （出發看 `ArrivalAirportID`、抵達看 `DepartureAirportID`）；表定／預計／實際時間是當地時間、帶日期，
       `actUtc` 是 `Actual…Time`（沒有實際、但狀態已起飛／已降落時放預計），其他放 `Estimated…Time`
     - `status` 是中文 `DepartureRemark`／`ArrivalRemark`（空的才用 `…RemarkEn`）；`class` 照 `cancellations.py`
       的台灣規則（台灣三個來源的對照表合起來加單一中文／英文的用語；查不到時開頭「取消」→ 取消、「延誤」「延遲」
       → 延誤；預計／實際比表定晚 60 分鐘以上也算延誤），對照表沒列的是 `other` 並記 log。貨機（`IsCargo`）不存；
       共掛：某列的班號列在同方向、同表定時間另一列的 `CodeShare` 裡就是掛名列，併進那一列的 `codeshares`
     - 沒有補過去的功能（FIDS 只有即時）

     **補香港**：Actions 手動跑 `events` workflow、勾 `backfill-flights`（本機
     `python -m hongthai.events backfill-flights --archive data --from 2026-10-19`）：香港 `past?date=` 從
     `--from` 到今天（香港日期，和事件期間重疊的部分）每天查出發、抵達各一次，全部的組接在一起再逐班轉換（同一班
     在相鄰兩天各有一份時只留較新的），照同樣的格式補進來（`t` 是實際抓的時間，多 `"backfill": true`；同一班
     同狀態不重寫），最後印補了幾天、幾班、寫了幾行。桃園、松山、高雄、澳門
     只有當天，補不到，只記 log

  颱風位置一行一點（日期是**發布時間**的 UTC 日期；同一來源同一 `issuedAt`＋`validAt` 已經有就不寫）：

  ```json
  {"t": "2026-10-20T06:07:00Z", "issuedAt": "2026-10-20T03:45:00Z", "kind": "analysis",
   "leadHours": 0, "validAt": "2026-10-20T03:00:00Z", "lat": 16.2, "lon": 134.9,
   "pressureHpa": 945, "windKt": 100, "gustKt": 140, "source": "jma", "raw": {…}}
  ```

  `kind` 是 `analysis`（現報）或 `forecast`；`windKt` 是最大平均風——**JMA 是 10 分鐘平均、JTWC 是
  1 分鐘平均**，不能直接比；JTWC 只有現報有 `pressureHpa`，另有 `warning`（警報編號）；`raw` 是 JMA 的
  原始那筆、JTWC 的 `T` 行原文。正式最佳路徑之後在 HD22 換
- **颱風路徑**（HD21，`src/hongthai/tracks.py`）`tracks/<起報 YYYYMMDDTHHMM>Z-<模式>.json`：每個模式
  每一報抽一次（已經有的跳過），颱風過後對最佳路徑算每個提前時間的距離誤差（HD22）。主 build 裡是來源
  `tracks`（模式都抓完後跑、預算 150 秒；`latest.json` 只多 `sources.tracks`，期間外不跑），兩種做法：
  - **IFS（`ifs`）、IFS 系集（`ifs-ens`）**：ECMWF 開放資料自帶的颱風路徑產品，不自己找中心。請求是
    `stream="oper"`／`"enfo"`、`type="tf"`、`step=360`（00／12Z）或 `144`（06／18Z），BUFR，用 `eccodes`
    解析；00Z 那報 oper 42,726 bytes、enfo 1,252,262 bytes。用這一報 HRES 的時次（系集的路徑產品四個時次
    都有）。只留事件那顆：`stormIdentifier` 等於 JTWC 編號（`wp2926` → `29W`）或名稱等於事件名稱的英文
    （`CHAMPI`）——**ECMWF 把 29W 叫 `36W`**，實際靠名稱比到；都比不到就取離 JMA／JTWC 現報 300 公里內最近的。

    ```json
    {"model": "ifs-ens", "run": "2026-10-20T00:00:00Z",
     "storm": {"id": "36W", "name": "CHAMPI", "matchedBy": "name", "observed": {"lat": 16.0, "lon": 135.6}},
     "members": [{"member": 1, "points": [{"validAt": "2026-10-20T00:00:00Z", "lat": 16.1, "lon": 135.1,
                                           "pressureHpa": 953.0, "windKt": 119.0}, …]}, …],
     "mean": [{"validAt": "2026-10-20T00:00:00Z", "lat": 16.0, "lon": 135.5, "n": 51}, …]}
    ```

    `members` 的 HRES 只有一個（`member: 0`）；系集 51 個（1–50、51 是控制報）。起報那一刻的點是 ECMWF 的
    分析位置，`observed` 是發布中心的觀測位置；`pressureHpa` 是中心氣壓、`windKt` 是 10 米最大風（節）。
    `mean` 是系集每個時間點有點的成員的**中位數位置**（經緯各取中位數），成員少於 10 個的時間點不寫；
    HRES 的 `mean` 是空的。產品裡沒有這顆時 `storm: null`、`members: []`（照寫，表示那報找過了）。系集一報
    約 110–140 KB
  - **GFS、AIGFS、AIFS**：事件期間三個來源多抓海平面氣壓（GFS、AIGFS 的 `PRMSL:mean sea level`、AIFS 的
    `msl`；步長和原本一樣，起報後第一個 6 小時格起 120 小時、每 6 小時），從氣壓場找中心：
    1. 起點：起報時間前後 3 小時內 JTWC、再 JMA 的現報（`position/` 的 `analysis`，離起報時間最近的）；
       都沒有就用 `events.json` 可以加的 `"seed": {"lat", "lon", "at"}`（`at` 也要在 3 小時內）；再沒有就用
       同一報 ECMWF 路徑產品裡那顆的觀測位置（`ecmwf-tf`；HD20 上線前的報沒有現報，補過去的報靠這個）；
       都沒有就跳過這報、記 log
    2. 第一個步長在起點 ±4° 的方框找海平面氣壓最小值；之後每步在上一步中心 ±3° 的方框找（6 小時移動上限
       約 330 公里）；格點 0.25°、不內插
    3. 停止（這步起不再追）：最小值 > 1005 hPa（`weak`）、方框裡最小點在邊界上（`edge`）、中心跨出北緯
       0–40°／東經 100–180°（`domain`）、步長不連續（`gap`）；追到最後一個步長是 `end`

    ```json
    {"model": "gfs", "run": "2026-10-20T00:00:00Z",
     "seed": {"lat": 16.0, "lon": 135.6, "at": "2026-10-20T00:00:00Z", "source": "ecmwf-tf"},
     "points": [{"validAt": "2026-10-20T00:00:00Z", "lat": 16.25, "lon": 135.75, "mslpHpa": 924.0},
                {"validAt": "2026-10-20T06:00:00Z", "lat": 16.75, "lon": 134.25, "mslpHpa": 921.8}, …],
     "stop": "weak"}
    ```

    `seed.source` 是 `jtwc`／`jma`／`events.json`／`ecmwf-tf`。一報約 1.7 KB
  - **補過去的報**：Actions 手動跑 `events` workflow、勾 `backfill-tracks`（本機
    `python -m hongthai.events backfill-tracks --archive data --from 2026-10-19T00:00Z`）：讀 `--from` 以後
    每份快照 `history/events/<id>/<時間>.json` 的 `runs`，每個模式每個時次只抽一次（已經有的跳過；IFS／系集
    用 `runs.ecmwf` 與 `runs.ecmwfEns`），步長照那一報 build 時的（最早引用它的那份快照的 6 小時格起 120
    小時）。GFS、AIGFS 從 AWS 重抓海平面氣壓（留 30 天）、IFS、AIFS 從 ECMWF 開放資料抓（約 4 天，拿不到
    記 log）。2026-10-20 08:30Z 在雲端開發機對 `data` 分支實跑：21 份快照 → 22 份路徑（10-18 12Z 到 10-20
    00Z，IFS／系集各 6、GFS 6、AIGFS 2、AIFS 2），下載 190,933,455 bytes、175 秒
  - **WeatherNext 3**（HD15，`wn3`）：同 GFS 那套找中心（`tracks.grid_field` 把任何規則經緯網格換成 `Field`，
    GFS／AIGFS／AIFS 的 GRIB 也改經過它，結果不變），用統計 Zarr 的**平均**海平面氣壓
    `mean_sea_level_pressure_mean`（0.1°，每 6 小時），存 `tracks/<起報>-wn3.json`（格式同 GFS）。
    `report-only` 時是 5 天前那一報（下一條）；`private`
    （預設，HD15b）build 不抽，只有補抓（下一條）寫，點只到「現在 − 1 小時」
- **WeatherNext 3 事件檔**（HD15，`src/hongthai/wn3report.py`）`wn3/<起報 YYYYMMDDTHHMM>Z.json`：51 個機場
  從起報起算的 20 格（`leadHours` 6–120），每格的數字同 `models[]` 的 `wn3` 那筆（`windKt`、估算 `gustKt`、
  `gustFactor`、`crosswindKt`、`rain6hMm`、`windKtP90`、`levels`、`level`）。`report-only`（預設）只寫
  **起報 ≤ 現在 − 121 小時**的那一報（最後一個有效時間也在 1 小時以前，資料是 CC BY 4.0），所以事件期間每報
  build 抓的是 5 天前那一報，期間最後 5 天的報要事後補：

  ```json
  {"model": "wn3", "run": "2026-10-20T00:00:00Z", "mode": "report-only", "via": "bigquery",
   "license": "CC BY 4.0", "attribution": "Google WeatherNext 3, © 2026 Google LLC, CC BY 4.0",
   "airports": {"RCTP": [{"from": "2026-10-20T00:00:00Z", "to": "2026-10-20T06:00:00Z", "leadHours": 6,
                          "windKt": 21.4, "gustKt": 31.7, "gustEstimated": true, "gustFactor": 1.48, …,
                          "windKtP90": 29.8, "levels": {…}, "level": "low"}, …], …}}
  ```

  `vote`、`private`（私人 bucket 那份）時 `license` 是條款網址、`attribution` 是條款要的那段固定標註。**補報**（HD15b 改）：
  `events` workflow 勾 `backfill-tracks` 時接著補 WN3：`--from` 以後、事件期間**每個已發布的主報**都抓，但
  **公開寫進 `data` 分支的只留有效時間已經過了 1 小時的部分**——每格的 `to` ≤ 現在 − 1 小時才寫、路徑檔的點
  `validAt` ≤ 同一個時間（查詢也只查到那裡）；截過的檔多 `"clippedAt": "<截到的時間>"`，路徑檔的 `stop` 是
  `clipped`，兩個檔都標 `license: "CC BY 4.0"`、`attribution`。之後再勾一次，`clippedAt` 之後又有格過了 1 小時
  的報會重抓、覆寫；整報 120 小時都寫了而且有路徑檔的不再抓。用 Actions 的服務帳號，還沒核准時第一報 403
  就停。G 用 `history/gustfactor/latest.json` 的。報告工具（`load_wn3`）把缺的格當沒有預報
- **WeatherNext 3 隱形旁觀的事後公開**（HD15b，`src/hongthai/wn3private.py`）：`events` workflow 每小時那支
  在 00Z 那次（或手動勾 `wn3-archive`）跑 `python -m hongthai.events wn3-archive --archive data`：私人 bucket
  `observe/` 裡起報 ≤ 現在 − 121 小時、還沒搬過的，複製到 `data` 分支 `history/wn3/<起報>.json`（格式同上、
  `mode: "private"`，`license`、`attribution` 換成 CC BY 4.0 的）；起報落在事件期間的，`history/events/<id>/wn3/`
  也放一份（已經有就不覆寫，只有補抓時截過的 `clippedAt` 那份會換成整份）。私人 bucket 的檔留著。日誌只印檔名、
  起報時間與錯誤碼
- **新模式回補**（HD33a，`src/hongthai/sources/openmeteo_backfill.py`）`backfill/openmeteo-<模式>.jsonl`：
  UKMO（`ukmo`）、GEM（`gem`）、ARPEGE（`arpege`）、CMA GRAPES（`cma`）經 Open-Meteo
  [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api) 回補事件期間的逐時預報，**只給報告比**：
  不進 `latest.json`、`models[]`、等級、投票、AI、網頁（Duado spec 第 16 節「新模式」：先旁觀、不投票，比過準確度
  再決定投票或加權；旁觀進 `latest.json` 是 HD33b）。Actions 手動跑 `events` workflow、`backfill-openmeteo` 填
  事件 id（例如 `29W`；本機 `python -m hongthai.events backfill-openmeteo --archive data --event 29W`）：
  - 期間：`from` 台灣 00:00 所在的 6 小時格（29W 是 10/18 12Z）到 `to` 隔天台灣 00:00 與現在（取整點）早的那個
  - 一個模式一個請求（模式代號不對或沒存只壞那一個）、每個請求一次帶事件的全部機場：`models=<代號>`、
    `hourly=` 四個變數 `wind_speed_10m`、`wind_direction_10m`、`wind_gusts_10m`、`precipitation` 各接
    `_previous_day0`…`_previous_day5`（24 個）、`start_date`／`end_date`（UTC 日期）、`wind_speed_unit=kn`、
    `timezone=UTC`；模式之間停 2 秒。加權呼叫次數一個模式 2.4 × 26 ＝ 62.4、四個 249.6（< 每分鐘 600）
  - `_previous_dayN` 是提前 N 天的那一報對同一個時間的預報（文件：day1 是 valid time 前 24 小時預報的值，
    最多到 day 7；day0 是最新一報）。一行一個機場、一個小時、一個 N，**只追加**（同一個 `icao`、`validAt`、
    `previousDay` 已經有就跳過，值不一樣也不覆蓋）；風速、陣風、雨量都是 `null` 的行不寫，之後重跑還能補：

    ```json
    {"t": "2026-10-25T01:00:00Z", "icao": "RCTP", "validAt": "2026-10-21T06:00:00Z", "previousDay": 1,
     "windKt": 28.4, "windDir": 52.0, "gustKt": 41.2, "gustEstimated": false, "precipMm": 0.6}
    ```

    `gustKt` 是前一小時最大陣風、`precipMm` 前一小時雨量（同 HD16）；某個模式的陣風在整個回應裡全是 `null`
    → 那個模式每行 `gustEstimated: true`、`gustKt: null`，報告用平均風 × 機場的估算係數 G
  - **實測**（2026-10-25 00:10Z，雲端開發機）：四個模式都有陣風；有值的提前天數 UKMO 0–6、GEM 0–7、CMA 0–4、
    **ARPEGE 0–3**（報告的 96–120 段沒有 ARPEGE），10/18 起的都在。四個請求各約 663–693 KB、14–45 秒（開發機 TLS
    常被斷、有重試），共 2 分 17 秒；10/18 12Z～10/25 00Z 寫了 UKMO、GEM 各 24,492 行、CMA 20,410、ARPEGE 16,328。
    `_previous_day0` 的鍵回來時不帶後綴（`wind_speed_10m`）。`gem_global` 和文件現在寫的 `cmc_gem_gdps` 回的值逐點一樣。
    Single Runs API 對照 GEM：`_previous_day1` 等於提前 24–47 小時的那一報
  - 合併後 Shawn 手動跑一次、10/27 定稿前再跑一次（第二次只補新的小時）。**`openmeteo-ukmo.jsonl` 是 CC BY-SA 4.0**
    （UK Met Office 的條款，下面「資料來源與授權」），用到 UKMO 數字的報告也要同樣標
- **推 `data` 分支**：每小時（HD51 起是 `events.yml` 的 publish job）和每天四次的主 build（HD45 起是它的 publish job）可能同時推，兩邊都用 `tools/push_data.sh`：commit 後
  `git pull --rebase origin data` 再推，失敗重試 3 次（間隔 20 秒）。兩邊寫的檔不重疊，不會衝突
- 實際停飛照舊用 `history/cancellations/`（不用另外存）
- **驗證報告**（HD22，`tools/report_29w.py`；只讀上面這些檔（含 `flights/`）與 `history/cancellations/`、`history/ai/`，不改任何
  輸出、只用標準函式庫）。在 repo 根目錄、`data` 是 `data` 分支的 checkout：

  ```
  python -m tools.report_29w --archive data --event 29W \
    [--jtwc bwp292026.dat] [--jma bst_all.txt] [--jma-id 2630] [--cutoff 2026-10-22T04:00Z] \
    [--until 2026-10-25T14:00+08:00] [--truth-until 2026-10-26T24:00+08:00] \
    [--cancel-rate 0.3 --cancel-count 10] [--out report/29W.md] [--json report/29W.json]
  ```

  29W 實際用法（HD36；預報算到 10/25 14:00 之後的第一報，實測到 10/26 當天結束）：

  ```
  python -m tools.report_29w --archive data --event 29W --jtwc bwp292026.dat \
    --until 2026-10-25T14:00+08:00 --truth-until 2026-10-26T24:00+08:00 --out report/29W.md --json report/29W.json
  ```

  標準輸出印摘要（沒給 `--out` 就整份 Markdown 印出來）；`--json` 是同樣的數字給之後畫圖。規則（Shawn
  2026-10-20 定案）：
  - **提前時間**分 0–24、24–48、48–72、72–96、96–120 小時：格是 `from − generatedAt`（這一報所在的那格算
    0–24，已經結束的格不算），WN3 事件檔是 `from − 起報`，路徑是 `validAt − 起報`
  - **版本**：`generatedAt` < `--cutoff`（台北 10/22 12:00）是「定版前」（5 票與試跑中的 8 票）、之後「定版後」；
    只有規則燈分版本
  - **(a) 陣風**：快照 `slots[].model.models[]` 的 `gustKt`（估算的模式標 `*`；HD14 前的快照從 `ec`／`gfs`
    拼）與 `wn3/` 事件檔，對格內 METAR 最大（有陣風用陣風、沒有用平均風）；印 MAE、偏差（預測 − 實測）、n，
    全部的格與格內最大平均風 ≥ 10 節兩組，另印 37／48 節的命中／漏報／誤報。系集沒有陣風不列
  - **(b) 等級**：事件機場裡有航班資料的（29W 是桃園、松山、高雄、香港、澳門；澳門 2026-10-20 才加進事件，之前的報沒有它的快照）。一格停飛＝
    （出發＋抵達）取消率 ≥ `--cancel-rate` 或取消 ≥ `--cancel-count` 班；格結束時間晚於航班資料最新的
    `asOf` 的還沒有結果。「判中或高」與「判高」各一組，印 TP／FP／FN／TN、精確率、召回率。**每格**只有規則燈；
    AI 的燈是整個機場 5 天一個等級，所以另算**每報每機場**（0–120 小時內任一格停飛；規則燈取同範圍最高等級
    一起比），提前段只印召回率（依第一個停飛格的提前時間）
  - **停飛實測加讀逐班航班**（HD37，Shawn 2026-10-25 定案）：
    - 來源依機場選：`history/cancellations/` 有的機場（桃園、松山、高雄、香港、澳門）照舊用它；沒有的機場用逐班
      紀錄 `flights/`（`source: tdx`，29W 是台中、台南、花蓮、台東、澎湖、金門、馬祖南竿）。同一班（`airport`、
      `dir`、`flight`、`schedUtc`、`source`）取 `t` 最新的一行，依表定時間歸格，停飛規則和取消統計完全一樣；那格
      沒有航班不算。(b) 的範圍因此變大，摘要寫明哪些機場用哪個來源
    - 實測的最後時間每個機場各一個：資料最新的時間和 `--truth-until` 早的那個。取消統計是那個機場的 `asOf`；
      逐班是**整批最新的 `t`**（所有 `source: tdx` 的行裡最大的，十個機場是同一個請求抓的）——逐班只在有變化時寫，
      班次很少的機場自己最新的 `t` 會停在很早（主對話 2026-10-25 審查 #106）
    - **班次少**：那格表定（出發＋抵達）少於 4 班（`FEW_FLIGHTS`），取消統計的機場也照同一個標準。規則照判（一班
      取消就可能過 30%），只是另外列：每格表與每報每機場表的每一列下面多一列「其中班次少」——每格是那些格的子集，
      每報每機場是結果靠班次少的格決定的窗（有停飛時停飛的格全是班次少；沒停飛時有實測的格全是班次少）
    - 窗裡的格都沒有航班列（例如逐班紀錄開始之前的報）不當成「沒停飛」，另計（跳過的表）
    - **狀態重新分類**（只在報告裡，不改存檔）：`class: other` 的 `加班` → 正常；`轉降` → 新類「轉降」（不算取消，
      另外計數）；`預計HH:MM到站／離站／出發`（可帶日期）→ 預計比表定晚 60 分鐘以上算延誤、否則正常（沒寫日期照
      `cancellations.py` 的規則推）；其他照舊 `other`，列出前 10 種與次數
    - (b) 開頭多一段「停飛實測」：每個機場的來源、資料最新的時間、實測算到哪裡、格數、班次少的格數、取消／延誤／
      轉降班數（只算實測算到之前結束的格）。JSON 的 `levels` 多 `fewFlights`、`slotFew`、`windowFew`、
      `windowCompleteFew`、`truthSources`、`flightClasses`、`reclassified`、`unknownStatuses`，`skipped` 可能多
      `windowNoFlights`（原有欄位不改名）；沒有 `flights/` 時原有欄位的數字和 HD37 前一樣
  - **(c) 路徑**：`tracks/` 每個點對真相線性內插到同一 `validAt`（相隔超過 12 小時不內插）的大圓距離；IFS 用
    HRES、系集用中位數位置，系集另印成員誤差與離散（成員到中位數）。`--jtwc`（ATCF b-deck）、`--jma`
    （`bst_all.txt` 依名稱 `CHAMPI` 挑，或 `--jma-id` 指定；單一颱風的檔直接用）給了哪份比哪份、並列；
    都沒給時用 `position/` 的現報當暫時真相（JTWC 內插得到用 JTWC，不然用 JMA），報告標「暫時真相：現報」
  - **兩個截止**（HD36，Shawn 2026-10-24 定案）：時間是 ISO 8601、要寫時區（`Z` 或 `+08:00`），`T24:00` 當隔天
    `T00:00`，看不懂就印錯誤、回 1
    - `--until`（預報算到哪一報）：`generatedAt` ≤ 時間的報全部算，再加上之後的第一報；之後還沒有報就只算到
      時間以前的（摘要寫「時間之後還沒有報」）。WN3 事件檔用起報、同一個規則；模式路徑只收留下的報用過的起報。
      不給＝全部的報
    - `--truth-until`（實測到哪裡，`T`）：METAR、颱風真相、航班只用到 `T`；不給＝`events.json` 那筆 `to` 的台灣
      日期隔天 00:00（`to: 2026-10-26` → 10/26 16:00Z）。實測的最後時間取 `min(T, 該資料本身最新的時間)`（航班
      是 `asOf`）。超過的**不算命中也不算誤報**，另計「超過實測截止」：(a) 格的 `to` 晚於 `T`；(b) 每格：格的
      `to` 晚於實測的最後時間；(c) 真相只用 `validAt` ≤ `T` 的點，模式路徑晚於 `T` 的點不算
    - (b) **每報每機場**的窗截到實測的最後時間：超過的格丟掉（計「截短的窗」），截短後一格不剩的不算（計「截短後
      沒有實測」），其他照原規則比（任一格停飛＝有停飛，第一個停飛格照截短後的窗）；規則燈的預測仍取整個
      0–120 小時的最高等級。截短版是主表，下面附「只算完整窗」（沒有格被丟掉的）當對照。規則燈的每格照舊
    - 摘要最上面寫預報算到哪一報（`generatedAt`、台北時間、`--until`）、實測到哪裡與兩個截止各排除了幾報／幾筆；
      JSON 多 `until`、`untilHasNext`、`lastReport`、`excludedByUntil`、`truthUntil`、`truthUntilDefault`、
      `gust.pastTruth`、`levels.truthLast`、`levels.windowComplete`、`levels.skipped` 的 `slotPastTruth`／
      `windowTruncated`／`windowNoTruth`、`tracks[].pastTruth`（原有欄位不改名）
  - **旁觀・回補**（HD33a）：事件目錄有 `backfill/openmeteo-*.jsonl` 時多算這四個模式，**沒有這個目錄時報告與
    JSON 和以前一字不差**。`--airports`（預設 repo 的 `airports.json`）給門檻與跑道，只在有回補檔時讀
    - **提前時間**：起報當成「格開始時間減 `previousDay` 天那一天的 00Z」（一格裡的小時用同一個起報），提前時間＝
      格的 `from` − 起報＝24N＋0／6／12／18 小時，照上面的切法：`previousDay` 0 → 0–24、1 → 24–48 … 4 → 96–120；
      5 是 120 小時以後，不算（檔裡照存）。同一個（模式, 起報）的格合成一報，像 WN3 事件檔一樣比
    - **一格的預測**照 `assess.hourly_for_slot`（ICON／JMA 那套）：有陣風取 (from, to] 小時的最大陣風、側風每小時
      用陣風與風向算再取大；估算的取 [from, to] 最大平均風 × G（快照裡同一機場估算陣風那幾筆的 `gustFactor`，起報
      當時或之前最近的一報，之前沒有用最早有的那報，都沒有 1.4），側風用每小時平均風 × G。(from, to] 6 個小時都有
      的格才算（資料頭尾的半格不算）
    - **模式等級**：單一模式的陣風（≥ 37 中、≥ 48 高）與側風（≥ 27 中、≥ 33 高）取較高，門檻照 `airports.json`
    - `--until`：起報 ≤ 留下的最後一報的 `generatedAt` 才算；`--truth-until` 同 (a)、(b) 每格
    - (a) 三張表最後多四列，標「（旁觀・回補）」（估算陣風一樣標 `*`）；(b) 多一張**每格各模式的風等級**對停飛實測：
      快照 8 個模式各自的 `levels.wind` 和回補四個並列（之後決定投票或加權的依據；不分版本；停飛實測同 HD37，
      含逐班紀錄的機場，表上方另寫算進來的格次裡班次少的有幾個）；摘要多一行回補的行數
      與起報範圍。JSON 多 `backfill`（`rows`、`gustEstimated`、`runs`、`excludedRunsByUntil`、`gust`、`modelLevels`、
      `modelLevelsSkipped`），原有欄位不變
  - 最後是資料完整度（每天幾報、每報 8 個模式有幾個、METAR 每站幾小時有觀測、跳過的格與超過實測截止的、路徑
    每報每模式追到幾步與停止原因）與每報一行的附錄

## AI 對決

HD5（第四階段，Shawn 2026-10-18／19 定案）：每個機場三顆燈——**規則**（現有等級）、**Claude**
（`claude-opus-5-6`）、**Gemini**（`gemini-4-neon`，Vertex AI）。兩個 AI 各自讀該機場的全部數據，
給自己的等級（低／中／高）與一段短評，像評論員；數據照舊全部保留給讀者。程式在 `src/hongthai/ai/`。

- **只評哪些機場**（`ai/select.py`）：未來 5 天任一格 `level` 是中／高／已確認，或和上一份 `latest.json`
  同機場同 `from` 的格 `level` 不同（「等級有變」，`unknown` 和 `low` 互換也算）。依「5 天內最高等級
  （已確認 > 高 > 中 > 低）、再依第一個達到那級的格早的」排序，**每報最多評 20 個**；其他機場兩顆 AI 燈
  直接寫「沒看到明顯風險」、不呼叫（`skipped`）；符合條件但排在 20 個之後的記 `error: "run_cap"`
- **換模型**（HD69，2026-12-26，Shawn 決定更新到最新）：Claude 從 `claude-opus-5-5` 換成 **`claude-opus-5-6`**
  （12/21 出，[同價](https://platform.claude.com/docs/en/models/opus-5-6/overview)；思考一直開著、不收 `temperature`，和 5.5 一樣；
  `effort` 照舊明寫 `low`，不用預設的 `medium`）。Gemini 照舊 `gemini-4-neon`，備援照舊 `gemini-4-argon`：它在 Gemini API
  12/15 停了，但我們走 Vertex，那邊[生命週期頁](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/model-versions)寫
  「2027-10-13 或之後」才停（12/26 查），12/25 那報也真的評成功兩次。**成績照模型分開**：戰績每筆送出的都寫 `model`、
  `timing/` 的 `ai` 那行多 `models`；沒寫 `model` 的舊紀錄照日期判斷（`config.UNLABELED_MODELS`：Claude 是 5.5，Gemini 到 11/18 是
  Argon、之後 Neon）。`tools/calibration_report.py` 期間裡換過模型時分開列、不合計，`tools/ai_cost.py` 合計下面每個模型再列一行
- **第三家 OpenAI**（HD63，Shawn 2026-12-18 決定加；**2026-12-26 打開**，`ai/openai_api.py`）：模型 `gpt-6.3-astra`（`config.MODELS`）。
  - **打開**：`sources` environment 加 secret `OPENAI_API_KEY`、repo 的 Variables 加 `AI_OPENAI`＝`1`，兩個都有才開
    （`config.active_keys`；只有開關沒有金鑰時當作關、日誌印一行）。下一次有評的那報起出現 `openai` 那顆；不評的那報不會
    先冒出一顆「資料不足」。**關掉**：Variable 刪掉或改成別的值，下一報就沒有這一家
  - **關著時所有輸出和只有兩家時一樣**。開著時名額（每天 10 次、颱風日留 3 次、429 不算）、重試、並行都各家獨立，
    `history/ai/` 的戰績多 `openai`、另外兩家那幾欄不變；回測報告（`tools/calibration_report.py`）從它有紀錄那天起另外列，
    「兩個 AI 都有評的窗」那幾組不受影響，三家同一批窗另成一組
  - 送法照官方 Python SDK 3.74.1 的型別說明（2026-12-22 查；官方網站的內文當天讀不到）：Chat Completions、`store: false`、
    嚴格 JSON 格式、`reasoning_effort: low`、`max_completion_tokens` 6000、不送 `temperature`；快取斷點同 Claude 放兩個。
    逾時 90 秒、3 條並行、429 等 20 秒最多重試 2 次（額度用完的不重試）。**還沒實跑**，逾時與輸出上限第一次打開後看戰績調
  - **單價**（HD70，[官方價目頁](https://developers.openai.com/api/docs/pricing) 2026-12-26 查，Standard、輸入 272,000 token 以內）：
    Astra input 8、output 40、快取寫入 10（30 分鐘）、快取讀 0.40；便宜一級的 `gpt-6.2-sol` 是四分之一（2／10／2.5／0.10），也填好了
  - 多模式綜合那段（WeatherNext 3 的等級）**先不給 OpenAI**（`config.BLEND_KEYS`）：2026-10-28 的定案只寫 Claude、Gemini。
    投票結果與規則燈本來就含 WeatherNext 3 那一票，三家看到的一樣
- **哪幾報評**（HD50，Shawn 2026-11-11 00:51 定案；`ai/schedule.py`，設定 `config.SCHEDULE`）：平常 Claude、Gemini
  **只評台灣早上那一報**（09:05，01:05Z 那個時段）；**有颱風而且有高**時多評晚上那一報（21:05，13:05Z 那個時段）。
  「有颱風」＝這一報的 `typhoons.json` 的 `storms` 有還沒結束的颱風（減弱或結束的在 `ended`、範圍外的在 `outOfRange`，
  都不算）；「有高」＝任一機場的規則燈綜合等級（5 天內最高，`select.max_level`，選機場用的同一個）是高（已確認也算）。
  04:25、16:25 那兩報不評。「時段」照 `build.slot_of`（同「這個時段已經出過就跳過」，HD25），排程晚到、Worker
  與 GitHub 都觸發、手動按的都一樣；手動 build 的 `workflow_dispatch` 多一個輸入 `ai`（`auto` 預設，照時段；`on` 一律評；
  `off` 一律不評），排程與 Worker 都是 `auto`。改回一天四報只要把 `config.SCHEDULE` 改成
  `{"always": (1, 8, 13, 20), "typhoonHigh": ()}`。
  - **不評的那報**：不呼叫、不寫戰績與每日次數，每個機場**沿用上一份 `latest.json` 的 `ai`**（兩顆燈與原本的
    `evaluatedAt`，網頁照樣顯示「評估於〈時間〉」）。沒有上一份、那個機場上一份沒有 `ai`、上一份的 `evaluatedAt`
    是 `null`（兩顆都 `error`，沒有時間不能判斷新舊）或超過 26 小時（`config.CARRY_MAX_AGE_H`）→ 兩顆
    `error: "off_schedule"`；上一份那顆是「沒看到明顯風險」（`skipped`）或等級比這一報的規則燈低（已確認當高比），
    而這一報規則燈已經是中以上 → 那顆 `error: "stale"`（不讓舊的「沒風險」掛在亮燈的機場上）；上一份是 `error`
    的照樣沿用。`timing/` 的 `ai` 那行 `calls` 全 0、`costUsd` 0、多 `skipped`
  - **費用估計**（HD47 後每次 Claude 約 US$0.098、Gemini 約 US$0.040，12/1 起約 US$0.081；平常每報約 9 個機場）：
    平常約 US$38／月（12/1 起約 US$49）；颱風而且有高的日子每天約 US$7（2 報 × 最多 20 個機場 × 兩家）。
    HD50 之前一天四報約 US$150–188／月
- **給模型看什麼**（`ai/prompt.py`）：那個機場的精簡文字（不丟整段 JSON）——機場名、時區、METAR、TAF 原文、
  生效中的警報、已確認停飛，20 格每格的當地時段、等級、依據、官方（TAF 平均風／陣風、側風、警報）、
  模式（EC／GFS 陣風、側風、`p29Kt`／`p49Kt`）、一致性、落差，單位一律節、機率用百分比；另附規則燈的
  門檻（37／48 節、側風 27／33 節、`p49Kt` 30%；HD47 起排在最前面當快取前綴，原本在最後）。系統提示全文在 `ai/prompt.py` 的 `SYSTEM`。
  HD8 起每格多給 `causes`、官方層 `wx`（現象、能見度、雲底、三類等級）、模式層的雨量／降水型態／
  `p24hRain50`／GFS 能見度，METAR 多給能見度、天氣、雲底，規則說明加三類的門檻；系統提示加「短評第一句
  要點出主因天氣（強風／側風、大雨／雷雨、大雪／結冰、濃霧／低雲）」，用字對照加 zh-CN 浓雾、能见度、云底、
  结冰、米、英尺（zh-HK 同台灣寫法），內部代號多 `ptype`、`rain6hMm`、`visibilityM`、`ceilingFt`、`causes`、
  `p24hRain25`、`p24hRain50`、`APCP`、`CSNOW`、`CFRZR`，簡繁抽查多「霧／雾」「見／见」
- **規則**：AI 只能根據給它的數據講，不能用其他知識或外部資訊、不能自己估機率；短評 zh-TW 60–120 字，說明
  依據哪幾格、哪些數字，只講風險判讀、不給乘客建議；**一次輸出四語，以 zh-TW 為準，zh-HK、zh-CN、en 是
  忠實翻譯，內容完全一樣、不得增減**，zh-HK、zh-CN 用當地用語。回應一定要是
  `{"level", "sentences": {四語逐句}}` 的 JSON（HD40；HD5–HD39 是 `{"level", "comment": {四語}}`），不然記
  `bad_format`（外面包了 ``` 或前後多了說明文字時，取第一個 `{` 到最後一個 `}` 之間再解析，HD6）；字數上限
  中文每語 300 字、en 800 字（`config.MAX_COMMENT_CHARS`，算接起來的整段）
- **只陳述資料來源、不延伸推論＋逐句出處**（HD40，2026-10-27；氣象署 10/27 書面回覆第 1 點：忠實引用國外
  氣象機構的預測屬「播報」，AI 評論**逾越資料來源做延伸詮釋**又公開發布可能涉及預報；Shawn 16:52 定案第 3 點，
  全文在 `docs/worklog/2026-10-27.md`）：
  - 系統提示規則第 2 條（緊接「只能根據數據」）：「只陳述資料來源說了什麼，不自行延伸推論：每一句都要能在
    使用者訊息裡找到根據（哪個來源、哪一格、什麼數字、幾個模式怎麼投）。不能預測資料沒寫的天氣變化（例如
    「風會再增強」「颱風可能轉向」），不能把一個來源的說法延伸到它沒涵蓋的時段或地點，也不能自己歸納資料
    沒寫的原因或趨勢。」等級照舊要給、可以和規則燈不同，但短評裡說明等級時只能引用資料（第 5 條）
  - 精簡文字每一段資料前面加來源代號 `[taf]`、`[metar]`、`[warning]`、`[confirmed]`、`[ifs]`…、`[vote]`、`[rule]`
    （`prompt.tag`；每格那一行 `｜` 隔開的每一段都有，官方層拆成機場預報〔或觀測〕與套用的警報兩段，模式層拆成
    投票與系集機率兩段，模式明細每行是那個模式的 id）；表頭、每格標題與「提醒：」開頭的行不標
    （`prompt.UNLABELED`）。代號清單與說明在系統提示的「來源代號」那段（`prompt.SOURCE_TEXT`），和
    `config.SOURCES` 一一對應；`tests/test_ai_sources.py` 擋「精簡文字多了新段落卻沒有代號」
  - 模型回 `{"level", "sentences": {"zh-TW": [{"text", "src": [代號…]}, …], "zh-HK", "zh-CN", "en"}}`，**不另寫整段
    短評**：`comment` 由程式把同一語的句子依序接起來（中文直接接、en 用空白隔開，`parse.join_sentences`；模型
    多給的 `comment` 不用）。檢查（`parse.parse_sentences`，不合格記 `bad_format`、照舊不重試，**不幫模型補代號**）：
    沒有 `sentences`（舊格式）、四語有缺或不是非空陣列、句子不是 `{"text", "src"}` 或 `text` 空白、`src` 不是非空
    字串陣列或有不在 `SOURCES` 的代號（大小寫要一樣）、四語句數不同、同一個位置的 `src` 不同（代號或順序）。
    接起來的四語再照舊做用字檢查（`check_wording`），另外句子裡寫了 `[代號]`／`［代號］` 記 `bad_wording`
    （例如 `en/[ifs]`）
  - 預算（用 10/27 08:27Z 那報 8 個機場、10/25–27 的戰績估，**沒有實跑**）：系統提示 2,938 → 3,973 字（約 +900
    token，Claude 走快取讀取）、每個機場的精簡文字約 20,700 → 23,000 字（代號，約 +1,100–1,800 token）；輸出每句多
    `{"text": …, "src": […]}` 的結構，5 句×4 語約 +300 token（Claude 10/25–27 輸出含思考中位數 1,095、最大 1,412，
    `max_tokens` 3,000 夠，不改）。每次呼叫約 Claude US$0.087 → 0.10、Gemini（促銷價）US$0.034 → 0.042；
    一報 20 個機場兩家合計約多 US$0.4。上線後用 `tools/ai_cost.py` 比 HD40 前後的實際數字
- **免責**：頂層 `ai.disclaimer`「AI 評論僅供參考，以航空公司與機場公告為準」（四語）
- **保險**（`ai/config.py`）：每報最多評 20 個機場；每天（UTC）每個模型的呼叫上限 `DAILY_CAP` **10 次**
  （HD52，2026-12-04；HD47 是 160、HD11 起開發期間是 0＝不限）。HD47 的 160 是 PAT 外洩時的最後防線；HD52 改成管
  **每月 US$30 的預算**：`tools.ai_cost` 11/12–12/3（51 個機場、一天 1 報）Claude 249 次 US$22.94（每次約 US$0.092、
  約 US$31／月）、Gemini 243 次 US$14.18（每次約 US$0.077、約 US$19／月），平均一天約 11 次；加了冬天常亮燈的北方
  機場不擋會超過，所以 10 × US$0.092 × 30 ≈ US$28／月。**數字 Shawn 還沒定（pending），之後改 `DAILY_CAP` 一行就好**。
  - **名額照排序給**（`ai/run.py` 的 `Duel`）：一報開始時把今天剩的次數照選機場的順序（5 天內最高等級高的在前、
    同級看第一個達到那級的格早的，不是 `airports[]` 的順序）分給前幾個機場，每個模型各自算；**排不到的機場那顆燈
    `status: "error"`、`error: "daily_cap"`、不送**（網頁顯示資料不足），`sources.ai.errors` 記 `daily_cap`
    （網頁照 HD11 之前的顯示）。重試、WN3 重生、換模型也算次數，但只能用「剩的次數 − 還沒開始評的排到的機場數」，
    不會吃掉排在後面的機場的名額
  - **被 429 擋掉的不算名額**（HD60，2026-12-22；`config.UNBILLED_CODES`、`run.Duel` 的 `held`）：12/6 上限改成 10 以後，
    Gemini 每天早上那報 10 次裡 2–7 次一送出去就回 `http_429`（0.1–0.2 秒、沒有 token），每次都用掉一個名額，等 20 秒
    重試時已經沒有名額，那幾個機場就沒有 Gemini 短評（12/6–12/22 平均只評到 5.6 個）。現在送出前照樣先記一次，回 429 就把
    名額還給**那個機場**，它的重試（最多 2 次）與換 Argon（1 次）用這個名額，別的機場拿不走；都還是 429 就放掉名額、記
    `http_429`。所以「可能計費的呼叫」每個模型每天還是最多 10 次，一個機場最多送 4 次。只有 429 這樣算：503／504、逾時、
    連線錯誤看不出模型有沒有跑，照舊算一次；有回應的失敗（格式、用字）有計費，也照舊算一次。這一報空出來的名額不補給
    排不到的機場，留給同一天之後的報（晚上那報、手動 build；讀同一個次數檔、同一個算法）。預算到了還在路上的請求算一次
  - **Gemini 維持 3 條並行、不拉開間隔**（HD60 看資料決定）：12/11–12/22 十二報的送出時間，前三個一起送的 36 次只有
    1 次 429，之後和同時幾條無關，和前 60 秒成功送出幾個有關（3 個以內 12/62、4 個以上 36/54）。照這個比例模擬，240 秒
    預算內 10 個機場評得到幾個：以前 6.0（實際 5.6）、名額改了以後 3 條 9.5、2 條 8.7、3 條加間隔 10／12／15 秒
    9.0／8.8／7.7——放慢會讓排在後面的機場來不及送
  - **颱風日兩報共用**：颱風而且有高時一天評 2 報（01:05Z、13:05Z，同一個 UTC 日），共用當天的 10 次。早上那報
    **有颱風**（`typhoons.json` 的 `storms` 有還沒結束的）時先留 3 次（`config.EVENING_RESERVE`，每個模型）給晚上
    那報，早上最多用 7 次；晚上那報還要「有高」才評，早上不知道，有颱風就先留。沒颱風的日子晚上不評、不留。
    晚上那報與手動 build 用剩下的全部（`ai_schedule.reserve`）
  - UTC 隔天換一個次數檔、從 0 算起。`history/ai/calls-<日期>.json` 記每個模型今天用掉幾次名額（成功失敗都算，HD60 起
    不含被 429 擋掉的）；`timing/` 的 `calls` 是送出幾次、`counted` 是其中算進名額的；
  另有 Anthropic workspace 每月硬上限（原 30 美元，2026-10-21 為了撐過颱風調到 100）、GCP 30 美元預算警示（在平台上設）；格式不對、逾時、API 錯誤都記 `error`、**不重試**（兩個 SDK
  的自動重試都關掉；唯一例外是快回的 `http_503`／`http_504` 重試一次，見下一條）；單次請求逾時 Claude 60、Gemini 90 秒（HD23 是 45，2026-11-20 換 Neon 後 90）
  （`config.TIMEOUT_S`，HD23 前都是 60）；剩下的預算不到該模型逾時＋5 秒（`config.SEND_MIN_LEFT_S`：65／50 秒）就不再
  送新請求、記 `timeout`（HD23；以前是不到 0.1 秒才不送）；整個 AI 步驟預算 240 秒（`BUDGET_S["ai"]`；HD12 前 180 秒，
  HD11 後第一報 178.2 秒頂到預算），兩個模型**平行**呼叫、每個模型的並行數 Claude 4 條、Gemini 3 條
  （`config.PARALLEL`；HD6 時 4 條撞過 429、降到 2；HD12 升回 3 再觀察；2026-11-20 Neon 的 429 回來了，降回 2 條會超過
  預算，改成 429 等 20 秒重試最多 2 次、再不行換 Argon，維持 3 條，見下一點），超過的機場記
  `timeout`。AI 失敗不影響 `latest.json` 其他內容
- **`http_503`／`http_504` 只重試一次**（HD17，Shawn 2026-10-20 定案；`ai/run.py`，`config.RETRY_CODES`）：
  閘道沒回應（Vertex 閘道逾時）不是模型回了壞東西、也不計費，所以同一個請求、不改內容再送一次；只在**剩餘預算
  ≥ 70 秒**（`config.RETRY_MIN_LEFT_S`，一次請求逾時 60 秒）時重試，不夠就照舊記 `http_504`。重試也算一次呼叫
  （`sources.ai.calls`、次數檔都加 1；到每日上限就不重試）。重試成功就是 `ok`；重試仍失敗記第二次的
  代碼、戰績 `detail` 後面加 `:retried`（例如 `"http_504:-:-:retried"`），`seconds` 是兩次合計。
  **Gemini 的 `http_429` 等 20 秒再重試，最多 2 次**（2026-11-20 Shawn 決定；`config.RETRY_429_WAIT_S`、
  `RETRY_429_TIMES`，只有 Gemini）：11/20 手動 build Neon 3 條並行 10 筆有 5 筆一回來就是 429（逾時拉長後
  沒有逾時了）；先試等 5 秒重試一次，第二次 build 8 筆 429 只救回 2 筆（4/10），改成 20 秒、2 次。條件同上
  （每次都是快失敗、剩餘預算夠；HD60 起 429 還回來的名額一定夠重試），等的時間算在 `seconds` 裡，預算到了就不等。Claude 的 429
  照舊不重試。
  **重試完還是失敗就改用 Gemini 4 Argon 評一次**（同一天 Shawn 決定；`config.ALT_MODEL`）：WN3 違規與
  `no_api_key`／`http_401`／`http_403`／`daily_cap`（`ALT_SKIP`）以外的任何錯都換；條件同重試、也算一次呼叫。
  燈的 `model` 是實際評的模型（`gemini-4-argon`，網頁照燈上的 `model` 顯示名稱），戰績 `detail` 尾巴加
  `:alt`（換了還是失敗才有 `detail`），戰績那筆的 `model` 是 `"gemini-4-argon"`（成功也有）。Neon 那次的
  token（內容錯也有計費）照 WN3 重生的做法加進 `usage` 合計；Argon 那次的成敗不算 Neon 備援區域的連續次數。
  費用估算照實際評的模型算（HD69 前一律照 Neon；Argon 12/1 起比 Neon 貴）。**時間預算**：剩不到該模型逾時＋5／＋10 秒
  （Gemini 95／100 秒）就不再送新請求、重試或換模型，所以 240 秒裡大約前 140 秒才送得出去；Neon 全面 429
  時每個機場約 55–75 秒（3 次快失敗＋等 40 秒＋Argon）、等的時候佔著一條線，3 條線約評得到 6–9 個機場，
  其他記 `timeout`；Neon 本身逾時（90 秒）或慢回的 504 再換 Argon，一個機場可以佔一條線約 2 分鐘。
  `http_400`、`bad_format`、`bad_wording`、`refusal`、`timeout` 都**不重試**。程式兩個模型共用，Claude 的 5xx 很少見，
  但一樣適用。起因是 2026-10-19T18:07Z 那報（HD13 合併後第一報）：Gemini 4 個 `http_504`（RCFG、RCKH、ROIG、
  ZSQZ），每個都卡 57 秒才回，依字母順序 3 條並行時 RCFG／RCKH、ROIG／ZSQZ 幾乎同時送，偏向是負載相關（前一報是
  2 個）。Gemini 20 筆共約 470 秒，3 條並行約 157 秒；降回 2 條會到 235 秒、撞 240 秒預算，所以**維持 3 條並行**，
  改成 504 重試一次
- **只有快失敗才重試、連續 504 切備援區域**（HD23，2026-10-20 定，29W 凍結前的止血）：2026-10-20T13:43Z 那報
  Gemini 9/20 ok、`http_504` 10 個、`http_429` 1 個（當天四報 Gemini 失敗 0 → 0 → 4 → 11）；三個 504 重試後仍 504、
  各吃 114 秒（57＋57，Vertex 閘道自己的逾時），AI 步驟 239.3 秒頂到 240 秒預算；另有幾個 504 是 0.3–3 秒就回（像
  `global` 端點故障、不是負載）。HD17 的重試在慢 504 上反而把預算吃光，所以改成：
  - 第一次**花不到 15 秒**（`config.RETRY_FAST_FAIL_S`）就回 503／504 才重試（瞬間故障，重試便宜）；等了 15 秒以上
    才失敗的（閘道逾時）**不重試**，直接記，戰績 `detail` 後面加 `:slow`（例如 `"http_504:-:-:slow"`）。重試的剩餘
    預算門檻跟著逾時走：該模型逾時＋10 秒（`config.RETRY_MIN_LEFT_S`：Claude 70、Gemini 100；HD23 時是 55）
  - Gemini 單次逾時 45 秒：成功的請求實測 7–30 秒；57 秒才回的閘道 504 會變成 45 秒的 `timeout`（一樣是失敗、省 12 秒）
  - 2026-11-20 換 Gemini 4 Neon 後 Gemini 逾時改 90 秒、`max_output_tokens` 改 6000（`GEMINI_MAX_TOKENS`）：Neon 成功的請求 26–43 秒、思考 LOW 也用 2,300–2,700 token，11/19 手動 build 在 45 秒／3000 token 下 11 次只成功 5 次
  - **備援區域**：同一報 Gemini 在主要區域（`GOOGLE_CLOUD_LOCATION`）**連續** 3 次（`config.FALLBACK_AFTER`）
    `http_503`／`http_504`／`timeout`／`http_429`（429 是 2026-11-20 加的：那天第三次手動 build Neon 與換用的 Argon
    在主要區域全部 429，區域端點的容量各自算；依結果回來的順序；成功或其他錯誤歸零，重試也算一次），之後的 Gemini 請求
    （含重試）改送備援區域 `GOOGLE_CLOUD_LOCATION_FALLBACK`（沒設是 `us`；空字串或和主要一樣＝關掉），備援的 client
    第一次要用才建、同一把服務帳號。備援回 `http_404`（模型不在那一區）、連續 2 次失敗（`config.FALLBACK_GIVE_UP`；
    `bad_format`、`bad_wording`、`refusal` 是回答不能用、不算區域失敗）或 client 建不了，就不再用、退回主要區域，
    這一報不再切。用備援那次失敗的 `detail` 最後加 `:fallback`（例如 `"timeout:-:-:fallback"`、
    `"http_504:-:-:retried:fallback"`；成功的照舊沒有 `detail`）；`sources.ai.geminiLocation` 記最後用的區域
  - 用 13:43Z 那報的 20 筆秒數重算（3 條並行、依送出順序；同樣方法重算原本是 239.2 秒，對得上實際）：慢 504 不重試、
    逾時 45 秒後約 **163 秒**。那報成功與失敗交錯，連續 3 次要到最後幾個快 504 才會出現，備援在那報幫不上多少
- **提示快取與 token 紀錄**（HD26，2026-10-21 Shawn 看了帳單：Claude 10/19 US$8.72、10/20 US$11.83，GCP 10/18–10/20
  約 US$12.9）：**只改送法與紀錄**，提示文字、順序、模型、`effort`／`thinking_level`、溫度、`max_tokens` 都沒動，
  `latest.json` 沒加欄位
  - **Claude**：`system` 改成一個 text block（內容就是 `SYSTEM`）加 `cache_control: {"type": "ephemeral"}`
    （預設 5 分鐘 TTL；一報 AI 約 1.5–2 分鐘，夠）。Opus 5.5、5.6 最小可快取長度 512 token（低於的話 API 不報錯、只是不快取，
    `cacheRead` 一直是 0）。第一次寫入 1.25 倍 input 單價、之後讀取 0.05 倍
  - **Gemini**：靠 Vertex 的**隱含快取**（所有專案預設開、自動、不用改送法；`system_instruction` 每次一樣就是前綴），
    命中時 `cached_content_token_count` > 0、那段打 1 折。**Gemini 4 的最小長度是 4,096 token**，`SYSTEM` 比這短、
    每個機場的訊息從第一行（機場名）就不一樣，所以現在大概**不會命中**——這支對 Gemini 主要是記數字。
    不做顯式 context caching（`CachedContent` 要多一次 API 呼叫、按小時收儲存費，Argon 504 時還多一個會失敗的步驟）
  - **Claude 每報第一個機場先單獨評完，再開 4 條線**（`ai/run.py`，`config.WARMUP`）：同時起跑的話每條線各寫一次
    快取。只改送出順序，每個機場送的內容不變；第一個失敗也照樣開線，預算守門照舊。代價是 Claude 多等一輪
    （約一次呼叫的時間）。**Gemini 不先單獨評**、照舊直接開 3 條線：隱含快取最小 4,096 token，`SYSTEM` 不到，
    先評一個沒有好處、504 時還拖慢備援
  - **`usage`**：每次有回應的呼叫（成功或失敗）在戰績那筆記 token 數（下面「對決戰績」）；`timing/` 的 `ai` 那行
    多兩家的合計 `usage` 與估計費用 `costUsd`（上面「耗時紀錄」）
  - **單價**（`ai/config.py` 的 `PRICES`，美元／百萬 token，2026-10-21 查；HD69 起鍵是模型 id、舊模型留著）：Claude Opus 5.5、5.6 input 4、output 20、
    cache write（5 分鐘）5、cache read 0.20（[prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)）；
    Gemini 4 Argon（Vertex、global）到 11/30 促銷價 input 2、output 10（含思考，"response and reasoning"）、cached input
    0.10，12/1 起 4／20／0.20；非 global（備援 `us`）貴 10%，估計一律用 global
    （[Vertex AI pricing](https://cloud.google.com/vertex-ai/generative-ai/pricing)、
    [context caching](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/context-cache/context-cache-overview)）。
    單價查不到的寫 `None`、費用就是 `null`
  - **`tools/ai_cost.py`**：讀戰績的 `usage`，印每天、每報、每家的呼叫數、每次平均 input／output／思考／快取讀寫
    token、快取命中率、估計費用：

    ```sh
    python -m tools.ai_cost --archive ../hongthai-data --from 2026-10-21          # 印表
    python -m tools.ai_cost --archive ../hongthai-data --from 2026-10-21 --json   # JSON（給之後畫圖）
    ```

    命中率兩家公式不同：Claude 的 `input_tokens` **不含**快取讀寫，用 `cacheRead ÷ (input + cacheRead + cacheWrite)`；
    Gemini 的 `prompt_token_count` **含**快取命中的部分，用 `cacheRead ÷ input`。Gemini 沒命中、沒思考時回應不帶那兩個數
    （記 `null`），算命中率與費用時當 0。HD26 之前的戰績沒有 `usage`，不算
  - 省錢的做法（沿用評論、每天 2 次、Gemini 上限、規則移進快取前綴）在 10/21 日誌「待決定」；規則移進快取前綴在
    HD47 做了（下一條），其他的選項與估計在 HD47 的 PR 說明
- **成本：快取前綴與純格式精簡**（HD47，2026-11-10；評論內容、輸出格式、規則、模型、每報 20 個機場都不變）：
  - **量**：`python -m tools.ai_cost --archive ../hongthai-data --from 2026-11-01 --to 2026-11-09 --breakdown`
    用 `data` 分支每報的快照重建每次呼叫送出的文字，拆成各段（系統提示的規則／來源代號／用字、每格各段、每個模式的
    明細、多模式綜合、規則燈說明、提醒…）印每段平均幾個 token、佔幾 %、是不是每個機場都一樣，以及改排序前後的
    估計命中率與每次費用。token 是估計（文字切「片」、每家一個係數用同期實際 `usage` 校準；11/01–11/09 的 340 次
    誤差 Claude 0.8%、Gemini 0.2%）；公開快照沒有 WN3 數值，多模式綜合那段用別的模式的數字當佔位重建長度。
    **提示詞全文不存檔、不印**，只印 token 數。要裝 `requirements.txt`；合併後量新資料加 `--calibrate-as after`
  - **為什麼 Claude 命中只有 15%**：快取斷點只在系統提示（約 3,700 token）後面，一次呼叫約 22,300 token，其餘
    約 83% 是每個機場自己的資料（各模式明細約 48%、每格各段約 17%、多模式綜合約 6%）；同樣每個機場都一樣的
    「規則燈怎麼算」（約 1,250 token）原本排在最後、斷點之後，沒進快取
  - **改排序**（`ai/prompt.py`、`ai/claude.py`）：送出的文字分兩塊（`prompt.Prompt`）——**共用前綴**＝規則燈怎麼算
    （`shared_text`；只分有沒有多模式綜合兩種）排最前面，Claude 在它後面放**第二個快取斷點**（user 訊息第一個
    text block 加 `cache_control`）；機場自己的資料排後面，最後是原本的三行「提醒」（「上面資料」的說法照舊成立）。
    文字內容一字不改、只換順序。Claude 每報**每一種共用前綴的第一個機場**先單獨評完再開線（`run.warmups`，最多兩個、
    依序）。WN3 違規拿掉那段重生時共用前綴不變，照樣命中
  - **純格式精簡**：模式明細不列「這個機場每一格都沒資料」的欄位（歐洲模式、德國模式等的 `visibilityM —`、
    `fog —`，美國 AI 模式的 `ptype —`、`snow —`…；每格標題那行寫明），某一格有資料的欄位其他格照寫「—」；數字、
    小數位（本來就用 `:g`，沒有多餘的 0）、其他欄位都不變，WN3 防洩漏比對的整數也不變
  - **Gemini**：系統提示約 2,760 token、加上規則燈說明約 3,700，還是不到隱含快取最小的 4,096，**不會命中**；送的
    文字和 Claude 同樣順序（`str(Prompt)` 一整段），省下的只有純格式精簡那部分
  - 估計（11/01–11/09 重建）：Claude 每次 input 18,600 → 16,400、快取讀 3,300 → 4,300、命中 15% → 20%、每次
    US$0.106 → 0.098（約 −7%）；Gemini 每次 input 16,600 → 15,900、US$0.042 → 0.040（約 −4%，促銷價）
- **錯誤訊息**（HD30，2026-10-22 01:05Z 那報 Claude 20 個全部 `http_400`，紀錄只有 `http_400:-:-`，到 Console
  才知道是餘額不足）：HTTP、逾時、網路錯誤時記下 API 回的錯誤訊息（`AiError.message`），~~只進戰績與
  `timing/`~~，`latest.json` 的 `sources.ai.errors` 照舊只有代碼；提示詞、模型、參數都沒動。**HD56 起公開的檔只放
  代碼**：戰績與 `timing/` 都在公開的 `data` 分支，供應商回的文字可能帶著提示的片段，所以戰績的 `message` 與
  `errorMessages` 欄位名不變、值改成那次錯誤的代碼（例如 `http_400`）；訊息原文只在記憶體與沒有多模式綜合那段的
  機場的 log
  - Claude：`anthropic.APIStatusError` 的 `body`（`{"type": "error", "error": {"type", "message"}}`）→
    `"<type>: <message>"`（例如 `"invalid_request_error: Your credit balance is too low ..."`），取不到用 `str(e)`
  - Gemini：`google.genai.errors.APIError` 的 `status`／`message` → `"<status>: <message>"`（例如
    `"DEADLINE_EXCEEDED: Deadline expired before operation could complete."`），都沒有用 `str(e)`
  - 逾時、網路錯誤（含 Gemini 服務帳號換不到 token 的 `http_401`）：例外類別＋`str(e)`（例如
    `"ReadTimeout: The read operation timed out"`）
  - **清理**（`parse.clean_message`）：先把看起來像金鑰或權杖的片段換成 `***`（`sk-ant-` 開頭、`AIza` 開頭、
    `Bearer ` 後面、長度 ≥ 32 的英數字串，含 `_`、`-`），再把換行與連續空白改成一個空白、只留前 200 字
    （`parse.MAX_MESSAGE_CHARS`）。不記請求內容與回應內文；`bad_format`、`bad_wording`、`refusal`、`no_api_key`
    沒有訊息
  - log 那行照樣印，訊息接在代碼後面：`AI claude RJTT 失敗：http_400: invalid_request_error: Your credit balance
    is too low ...［http_400:-:-］（0.4 秒）`；HD56 起有多模式綜合那段的機場（日韓以外）只印
    `AI claude RCTP 失敗：http_400［http_400:-:-］（0.4 秒）`
- **WeatherNext 3：多模式綜合與洩漏檢查**（HD43，2026-10-28 Shawn 定案）：
  - `WN3_MODE=vote` 時，日本、南韓以外、這一報有 WN3 資料的機場，精簡文字最後多一段 `[multi] 多模式綜合`
    （`prompt.multi_lines`）：每格一行整體等級與四個分項等級（風、雨、雪、霧；HD56 起**只有等級、沒有任何數值**，
    HD43 原本還給平均風、估算陣風、側風、6 小時雨量），不寫模式名（不出現 WeatherNext、WN3、Google 的新一代
    AI）；那段的說明與系統提示第 10 條都寫明「只能影響整體判斷、不能說是哪個模式說的；用到這段的句子 `src` 寫
    `multi`」。投票句照 `model.vote`
    （含 WN3 那票），規則說明多一句「另有一個模式也投一票」。WN3 不是一般的模式明細（`Model.ai=False`）
  - **程式檢查**（不只靠提示詞）：格式通過後先查名字（`parse.check_wn3_names`，在一般用字檢查之前）：四語任一語
    出現 `WeatherNext`／`Weather Next`／`WN3`（不分大小寫）或白話名（新一代 AI、next-generation AI）→ 違規。
    HD43 的數字檢查（`prompt.wn3_numbers`：那段獨有的整數）HD56 拿掉了：那段沒有數字可擋，而且整數比對擋不住
    小數（23.4）與和其他模式同整數的值；`parse.check_wn3` 只剩「沒給那段卻用 `multi`」（`bad_format`）
  - 違規（`parse.Wn3Leak`，代碼 `bad_wording`、標記 `wn3/name`；HD56 前還有 `wn3/number`）→ **同一段文字重生一次**；再違規 →
    **這個機場這一報拿掉那段重生**（`airport_text(..., wn3=False)`；這次 `src` 用 `multi` 是 `bad_format`）；第三次
    照一般的流程（還是違規就是 `bad_wording`、`detail` 尾巴 `wn3/…`）。重生同 HD17 的重試：算一次呼叫、要有剩餘
    預算；被丟掉那幾次的 token 數加進 `usage` 合計（費用照算）。沒有那段的機場（日韓、這一報沒有 WN3）照舊，名字
    違規直接 `bad_wording`、不重生
  - 紀錄：`sources.ai` 的 `wn3Retries`、`wn3Dropped` 只有次數；log 只印標記（`wn3/name`），不印違規的句子；
    戰績（`history/ai/`）照舊只存等級與格，**提示詞（含 WN3 等級）不存檔**。HD56：有那段的機場，任何錯誤的 log
    都只印代碼與 `trace()`（HD43 只擋內容錯誤），沒預期的例外只印類別
  - 誤判：名字檢查的 `WN 3` 要前後不是英數字才算
  - 成本：那段每個機場約 2,300 字（20 格；2026-10-28 用假資料量），約 1,800–2,300 token；HD56 只給等級之後約
    1,300 字（下面的估計是 HD43 的，現在約少四成）。每報最多 20 個機場、兩個
    模型 → Claude 約 4.6 萬 token × US$4／百萬 ≈ **US$0.18**、Gemini 約 4.6 萬 × US$2（促銷，12/1 起 4）≈
    **US$0.09**；一報合計約 US$0.27（一天 4 報約 US$1.1）。每次重生是整個機場再評一次（Claude 約 US$0.08、Gemini
    約 US$0.04）
- **模型參數**：Claude 用官方 `anthropic` SDK（Messages API），`max_tokens` 3000（HD6；HD5 是 1200）、
  `effort: "low"`；**不送 `temperature`**——Opus 5.5、5.6 不接受取樣參數（送了回 400），思考也關不掉、思考的
  token 算在 `max_tokens` 裡，所以用 `low` 留空間給四語短評；沒開 server-side fallback（換別的模型回答，
  戰績會記錯人）。Gemini 用 `google-genai` SDK（`vertexai=True`、`location` 用 `GOOGLE_CLOUD_LOCATION`、
  服務帳號憑證），`max_output_tokens` 3000、`temperature` 0.3、`response_mime_type: application/json`、
  `thinking_config` 的 `thinking_level: LOW`、`include_thoughts: false`（HD6）——Gemini 4 的思考關不掉、
  **送 `thinking_budget` 回 400**、不支援 `MINIMAL`，`LOW` 是能設的最低；思考的 token 也很可能算在
  `max_output_tokens` 裡
- **第一次實跑（2026-10-19T03:57Z）與 HD6 的修正**：`bad_format` Claude 9/20、Gemini 17/20。成功的 13 則
  en 短評長度 318–400 字（關島剛好 400）、中文 127–192 字——en 被 HD5 的 400 字上限擋下應是大宗，所以 en
  放寬到 800、中文 300；另外 `max_tokens` 加到 3000、Gemini 思考設最低，防思考吃掉輸出上限而被截斷。
  之後失敗的原因直接看戰績檔的 `detail`（見下面「對決戰績」）
- **Gemini 的 `http_429`**：`gemini-4-neon` 走 `global` endpoint 的 Standard PayGo，**沒有可以在 GCP
  申請提高的每專案每分鐘請求數配額**：吞吐量是**組織層級的用量級距（usage tier）**，依整個組織過去 30 天
  在 Vertex AI（Agent Platform）的花費自動調整（Tier 1：花費 10–250 美元，Pro／Argon 優先吞吐量
  500,000 TPM；Tier 2：250–2,000 美元，1,000,000 TPM；以上類推），超過的流量有空閒容量時照樣服務，
  忙的時候先被節流回 429——**429 不代表撞到固定配額**，是當下資源競爭。新專案花費很少，大概還在 Tier 1
  以下，所以 Gemini 降成 2 條並行、讓請求不要一次擠進去（HD12 升回 3 條再觀察）。Shawn 要做的：在 GCP 控制台
  「Vertex AI（Agent Platform）→ Dashboard」看組織目前的級距（要專案的 `roles/aiplatform.viewer` 與帳單帳戶的
  `roles/billing.viewer`）；要更多只能找 Google Cloud 業務談 Custom Tier，或改買 Priority PayGo／
  Provisioned Throughput——**以我們每天幾十到一兩百次的量都不值得**，先觀察 2 條並行後還有沒有 429。
  「IAM 與管理 → 配額與系統限制」裡 `aiplatform.googleapis.com` 的
  `global_generate_content_requests_per_minute_per_project_per_base_model` 這類配額，文件寫的是 Gemini Omni、
  Lyria 這些生成媒體模型用的，不是 Argon 文字生成。來源：
  [Standard PayGo](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/standard-paygo)、
  [Troubleshooting error code 429](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/deploy/error-code-429)、
  [Quotas and system limits](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/quotas)
- **用字規則與檢查**（HD6，產品負責人 2026-10-19 定案；規則寫在系統提示的「用字」那段，檢查在
  `ai/parse.py` 的 `check_wording`，詞表集中在 `ai/config.py`，之後要加詞只改那裡）：
  1. **不出現內部代號**：`p29Kt`、`p49Kt`、`EC`、`GFS`、`HRES`、`TAF`、`METAR`、`crosswindKt`、`gustKt`、
     `basis`、`agreement` 等欄位名或縮寫都不寫（`causes`、`basis`、`agreement`、`slots` 在 en 是常用字，例外，HD17），改成白話——「歐洲模式」「美國模式」、「陣風超過 49 節的機率
     56%」、「機場預報（TAF）」第一次可以括號附原名、之後只寫「機場預報」，「機場觀測」（METAR）同樣；
     側風、陣風、平均風直接用中文；數字照抄資料
  2. **四語照 Duado 的語系規則**：zh-TW 台灣用語；zh-HK 書面語加香港用語、不用粵語口語（颱風警報 →
     颱風警告，只有香港天文台的熱帶氣旋警告信號才寫「信號」；飯店 → 酒店、計程車 → 的士、公車 → 巴士…）；
     zh-CN 簡體加大陸用語（台风、侧风、阵风、机场预报、信号、节；機率 → 概率、資料 → 数据，HD7）；
     en 自然英文，時間寫 `10/19 12:00–13:00` 或 `12–13 h local`、不寫「時」；四語內容完全一樣，只換用語
  3. **不寫英文等級字**：不出現「高（high）」；中文「低／中／高」，英文 Low／Medium／High
  4. **叫法一致**：中文三語統一「停飛風險」（zh-CN「停飞风险」）；英文統一 disruption risk

  格式檢查通過後再檢查用字，不過就記 `error: "bad_wording"`（不採用、不重試，和其他錯誤一樣）：
  - 四語任一語出現內部代號（`config.FORBIDDEN_TOKENS`：`p29Kt`、`p49Kt`、`p37Kt`、`p10`、`p15`、`p25`、
    `HRES`、`GFS`、`EC`、`crosswindKt`、`gustKt`、`hresGustKt`、`basis`、`agreement`、`slots`、
    `latest.json`）；大小寫不分、整字比對（前後不能是英文字母、數字、底線，所以「EC陣風」抓得到、
    `ECMWF`、`TAFF` 不算）。**英文常用字例外**（HD17，`config.EN_PLAIN_WORDS`）：`causes`、`basis`、`agreement`、
    `slots` 在 en 不擋（"strong wind causes…"、"on the basis of"、"models are in agreement"、"afternoon slots"），
    中文三語照擋（中文短評裡出現這些英文字只會是抄欄位名）；其他代號四語都照擋。起因是 18:07Z 那報 4 個
    `bad_wording` 全是 `en/causes`（Claude RCYU、Gemini RCFN／RCTP／ROMY）——HD8 把 `causes` 當代號擋、整字
    比對又不分大小寫，英文寫 "causes" 當動詞就被擋，是檢查誤判、不是模型用字問題
  - `TAF`／`METAR` 可以在括號裡出現一次（「機場預報（TAF）」「airport forecast (TAF)」），沒括號或第二次以上算違規
  - 中文三語出現「（high）」「(medium)」這類英文等級字
  - zh-HK 出現粵語口語字：喺、嘅、咗、嚟、啱啱、唔、佢、冇、咁
  - zh-CN 有繁體常見字（颱 風 機 場 預 報 節 側 陣）；zh-TW、zh-HK 有簡體常見字（风 机 场 预 报 节 侧 阵）
  - zh-CN 用了台灣用語（HD7，`config.ZH_CN_TAIWAN_TERMS`：机率、资料；要寫「概率」「数据」）；zh-TW、zh-HK
    不受這條影響（本來就寫「機率」「資料」）
  - 中文三語裡有一語寫「停飛／停飞」、又有一語寫「航班取消」；en 寫 cancellation risk 或 suspension risk
  - en 有任何中日文字或全形字（Unicode `\u3000–\u30ff`、`\u3400–\u4dbf`、`\u4e00–\u9fff`、`\uff00–\uffef`）

  log 會寫是哪一語、哪個詞（例如 `zh-HK：粵語口語「喺」`、`en 含中日文字「時」`、`zh-CN 用了台灣用語：机率`）。第一次實跑抓到的四則
  （MZG 滿是代號、NRT 的 zh-HK 用了「喺、同、啱啱」、MMY 寫「高（high）」、TNN zh-CN「航班取消风险」
  zh-TW 卻是「停飛風險」）和 GUM 的 en「10/19 12–13 時」都在 `tests/test_ai.py` 當案例；HD6 後第二次實跑
  （04:39Z）Gemini 的 zh-CN「资料」「机率」（PGUM）也是（HD7）
- **金鑰**：見上面「怎麼跑」的四個環境變數；HongThai 專屬（各月上限 30 美元、不跟 Duado 共用），只放 Actions secrets
- **對決戰績**（`data` 分支 `history/ai/<YYYY-MM-DD>.json`，UTC 日期一天一檔；不進 Pages、不進 `latest.json`）：
  每報每個機場一筆，同一跑次同一機場新的覆蓋舊的（同 `cancellations` 的寫法），依 `run`、`airport` 排序。
  只存等級與格，不存短評全文（短評在 `history/<時間>.json` 裡）。11/18 拿來對 `history/cancellations/`
  回看規則、Claude、Gemini 誰事前比較準：

```json
{ "run": "2026-10-19T02:15:00Z", "airport": "RCKH", "selected": "level",
  "rule": { "maxLevel": "high", "firstFrom": "2026-10-23T00:00:00Z" },
  "claude": { "status": "ok", "level": "high", "model": "claude-opus-5-6", "seconds": 21.7 },
  "gemini": { "status": "ok", "level": "medium", "model": "gemini-4-neon", "seconds": 34.2 },
  "slots": [ { "from": "2026-10-19T00:00:00Z", "level": "low" } ] }
```

- `selected`：被選的原因 `"level"`／`"changed"`，沒被選（含 `run_cap`）是 `null`；`rule.maxLevel` 是 5 天內最高
  等級（全部 `unknown` 是 `null`）、`firstFrom` 是第一個達到那級的格；`slots` 是 20 格的 `from` 與 `level`
- `model`：真的送出的呼叫（成功、失敗）是哪個模型評的（HD69 起每筆都寫；以前只有換 `ALT_MODEL` 時寫，沒寫的照日期判斷，
  見上面「換模型」）
- `claude`／`gemini` 呼叫失敗時多一個 `detail`（HD6，不記短評內容；`latest.json` 不加）：
  `"<代碼>:<stop_reason>:<輸出 token 數>[:<標記>]"`，例如 `"bad_format:max_tokens:3000"`（被截斷）、
  `"bad_format:end_turn:1650:en_too_long"`、`"bad_wording:STOP:700+900:zh-HK/喺"`、`"http_429:-:-"`（沒拿到
  回應的欄位寫 `-`）。Claude 的 token 數是 `usage.output_tokens`（含思考）；Gemini 是
  `candidates_token_count`，有思考時寫成 `<回答>+<思考>`（`thoughts_token_count`）。標記是解析失敗的種類
  （`not_json`、`not_object`、`level`、`missing_<語>`、`<語>_too_long`；HD40 起 `no_sentences`、`<語>_sentence`、
  `<語>_no_src`、`<語>_src_unknown`、`sentence_count`、`src_mismatch`，HD40 前有 `no_comment`）或用字違規的
  `<語>/<詞>`。`daily_cap`、`run_cap`、`no_api_key`、`timeout`（預算到了沒送）沒呼叫，不寫 `detail`。
  log 也印同一串（`AI gemini RCKH 失敗：bad_wording: zh-HK：粵語口語「喺」［bad_wording:STOP:700+900:zh-HK/喺］`）
- `claude`／`gemini` 真的送出的呼叫（成功、失敗都算）多一個 `seconds`（HD12，`latest.json` 不加）：從送出到
  收到回應或出錯花幾秒，一位小數，例如 `{ "status": "ok", "level": "high", "seconds": 23.4 }`、
  `{ "status": "error", "level": null, "detail": "http_504:-:-", "seconds": 57.2 }`；`http_503`／`http_504` 重試過的
  是兩次合計（HD17）。`detail` 的標記之後可能接 `:retried` 或 `:slow`（HD17、HD23），最後可能再接 `:fallback`（HD23）。`skipped`、`run_cap`、
  `daily_cap`、`no_api_key`、`timeout`（預算到了沒送）沒送出，不寫 `seconds`；送出後預算先到、結果不採用的
  （記 `timeout`）也不寫
- `claude`／`gemini` 真的送出的呼叫多一個 `usage`（HD26，`latest.json` 不加；和 `seconds` 同時出現）：
  - Claude：`{"input": input_tokens, "output": output_tokens, "cacheRead": cache_read_input_tokens,
    "cacheWrite": cache_creation_input_tokens}`（`output` 含思考、`input` 不含快取讀寫）
  - Gemini：`{"input": prompt_token_count, "output": candidates_token_count, "thinking": thoughts_token_count,
    "cacheRead": cached_content_token_count}`（`input` 含快取命中的部分）
  - 失敗但有回應的（`bad_format`、`bad_wording`、`refusal`）也記；沒有回應（`timeout`、`http_504` 之類）是 `null`；
    回應裡缺的欄位寫 `null`、不寫 0。重試過的是第二次那次的

  ```json
  "claude": { "status": "ok", "level": "high", "seconds": 21.7,
              "usage": { "input": 9120, "output": 1840, "cacheRead": 2400, "cacheWrite": 0 } },
  "gemini": { "status": "ok", "level": "medium", "seconds": 18.3,
              "usage": { "input": 11800, "output": 880, "thinking": 1100, "cacheRead": null } }
  ```
- `claude`／`gemini` 因 HTTP、逾時、網路錯誤失敗時多一個 `message`（HD30，`latest.json` 不加；只在有錯誤時）：
  HD56 起是那次錯誤的代碼（之前是 API 回的錯誤訊息原文；見上面「AI 對決」的「錯誤訊息」）；重試過的是第二次的。
  內容錯誤（`bad_format`、`bad_wording`、`refusal`）沒有

  ```json
  "claude": { "status": "error", "level": null, "detail": "http_400:-:-", "seconds": 0.4, "usage": null,
              "message": "http_400" }
  ```

## 分享預覽圖

HD1（規格 Duado #374，預設值 Shawn 2026-10-19 拍板；HD39 換新品牌）：每報 build 跑完，用 Pillow 畫每個機場一張
**1200×630** 的 PNG，發布在

`https://duadoapp.github.io/hongthai/og/<iata 小寫>.png`（例如 <https://duadoapp.github.io/hongthai/og/tpe.png>）

Duado 用 Pages Function 轉送這張圖當分享預覽卡，`latest.json` 沒有加欄位。程式在 `src/hongthai/og.py`。

- 內容（HD39 起是 HongThai 網頁的品牌「風眼夜航」，Duado HW8：深夜藍底 `#0E1726`、文字 `#E8EEF6`，
  大圓角色塊，不用框線與陰影；色碼照 Duado `site/hongthai/theme.ts` 的 token，集中在 `og.COLORS`、
  `og.LEVEL_COLORS`，**改色時兩邊一起改**；不放地圖）：
  - 左上 IATA 大字（Space Grotesk Bold，160 px），其下機場名 zh-TW（Noto Sans TC Bold 56 px）與
    en（Space Grotesk Medium 36 px，`textSoft`）
  - 右上燈號：300×110、圓角 28 的色塊，裡面寫等級字（Noto Sans TC Bold；色弱只看深淺也分得出）。
    顏色：低 `#2F4263`（字 `textSoft`，外圈 2 px `lowEdge #5A6E8F` 內框，深底上才看得出邊）、
    中 `#F2B84B`、高 `#FF6B5A`、已確認 `#E8EEF6`（這三種字用底色 `night`）、資料不足 `#4F5864`
    （網頁的 none：`text` 不透明度 0.3 疊在底色上；字 `text`）
  - 色塊下一行小字；左下「更新 2026-10-19 02:15（當地時間）」（機場時區的 `generatedAt`，`textMuted`）；
    右下品牌：漩渦 LOGO（52 px，`eye #5CC8E8`）＋字標「HongThai」＋「風颱」（`textMuted`），下面
    「duado.app/hongthai」（`textMuted`）。LOGO 與字標照 Duado `site/hongthai/brand.ts`：漩渦是中心圓
    r=7 與兩條弧線（viewBox 48、線寬 3、圓頭）；字標用 brand.ts 的 Space Grotesk Bold 外框路徑
    （`WORDMARK_PATH`，貝茲曲線攤平成多邊形畫），高度是 LOGO 的 0.6 倍，和網頁一模一樣
  - 時間軸（HD4，網頁時間軸的縮小版）：機場名下方、更新時間上方，未來 5 天 20 格照 `slots` 的順序各一個
    小圓角色塊（高 28、圓角 8、間隔 6，寬度依可用空間算、最多 48；色塊裡不寫字），顏色和燈號同一套
    （`og.LEVEL_COLORS`，低一樣有內框；沒有等級當資料不足）。寬度和左側文字區對齊；三顆燈時左側太窄，
    改放到燈號下方整排橫跨（1200 − 2×64 以內）。每天第一格下方標當地日期 `M/D`（Space Grotesk 20 px，
    `textMuted`）：一格的日期以
    它的 `from` 換成機場當地時間為準，第一格一定標（就算不是當地那天的第一格），之後當地日期變了就標，
    最多 6 個；兩個標籤太近時後一個往右推、超出時間軸右邊就往左收。不標時刻
- 燈號是這個機場**未來 5 天（20 格）裡最高的等級**，小字寫第一個達到那個等級的格的當地日期時段：
  - 「最高：高　10/23 14–20 時」；結束在當地午夜寫「18–24 時」；跨午夜寫兩個日期「10/23 20 時–10/24 02 時」
    （UTC+8 的機場每天有一格這樣）
  - 那格有 `causes` 時後面接主因（HD8，`causes[0]`）：「最高：高　10/23 08–14 時・強風」，`wind` 強風、
    `rain` 大雨、`snow` 大雪、`fog` 濃霧（`og.CAUSE_TEXT`）；`causes` 是空的就不加
  - 全部低：「未來 5 天：低」
  - 有 `confirmed` 的格（視為高）：色塊「已確認」、小字「已確認停飛　<第一個已確認的格>」
  - 全部 `unknown`：色塊與小字都是「資料不足」；有的格 `unknown`、有的有等級時只看有等級的
- 三顆燈（HD5，`og.lights_for`）：機場的 `ai` 兩顆都是 `skipped` 或 `error` 時照舊一顆規則燈（不畫標籤）；
  任一顆 `ok` 時畫三顆，標籤「規則」「Claude」「Gemini」：規則燈同上（等級與小字），AI 燈畫模型的等級，
  短評不畫、小字留空；`error` 的那顆用資料不足色塊寫「資料不足」，`skipped` 的用低。色塊並排、寬度自動縮，
  時間軸移到燈號下方整排。**AI 兩顆都失敗（`error`）時仍是一顆規則燈**（例如 2026-10-19T03:57Z 那報的
  高雄，兩顆都 `bad_format`；同一報關島的 Claude 是 `ok`，就是三顆）
- PNG 用固定調色盤（品牌色＋反鋸齒的中間色，`og._palette`）＋`optimize=True`：每張約 13–17 KB，
  51 張約 0.7 MB；本機畫 51 張約 3.3 秒（HD39 用 Pages 上 2026-10-24T13:06Z 那份 `latest.json` 實測
  736 KB、3.3 秒；HD4 時 943 KB、3.5 秒；HD1 時 893 KB、3.2 秒）
- 在 `publish()` 之後、Pages 上傳之前畫（`build.draw_og`），寫到 `public/og/`；整次 build 失敗改發布上一份
  `latest.json` 時，也用那一份畫。畫圖失敗只 log、不讓 build 失敗；預算 60 秒（`BUDGET_S["og"]`）；
  `history/timing/` 多一行 `source: "og"`（`ok`、`seconds`、`bytes` 是全部圖的總大小）
- 字型（`assets/fonts/`，都是 SIL OFL 1.1，只放子集，各附 `OFL-*.txt`；HD39 起）：ASCII 與數字用
  **Space Grotesk**（只收 ASCII；IATA 大字用 Bold、其他 Medium），其他字用 **Noto Sans TC**（機場名與燈號字
  Bold、其他 Regular）。Pillow 不會自動補字，所以逐字分段、各段用自己的字型畫。來源、版本、子集大小見
  `assets/fonts/README.md`
- **加了機場或改了機場名之後要重做子集**：`python tools/make_font_subset.py`（下載完整字型到暫存目錄、
  取子集寫回 `assets/fonts/`）。沒重做的話 `tests/test_og.py` 的涵蓋檢查會紅

HD15（2026-10-20，Google WeatherNext 3；`schema` 維持 `1`，**只加值**；核准與條款確認前不用轉 Duado）：

- **`WN3_MODE=vote`（預設，HD43，2026-10-28；網頁是 Duado HW24）**：只加欄位、不改名——
  - 頂層 `models[]` 第 12 筆（接在 `cma` 後面）`{"id": "wn3", "name": {四語都是 "Google WeatherNext 3"},
    "voting": true, "votesOnlyHigh": false, "valuesHidden": true, "levelPublic": true}`；**`valuesHidden` 是新欄位**
    （只有這筆有）：網頁那列不顯示數字。**`levelPublic` 是 HD48 的新欄位**（網頁是 Duado HW26）：有它時那列畫每格
    它自己的高／中／低（`level`）；沒有這個欄位的舊資料（或 `WN3_PUBLIC_LEVEL=0`）照 HW24 不畫高低。
    `WN3_VOTING=0` 時 `voting: false`
  - 頂層 `runs.wn3`：這一報用的起報（ISO，WN3 這一報沒有資料是 `null`）
  - `slots[].model.models[]` 的 `wn3` 那筆**只有** `{"id": "wn3", "valuesHidden": true, "level": …}`：沒有任何數字、
    沒有 `run`、`levels`；`level`（HD48）是它自己的整體等級 `"low"`／`"medium"`／`"high"`，這格沒資料是 `null`
    （`WN3_PUBLIC_LEVEL=0` 時沒有這個鍵）。**日本、南韓的 27 個機場**（`region` 是 `okinawa`、`japan`、`japan-north`、`korea`）
    **沒有這筆**
  - `model.vote` 的票數照實算（含 WN3；日韓不含）；`model.level`、`level`、`causes`、`gap`、一致性只看綜合結果
  - 機場頁 `airports/<iata>.json` 的 `slots3h`、`slots6h` 同上
  - `sources.wn3`：`{"ok", "seconds", "mode": "vote", "run", "stored": "written"|"exists"|"previous",
    "attribution", "rain"}`，這一報有查（`written`）時再加 `via`、`bytes`、`estimateBytes`、`bytesProcessed`、
    `bytesBilled`（同下）；`previous`（最新一報還查不到、用私人 bucket 裡前一報的）時多 `latestError`（錯誤碼）。
    `rain`（HD49）：這一報的 WN3 有沒有雨量（`true`／`false`；`exists` 看 `points/` 裡有沒有），有查而且 Zarr 的雨量
    讀不到時多 `rainError`（只有錯誤碼：`zarr_no_rain`、`zarr_not_hourly`、`zarr_empty`、`rain_timeout`、`http_403`、
    例外類別名），風照用、雨不投。`history/timing/` 的 wn3 那行也多 `rain`、`rainError`。
    `attribution` 是 GDM 即時資料條款 Section 4(b) 的固定標註原文，前面加取得管道：
    `"Google WeatherNext 3 via Google BigQuery. © 2024-6 Google LLC, whose machine learning models were used to
    create the experimental data made available under the following licence terms
    https://storage.googleapis.com/weathernext-public/terms-of-use.pdf. This data is intended for experimental
    modelling only and is not intended, validated, or approved for real world use."`（`zarr` 時是 Google Cloud
    Storage）。失敗時 `ok: false`、`error`、`mode`（那一報沒有 WN3 的票）
  - 歷史快照（`history/<時間>.json`）就是 `latest.json`，一樣乾淨；原始回應不存
- **`WN3_MODE=private`（HD15b，2026-10-26）**：`latest.json` 唯一的變化是每報多 `sources.wn3`，**只有
  中繼資料**：`{"ok", "seconds", "mode": "private", "run", "stored": "written"|"exists"}`，這一報有查 BigQuery
  （`stored: "written"`）時再加 `via`、`bytes`、`estimateBytes`、`bytesProcessed`、`bytesBilled`（同下）；同一個
  起報已經在私人 bucket 裡是 `stored: "exists"`（沒查）。失敗時 `ok: false`、`error`（`no_credentials`、
  `http_403`、`gcs_http_403`、`bq_bytes_limit` 之類）、`mode`。**不放任何預報值或等級**；頂層 `models`、
  `runs`、每格 `models[]` 都沒有 `wn3`。`history/timing/` 的 wn3 那行多 `stored`（`vote` 也是）。HD15c 的
  `r2`、`r2Files`、`r2Bytes` HD43 拿掉了
- **`WN3_MODE=report-only`**：`latest.json` 唯一的變化是事件期間、5 天前那一報落在期間內的報多
  `sources.wn3`：`{"ok", "seconds", "mode": "report-only", "run", "via": "bigquery"|"zarr", "bytes",
  "estimateBytes", "bytesProcessed", "bytesBilled", "rain"}`，BigQuery 失敗退到 Zarr 時多 `bqError`、氣壓讀不到時
  多 `mslpError`、雨量讀不到時多 `rainError`（HD49）；失敗時 `ok: false`、`error`（核准前 `http_403`）、`mode`。頂層 `models`、`runs`、每格
  `models[]` 都**沒有** `wn3`
- ~~`WN3_MODE=observe`~~（**公開數值**）HD56 拿掉了：設了也退回 `vote`（印一行警告），`latest.json` 不會再有帶數值的
  `wn3` 那筆。`build.yml` 上傳 artifact 之前的獨立檢查（`tools/check_wn3_public.py`）：公開的檔（`public/` 與 `data`
  這次新增、修改的 JSON）裡 `id` 是 `wn3` 的每一筆只能有 `id`、`valuesHidden`、`level`（`level` 只能是等級或
  `null`），頂層 `models[]` 那筆只能有 `id`、`name`、`voting`、`votesOnlyHigh`、`valuesHidden`、`levelPublic`；多了
  就讓 build job 失敗、不上傳（錯誤只印檔名與鍵名）
- 大小：`vote` 每格多 33 bytes × 720 格 ≈ 多 24 KB；`report-only`、`private` 不變

#### WeatherNext 3 旁觀等級（R2，HD15c）——HD43 停用

HD15c（2026-10-28 定案）把只有等級的檔上傳 Cloudflare R2、由 Duado 的轉送程式依訪客國家轉給網頁；同一天
HD43 改成 WN3 投一票（上面 `vote`），**等級不再單獨公開**，R2 上傳（`wn3levels.py`）、`sources.wn3.r2*`、
`build.yml` 的 `R2_*` 都拿掉了。`R2_*` secrets 沒設過就不用管；設過的可以刪。

## 發布設定（產品負責人要做的）

1. **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**
2. **Settings → Secrets and variables → Actions → New repository secret**：名稱 `CWA_API_KEY`，
   值是中央氣象署開放資料平台的授權碼（<https://opendata.cwa.gov.tw> 免費註冊後在「取得授權碼」）
3. AI 對決（HD5）：同一頁再新增四個 secret——`ANTHROPIC_API_KEY`、`GOOGLE_SERVICE_ACCOUNT_JSON`（服務帳號
   金鑰 JSON 整份原文）、`GOOGLE_CLOUD_PROJECT`、`GOOGLE_CLOUD_LOCATION`（`global`）。2026-10-19 已放好
4. WeatherNext 3（HD15）用同一把服務帳號，**不加新的 secret**。核准後：
   - Google Cloud 主控台 → BigQuery → Analytics Hub 找 WeatherNext 3 的 listing、訂閱，在
     `GOOGLE_CLOUD_PROJECT` 那個專案建連結資料集、**資料集取名 `weathernext_3`**（或在
     **Settings → Secrets and variables → Actions → Variables** 設 `WN3_BQ_TABLE`＝完整的
     `專案.資料集.weathernext_3_0_0_0p1deg`）
   - 服務帳號在那個專案要有 BigQuery Job User（跑查詢）；讀 GCS 統計 Zarr 要 allowlist 有含這個服務帳號
   - 開關（Variables，不是 secret）：`WN3_MODE`（`vote`／`private`／`report-only`，沒設＝`vote`；HD56 拿掉的
     `observe` 設了也是 `vote`；
     **HD43 起要讓它沒設或設 `vote`**——之前設成 `private` 的要刪掉或改掉，不然不投票）、`WN3_VOTING`
     （`0` 只旁觀，沒設＝投票）
   - 隱形旁觀（HD15b）與投票（HD43，另存 `points/<起報>.json`）：私人 bucket **`<GOOGLE_CLOUD_PROJECT>-wn3-private`**（us-central1、公開存取封鎖），
     服務帳號在這個 bucket 要有 Storage Object Admin（查、寫、列、讀）；名字不同時設 Variable
     `WN3_PRIVATE_BUCKET`。BigQuery 預算提醒 US$5／月、每日查詢上限 100 GiB
5. TDX（HD32，事件保存的台灣機場航班；HD38 起 build 也用）：在 <https://tdx.transportdata.tw/> 註冊會員（基礎會員免費），
   【會員中心 > 資料服務 > API金鑰】取得 Client Id 與 Client Secret，新增兩個 secret：`TDX_CLIENT_ID`、
   `TDX_CLIENT_SECRET`。沒設時 `events` 與 `build` 只是跳過 TDX，其他照跑（`events.yml`、`build.yml` 都讀這兩個）
6. **Actions → build → Run workflow** 手動跑一次，然後開
   <https://duadoapp.github.io/hongthai/latest.json> 確認

之後每天 UTC 01:05、08:25、13:05、20:25（台北／香港 09:05、16:25、21:05、04:25）自動跑（下面「排程」）。

### build／publish 兩個 job（S1 L25，HD45）

`build.yml` 以前是一個 job 同時拿 AI 與來源的金鑰、可寫 repo 的 token、Pages 部署的 OIDC token——三樣都有用途，但相依套件被動手腳時
一次全拿到。HD45 起拆成兩個 job，頂層 `permissions` 只有 `contents: read`：

| job | secrets | token 權限 | 做什麼 |
| --- | --- | --- | --- |
| `build` | 來源與 AI 的全部（`CWA_API_KEY`、`ANTHROPIC_API_KEY`、`OPENAI_API_KEY`、`GOOGLE_*`、`TDX_*`） | `contents: read` | 裝套件、取出 `data` 分支（只讀）、跑 `python -m hongthai.build`，把結果包成兩個 artifact |
| `publish`（`needs: build`） | 沒有 | `contents: write`、`pages: write`、`id-token: write`，`environment: github-pages` | 下載 artifact → 推 `data` 分支 → 發布 Pages。**不裝 Python 套件、不執行這個 repo 的 Python 程式** |

兩個 job 之間只靠 artifact（都只留 **1 天**）：

- `data-changes`：`base`（build 取出 `data` 時的 commit，還沒有 `data` 分支時是空的）、`data.patch`（worktree 裡 `git add -A` 之後的
  `git diff --cached --binary`，新增、修改、刪除都在裡面）、`tree`（加完之後的樹）。publish 在 `base` 那個 commit 上套用 patch（同一棵樹，
  一定套得上）、核對樹和 `tree` 一樣，再照舊交給 `tools/push_data.sh`（commit、rebase 到遠端最新的 `data`、重試）——build 期間
  `events.yml`／`longrange.yml` 先推了 `data` 的情況和以前一樣靠 rebase（`.jsonl` 的 `merge=union` 也一樣）。用 patch 不用 bundle：
  `data` 是深度 1 取出的，bundle 要對方先有前一個 commit 而且掛在某個 ref 上才收；patch 是純文字、套用前後各有一道檢查
- `github-pages`：`public/` 整個目錄（`upload-pages-artifact` 在 build 上傳，publish 的 `deploy-pages` 直接用；只有 `public/latest.json`
  存在時才有）

**公開 repo 的 artifact 登入 GitHub 就能下載**，所以裡面只能有本來就要公開的檔：`data.patch` 就是接著要推上公開 `data` 分支的內容、
`github-pages` 就是接著要發布的網站。WeatherNext 3 未來時段的數值只在 build 的記憶體與私人 bucket（`wn3private.py` 直接走 GCS API、
不落地），寫進 `data/`、`public/` 之前已經藏掉（`build.hide_wn3`），所以不會進 artifact。**不要在 build job 加別的 `upload-artifact`
（例如除錯用的暫存檔）**。

其他行為照舊：這個時段出過就跳過時，publish 照跑（只推 `history/timing/` 那一行 skip）、Pages 那一步是灰的；`python -m hongthai.build`
失敗時改發布上一份、build job 標紅，publish 照樣推 `data` 與發布；`concurrency: build` 掛在整個 run，兩個 job 之間不會被另一次 build
插隊。artifact 的 `base`／`tree` 在 publish 先檢查格式（40 個十六進位字元）才用。`tests/test_workflow_build.py`（不連網）檢查這些界線，
並拿本機的 git repo 把打包與還原那兩段 shell 實際跑一遍。

還有的風險：build job 被動手腳時仍然可以決定「要發布什麼內容」（改 `latest.json`、往 `data` 分支塞檔），也拿得到 AI 與來源的金鑰；
拆開之後它拿不到的是可寫 repo 的 token（改不了 `main`、workflow、其他分支）與 Pages 的 OIDC token。`longrange.yml` 還沒拆
（它沒有任何 secret，只有可寫的 token）。

### events 的 collect／publish 兩個 job（HD51）

金鑰放在 **`sources` environment**（2026-12-06，R2 審查）：`build.yml` 的 `build` 與 `events.yml` 的 `collect` 都寫
`environment: sources`，這個 environment 在 **Settings → Environments** 設成只准 `main` 分支用——手動觸發時選別的分支，
有金鑰的 job 會被擋下。金鑰（`ANTHROPIC_API_KEY`、`CWA_API_KEY`、`GOOGLE_SERVICE_ACCOUNT_JSON`、`TDX_CLIENT_ID`、
`TDX_CLIENT_SECRET`）填在 environment 裡、repo 層級的同名金鑰刪掉；`GOOGLE_CLOUD_PROJECT`、`GOOGLE_CLOUD_LOCATION`
不是金鑰，留在 repo 層級。environment 裡沒有的名稱會照舊讀 repo 層級的。

`events.yml`（每小時）比照上面拆開，頂層 `permissions` 只有 `contents: read`：

| job | secrets | token 權限 | 做什麼 |
| --- | --- | --- | --- |
| `collect` | `GOOGLE_SERVICE_ACCOUNT_JSON`、`GOOGLE_CLOUD_PROJECT`、`CWA_API_KEY`、`TDX_*` | `contents: read` | 裝套件、取出 `data` 分支（只讀）、跑每小時那支與勾選的 backfill，最後把 `data` worktree 的變更包成 artifact |
| `publish`（`needs: collect`） | 沒有 | `contents: write` | 下載 artifact → 套 patch、核對樹 → `tools/push_data.sh events`。**不裝 Python 套件、不執行這個 repo 的 Python 程式** |

- artifact 只有一個 `data-changes`（`base`、`tree`、`data.patch`，和 build 的同一種包法，留 **1 天**）。現在不在事件期間，一天只有 00Z 那次
  有變更（WeatherNext 3 搬家，2026-11-08～13 實測每次 4 個檔、patch 約 1.4 MB）；事件期間每小時多 METAR、颱風現報與航班紀錄
  （估計幾十到幾百 KB），手動 backfill 視補了多少
- **沒有變更就不包、publish 不起來**（期間外 `hourly` 印一行就結束、或這個小時沒有新資料）：「包 data 分支的變更」印「沒有新檔案」，
  「上傳 data 變更」與整個 publish job 是灰的，run 綠。以前是 `push_data.sh` 印「沒有新檔案」不推
- 以前就是一次 run 最後推一次（一個 commit `events: <UTC 時間>`，每小時那支和勾選的 backfill 的變更都在裡面），現在也是；
  時間是 publish 推的時候，比以前晚十幾秒
- collect 有步驟失敗：不包、publish 不起來、run 紅（以前失敗之後的「推 data 分支」也不會跑）。publish 推失敗：run 紅，這個小時的
  資料下個小時再存（METAR、航班紀錄去重，颱風現報存當時最新的）
- `concurrency: events`（不取消進行中的）掛在整個 run；手動 backfill 的 `timeout-minutes: 90` 在 collect，publish 另外 10 分鐘
- artifact 登入 GitHub 就能下載，裡面只有接著要推上公開 `data` 分支的內容：WeatherNext 3 只有起報超過 121 小時的報（`wn3-archive`）
  與補抓時有效時間已過 1 小時的格（`backfill-tracks`，`clippedAt`）會寫進 `data/`；補抓下載的暫存檔在系統暫存目錄
  （`tempfile.TemporaryDirectory`，不在 `data/`、也不在 artifact 的路徑），跑完就刪。**不要在 collect job 加別的 `upload-artifact`**
- `tests/test_workflow_events.py`（不連網）檢查這些界線、手動輸入與各步驟的 `if:`，並拿本機的 git repo 把打包與還原實際跑一遍

### 排程（HD25）

GitHub 自己的排程延遲太嚴重（2026-10-20～21 實測：build 13:05Z 那報 17:53Z 才觸發、20:25Z 那報 23:14Z；`events`
的整點 cron 18 小時只自動跑了 4 次），所以改成：

- **主鬧鐘：Cloudflare 排程 Worker**（`cloudflare/trigger/`，`hongthai-trigger`）。三條 Cron Triggers（UTC）：
  `5 1,13 * * *`、`25 8,20 * * *` → `build.yml`；`7 * * * *` → `events.yml`。用 GitHub REST API
  `POST /repos/Duadoapp/hongthai/actions/workflows/<檔名>/dispatches`（`ref: main`、`inputs: {trigger: "cloudflare"}`）
  觸發；失敗（非 204）在 Worker 日誌記狀態碼與回應前 300 字、隔 30 秒重試一次。token 是只授權這個 repo、只有
  Actions: Read and write 的 fine-grained PAT，放 Worker 的 secret，不進 repo。部署、換 token、看日誌、暫停見
  [`docs/cloudflare-trigger.md`](cloudflare-trigger.md)
- **備援：GitHub 自己的 cron**（`build.yml`、`events.yml` 的 `schedule` 照舊，不刪）
- **跳過規則**（只有 build）：`--trigger` 是 `schedule`（GitHub 排程）或 `cloudflare` 時，`build.py` 開頭（下載
  任何模式之前）算出這個時段的排定時間（四個時間裡 ≤ 開始時間的最近一個），`data` 分支的 `latest.json` 的
  `generatedAt` ≥ 排定時間就跳過：印一行「這個時段 HH:MMZ 已經在 <generatedAt> 出過，跳過」，不產生、不發布
  Pages，`history/timing/` 只記一行 `source: "skip"`（推 `data` 分支的只有這一行），workflow 成功結束。
  `concurrency: build` 不取消，兩邊同時觸發時第二個排隊，進來時第一個已經推上 `data` → 跳過。
  **手動按的（`manual`，Run workflow 的預設）一律照跑**；讀不到上一份 `latest.json` 時也照跑
- `events` 不跳過（多跑一次只是去重）；`trigger` 只印在 log
- `longrange`（HD42，遠期關注）每天一次 11:47Z，**只用 GitHub 自己的 cron**（不經 Worker、不跳過；晚到只是
  晚一次 build 才發布到 Pages，見上面「遠期關注」）
- `history/timing/` 每報第一行（`start`）多 `trigger`、`slot`（排定時間，手動是 null）、`startedAt`（job 開始，
  含排隊時間）、`delayMinutes`，看 Worker 準不準；`latest.json` 沒有這些欄位

## 資料來源與授權

| 來源 | 內容 | 授權 |
| --- | --- | --- |
| [ECMWF 開放資料](https://www.ecmwf.int/en/forecasts/datasets/open-data)（經 AWS／Google 鏡像） | HRES 10 米陣風（`10fg`／`10fg3`）與 10 米風（`10u`／`10v`）、系集陣風機率（`10fgg10`／`10fgg15`／`10fgg25`；HD42 的遠期關注另抓 `10fgg15`／`10fgg25` 到 360 小時，只進 `longrange.json`）；HD8 起 HRES 總降水 `tp`、降水型態 `ptype`、2 米溫度 `2t`，系集 24 小時雨量機率 `tpg25`／`tpg50` | CC BY 4.0，© ECMWF |
| NOAA GFS（[AWS 開放資料鏡像 `noaa-gfs-bdp-pds`](https://registry.opendata.aws/noaa-gfs-bdp-pds/)，[NOMADS](https://nomads.ncep.noaa.gov/) 備援） | 地面陣風 `GUST`、10 米風 `UGRD`／`VGRD`；HD8 起 6 小時降水 `APCP`、類別降水 `CRAIN`／`CFRZR`／`CICEP`／`CSNOW`、地面能見度 `VIS` | 美國政府公有領域 |
| NOAA GEFS（[AWS 開放資料 `noaa-gefs-pds`](https://registry.opendata.aws/noaa-gefs/)；HD42 遠期關注，**只進 `longrange.json`**） | 美國系集 31 個成員（`gec00`、`gep01`…`gep30`）0.5° 的地面陣風 `GUST`（`pgrb2bp5`），第 6–15 天每 6 小時；b 檔沒有陣風時改用 `pgrb2ap5` 的 10 米風 `UGRD`／`VGRD` | 美國政府公有領域（NOAA） |
| [ECMWF AIFS Single](https://www.ecmwf.int/en/forecasts/datasets/open-data)（ECMWF 開放資料，經 AWS／Google 鏡像；HD14） | AI 模式的 10 米風 `10u`／`10v`、總降水 `tp`、降雪 `sf`、2 米溫度 `2t`（每 6 小時） | CC BY 4.0，© ECMWF |
| NOAA AIGFS（[AWS 開放資料 `noaa-nws-graphcastgfs-pds`](https://registry.opendata.aws/noaa-nws-graphcastgfs-pds/)；HD14） | AI 模式的 10 米風 `UGRD`／`VGRD`、6 小時降水 `APCP`、2 米溫度 `TMP` | 美國政府公有領域 |
| [Open-Meteo](https://open-meteo.com/)（[預報 API](https://open-meteo.com/en/docs) `models=icon_global,jma_gsm`、[系集 API](https://open-meteo.com/en/docs/ensemble-api) `models=google_weathernext2_ensemble`；HD16） | DWD ICON global 與 JMA GSM 的逐時 10 米風、風向、陣風（ICON）、雨量、降雪、天氣碼；Google WeatherNext 2 系集 64 個成員的 10 米風（6 小時一點；HD42 起每天另抓一次第 6–15 天，只進 `longrange.json`） | **CC BY 4.0**（Open-Meteo 的資料授權；原始模式 © DWD、JMA、Google）。**免費版只限非商業**、每日 10,000／每月 300,000 次（加權）：**一旦 HongThai 或 Duado 收費、訂閱或放廣告，必須改買 Open-Meteo 商業方案或拿掉這三個模式**。（贊助，2026-10-21 Shawn 定案）照 [Open-Meteo 條款](https://open-meteo.com/en/terms)，自願捐款（tip jar）屬於非商業：網頁頁尾連到 duado.app/support（Ko-fi，只收單次自由贊助）。**之後不能開 Ko-fi 的 Memberships 或月費、不能放廣告或贊助商 logo**，否則要改買 Open-Meteo 商業方案或拿掉這三個模式。網頁與資料來源標「Open-Meteo（CC BY 4.0）・DWD ICON・JMA・Google WeatherNext 2」。Google 對即時 WeatherNext 資料另有實驗條款，Open-Meteo 的授權來源查不到（上面「已知的保守假設」） |
| [DWD 開放資料](https://opendata.dwd.de/weather/nwp/v1/m/icon/)（HD64，**只在 `OPENMETEO_MODE=direct` 時用**，預設沒有開） | ICON global 原生網格的 `VMAX_10M`、`U_10M`、`V_10M`、`TOT_PREC`、`SNOW_GSP`、`SNOW_CON`、`WW` 與座標 `CLAT`、`CLON` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，出處寫「Deutscher Wetterdienst (DWD)」（`sources.icon.attribution`） |
| [Open-Meteo](https://open-meteo.com/) [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api)（HD33a，**只存進 `data` 分支給驗證報告比，不進 `latest.json`**） | UK Met Office Global 10 km（`ukmo_global_deterministic_10km`）、ECCC GEM Global（`gem_global`；文件現在寫 `cmc_gem_gdps`，實測是同一份資料的別名）、Météo-France ARPEGE World（`meteofrance_arpege_world`）、CMA GRAPES Global（`cma_grapes_global`）提前 0–5 天的逐時 10 米風、風向、陣風、雨量 | Open-Meteo（CC BY 4.0）・UK Met Office・ECCC GEM・Météo-France ARPEGE・CMA GRAPES。Open-Meteo [授權頁](https://open-meteo.com/en/licence)列的原始資料條款：UK Met Office **[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.en)**（Open-Meteo UKMO 頁：衍生產品要用相同或相容的授權再散布，所以 `backfill/openmeteo-ukmo.jsonl` 與用到 UKMO 數字的報告標 CC BY-SA 4.0）、加拿大 CMC（[ECCC 開放資料授權](https://eccc-msc.github.io/open-data/licence/readme_en/)）、Météo-France（[開放資料授權](https://donneespubliques.meteofrance.fr/?fond=dossier&id_dossier=1)）、中國氣象局 CMA（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。免費版只限非商業，條件同上一列 Open-Meteo |
| [Open-Meteo](https://open-meteo.com/)（預報 API 同上一列的請求，HD33b 加 `cmc_gem_gdps`、`meteofrance_arpege_world`、`cma_grapes_global`） | 三個旁觀模式（不投票）的逐時 10 米風、風向、陣風、雨量、降雪、天氣碼 | Open-Meteo 的 [授權頁](https://open-meteo.com/en/licence) 逐一列原始資料的條款：Canadian Meteorological Centre（ECCC 開放資料授權）；Météo-France（Météo-France 公共資料授權）；China Meteorological Administration（CC BY 4.0）。非商業條款同上一列。網頁與資料來源標「Open-Meteo（CC BY 4.0）・ECCC・Météo-France・CMA」。**UK Met Office 不進 `latest.json`**：Open-Meteo 的 UKMO 資料是 **CC BY-SA 4.0**（UKMO 文件頁：衍生產品要用相同或相容的授權再發布），放進來整份 `latest.json` 與網頁都要跟著 ShareAlike；2026-10-25 Shawn 定案只用在 HD33a 的 29W 報告比對 |
| [Google WeatherNext 3](https://developers.google.com/weathernext)（BigQuery `weathernext_3_0_0_0p1deg`，備援 GCS `gs://weathernext3_statistics_spatial/`；HD15，要 allowlist） | 64 成員統計（p50、平均、p90）的逐時 10 米風、平均 u／v、1 小時雨量、2 米溫度；平均海平面氣壓（颱風路徑） | **有效時間在 1 小時以前：CC BY 4.0**（© Google LLC）；**1 小時內或未來：[GDM Real-Time Weather Forecasting Experimental Data Terms of Use](https://storage.googleapis.com/weathernext-public/terms-of-use.pdf)**——不能公開未修改的數字、日本是限制國家（下面「WeatherNext 3 的條款」）。所以預設 `vote`（HD43；HD15b 的 `private` 也可以切）：即時的數值只放私人 bucket，公開的只有每格的整體等級（HD48）、有效時間過了 1 小時的部分（補抓）與起報超過 121 小時的報（`history/wn3/`），後兩者標 CC BY 4.0。會公開數值的 `observe` HD56 拿掉了，上傳 artifact 前另有獨立檢查（`tools/check_wn3_public.py`） |
| [AviationWeather.gov Data API](https://aviationweather.gov/data/api/) | TAF、METAR | 美國政府公有領域 |
| [OurAirports](https://ourairports.com/data/)（`airports.csv`、`runways.csv`） | 新增 68 個機場（H9 的 36 個、HD3 的 10 個、HD52 的 12 個、HD53 的 10 個）的座標與跑道真北方位、ICAO／IATA 核對 | 公有領域（Unlicense） |
| [OpenStreetMap](https://www.openstreetmap.org/way/114511749)（跑道 way 114511749 的兩端座標，HD3；HD53 加 way 183942900、395921775） | 石垣、長白山、煙台跑道真北方位（用座標算出的一個數字） | © OpenStreetMap contributors，[ODbL](https://www.openstreetmap.org/copyright) |
| [美國國家氣象局 api.weather.gov](https://www.weather.gov/documentation/services-web-api)（`/alerts/active?zone=GUZ001`，HD3） | 關島的颱風／熱帶風暴警報與守視（NWS 關島分處 Tiyan 發布） | 美國政府公有領域 |
| [日本氣象廳防災資訊](https://www.jma.go.jp/bosai/warning/)（JMA 網頁用的 JSON `bosai/warning/data/r8/<office>.json`、`bosai/common/const/area.json`，**非正式介面**；HD9） | 日本與沖繩 11 個機場所在市町村的大雪警報、大雪特別警報、暴風雪警報 | [氣象廳網站利用規約](https://www.jma.go.jp/jma/kishou/info/coment.html)：公共データ利用規約（第 1.0 版，PDL 1.0），註明出處「出典：気象庁ホームページ」即可使用與再發布 |
| [WMO 惡劣天氣資訊中心 SWIC](https://severeweather.wmo.int/)（香港天文台代 WMO 經營；網頁用的 `json/wmo_all.json` 與 `v2/cap-alerts/<url>` 的 CAP 原文，**非正式介面**；HD29） | 中國氣象局（各級氣象台）、韓國氣象廳、菲律賓 PAGASA 的 CAP 警報（中國大陸 24 個（HD53 起）、韓國 6 個（HD52 起）、菲律賓 3 個機場） | [SWIC 使用須知](https://severeweather.wmo.int/note.html)：「The information is free for re-use by media or other websites. When doing so, it should be indicated that they are issued by the respective Tropical Cyclone RSMCs, TCWCs or NMHSs.」——可再使用，要註明由相應機關發布：**中國氣象局**（China Meteorological Administration，CAP 的發布台，例如溫州市氣象台）、**韓國氣象廳**（Korea Meteorological Administration）、**菲律賓大氣地球物理天文管理局 PAGASA**（Philippine Atmospheric, Geophysical and Astronomical Services Administration）；`warnings[].text` 結尾都標「經 WMO SWIC」。同一頁也寫：「If no warning is found on land on the SWIC map, it may be due to other reasons apart from no warning is in effect for that area.」——**SWIC 沒有不代表官方沒發**（警報沒有 CAP 格式或 feed 抓不到），網頁要寫清楚 |
| [香港天文台開放數據](https://www.hko.gov.hk/en/weatherAPI/doc/files/HKO_Open_Data_API_Documentation.pdf)（data.gov.hk） | 天氣警告摘要（熱帶氣旋信號；HD8 起加暴雨警告信號 `WRAIN`、雷暴警告 `WTS`，同一個請求） | [data.gov.hk 使用條款](https://data.gov.hk/tc/terms-and-conditions) |
| [中央氣象署開放資料平台](https://opendata.cwa.gov.tw/)（`W-C0034-001` 颱風警報；HD8 起加 `W-C0033-001` 天氣特報；HD13 起加 `O-A0003-001` 氣象觀測站-10分鐘綜觀氣象資料） | 海上／陸上颱風警報與警戒區（台灣十個機場）；各縣市目前的天氣特報（只用大豪雨、超大豪雨、濃霧）；金門 467110、馬祖 467990 局屬站的能見度、天氣、風（當這兩個機場的 METAR） | [政府資料開放授權條款](https://data.gov.tw/license) |
| [中央氣象署開放資料平台](https://opendata.cwa.gov.tw/)（`W-C0034-005` 颱風消息與警報-熱帶氣旋路徑；HD34） | 颱風地圖 `typhoons.json`：進過台灣附近（北緯 18–30、東經 112–130）的熱帶氣旋整個生命期的過去路徑、目前位置、預報點、70% 機率圈、七級與十級風暴風半徑。**只轉載、不計算**（不平滑、不內插、不延伸）；HD41 起另依七級與十級風暴風半徑**推算**機場的進入／離開時間（`entries`，標明「依中央氣象署官方暴風圈預報推算」，不是氣象署發布） | [政府資料開放授權條款](https://data.gov.tw/license)：出處標「資料來源：中央氣象署」並連到[颱風消息頁](https://www.cwa.gov.tw/V8/C/P/Typhoon/TY_NEWS.html)（`typhoons.json` 的 `url`） |
| [日本氣象廳（WMO 西北太平洋區域專責氣象中心）颱風資訊](https://www.jma.go.jp/bosai/map.html#contents=typhoon)（JMA 網頁用的 JSON `bosai/typhoon/data/targetTc.json`、`<代號>/specifications.json`、`<代號>/forecast.json`，**非正式介面**；HD34） | 颱風地圖 `typhoons.json`：從沒進過台灣附近的熱帶氣旋（境外）的過去路徑、目前位置、預報點、予報円、暴風警戒域、強風域、暴風域。**只轉載、不計算**；只把 JSON 改成 `typhoons.json` 的格式，數值與單位照原文；HD41 起另依暴風警戒域、暴風域、強風域**推算**機場的進入／離開時間（`entries`，加註「非日本氣象廳發布」，屬「加工」） | [氣象廳網站利用規約](https://www.jma.go.jp/jma/kishou/info/coment.html)（公共データ利用規約第 1.0 版）：要寫出處，編輯、加工過的要另外註明，例如「出典：気象庁ホームページ（https://www.jma.go.jp/bosai/map.html#contents=typhoon）」＋「気象庁「台風情報」を加工して作成」；不能寫成像是氣象廳自己做的。同頁提醒《氣象業務法》第 17 條（預報業務許可）：轉載氣象廳發布的路徑與暴風圈，不另外做預報 |
| [澳門地球物理氣象局 XML](https://xml.smg.gov.mo/)（`c_typhoon.xml`／`e_typhoon.xml`；data.gov.mo 資料集[「熱帶氣旋信號」](https://data.gov.mo/Detail?id=15044781-1752-4f98-b87e-508208d70408)） | 熱帶氣旋信號 | [澳門政府數據開放平台使用條款](https://data.gov.mo/)：免費使用與再發布，須註明「澳門特別行政區政府數據開放平台」與取得日期 |
| [香港機管局航班資訊](https://data.gov.hk/tc-data/dataset/aahk-team1-flight-info)（data.gov.hk） | 算每 6 小時格的取消／延誤統計（不存原始資料） | data.gov.hk 使用條款 |
| [桃園國際機場即時航班](https://data.gov.tw/dataset/26194)（data.gov.tw） | 算每 6 小時格的取消／延誤統計（不存原始資料） | 政府資料開放授權條款 |
| 松山機場即時航班（data.gov.tw [37242](https://data.gov.tw/dataset/37242)／[37248](https://data.gov.tw/dataset/37248)／[37317](https://data.gov.tw/dataset/37317)／[37319](https://data.gov.tw/dataset/37319)） | 算每 6 小時格的取消／延誤統計（不存原始資料） | 政府資料開放授權條款 |
| 高雄機場即時航班（data.gov.tw [33656](https://data.gov.tw/dataset/33656)／[33655](https://data.gov.tw/dataset/33655)／[33651](https://data.gov.tw/dataset/33651)／[33649](https://data.gov.tw/dataset/33649)） | 算每 6 小時格的取消／延誤統計（不存原始資料） | 政府資料開放授權條款 |
| [TDX 運輸資料流通服務平臺](https://tdx.transportdata.tw/)（交通部；基礎服務「公共運輸-航空」v2 `Air/FIDS/Airport`；HD32） | 台灣十個機場的逐班航班狀態，存事件保存的 `flights/`（`source: "tdx"`，不存原始回應）；HD38 起台中、台南、花蓮、台東、澎湖、金門、馬祖南竿的每 6 小時取消／延誤數進 `latest.json`（`slots[].flights`，`source: "tdx"`） | 政府資料開放授權條款（平臺[資料授權利用條款](https://tdx.transportdata.tw/term)）：公開發行或展示時須標示資料來源為「交通部運輸資料流通服務平臺」或其資料來源單位（例如「資料來源：交通部運輸資料流通服務平臺（TDX）」） |
| 澳門民航局航班資訊（data.gov.mo [離港（英文）](https://data.gov.mo/Detail?id=f910cf2e-5e30-45c3-9e62-3eb6bf912db3)／[抵港（英文）](https://data.gov.mo/Detail?id=44b62bd1-6c84-421f-b571-52ab184c7df3)） | 算每 6 小時格的取消／延誤統計（不存原始資料） | 澳門政府數據開放平台使用條款 |
| [Space Grotesk](https://github.com/floriankarsten/space-grotesk)（Google Fonts，wght 500／700 靜態檔的子集；HD39） | 分享預覽圖的英文與數字；字標「HongThai」的外框（Duado `brand.ts`） | [SIL OFL 1.1](../assets/fonts/OFL-SpaceGrotesk.txt) |
| [Noto Sans TC](https://fonts.google.com/noto/specimen/Noto+Sans+TC)（Google Fonts，wght 400／700 靜態檔的子集；HD1 備援，HD39 起是中文主字型） | 分享預覽圖的中文字 | [SIL OFL 1.1](../assets/fonts/OFL-NotoSansTC.txt) |

HD8 新參數（2026-10-19 查 ECMWF 18Z oper／12Z enfo ep 的 index 與 GFS 00Z 的 `.idx`，實測下載量）：
- ECMWF HRES：`tp`、`ptype`、`2t` 和 `10u`／`10v` 同一個請求、只抓 6 小時整的步長（多抓第一格的開始步長來算
  6 小時雨量）；每個步長約 0.9、0.95、0.66 MB。HRES 的 index **沒有能見度**（`vis`），所以 EC 不算霧。
  `ptype` 代碼照 [ECMWF 參數 260015](https://codes.ecmwf.int/grib/param-db/260015)。系集 `tpg25`／`tpg50`
  每個窗約 0.07–0.15 MB。實測（AWS 鏡像，06:20Z）：陣風 52.7 MB／17 秒、風＋降水 85.6 MB／91 秒
  （H10 時只有風 29.6 MB）、系集 12.8 MB／42 秒，**共 151.0 MB、165.6 秒**（H10 時約 92 MB；預算 300 秒）
- GFS：`.idx` 裡 `APCP:surface` 有兩筆（`<fh−6>-<fh> hour acc` 那桶與從起報累積的），類別降水有瞬時與
  `ave` 兩種，所以要比對時效字串（`gfs.IDX_FIELDS`／`IDX_OPTIONAL`）；f000 沒有 `APCP`。每個步長多約
  1.24 MB，實測（AWS，00Z）**73.8 MB、53.8 秒**（H10 時約 50 MB；預算 180 秒）。這幾筆找不到時只 log、
  陣風照抓
- 氣象署天氣特報用 `W-C0033-001`（各縣市目前的特報，用 `cwaAreas` 比縣市名），不用 `W-C0033-002`（每則特報
  的影響區域，名稱是另一套）；沒有授權碼沒辦法實抓，格式照平台文件寫、原始回應存
  `history/raw/<日期>/<時間>-cwa-hazards.json`，第一次實跑後要對一次（2026-10-19 06:56Z 第一報對過，格式相符）
- 局屬站觀測（HD13）用 `O-A0003-001`「氣象觀測站-10分鐘綜觀氣象資料」（舊名「現在天氣觀測報告」），參數
  `StationId=467110,467990`；欄位照 [平台 API 文件](https://opendata.cwa.gov.tw/apidoc/v1)（swagger 的
  `WeatherElement` 列舉：`Weather`、`VisibilityDescription`、`WindDirection`、`WindSpeed`、`GustInfo`…）與
  [資料標準說明文件 V1.05](https://opendata.cwa.gov.tw/opendatadoc/Observation/O-A0003-001.pdf)（路徑
  `//Station/WeatherElement/...`、缺測 `-99`／`X`、風向不定 `990`、天氣描述附表 2）寫。沒有授權碼沒辦法實抓，
  原始回應存 `history/raw/<日期>/<時間>-cwa-obs.json`，合併後第一報要對一次

HD14 新模式（2026-10-20 實測，細節在 `src/hongthai/sources/aifs.py`、`aigfs.py` 開頭）：
- AIFS Single：`ecmwf-opendata` 的 `Client(model="aifs-single")`，`stream="oper"`、`type="fc"`、0.25°；
  一天 4 報、每 6 小時一個步長；`tp`／`sf` 從起報累積、**單位是 mm（kg m⁻²），不是 HRES 的 m**。沒有陣風、
  降水型態、能見度。AWS 鏡像 `ecmwf-forecasts` 有 `aifs-single/` 路徑，鏡像順序同 HRES。21 個步長加第一格
  的開始步長 66 MB，從 ECMWF 入口 55 秒（AWS 當時連 `.index` 都回 503 Slow Down）
- AIGFS：`aigfs.<YYYYMMDD>/<HH>/model/atmos/grib2/aigfs.t<HH>z.sfc.f<FFF>.grib2`（地面檔，約 8 MB；旁邊有
  `.idx`，另有約 70 MB 的氣壓層檔 `pres` 不用）；一天 4 報、每 6 小時到 384 小時，起報後約 7.5 小時出齊。
  用 `.idx` 的 byte 範圍只抓 `UGRD`／`VGRD:10 m`、`TMP:2 m`、`APCP` 一筆（有「前 6 小時」那桶就用它，沒有
  就用從起報累積的那筆相減），每個步長 3 個 `Range` 請求、約 2.4 MB，21 個步長 51 MB、38 秒。NOMADS
  `/pub/data/nccf/com/aigfs/prod/` 有同樣的檔，但沒有 `filter_aigfs` 裁區 CGI，**不做備援**（AWS 失敗就沿用）

HD16 Open-Meteo（2026-10-20 11:17Z 實抓，細節在 `src/hongthai/sources/openmeteo.py` 開頭）：
- 兩個請求、各一次帶 51 個機場的座標：預報 `api.open-meteo.com/v1/forecast?models=icon_global,jma_gsm&hourly=
  wind_speed_10m,wind_direction_10m,wind_gusts_10m,precipitation,snowfall,visibility,weather_code&forecast_days=6
  &wind_speed_unit=kn&timezone=UTC` 632,290 bytes、1.0 秒；系集 `ensemble-api.open-meteo.com/v1/ensemble?models=
  google_weathernext2_ensemble&hourly=wind_speed_10m&forecast_days=6&temporal_resolution=native
  &wind_speed_unit=kn&timezone=UTC`：實抓時照提示詞多帶 `wind_direction_10m,precipitation`，1,635,607 bytes、
  1.2 秒；只要風速約 561 KB。**系集只要風速**：WN2 只投風的高、不算側風、不投雨，而且 3 個變數會超過每分鐘上限
- **加權呼叫次數**（文件 API 頁「equivalent to N calls」的公式：`max(1, 變數數 × 模式數（系集是成員數）÷ 10 ×
  max(1, 天數 ÷ 14)) × 座標數`）：預報 1.4 × 51 ＝ 71.4、系集 6.4 × 51 ＝ 326.4，**一報 397.8、一天 4 報約
  1,591**（每月約 4.9 萬）。免費版上限是**每分鐘 600**、每小時 5,000、每日 10,000、每月 300,000（使用條款）：
  照提示詞抓系集 3 個變數是 19.2 × 51 ＝ 979.2，一個請求就超過每分鐘 600，所以只抓風速。沒超過提示詞的
  每日 5,000，WeatherNext 2 也是 51 個機場全抓
- JMA GSM 沒有陣風（`wind_gusts_10m_jma_gsm` 全是 `null`、單位 `undefined`）→ 估算；ICON global、JMA GSM 都沒有
  能見度。系集的成員 0 是不帶後綴的 `wind_speed_10m`，其他 `_member01`…`_member63`
- HD33b 的三個旁觀模式（2026-10-25 00:08Z 開發機實抓，51 個機場、和 build 同一個請求；細節在
  `openmeteo.py` 開頭）：預報 1,403,007 bytes、系集 555,903 bytes，資料＋metadata 共 3.9 秒。三個都有陣風、
  雨量、降雪、天氣碼；**CMA 有能見度**，GEM、ARPEGE 沒有。GEM 144 小時全有，ARPEGE 只到起報後約 102 小時、
  CMA 約 122 小時。GEM 的代號 `cmc_gem_gdps`（同 HD33a）和 `gem_global` 回的資料一樣（各 381 KB、7,344 筆
  全有值）。metadata 的路徑和模式名不同：`cmc_gem_gdps_15km`（`cmc_gem_gdps` 的 metadata 停在 2026-05）、
  `meteofrance_arpege_world025`、`cma_grapes_global`。預報 7 個變數 × 5 個模式 → 3.5 × 51 ＝ 178.5，
  **一報 504.9**（< 每分鐘 600）、一天 4 報約 2,020；HD42 的遠期關注每天再加一次 326.4，一天約 2,346（下面「遠期關注」）
- **HD52（63 個機場）**：預報 220.5、系集 403.2，**一報 623.7，超過每分鐘 600**。`openmeteo.Throttle` 記最近
  62 秒送出的加權次數，下一個請求會超過 600 就先睡到最早那筆滑出視窗（預報 220.5 先送，系集 403.2 再送時
  220.5＋403.2 > 600 → 等約 62 秒），等了多久記在 `sources.openmeteo.waitedS`；所以預算 90 → 150 秒。一天
  4 報約 2,495，加遠期關注 403.2 約 2,898（< 5,000）。單一請求 > 600 的情況（系集約 94 個機場）到時候要把座標
  拆成兩個請求
- **HD53（73 個機場）**：預報 255.5、系集 467.2，一報 722.7（一樣超過 600，Throttle 照樣只等一次約 62 秒，預算
  150 秒不變）；一天 4 報 2,890.8＋遠期 467.2 ＝ **約 3,358**（< 5,000）；單一請求最大 467.2 < 600
- 起報時間用 metadata API（`api.open-meteo.com/data/dwd_icon/static/meta.json`、`…/jma_gsm/…`、
  `ensemble-api.open-meteo.com/data/google_weathernext2_ensemble/static/meta.json` 的
  `last_run_initialisation_time`）。11:21Z 查：ICON 06Z（09:26Z 上 API）、WeatherNext 2 00Z（11:02Z 上 API）
- 雲端開發機連 Open-Meteo 時 TLS 建立約四成在 30 秒後被斷（curl、`requests` 都一樣、和請求大小無關，像是開發機
  出口的問題；當天測試時也照提示詞的 3 變數系集打了幾次，每次 979 次加權，超過每分鐘上限）。Actions 上沒試過，
  **合併後前幾報要看 `sources.openmeteo`**：常常 `network` 失敗的話，考慮只對連線失敗（請求沒到 API、不算次數）
  重試一次

NWS（關島、帛琉，HD3，2026-10-18 查）：
- 關島：`/zones?area=GU` 有 `GUZ001`（public／fire，名稱 Guam，`cwa` 是 GUM＝NWS 關島分處）；PGUM 的
  `/points/13.485,144.7973` 的 `forecastZone` 是 `GUZ001`。`/alerts?zone=GUZ001` 查得到超強颱風 Champi（29W）
  期間的 `Typhoon Watch`（10-15 起）與 `Typhoon Warning`（10-16 發布、10-18 17:51 ChST 解除，每次更新
  `messageType` 是 `Update`、解除是 `Cancel`），格式和美國本土一樣 → **接了**（`src/hongthai/sources/nws.py`）
- 帛琉：`/zones?area=PW` 有 `PWZ001`–`PWZ008`（PTRO 在 Airai＝`PWZ003`；`cwa` 是 `PQW`，但 `/offices/PQW`
  回 404，`/points/7.367,134.5441` 回 500；zone 2026-04-16 才生效）。`/alerts?area=PW` 自 2026-04-01 起
  一筆警報都沒有（`/alerts/active?zone=PWZ003` 是空的 FeatureCollection），Champi 期間也沒有；TC 本地聲明
  （HLS）的地點只有 `PQ2`（關島與北馬里亞納）。看不出 NWS 會在這個端點發帛琉的颱風警報 → **先不接**
  （`warningSources: []`，`official.warnings: false`），之後看到帛琉的警報再接（加 `nwsZone: "PWZ003"`）

JMA（日本與沖繩，HD9，2026-10-20 實抓；細節在 `src/hongthai/sources/jma.py` 開頭）：
- 舊的 `bosai/warning/data/warning/<office>.json` 停在 2026-05-28（`Last-Modified` 同一天）：JMA 那天換成新的
  防災氣象資訊（令和 8 年，多了「危險警報」），網頁改讀 `bosai/warning/data/r8/<office>.json`。新格式最上層
  是 list，每筆是一種電文（`dataTypeCode` VPWW55 大雨、56 土砂災害、57 高潮、58 風、59 波浪、61 雷・濃霧等；
  雪的那種 10 月還沒出現，所以不看 `dataTypeCode`，每種電文取最新一報再合起來找），每筆
  `warning.class20Items[]` 是 `{"areaCode": <市町村代碼>, "kinds": [{"code", "status"}]}`
- 警報種類代碼照 JMA 警報頁 JS 的對照表（`elem`／`level`）：大雪 注意報 `12`、警報 `06`、特別警報 `36`；
  暴風雪 注意報（風雪）`13`、警報 `02`、特別警報 `32`；暴風 `05`／`35`、大雨特別警報 `33`。提示詞印象中的
  「大雪特別警報 33、暴風雪警報 05」是舊制的記錯，以這份為準
- `status` 有 `発表`、`継続`、`解除`、`発表警報・注意報はなし`；不是後兩種就算生效中。`infoType` 是 `取消` 的那筆不算
- 2026-10-20 10Z 一次實抓 11 個 office 共 8.6 秒，沒有任何機場有大雪或暴風雪警報（千歲市當時是濃霧注意報）

航班：澳門機場官網只有伺服器端產生的 HTML（不爬），改用 data.gov.mo 上民航局的開放 API；它要一個
`Authorization: APPCODE …` 標頭，值是平台發給所有匿名使用者的公開共用碼，程式每次從資料集說明 API 取，
不寫進程式也不存檔。細節在 `src/hongthai/sources/flights.py` 開頭。

HD15 WeatherNext 3（2026-10-20 查，**還沒核准、沒有實抓**；細節在 `src/hongthai/sources/wn3.py` 開頭）：
- 申請：WeatherNext Data Request Form（產品負責人的 Google 帳號＋Actions 服務帳號，勾 WN3 BigQuery、WN3 GCS
  Zarr、WN2 GCS Zarr、WN2 Mean GCS Zarr，兩份條款同意），審核 5–7 個工作天；一次核准涵蓋 GCS、BigQuery、
  Earth Engine；不用付費合約
- 結構照公開的 Colab 範例（`gs://weathernext-public/colabs/WeatherNext_3_Starter_Guide_*.ipynb`，可以匿名
  下載）：BigQuery 一列一個 0.1° 格點一報（`init_time`、`geography`、`geography_polygon`、REPEATED
  `forecast{time, hours, <變數>_{mean,p10,p25,p50,p75,p90}}`），依 `init_time` 每日分割；統計 Zarr
  `.../weathernext_3_0_0_statistics/zarr/2026_to_present/<YYYYMMDD_HHhr_XX_preds>/predictions.zarr/`，
  `lead_time`（1–360 小時）× `lat_0p1` × `lon_0p1`（0–360），一個 chunk 是一個時間一整張全球（約 25.9 MB
  未壓縮）；64 成員原始在 `gs://weathernext3_spatial/`（requester pays，一個 chunk 是一個成員 6 小時一張全球）
- 發布時間（dissemination schedule）：主報 GCS 起報後 7:45、BigQuery 8:10（±15 分鐘）；中間的逐時起報到
  48 小時、7:10／7:25
- 查詢（`wn3.build_sql`，一報一個；`@init` 是起報、`@h0`／`@h1` 是要的提前小時）：

  ```sql
  SELECT ST_X(t.geography) AS lon, ST_Y(t.geography) AS lat,
    ARRAY(SELECT AS STRUCT f.hours, f.wind_speed_10m_p50, f.wind_speed_10m_mean, f.wind_speed_10m_p90,
                 f.u_component_of_wind_10m_mean, f.v_component_of_wind_10m_mean,
                 f.total_precipitation_1hr_mean, f.temperature_2m_mean
          FROM UNNEST(t.forecast) AS f
          WHERE f.hours BETWEEN @h0 AND @h1 ORDER BY f.hours) AS forecast
  FROM `<專案>.weathernext_3.weathernext_3_0_0_0p1deg` AS t
  WHERE t.init_time = @init
    AND ST_DWITHIN(t.geography, ST_GEOGFROMTEXT('MULTIPOINT((121.2328 25.0777), …51 個機場)'), 8000)
  ```

  回 51 個機場附近 1–4 格 × 121 小時（Python 取最近那格）。掃描量見上面「已知的保守假設」（分割一天約 1 TB
  的上限、靠叢集才會小；`maximum_bytes_billed` 8 GB 保底不收錢）
- Zarr 讀每 6 小時的風（p50、平均、p90、平均 u／v）。一報
  21 個時間 × 5 個變數 × 一張全球 25.9 MB ≈ **2.7 GB 未壓縮**（壓縮後估 1 GB 上下）；路徑用的平均海平面氣壓
  21 張 ≈ 545 MB 未壓縮。若 Google 的 Zarr 有分片（sharding）、內層 chunk 小，逐點索引只抓有機場的那幾塊，
  會小很多——核准後第一報看 `sources.wn3.bytes`。成員路徑（`<報>-wn3-ens.json`）一報要讀 64 × 20 張全球、
  上百 GB，不做
- **Zarr 的逐時雨量**（HD49，2026-11-11 Shawn 定案「要加，build 多約 1 分鐘可以」；`wn3.zarr_rain`）：
  `total_precipitation_1hr_mean`（m，前 1 小時；公開的 Statistics Colab 列的變數與單位，`lead_time` 逐時
  1–360、chunk `(1, 1801, 3600)`），只讀投票窗要的時效（每格 (from, to] 的小時：`vote` 約 1–132、`report-only`
  7–126 這類），m → mm 用 BigQuery 那條路同一個 `_hour`、加總用同一個 `assess.wn3_for_slot`（缺的小時照
  BigQuery 的規則：有的照加、整格沒有是 null）。一報約 120–132 張全球 ≈ **3.1–3.4 GB 未壓縮**（雨量多半是 0，
  壓縮後估 0.5–1 GB）；6 個時效一批、4 批並行（zarr 一批內的 chunk 自己也並行抓），最多 90 秒
  （`RAIN_TIMEOUT_S`，來源預算 120 → 210 秒）。變數不在、時間軸不是逐時、讀失敗或超時：**風照用、雨當沒有**
  （`sources.wn3.rain: false`＋`rainError`）。`points/` 變成每小時一列（6 的倍數以外的小時風是 null、只有雨量，
  約 0.6 → 2 MB），`observe/`／`history/wn3/` 的格式不變（`rain6hMm`、`levels.rain` 從 null 變成有值）。
  **核准後第一報看 `sources.wn3.seconds`、`bytes`、`rain`**
- **匿名試讀（2026-10-20 12:2xZ，雲端開發機）**：`gs://weathernext3_spatial/` 與
  `gs://weathernext3_statistics_spatial/` 列目錄、讀 `zarr.json` 都被拒——`curl
  "https://storage.googleapis.com/storage/v1/b/weathernext3_spatial/o?maxResults=5"` 回 `401`「Anonymous
  caller does not have storage.objects.list access」，`https://storage.googleapis.com/<bucket>/zarr.json` 回
  `403`；`gsutil ls gs://weathernext3_spatial/` 回「ServiceException: 401 Anonymous caller does not have
  storage.objects.list access」，`gcsfs`（`token="anon"`）也是 401。**歷史（CC BY 4.0）的資料也要核准才讀得到**，所以 `backfill-tracks` 補 WN3 要等核准、用服務帳號。
  公開的只有 `gs://weathernext-public/`（條款 PDF、Colab 範例、WN3 資料出處 PDF）

#### WeatherNext 3 的條款（HD15，2026-10-20 讀 `terms-of-use.pdf` 全文，Last modified 3 September 2026）

- 適用範圍：「These … Terms of Use apply to any data that relates to a time less than 1 hour ago and the future」；
  「Any data that relates to a time 1 hour ago or more is licensed under … CC BY 4.0」
- 能做的（Section 2）：「any internal purpose」、「to create and share a Value Added Service in accordance with
  Section 3」、分享給「clearly identified third parties via controlled distribution (which does not enable onward
  sharing), solely for educational purposes」
- **不算加值、等於原始資料的**（Section 3）：「material resulting from the colouring, formatting, compressing,
  fixed or arbitrary percentage adjustment, geometric transformation, sub-setting of areas, or custom
  combinations of time-steps, parameters or model runs … Such material is considered unmodified Real-Time
  Experimental Data」，原始資料只能照 Section 2 分享——**所以 `latest.json`／網頁上每個機場的風、雨數字（取點、
  挑時間、乘 G）都不能公開**
- 看不出原始數字的加值（Non-Retrievable VAS，例如只有等級）可以公開（「You may share a Non-Retrievable VAS with
  third parties, including by publication」），但要固定標註（Section 4(b)）：「© 2024-6 Google LLC, whose
  machine learning models were used to create the experimental data made available under the following licence
  terms https://storage.googleapis.com/weathernext-public/terms-of-use.pdf. This data is intended for
  experimental modelling only and is not intended, validated, or approved for real world use.」，另外要註明用哪個
  Google 產品取得（BigQuery／Cloud Storage）
- 看得出原始數字的加值（Retrievable VAS）只能「via controlled transmission or supply to clearly identified and
  known third parties」——不能公開
- **限制國家**（Section 1(c)、Section 4(b)）：「a resident of Japan, South Korea, Indonesia, Cuba, Iran, North
  Korea, Crimea …」、不能「by otherwise making these available in a Restricted Country」——HongThai 有 11 個日本
  機場、網頁日本看得到，就算只公開等級也有問題
- 能不能存：條款沒限制內部保存；被終止時要「delete and cease any use (including sharing)」（Section 5）。**公開的
  `data` 分支等於公開分享**，所以即時資料不能存進去；1 小時以前的部分是 CC BY 4.0，可以存、標「Google
  WeatherNext 3, © 2026 Google LLC, CC BY 4.0」
- 結論：HD15 時預設 `report-only`，只存 CC BY 4.0 的部分（起報 ≤ 現在 − 121 小時那一報）。要公開即時數字要先拿到
  Google 的書面同意（weathernext@google.com；條款說 email 就算書面），同意的範圍要涵蓋日本機場與公開網頁；當時留的
  `observe` 模式 HD56 拿掉了（見最後一條）
- **2026-10-26 核准後（HD15b）**：條款重讀沒變。「relates to a time less than 1 hour ago and the future」照比較嚴的
  讀法看**有效時間**（Google 回信前）：有效時間還沒過 1 小時的數值一律不出現在任何公開的地方——`latest.json`、
  GitHub Pages、`data` 分支、**Actions 的日誌與 artifact**（公開 repo 誰都看得到）、PR 說明與留言、測試 fixture。
  內部用途可以 → 預設 `private`（隱形旁觀，結果只放私人 bucket）；起報超過 121 小時的報每天搬進 `data` 分支；
  統計（findings）可以公開，附 Section 4(b) 的標註
- **2026-10-28 Google 回信後（HD15c）**：只有等級的檔（看不出原始數字）照 Section 3 可以公開，附 Section 4(b) 的
  標註與取得管道；不能在限制國家提供——等級不進 `latest.json`（github.io 在限制國家打得開），改傳 Cloudflare R2，
  由 Duado 的轉送程式依訪客國家擋。Google 回信說日本、南韓不給書面同意；Shawn 定案 51 個機場都傳（條款限制的是
  在限制國家提供、不是預報地點），只擋限制國家的訪客（上面「WeatherNext 3 旁觀等級（R2）」；HD43 停用）
- **2026-10-28 Google 第三封回信後（HD43，Shawn 20:35 定案、20:43 確認五題）**：界線看有效時間；不准公開未修改的
  WN3 數值，多模式綜合成的衍生等級可以（附出處＋實驗性聲明）；日韓不給豁免。所以 WN3 **投一票**、只進綜合燈號
  （`vote`），任何公開的地方（`latest.json`、`data` 分支、Pages、分享圖、Actions 日誌、PR、測試 fixture 的真實數值）
  都沒有 WN3 未來時段的數值，也不單獨公開它自己的高低；日本、南韓 15 個機場（HD52 起 27 個；HD53 的中國北方 10 個不排除）投票與 AI 都不含 WN3；AI（Claude、
  Gemini）拿得到但不准寫出數值或歸因（程式檢查＋重生）；`sources.wn3.attribution` 附 Section 4(b) 原文與取得管道；
  過去時段（有效時間早於現在 − 1 小時）照 CC BY 4.0（HD15b 的補抓與 121 小時後搬家照舊）
- **2026-11-11 Shawn 定案（HD48）**：WN3 自己的高／低**要顯示**（10/28 的待決定）。範圍：只公開每格的**整體等級**
  （`level`，高／中／低，沒資料 `null`）；分項等級（風、雨、雪、霧各自的 `levels`）、任何數值、達門檻比例照舊不公開；
  日本、南韓 15 個機場（HD52 起 27 個）照舊完全沒有 WN3；AI 的規則不變（不寫數值、不歸因、出處標「多模式綜合」）；`sources.wn3.attribution`
  照舊。主對話提醒過（10/28 記）：Google 回信明說可以的是「多個模式綜合成的等級」，單一模式的等級配上公開的門檻等於
  透露粗略範圍（例如陣風 ≥ 48 節），屬灰色地帶；Shawn 知情後決定顯示。做成開關 `WN3_PUBLIC_LEVEL`（預設開，repo
  Variable 設 `0` 關掉，輸出回到 HD43）
- **2026-12-06 R2 審查後（HD56，三道保險）**：(1) 會公開數值的 `observe` 模式拿掉（repo Variable 誤設成 `observe`
  會退回 `vote`、印一行警告），`build.yml` 在上傳任何 artifact 之前另跑獨立檢查 `tools/check_wn3_public.py`（不依賴
  設定；公開的檔裡 `wn3` 那筆多了鍵就讓 job 失敗、不上傳）；(2) AI 的多模式綜合那段只給等級（整體與風、雨、雪、霧
  四個分項），不再給數值——HD43 事後比對整數擋不住小數與和其他模式同整數的值；(3) 公開的 AI 錯誤紀錄（戰績的
  `message`、`timing/` 的 `errorMessages`）只留錯誤代碼，供應商回的文字可能帶著提示的片段；有多模式綜合那段的
  機場，日誌也只印代碼與 `trace()`
- 另外的免責（disclaimers 頁）：「not official weather forecasts, watches, or warnings」；Google Cloud 上的模型
  另有「must not … develop a similar or competing product」（指模型與輸出，HongThai 只取用預報值）

### 跑道方位

現有五個機場（`runwaySource: "aip"`）2026-10-18 查各地 AIP 的 AD 2.12（跑道物理特性）。METAR／TAF 與模式的
風向都是真北，所以 `headings` 用真北：

| 機場 | 跑道 | 真北（`headings`） | 磁方位（`magnetic`） | 來源 |
| --- | --- | --- | --- | --- |
| 桃園 RCTP | 05L/23R、05R/23L | 049.1° / 229.1° | 054° / 234°（真北＋磁偏 5°W 換算） | 臺灣 AIP AIRAC AMDT 04/26（2026-10-01 生效）AD 2 RCTP，[ais.caa.gov.tw](https://ais.caa.gov.tw/) |
| 松山 RCSS | 10/28 | 092.2° / 272.2° | 097° / 277°（磁偏 5°W 換算） | 同上 AD 2 RCSS |
| 高雄 RCKH | 09/27 | 091.9° / 271.9° | 096° / 276°（磁偏 4°W 換算） | 同上 AD 2 RCKH |
| 香港 VHHH | 07L/25R、07C/25C、07R/25L | 070.9° / 250.9° | 073.9° / 253.9°（AIP 原值） | 香港 eAIP AMDT 10/26（2026-10-01 生效）[VH-AD-2-VHHH](https://www.ais.gov.hk/) |
| 澳門 VMMC | 16/34 | 161.2° / 341.2°（AIP 只給整數 161°，小數由跑道頭座標算） | 164° / 344°（AIP 原值） | 澳門 AIP Part 3（AD），[aacm.gov.mo](https://www.aacm.gov.mo/en/industry-page/DataCompilation/AIP) |

台灣 AIP 只列真北方位；同方位的平行跑道記一組。

H9 的其餘 36 個（`runwaySource: "ourairports"`；石垣 HD3 改成 `"computed"`）取自 OurAirports `runways.csv`（2026-10-18 下載）的
`le_heading_degT`／`he_heading_degT`（真北），抽查上海浦東、羽田、仁川、那霸、台中五個的跑道號碼和
維基百科一致。整理規則：
- 關閉的跑道（`closed=1`）不要；比該機場最長跑道短一半以上的不要（仙台 12/30，1,200 m，客機不用）
- 方位差 1° 以內的平行跑道記一組（例如浦東 16L/34R、16R/34L、17L/35R、17R/35L 都是 162°）
- 沒有方位、但有兩端跑道頭座標的，用座標算真北方位（溫州 03/21、廣州 01L/19R、珠海 05/23、海口 10/28、
  福岡 16R/34L）；兩端方位對不起來的也改用座標（羽田 05/23 寫 57°／223°，座標算是 042.4°）
- 方位與座標都沒有的跑道不要（浦東 15/33，其他跑道還有）；整個機場都沒有的 `runways: []`（H9 時的石垣，
  HD3 補上了，見下面）

HD3 的十個（2026-10-18 18Z 下載的 OurAirports）照同樣的規則：
- 平行跑道併組：河內 11L/29R、11R/29L（107°）、胡志明 07L/25R、07R/25L（069°）、峴港 17L/35R、17R/35L（172°）、
  富國島 10L/28R、10R/28L（096°）、關島 06L/24R、06R/24L（065°）、宿霧 04L/22R（044°）、04R/22L（045°）記一組，
  方位取最長那條（04R/22L）的；芽莊 02R/20L 沒有方位，用跑道頭座標算是 018.7°，和 02L/20R 的 019° 差不到
  1°，併成一組 019°
- 馬尼拉 06/24（060.3°，3,737 m）與 13/31（134.8°，2,258 m）是兩組（13/31 比最長跑道的一半長）
- 克拉克 02L/20R 關閉（`closed=1`），只留 02R/20L（021.1°）；帛琉只有一條 09/27（091°）
- 有方位的也都用跑道頭座標驗算過，差都在 1° 以內

HD52 的十二個（2026-12-05 下載的 OurAirports）照同樣的規則：
- 新潟 10/28（093°，2,500 m）與 04/22（032°，1,314 m）是兩組（04/22 比最長跑道的一半長）
- 富山 02/20 沒有方位，用跑道頭座標算是 013.6°
- 小松 OurAirports 開放中的那條記成 `06T/24T`（`T` 是真北標記；同址另一筆 06/24 `closed=1`），照 AIP 習慣記 `06/24`（056°）
- 大邱 13L/31R、13R/31L（124.2°）、清州 06L/24R、06R/24L（051.8°）平行跑道併組，方位用跑道頭座標驗算
- 其餘（稚內、女滿別、旭川、釧路、函館、青森、花卷）各一條，方位和跑道頭座標差都在 1° 以內

HD53 的十個（2026-12-05 23Z 下載的 OurAirports）照同樣的規則：
- 北京首都三條平行（01/19、18L/36R、18R/36L，都是 173°；01/19 只是編號不同，方位一樣）記一組
- 北京大興 01L/19R、17L/35R、17R/35L（173°）一組、橫的 11L/29R（103°）另一組
- 天津 16L/34R（154°）、16R/34L（155°）併組，方位取最長那條（16R/34L，3,600 m）的 155°
- 哈爾濱 05L/23R（039°）、05R/23L（沒有方位，用跑道頭座標算是 039.3°）併組，取最長那條（05R/23L）的 039.3°
- 青島膠東 16/34、17/35 都沒有方位，用跑道頭座標算都是 162.4°，併組
- 長春 06/24（048.8°）、瀋陽 06/24（049°）、大連 10/28（095.6°）各一條，方位和跑道頭座標差都在 0.2° 以內
- **長白山 01/19、煙台蓬萊 05/23**：OurAirports 有跑道但方位與跑道頭座標都沒有，照石垣的做法用 OpenStreetMap
  跑道 way 兩端的座標算（`runwaySource: "computed"`，見下表）

石垣（`runwaySource: "computed"`，HD3）：新石垣機場只有一條跑道 04/22（2,000 m）。日本 AIP（AIS Japan）要註冊
登入，沙盒連不上（`aisjapan.mlit.go.jp` 被擋），所以用 OpenStreetMap 跑道 way 114511749（2026-03-23 版）兩端
節點的座標算：南端 24.3891577°N 124.2393589°E、北端 24.4037497°N 124.2508788°E，兩端距離 1,998 m（和跑道長
2,000 m 吻合），大圓起始方位 04 向 035.7°、22 向 215.7°（真北）。磁方位沒有官方數字，省略：

| 機場 | 跑道 | 真北（`headings`） | 磁方位（`magnetic`） | 來源 |
| --- | --- | --- | --- | --- |
| 石垣 ROIG | 04/22 | 035.7° / 215.7° | （省略） | OpenStreetMap way 114511749 兩端座標算（大圓起始方位，兩個方向各算一次） |
| 長白山 ZYBS（HD53） | 01/19 | 005.0° / 185.0° | （省略） | OpenStreetMap way 183942900（2022-09-07 版）兩端 42.0552946°N 127.6008920°E、42.0786082°N 127.6036622°E，相距 2,602 m（OurAirports 跑道長 8,530 ft＝2,600 m） |
| 煙台 ZSYT（HD53） | 05/23 | 042.2° / 222.2° | （省略） | OpenStreetMap way 395921775（2022-06-08 版）兩端 37.6487118°N 120.9657005°E、37.6714768°N 120.9917554°E，相距 3,415 m（OSM `length=3400`、OurAirports 11,155 ft＝3,400 m） |

程式碼以 [MIT](../LICENSE) 授權。
