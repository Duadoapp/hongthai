# 不靠 Open-Meteo 的資料來源盤點（HD64，2026-12-26）

背景：Open-Meteo 的免費 API 只限非商業使用，先準備好換掉它的路。這份盤點「現在經 Open-Meteo 的每個模式，有沒有原機構可以直接下載、
條文准許商業使用的來源」，並列出其他來源條款裡和商業使用有關的字句。**只列事實與出處，不下法律結論。**

「怎麼看的」欄的意思：

- **開過**：2026-12-26 用網頁讀取工具打開那一頁（回來的是工具整理的內容，部分是一天內的快照），或讀官方文件的原始檔
- **第三方**：打開的是別人整理的公開紀錄（多半是
  [master-weather-model-list](https://github.com/KnownStormChaser/master-weather-model-list)，作者寫明實際查過伺服器），不是原機構的頁面
- **沒開到**：頁面擋了讀取工具或內容是空的

本機的代理擋掉所有氣象資料主機，所以**盤點時沒有真的下載過任何一個 GRIB 檔**（之後 HD68 在 GitHub 上試抓過，見第 4 節）。

## 1. 結論

| 模式 | 現在 | 官方直接下載 | 條文准許商業使用 | 去留（建議） |
| --- | --- | --- | --- | --- |
| DWD ICON global（`icon`） | 投票 | 有，不用帳號 | 有（CC BY 4.0） | **留，改從 DWD 下載**（這支做好了，預設不開） |
| JMA GSM（`jma`） | 投票 | 高解析版要註冊、不准再散布；公開的只有 1.25° | 見第 2.2 節 | **拿掉** |
| Google WeatherNext 2 系集（`wn2-ens`） | 投票（只投高）；遠期關注 | 要核准；未來時段的原始數字不能公開 | 條款沒有「商業」這個詞，見第 2.3 節 | **拿掉**（Google 那一票有 WN3） |
| ECCC GEM（`gem`） | 旁觀 | 有，不用帳號 | 有（條文明寫） | 先拿掉；之後想要可以自己接 |
| Météo-France ARPEGE（`arpege`） | 旁觀 | 有，不用帳號 | 有（條文明寫） | 先拿掉；整包太大（第 2.5 節） |
| CMA GRAPES（`cma`） | 旁觀 | 有，不用帳號 | 沒找到這個產品自己的授權 | **拿掉** |
| Previous Runs（HD33a 事件回補） | 手動、只進報告 | 沒查到對應的官方歸檔 | — | **停用**；之後的驗證用自己每報存的 `history/` |

旁觀的三個拿掉，分母、票數、燈號都不變。

## 2. 逐個模式

### 2.1 DWD ICON global

| 項目 | 內容 | 出處 | 怎麼看的 |
| --- | --- | --- | --- |
| 網址 | `https://opendata.dwd.de/weather/nwp/v1/m/icon/p/<參數>/r/<起報>/s/PT<時效>H00M.grib2` | [清單頁](https://opendata.dwd.de/weather/nwp/v1/m/icon/p/) | 開過 |
| 舊網址 | `/weather/nwp/icon/grib/<HH>/…grib2.bz2` 在 2026-11-30 後停掉。**網路上多數範例還是舊的** | [icon-global.md](https://github.com/KnownStormChaser/master-weather-model-list/blob/main/models/nwp_models/global/germany/icon-global.md)（引 DWD 9/2 電子報） | 第三方；電子報本身沒開到 |
| 帳號 | 不用（「Access is granted without registration.」） | [README.txt](https://opendata.dwd.de/README.txt) | 開過 |
| 起報 | 00／06／12／18Z，伺服器只留最近 4 報 | 清單頁 | 開過 |
| 延遲 | 12/25 18Z 那報：20:38Z 開始、21:10Z 出齊（起報後 3 小時 10 分） | 清單頁的時間 | 開過 |
| 時效 | 06／18Z 到 120 小時；0–78 小時逐時、之後每 3 小時；陣風一路逐時 | 清單頁（`U_10M` 93 個檔、`VMAX_10M` 120 個檔） | 開過 |
| 00／12Z 的時效 | 到 180 小時 | icon-global.md | 第三方 |
| 格式 | GRIB2、一個檔一個欄位、CCSDS 壓縮、原生三角形網格 2,949,120 格（約 13 公里） | icon-global.md | 第三方 |
| 欄位 | 陣風、10 米風、總降水、降雪（格點與對流）、天氣碼；**沒有能見度** | 參數清單頁 | 開過 |
| 授權 | 「The Creative Commons BY 4.0 - Licence "CC BY 4.0" apply」 | [CDC Terms_of_use.pdf](https://opendata.dwd.de/climate_environment/CDC/Terms_of_use.pdf)（同一台伺服器，氣候資料區） | 開過 |
| 授權（全站） | 開放資料依 CC BY 4.0，要標出處 | DWD 的 legal notice 頁不讓工具讀；[source.coop](https://source.coop/dynamical/dwd-icon-grib) 有引用 | 第三方 |

CC BY 4.0 准許商業使用，條件是標出處、附授權連結、註明有修改。

檔案大小（12/25 18Z，清單頁，**開過**）：陣風 4.12 MB、`U_10M`／`V_10M` 各 3.91、總降水 1.8–2.9、兩種降雪各 0.4–0.65、
天氣碼 3.4–3.6、座標檔 2.6 MB。

### 2.2 JMA GSM

GISC Tokyo（日本氣象廳對外的資料站）有兩套：

| | 高解析 | 低解析 |
| --- | --- | --- |
| 網格 | 地面 0.25° | 1.25°（約 140 公里） |
| 大小 | 亞洲區域檔一個時效 4 MB | 一報一個檔約 140 MB（含高空各層） |
| 條件 | **要註冊**，而且「The information they contain/provide should not be re-distributed to any third party」 | 對外公開 |
| 出處 | [產品說明](https://www.wis-jma.go.jp/cms/gsm/product_information.html)、[條款](https://www.wis-jma.go.jp/cms/gisc_tokyo/terms_and_conditions.html)（開過） | 條款（開過）；大小是[第三方](https://github.com/ringsaturn/xue) |

- 同一份條款：「Commercial users are advised to contact the Japan Meteorological Business Support Center」（**開過**）
- 高解析的條件和「每報把數字寫進公開的 `latest.json`」合不起來
- 低解析的網格太粗，一格蓋掉好幾個海邊機場，拿來投風的票意義不大
- 氣象廳[網站的利用條款](https://www.jma.go.jp/jma/en/copyright.html)是 Public Data License 1.0、寫明和 CC BY 4.0 相容（**開過**），但
  GISC Tokyo 的條款另外管上面這些資料
- 氣象業務支援中心的付費方案沒有查

→ 建議拿掉。

### 2.3 Google WeatherNext 2 系集

- 原始檔在 Google Cloud Storage，要先核准。64 個成員各自一整張全球圖，照 Open-Meteo 公開程式碼裡寫的檔案結構算，一個成員一個時效
  未壓縮約 4 MB，一報 21 個時效 × 64 個成員約 5.6 GB（**算的**）
- 條款是 [GDM Real-Time Weather Forecasting Experimental Data Terms of Use](https://storage.googleapis.com/weathernext-public/terms-of-use.pdf)
  （2026-09-03 版，**全文讀過**），適用「less than 1 hour ago and the future」的資料；取點、挑時間、固定比例調整都算「unmodified」，
  只能照第 2 條分享
- 現在 `latest.json` 有 WN2 每格的風與達門檻比例；直接跟 Google 拿的話，這些數字要不要藏得和 WN3 一樣處理

→ 建議拿掉：WN3 已經有 Google 的一票，再接一次又大又要藏數字。拿掉後遠期關注（第 6–15 天）剩歐洲系集與 GEFS 兩套。

### 2.4 ECCC GEM（GDPS）

- `https://dd.weather.gc.ca/today/model_gdps/15km/<HH>/<時效>/`，GRIB2、一個檔一個欄位、0.15°；00／12Z 兩報，84 小時內逐時、之後每
  3 小時到 240 小時；有 10 米陣風、總降水、降水型態（官方文件的原始檔 [eccc-msc/open-data](https://github.com/eccc-msc/open-data)，
  12/18 版，**開過**）。檔案大小沒查到（目錄頁讀不到）
- 授權 2.1.1 版（2026 年 8 月）：「a worldwide, royalty-free, perpetual, non-exclusive licence to use the Information, **including for
  commercial purposes**」，要寫「Data Source: Environment and Climate Change Canada」（同一份原始檔，**開過**）

→ 條文最清楚的一個。旁觀模式不影響燈號，這次沒做。JMA 拿掉後想補一票，它是第一個候選，但要先照 HD33a 的做法比過準確度。

### 2.5 Météo-France ARPEGE

- `https://meteofrance-pnt.s3.rbx.io.cloud.ovh.net/pnt/<起報>/arpege/025/SP1/…`，GRIB2、0.25°、一天 4 報、到 102 小時
  （[data.gouv.fr](https://www.data.gouv.fr/datasets/paquets-arpege-resolution-0-25deg)，**開過**）
- 陣風、風、雨、雪都在 `SP1` 那包，一報約 0.7 GB；可以用 `Range` 但沒有索引檔（第三方）
- [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2.0)：「à des fins commerciales ou non」，要標出處（**開過**）

→ 只到 102 小時、一報 0.7 GB，又是旁觀，先拿掉。

### 2.6 CMA GRAPES

- `http://data.wis.cma.cn/DCPC_WMC_BJ/open/nwp/gmf_gra/`，GRIB2、0.125°、一個時效約 1.3–1.4 GB（第三方）
- 第三方紀錄寫「No CC-style license is published for this specific product」；Open-Meteo 的[授權頁](https://open-meteo.com/en/licence)
  把 CMA 標成 CC BY（**開過**）。沒找到中國氣象局自己對這個產品的授權頁
- Open-Meteo 的 [CMA 頁](https://open-meteo.com/en/docs/cma-api)寫 CMA 的下載服務最近「heavily overloaded」（**開過**）

→ 找不到原機構的授權，拿掉。

### 2.7 Previous Runs（HD33a）

`python -m hongthai.events backfill-openmeteo` 只在事件後手動跑，補 UKMO、GEM、ARPEGE、CMA 提前 0–5 天的預報給報告用。DWD 只留 4 報、
data.gouv.fr 約 15 天（第三方），沒查到「提前幾天的預報」的官方歸檔。之後的驗證用 `data` 分支每報存的 `history/<時間>.json`。
已經存的 `backfill/` 檔不用動。

## 3. 拿掉以後的分母與燈號

風的分母（`tests/test_icon_dwd_hd64.py` 有測；日本、南韓的機場沒有 WN3，各少 1）：

| `OPENMETEO_MODE` | 判高的分母 → 要幾票 | 判中的分母（不含系集）→ 要幾票 |
| --- | --- | --- |
| `openmeteo`（現在） | 9 → 5 | 7 → 4 |
| `direct`（留 ICON） | 7 → 4 | 6 → 3 |
| `off`（六個都拿掉） | 6 → 3 | 5 → 3 |

- 雨：現在 7 個模式投（含 WN3 有雨量時），`direct` 6、`off` 5
- 雪：現在 5 個（IFS、GFS、AIFS、ICON、JMA），`direct` 4、`off` 3
- 霧：一直只有 GFS，不變
- 遠期關注：三套變兩套，`wn2Ens` 每格是 `null`

**用真的資料重算**（`data` 分支 2026-11-11–12/25，每天取兩報共 90 報，扣掉 Open-Meteo 不完整的 6 報，剩 84 報、103,080 格）。做法：用每報存的各模式
等級重新投票；WN3 公開的只有整體等級，當成它風的等級。不拿掉任何模式時，算出來和當時的模式層等級 103,075／103,080 格一樣。

網頁燈號（官方層決定的格不受影響，剩 81,981 格；現在低 78,344、中 3,500、高 137）：

| 變化 | `direct` | `off` |
| --- | --- | --- |
| 低 → 中 | 128 | 381 |
| 低 → 高 | 2 | 5 |
| 中 → 高 | 71 | 106 |
| 中 → 低 | 225 | 30 |
| 高 → 中 | 32 | 24 |
| 高 → 低 | 3 | 5 |
| 合計 | 461（0.56%） | 551（0.67%） |

- `direct`：亮燈（中以上）3,637 → 3,539 格，少約 3%
- `off`：3,637 → 3,988 格，多約 10%
- 這是「等級變了幾格」，不是「變準或變不準」。這段期間沒有颱風直接影響的大事件，颱風時的變化可能更大
- 這裡假設 DWD 直接下載的 ICON 和 Open-Meteo 的一樣；實際會有小差別（第 4 節）

## 4. 直接下載的 ICON 和現在有什麼不同

| | 經 Open-Meteo | 直接下載 |
| --- | --- | --- |
| 陣風 | 6 個小時全看 | 6 個小時全看（HD69 起；以前只看第 3、6 小時，會漏掉尖峰） |
| 風向 | 逐時 | 格頭、格尾；中間用兩個向量平均 |
| 格點 | 換到規則網格，挑高度接近的陸地 | 原生網格最近的一格，海邊機場可能是海上的格 |
| 降雪 | 依氣溫修正過 | DWD 原始值 |
| 天氣碼 | 逐時 | 只有 11–3 月、北方有雨的格，看格尾 |

下載量（HD69 陣風改逐時以後，照清單頁的大小算；實測見下面）：

| | 檔數 | 大小 |
| --- | --- | --- |
| 平常 | 227–232 | 740–750 MB |
| 冬天（最多） | 247–252 | 約 820 MB |
| 全部逐時都抓（沒有採用） | 約 400 | 約 1.3 GB |

- **實測**（HD68，12/26 在 GitHub Actions 跑一次）：167 個檔、480 MB、13.7 秒、沒有缺檔；和同一報的 Open-Meteo ICON 比 1,387 格，陣風差中位數 0.0 節、
  最大 17.1 節
- **陣風逐時的實測**（12/30，run 52706946643）：242 個檔、793 MB、16.8 秒、沒有缺檔
- 實測前的估計：解碼在 2 核開發機上，用同樣格數的假資料量，一個檔 0.05 秒，150 個檔約 8 秒；其他都是下載時間
- 預算 180 秒，和 Open-Meteo 的 150 秒不會同時用到，所以整個流程的上限多 30 秒
- 現在其他模式一報合計約 340 MB，開了以後大約變三倍多。公開 repo 的 Actions 分鐘數不計費

## 5. 其他選項（這次沒做）

- **買 Open-Meteo 的商業方案**：[價格頁](https://open-meteo.com/en/pricing)（**開過**）——Standard 可商用，但不含系集與 Previous Runs；
  Professional 以上才有。頁面沒寫價錢。Standard 就能保留 ICON、JMA GSM 與三個旁觀模式，只少 WN2
- **Open-Meteo 放在 AWS 的資料庫**：[AWS 的登記頁](https://registry.opendata.aws/open-meteo/)寫授權 CC BY 4.0，沒有列其他限制
  （**開過**）；[免費 API 的條款](https://open-meteo.com/en/terms)寫的是「free API services」。兩邊字面上是不同的服務，能不能這樣用要問
  Open-Meteo。這樣做還是靠 Open-Meteo，所以沒有放進實作

## 6. 各來源條款裡和「商業使用」有關的字句

| 來源 | 字句 | 怎麼看的 |
| --- | --- | --- |
| [Open-Meteo 免費 API](https://open-meteo.com/en/terms) | 「You may only use the free API services for non-commercial purposes.」非商業的例子：「Private or non-profit websites or apps that do not have subscriptions or advertising.」商業的例子：「Websites or apps that have subscriptions or display advertisements」「Commercial products or promotional activities」。額度照 IP 與應用程式算 | 開過 |
| [Google WeatherNext 3／2 即時資料](https://storage.googleapis.com/weathernext-public/terms-of-use.pdf) | 全文沒有 commercial 這個詞。准許的用途：「any internal purpose」、照第 3 條做並分享加值服務。看不出原始數字的加值可以公開；「not intended for consumer use」；不能在日本、南韓等限制國家提供；Google 可以提前一個月通知開始收費 | 全文讀過 |
| [WeatherNext 聲明頁](https://developers.google.com/weathernext/guides/disclaimers) | WN2 在 Google Cloud 代管的版本：不能「develop a similar or competing product or service」 | 開過 |
| [ECMWF 開放資料](https://www.ecmwf.int/en/forecasts/datasets/open-data) | 「the data may be redistributed and used commercially, subject to appropriate attribution」 | 開過 |
| [NOAA（GFS，AWS）](https://registry.opendata.aws/noaa-gfs-bdp-pds/) | 「open to the public and can be used as desired」；不能暗示 NOAA 背書 | 開過 |
| [AviationWeather.gov](https://aviationweather.gov/data/api/) | 沒提商業使用；每分鐘最多 100 次 | 開過 |
| [data.gov.hk](https://data.gov.hk/en/terms-and-conditions)（天文台、香港機場航班） | 「for both commercial and non-commercial purposes on a free-of-charge basis」，要標出處 | 開過 |
| [政府資料開放授權條款](https://data.gov.tw/license)（氣象署、台灣各機場航班） | 第二條「不限目的」、可以再轉授權；第三條要附顯名聲明，沒附視為自始沒有授權 | 開過 |
| [日本氣象廳](https://www.jma.go.jp/jma/en/copyright.html)（警報、颱風） | Public Data License 1.0，和 CC BY 4.0 相容；另外提醒《氣象業務法》第 17 條（預報業務許可）、第 23 條（警報） | 開過 |
| [WMO SWIC](https://severeweather.wmo.int/note.html) | 「free for re-use by media or other websites」，要寫發布機關；沒提商業使用 | 開過 |
| [TDX](https://tdx.transportdata.tw/term) | 頁面內容要瀏覽器才會出來 | 沒開到 |
| [澳門數據開放平台](https://data.gov.mo/)（地球物理氣象局、民航局） | 頁面內容要瀏覽器才會出來 | 沒開到 |
| OurAirports、OpenStreetMap、字型 | 公有領域、ODbL、OFL | 這次沒重看，照技術說明「資料來源與授權」 |

## 7. 切換的步驟

**2026-12-30 比對後的結論是先不要切**，更新過的步驟與退回方法在 [2026-12-30-direct-compare.md](2026-12-30-direct-compare.md)。

1. 試抓：在 GitHub Actions 看「試抓 DWD ICON（每天與手動）」（`dwd-trial.yml`，HD68；2027-01-13 以前每天自動跑一次，也可以手動按；只印在 log，和同一報的 Open-Meteo ICON 比）。
   或在連得到 DWD 的電腦上跑（不用金鑰、不寫檔、不連 Open-Meteo），`latest.json` 用當時網站上的那份：

   ```
   curl -o latest.json https://duadoapp.github.io/hongthai/latest.json
   python -m hongthai.sources.icon_dwd --airports airports.json --latest latest.json
   ```

   看 `seconds`（要明顯小於 180）、`missing`（要是空的）、`compare`（陣風差的中位數應該在幾節以內）
2. Duado 網頁先改：ICON 的出處現在寫「經 Open-Meteo」，要能依 `sources.icon.attribution` 改成 DWD；少掉的模式列、
   `sources.icon`、`sources.openmeteo.error: "disabled"`、遠期關注少一套都要看過
3. repo 的 Variable `OPENMETEO_MODE` 設成 `direct`（build、longrange、events 三支 workflow 都讀它）
4. 看下一報 `history/timing/` 的 `icon` 那行（`ok`、`seconds`、`bytes`、`missing`）與 `runs.icon`
5. 要退回：刪掉那個 Variable，下一報就和現在一樣

切換後公開的檔裡，`runs` 的鍵一個都不少（拿掉的是 `null`），既有欄位的名稱與型別都沒變；頂層 `models` 與每格 `models[]` 會少掉拿掉的模式。
