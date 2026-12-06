# tests/fixtures

測試用的小樣本。

真實回應（2026-10-18 抓的，去掉多餘欄位）：
- `taf.json`、`metar.json`：AviationWeather.gov Data API
- `hko_warnsum_fire_{tc,en,sc}.json`：天文台 warnsum（當時只有黃色火災危險警告）
- `cwa_w-c0034-001_cancel.json`：氣象署 W-C0034-001（最近一筆是「解除颱風警報」）
- `gfs_tw_f006.grb2`、`gfs_hkmo_f006.grb2`：NOMADS GRIB filter 的 GFS 地面陣風＋10 米風（00Z f006），
  台灣（桃園、松山、高雄）與港澳兩個框
- `ecmwf_oper_subregion.grib2`、`ecmwf_ep_subregion.grib2`：ECMWF 開放資料的 HRES 陣風
  （`10fg`／`10fg3`）＋10 米風（`10u`／`10v`，同一報 2026-10-17 18Z、同樣步長，後加）與系集機率
  （`10fgg10/15/25`），從全球檔裁成 22–26°N、113–122°E
- `taf.json`、`metar.json` 後面三筆（RCSS、RCKH、VMMC）是 2026-10-18 04:50Z 抓的
- `taf.json` 再後面四筆（ZSPD、ROAH、RJTT、RKSI）與 `metar.json` 再後面五筆（同四站＋ROMY，宮古只有 METAR）
  是 H9 一次請求 41 站時（2026-10-18 17:1xZ）抓的；ZSPD 是 `MPS` 的 TAF
- `aifs_pus_subregion.grib2`（HD14）：ECMWF AIFS Single 2026-10-19 18Z 步長 6／12／18 的 `10u`、`10v`、`2t`、
  `tp`、`sf`；`aigfs_pus_f006.grib2`、`aigfs_pus_f012.grib2`：NOAA AIGFS 2026-10-19 12Z 地面檔的 `UGRD`／`VGRD`
  （10 米）、`TMP`（2 米）與兩筆 `APCP`（f006 都是 `0-6 hour acc`；f012 是 `6-12` 與 `0-12`）。都是全球檔
  用 eccodes 逐筆裁成 33.5–36.5°N、127.5–130.5°E（釜山附近，那時有雨）
- `gfs_all_f120.grb2`：NOMADS 一個框（HD3 換成 51 個機場的框：6.37–43.77°N、102.99–145.80°E，2026-10-18 12Z
  f120，GUST＋10 米風，113 KB；H9 原本是 41 個機場的框、約 64 KB），51 個機場都在框內
- `gfs_all63_f120.grb2`（HD52）：NOMADS 一個框，63 個機場的框 6.37–46.40°N、102.99–145.80°E（北界到稚內），
  2026-12-05 00Z f120，HD8 起的全部欄位（陣風、10 米風、降水、類別降水、能見度），271 KB（同一報 51 個機場的框
  254 KB）；`gfs_all_f120.grb2` 的框不含稚內、女滿別等（解析時會取到框邊的格點），所以另存一份
- `nws_alerts_active_guz001_none.json`：NWS `/alerts/active?zone=GUZ001`（2026-10-18 17:53Z，關島當時只有
  Wind Advisory、Flood Watch、Rip Current Statement、High Surf Advisory，沒有颱風的；`description`／`instruction`
  截到 300 字、去掉 `expiredReferences`）
- `smg_{c,e}_typhoon_none.xml`：SMG 熱帶氣旋信號 XML（當時沒有信號）
- `tsa_intl_departure.json`、`khh_intdep.json`、`mfm_departure_en.json`：松山、高雄、澳門航班（各前 5 筆）
- `hkg_arrival.json`：香港機管局航班資訊（每天只留 3 筆）
- `tpe_flights_big5.txt`：桃園機場即時航班（Big5，前 5 行）
- 上面五個航班檔後面加的幾筆（H6，測取消／延誤統計）是 2026-10-18 08:5xZ 抓的真實資料：
  松山 3 筆「延誤Delayed」共掛（`Master` 1／2／3）；高雄 3 筆（「延遲」兩筆、「登機」但晚 61 分一筆）；
  澳門 6 筆（`CANCELLED`、`DELAY UNTIL …`、`RESCHEDULE …`、`0`、`CHECK-IN … OPEN AT …`）；
  香港 10/18 那組加 2 筆（`Cancelled`、`Est at 00:30 (19/10/2026)`）；桃園 9 行（延遲共掛、晚 90 分、
  取消共掛、出發取消、晚 55 分的三個班號共掛）

