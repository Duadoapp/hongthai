<p align="center">
  <a href="https://duado.app/hongthai/"><img src="https://duadoapp.github.io/hongthai/og/tpe.png" alt="HongThai 分享預覽圖：桃園機場未來 5 天的停飛風險（每報自動更新）" width="720"></a>
</p>

<h1 align="center">HongThai 風颱</h1>

<p align="center">
  <b>未來 5 天，哪些機場可能停飛</b><br>
  台灣、港澳、中國、日韓、東南亞與西太平洋 73 個機場的停飛風險預報
</p>

<p align="center">
  <a href="https://duado.app/hongthai/"><b>duado.app/hongthai</b></a>
  ・免費・每天更新四次
</p>

<p align="center">
  <a href="https://github.com/Duadoapp/hongthai/actions/workflows/build.yml"><img alt="build" src="https://github.com/Duadoapp/hongthai/actions/workflows/build.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white">
  <img alt="GitHub Pages" src="https://img.shields.io/badge/資料-GitHub%20Pages-222?logo=github">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/授權-MIT-5CC8E8"></a>
</p>

---

## 看得到什麼

<p align="center">
  <img src="docs/readme/overview.png" alt="HongThai 網頁：颱風路徑與暴風圈、各等級機場數" width="900">
</p>

- 🛫 **73 個機場、十一個地區**：台灣、華東、華南・港澳、華北・東北、沖繩、日本、北海道・東北・北陸、韓國、越南、菲律賓、關島・帛琉
- 🕕 **每 6 小時一格，看未來 5 天**：時間一律是機場當地時間
- 🌬️ **四種天氣**：強風（含分跑道的側風）、大雨／雷雨、大雪／結冰、濃霧／低雲
- 📡 **30 小時內看官方**：機場天氣預報（TAF）與各地氣象機關的警報；之後由多個天氣模式投票
- 🤖 **兩個 AI 評論員**：Claude 與 Gemini 各自讀同一份數據，給自己的等級與短評，跟規則燈並排
- 🌀 **颱風**：路徑與暴風圈地圖，推算哪些機場會進暴風圈、什麼時候進
- ✈️ **已確認停飛**：機場公布的取消班次直接標出來
- 🔭 **遠期關注**：第 6–15 天只看系集成員的同意比例，有訊號才出現

<table>
  <tr>
    <td width="66%"><img src="docs/readme/airports.png" alt="機場卡：每 6 小時一格的燈號時間軸"></td>
    <td><img src="docs/readme/mobile.png" alt="手機版" width="260"></td>
  </tr>
</table>

<sub>上面的畫面用的是網頁內建的範例資料；即時的燈號請到 <a href="https://duado.app/hongthai/">duado.app/hongthai</a>。最上面那張分享預覽圖是每報自動產生的真實資料。</sub>

## 怎麼運作

```mermaid
flowchart LR
  A["官方資料<br>TAF, METAR, 各地警報"] --> C
  B["天氣模式<br>ECMWF, GFS, ICON, GSM"] --> C
  C["GitHub Actions<br>每天四次 build"] --> D["規則燈<br>Claude 與 Gemini 評論"]
  D --> E["latest.json 與分享預覽圖<br>GitHub Pages"]
  E --> F["duado.app/hongthai"]
```