真實內容、轉回 XML 格式：
- `smg_c_typhoon_{sig3,sig1_pending3,cancel}.xml`：2026 年颱風紅霞（2612）期間 SMG 的真實報告
  （3 號風球生效、1 號生效並預告改發 3 號、取消），取自公開存檔
  [Mark-MTR/weather-warnings-archive](https://github.com/Mark-MTR/weather-warnings-archive)（MIT；存的是 SMG 網站後端
  `new-api.smg.gov.mo` 把同一份 XML 轉成的 JSON），照 `c_typhoon.xml` 的元素順序轉回 XML。8 號以上沒有真實樣本，
  測試裡把 3 號的 `Inforce` 改成 `8ne`

真實警報、組成 active 的格式：
- `nws_alerts_active_guz001_typhoon.json`：超強颱風 Champi（29W）期間 `/alerts?zone=GUZ001` 的三則真實警報——
  Typhoon Warning 更新（2026-10-18 15:01 ChST）、Typhoon Watch 更新（10-16 08:50 ChST，涵蓋 GUZ001 與北馬
  MPZ001–003）、Typhoon Warning 解除（10-18 17:51 ChST，`messageType: Cancel`）——加上上面那份的 Flood Watch，
  包成 `/alerts/active` 的 FeatureCollection（同時生效的組合是拼的；欄位同上截短）

合成樣本（目前沒有颱風，照真實格式改出來）：
- `hko_warnsum_tc8ne_{tc,en,sc}.json`：依天文台 API 文件的回應範例格式，8 號東北信號
- `cwa_w-c0034-001_land.json`、`cwa_w-c0034-001_sea.json`：把真實的解除警報改成生效中的
  海上陸上／海上颱風警報

HD8（新天氣種類）：
- `taf_metar_wx_20261018.json`：`data` 分支的真實快照片段（只留解析用到的欄位）——TAF VVTS（2026-10-18 18:15Z，
  `TEMPO … 1200 +TSRA BKN015`）、RCTP（04:22Z，TEMPO 只有風、`visib` 是空字串）；METAR RJFK（22:30Z，
  `9999 BCFG FEW001`）、PGUM（18:15Z，`10SM BKN017 OVC022`）
- `cwa_w-c0033-001_heavy_rain.json`：**照平台文件組的格式，不是真實回應**（沒有授權碼抓不到）——金門縣大豪雨
  ＋濃霧、連江縣豪雨、高雄市超大豪雨（`hazards` 是物件）、臺北市已結束的大豪雨、臺中市沒有特報

HD13（金門、馬祖的霧）：
- `cwa_w-c0033-001_dense_fog.json`：`data` 分支 `history/raw/2026-10-19/0656Z-cwa-hazards.json` 的**真實回應**，
  只把金門縣的 `hazards` 換成一則濃霧特報（台灣時間 10/18 15:00–10/20 12:00；當時沒有濃霧特報）
- `cwa_o-a0003-001_obs.json`：**照平台 API 文件與資料標準說明文件 V1.05 組的格式，不是真實回應**（沒有授權碼
  抓不到）——金門 467110「陰有霧」能見度 `0.3`、風 090° 1.5 m/s、陣風 3.2 m/s（20 分鐘前）；馬祖 467990
  能見度 `-99`、風向 990、風速 `X`、陣風 12.0 m/s（13 小時前，不算）；臺北 466920（沒要的站，會被濾掉）

事件保存（HD20，2026-10-20 06Z 前後抓的真實回應，去掉沒用的欄位）：
- `events_metar_hours2.json`：AviationWeather `metar?…&hours=2` 25 站裡挑 RCTP、ROMY、VHHH、RJFF、ZSPD 的
  10 筆（半小時一報的站有兩三筆；RJFF 05:00Z 有陣風）
- `jma_targettc.json`、`jma_tc2636_specifications.json`：JMA bosai 的 `targetTc.json` 與 29W（`TC2636`）
  的 `specifications.json`（留 title、實況與前兩個預報點；拿掉 `galeWarning`、`stormWarning`、
  `probabilityCircleRadius`、`position.dm`）
- `jtwc_wp2926.tcw`：JTWC 29W 第 23 報（`WTPN52 PGTW 200300`，CRLF；拿掉風半徑的 `QUADRANT` 行，
  結尾的歷史路徑只留最後 3 行）

颱風路徑（HD21，2026-10-20 08Z 前後抓的 00Z 那報真實檔，用 eccodes 裁小）：
- `ecmwf_tf_oper_2026102000.bufr`：ECMWF 開放資料 `20261020000000-360h-oper-tf.bufr`（HRES 路徑產品，
  原檔 42,726 bytes、15 個 storm）只留 `36W CHAMPI`（29W）與 `21E TRUDY`（東太平洋）兩個訊息
- `ecmwf_tf_enfo_2026102000.bufr`：同一報的 `…-enfo-tf.bufr`（系集，原檔 1,252,262 bytes、56 個 storm）
  只留 `36W CHAMPI` 的成員 40–51（12 個，51 是控制報）與 `70W`（新生的擾動，沒有觀測位置）的成員 1–3
  （`extractSubsetIntervalStart`／`End`＋`doExtractSubsets`）

JMA 大雪警報（HD9）：
- `jma_r8_016000_none.json`、`jma_r8_474000_none.json`：JMA `bosai/warning/data/r8/016000.json`（石狩・空知・後志
  地方，新千歲的千歳市在裡面）與 `474000.json`（八重山地方，石垣）2026-10-20 10Z 的**真實回應**，原樣沒刪；當時
  沒有大雪、暴風雪警報（千歳市是濃霧注意報 `20`）
- `jma_r8_016000_snow.json`：拿上面那份改的**合成樣本**——風的電文（VPWW58）千歳市改暴風雪警報 `02`、札幌市改風雪
  注意報 `13`，另加三筆雪的電文（VPWW60，2026-12-10）：舊的那筆（札幌、惠庭大雪警報 `06`，千歳大雪注意報 `12`）、
  新的那筆（札幌大雪特別警報 `36`、千歳大雪警報 `06`、江別大雪＋風雪注意報、惠庭解除）、`infoType: 取消` 的那筆
  （千歳解除，不算）

HD16（Open-Meteo）：
- `openmeteo_forecast_3.json`：`api.open-meteo.com/v1/forecast` 一次 51 個機場的真實回應（2026-10-20 11:17Z，
  `models=icon_global,jma_gsm`、7 個逐時變數、`forecast_days=6`、`wind_speed_unit=kn`、`timezone=UTC`），
  只留桃園、石垣（29W 經過，ICON 陣風到 148.5 節）、新千歲三筆（照這個順序）；JMA 的陣風與兩個模式的
  能見度全是 null
- `openmeteo_ensemble_3x8.json`：`ensemble-api.open-meteo.com/v1/ensemble` 同時間的真實回應
  （`models=google_weathernext2_ensemble`、`temporal_resolution=native`），同樣三個機場、只留成員 0
  （不帶後綴的鍵）到 `member07` 共 8 個成員
- `openmeteo_previous_runs_2.json`、`openmeteo_previous_runs_2_nogust.json`（HD33a，**手造**，照 Previous Runs API
  的格式）：桃園、香港兩個地點，2026-10-21 00–12Z 逐時，4 個變數 × `_previous_day0`…`5`（風速 kn；day0 的鍵和
  實際回應一樣不帶後綴，2026-10-25 實測）；`day5`
  最後 3 個小時全是 null（那一報還沒有），桃園 `day0` 03Z 風速、陣風、雨量都是 null（只有風向）。`_nogust`
  那份陣風全是 null、單位 `undefined`（像 JMA GSM 那種沒有陣風的模式）

HD22（29W 驗證報告）：
- `bwp292026_sample.dat`：**合成樣本**，JTWC ATCF b-deck 的格式（逗號分隔；`YYYYMMDDHH`、`BEST`、緯經十分之一度
  帶 N／E），29W 在 2026-10-21 00Z–10-22 00Z 每 6 小時一點；00Z 有 34／50／64 節風圈三行（同一時間只留一點）
- `jma_bst_sample.txt`：**合成樣本**，JMA（RSMC Tokyo）`bst_all.txt` 的格式：表頭 `66666 <國際編號> …`、名稱在
  第 31–50 欄，資料行 `YYMMDDHH 002 <等級> <緯×10> <經×10> <氣壓> <最大風> …`；兩個颱風（2629 OTHERSTORM、
  2630 CHAMPI），報告工具要挑得出 CHAMPI

HD32（TDX 航空即時航班）：
- `tdx_fids_airport.json`：**手造**，`https://tdx.transportdata.tw/api/basic/v2/Air/FIDS/Airport` 的回應格式
  （swagger「公共運輸-航空」v2 的 `Airport_FIDS`／`FIDSDeparture`／`FIDSArrival` 欄位；還沒有金鑰、沒實抓）：
  台中（已飛帶實際時間、取消、預計晚 75 分鐘的準時、貨機、延誤、跨 UTC 日的抵達）、金門（`CodeShare` 字串
  與掛名列、HD32 時對照表沒有的「加班機」（HD38 起算正常）、沒有表定時間的一筆）、桃園（`CodeShare` 物件陣列、帶 `+08:00` 的時間、
  班號已含航空公司代碼、只有英文狀態）、松山（「已到」只有預計時間）

HD34b（颱風地圖：氣象署路徑的實際鍵名與配對）：
- `cwa_typhoon_1306z.json`：`data` 分支 `history/raw/2026-10-25/1306Z-cwa-typhoon.json`（氣象署 `W-C0034-005`
  的真實回應，115 KB）**裁過**：薔琵（CHAMPI，氣象署 `CwaTyNo` 29）的 `AnalysisData.Fix` 原本 92 點，只留每天
  `08:00+08:00` 那點（10-14 到 10-25，倒數兩點以外）加最後兩點，共 13 點（10-21 起的幾點落在台灣附近）；
  烟花（IN-FA，`CwaTyNo` 30）10 點、兩顆的 `ForecastData.Fix`（4、9 點）與 `result.fields` 都原樣；用
  `indent=1` 重新寫出
- `jma_typhoon_1306z.json`：同一報日本氣象廳的原始回應（`1306Z-jma-typhoon.json`，22 KB）原樣：TC2636（薔琵，
  2630，已是 `LOW`、只有實況）、TC2637（インファ，2631）
- `typhoons_1306z_mispaired.json`：同一報 HD34 輸出的 `typhoons.json`（`data` 分支根目錄，commit `1a30092`）：
  氣象署每顆都解析不到位置、氣象署烟花（`ty30`）被當成 2630 配給日本氣象廳薔琵（`others`），`outOfRange` 有
  氣象署薔琵（2629）。每顆的 `past` 只留頭兩點與最後一點

HD34c（颱風地圖：名稱對照表、減弱的颱風拿掉）：
- `cwa_typhoon_0826z.json`、`jma_typhoon_0826z.json`：`data` 分支 `history/raw/2026-10-26/0826Z-cwa-typhoon.json`
  （17 KB）與 `0826Z-jma-typhoon.json`（24 KB）原樣（commit `69b8591` 時的內容）：氣象署只剩烟花（IN-FA，`CwaTyNo` 30，
  最新定位 `MaxWindSpeed` 40）；日本氣象廳 `targetTc` 還留著 TC2636（薔琵，2630，title `category` 是 `LOW`，
  10-25 21:45 JST 的最後一報）與 TC2637（インファ，2631，`TY`）

HD34d（颱風名稱表自動更新）：三個機關的官方名單頁，2026-10-26 抓的（`sources/tcnames.py` 的解析測試、
`tests/test_tcnames.py`），只留需要的那段（第一行註解寫網址）：
- `tcnames_cwa_typhoon-07.html`：中央氣象署 `typhoon-07.txt` 的 `<p id="table_title_1">` 與表2-1（9 KB）
- `tcnames_hko_tc_2026.html`、`tcnames_hko_en_2026.html`：香港天文台 `tcname2026e.html` 中英文版的 `<title>` 與
  `table#sound`（36、41 KB）
- `tcnames_nmc.html`：國家氣象中心 `typhoon-name/index.html` 的 `<title>`、表名與生效日兩段、
  `table#typhoonNameTable`（含每格隱藏的 `div.meaning`，81 KB）
- 解析合併後和 repo 的 `typhoon_names.json` 的 140 筆完全一樣

HD53（中國北方機場、冬天三種中國氣象局預警）：`swic_cn_winter/`，2026-12-05 23Z 前後從 WMO SWIC 原樣抓的
（`tests/test_sources_hd53.py`）：
- CAP 原文（`https://severeweather.wmo.int/v2/cap-alerts/<url>`，每則 2–4 KB）：`blizzard-kangbao-yellow.xml`
  （河北康保縣暴雪黃色，`Blizzard`／`暴雪`）、`icy-road-youyu-yellow.xml`（山西右玉縣道路結冰黃色，`Icy Road`／
  `道路结冰`，沒有 `expires`）、`road-ice-snow-jiutai-blue.xml`（長春九台區道路冰雪藍色，`Road ice and snow`／
  `道路冰雪`，長春機場所在）、`road-ice-snow-baishan-yellow.xml`（白山市台道路冰雪黃色，只發渾江區 220602）、
  `cold-wave-qilian-yellow.xml`（青海祁連縣寒潮黃色，`cold wave`／`寒潮`）、`gale-penglai-yellow.xml`（煙台蓬萊區
  大風黃色，煙台機場所在，`msgType` `Update`）
- `wmo_all-north-china.json`：同一時間 `json/wmo_all.json` 裡發布台在新機場的地市（前 4 碼）或省台的 37 則
  （15 KB，`itemCount`、`lastUpdated` 照原檔）

HD57（發布 job 的允許清單）：
- `hd57_data_commits.json`：`data` 分支 13 個真實 commit 的變更清單（每筆只有舊模式、新模式、狀態、路徑，沒有內容；
  `git diff-tree -r --root --raw -z --no-renames <commit>`）。三支流程各幾種：`data`（一般的一報、事件期間含
  颱風路徑檔、月初新建 `.jsonl`、跳過時只有 timing 一行）、`events`（每小時、JTWC 原文、WN3 搬家、各種補抓、
  第一次建 `history/tdx/.gitattributes`）、`longrange`（每天、第一次）。`tests/test_check_data_changes.py`
  確認它們都符合 `tools/check_data_changes.py` 的清單