- 資料端（這個 repo）：Python，每天四次抓官方資料與模式預報、算出每個機場每一格的等級，輸出 `latest.json` 與每個機場的分享預覽圖，發布在 GitHub Pages
- 網頁端：在 [Duado](https://duado.app) 的網站裡，讀 `latest.json` 畫出列表、機場頁與颱風地圖
- 排程：Cloudflare 排程 Worker 準時觸發，GitHub 自己的排程當備援

## 開放的資料

每一報算完的結果都是公開的靜態檔，放在 GitHub Pages，不用金鑰：

| 檔案 | 內容 |
| --- | --- |
| [`latest.json`](https://duadoapp.github.io/hongthai/latest.json) | 73 個機場、每 6 小時一格的等級與原因，各天氣模式的數字，官方警報，AI 評論 |
| `typhoons.json` | 颱風的過去路徑、預報路徑與暴風圈，哪些機場會進暴風圈 |
| `longrange.json` | 第 6–15 天的遠期關注 |
| `og/<機場>.png` | 每個機場的分享預覽圖 |

欄位定義與範例在 [技術說明「輸出」](docs/technical.md#輸出)。要拿去用的話請注意：程式是 MIT 授權，但資料是從很多氣象機關與模式整理來的，各有各的授權與標註要求（見下面「資料來源與授權」）。

## 自己跑一次

需要 Python 3.12 以上。

```sh
git clone https://github.com/Duadoapp/hongthai.git
cd hongthai
pip install ".[dev]"
python -m hongthai.build      # 產生 public/latest.json 與 data/（歷史紀錄）
pytest -q
ruff check . && ruff format --check .
```

- 不設任何金鑰也跑得起來：需要金鑰的來源（中央氣象署、TDX、AI 評論、WeatherNext 3）會自動略過，其餘照算
- 一報要下載幾百 MB 的模式資料，視網路與來源狀況約幾分鐘到半小時
- 每個來源的時間預算、失敗時怎麼降級，見 [技術說明「怎麼跑」](docs/technical.md#怎麼跑)

## 專案結構

```
src/hongthai/
  build.py        一報的主流程：抓資料 → 算等級 → 輸出
  assess.py       規則燈：強風與側風、大雨／雷雨、大雪／結冰、濃霧／低雲
  sources/        每個資料來源一個檔（ECMWF、GFS、AIFS、Open-Meteo、DWD ICON、TAF／METAR、各地警報、航班）
  typhoons.py     颱風路徑、暴風圈與機場進圈時間
  longrange.py    第 6–15 天的遠期關注
  ai/             Claude 與 Gemini 的評論
  og.py           分享預覽圖
  events.py       颱風、大雪等事件期間的資料保存，給事後驗證用
tests/            單元測試（用存下來的真實回應當 fixture）
tools/            驗證與校準報表
cloudflare/       準時觸發排程的 Worker
docs/             技術說明、排程設定、開發日誌
.github/workflows/
  build.yml       每天四次的主要預報
  events.yml      每小時的事件資料保存
  longrange.yml   每天一次的遠期關注
  ci.yml          測試與 lint
```

## 怎麼驗證準不準

預報類的工具最怕自己說自己準，所以這個專案把每一報都存下來，事後拿實際發生的事來比：

- 每一報的完整輸出都留在 `data` 分支
- 颱風或大雪期間，另外每小時保存觀測、警報與機場公布的實際取消班次
- `tools/` 裡的報表拿預報對實際結果，檢查每個等級說了幾次、中了幾次

做法與目前的結果寫在 [技術說明「事件保存」](docs/technical.md#事件保存hd20)。

## 參與

歡迎開 issue 或送 PR，特別是這幾類：

- 某個機場的等級明顯不合理（請附機場、時間與當時的實際狀況）
- 想加的機場或地區
- 某個資料來源的格式變了、壞了
- 某地氣象機關的警報還沒接上

送 PR 前請先跑過 `pytest -q` 與 `ruff check .`。新的資料來源請附存下來的真實回應當測試資料，並在技術說明的「資料來源與授權」補上出處與授權。

## 資料來源與授權

程式碼採 [MIT 授權](LICENSE)。資料來自下列公開來源，完整清單、各自的授權與標註方式見 [技術說明「資料來源與授權」](docs/technical.md#資料來源與授權)：

- **天氣模式**：ECMWF 開放資料（HRES、系集、AIFS；CC BY 4.0，© ECMWF）、NOAA GFS／GEFS／AIGFS、經 Open-Meteo（CC BY 4.0）取得的 DWD ICON、JMA GSM 等、Google WeatherNext
- **機場預報與觀測**：AviationWeather.gov 的 TAF、METAR
- **各地警報**：中央氣象署、日本氣象廳、香港天文台、澳門地球物理氣象局、美國國家氣象局、WMO 惡劣天氣資訊中心（中國氣象局、韓國氣象廳、菲律賓 PAGASA）
- **航班狀態**：香港機管局、桃園、松山、高雄機場、澳門民航局的開放資料，以及交通部 TDX
- **機場與跑道**：OurAirports、© OpenStreetMap contributors（ODbL）

## English

**HongThai** (風颱, "typhoon" in Taiwanese) is a free, five-day **flight disruption risk** forecast for 73 airports across Taiwan, Hong Kong & Macau, China, Okinawa, Japan, Korea, Vietnam, the Philippines, Guam and Palau. Live site: [duado.app/hongthai](https://duado.app/hongthai/?lang=en).

### What it does

- Rates every 6-hour slot over the next five days for each airport, in local airport time
- Covers four hazards: strong wind (including per-runway crosswind), heavy rain and thunderstorms, snow and ice, fog and low cloud
- Uses official sources for the first 30 hours (aerodrome forecasts and national weather warnings), then a vote across several global weather models
- Tracks typhoons: past and forecast track, wind radii, and when each airport enters the storm
- Shows confirmed cancellations published by airports
- Lets Claude and Gemini each read the same data and give an independent rating, shown next to the rule-based one
- Flags days 6–15 only when enough ensemble members agree

### How it works

This repository is the data pipeline, written in Python. Four times a day a GitHub Actions workflow fetches the official data and model output, rates every airport and slot, and publishes static files on GitHub Pages. A Cloudflare scheduled Worker triggers the runs on time, with GitHub's own schedule as a fallback. The website that renders the data lives in the [Duado](https://duado.app) site.

### Open data

No key needed:

- [`latest.json`](https://duadoapp.github.io/hongthai/latest.json): ratings and reasons per airport and slot, per-model numbers, warnings, AI commentary
- `typhoons.json`, `longrange.json`, and a share image per airport

The code is MIT-licensed. The data is derived from many weather agencies and models, each with its own licence and attribution terms; see the source table in [docs/technical.md](docs/technical.md#資料來源與授權) (in Chinese) before reusing it.

### Run it yourself

Requires Python 3.12 or later.

```sh
git clone https://github.com/Duadoapp/hongthai.git
cd hongthai
pip install ".[dev]"
python -m hongthai.build      # writes public/latest.json and data/
pytest -q
ruff check . && ruff format --check .
```

It runs without any API keys: sources that need one are skipped and the rest still produce a forecast.

### Verifying the forecasts

Every run is archived on the `data` branch. During typhoons and heavy snow the pipeline also saves hourly observations, warnings and the cancellations airports actually announced. Reports under `tools/` compare past forecasts with what happened, to check how often each rating level was right.

### Contributing

Issues and pull requests are welcome, especially reports of ratings that look wrong for a specific airport and time, requests for new airports, broken data sources, and warning feeds that are not yet connected. Please run `pytest -q` and `ruff check .` before opening a pull request. Most of the documentation and code comments are in Traditional Chinese; issues in English are fine.

---

> **免責／Disclaimer**：這是用公開氣象資料自動算的參考資訊，預報有誤差。航班是否停飛以航空公司與機場公告為準，
> 依此做的任何決定由使用者自行負責。This is automated reference information and forecasts can be wrong. Always follow your airline and airport; any decision based on it is your own responsibility.
