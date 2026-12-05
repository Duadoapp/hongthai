# HD57：發布 job 不再照單全收收集端的 patch（R2 審查的發現）

模型：Fable 5.2，強度高（牽動三支流程）。只動 `.github/workflows/build.yml`、`events.yml`、`longrange.yml` 的 publish job 與 concurrency、
`tools/push_data.sh`、新增 `tools/` 下的檢查腳本、`tests/test_workflow_*.py` 與新測試、`docs/` 裡講這三支流程的說明。
**不要碰** `src/`、`airports.json`、`cloudflare/`、build／collect job 的步驟（HD53、HD56 同時在改；HD56 會在 `build.yml` 的 build job 加一步檢查，
和它衝突時我來解）。排程、觸發方式、輸入都不改。

先讀：三支 workflow 的 publish job、`tools/push_data.sh`、`data` 分支的 `.gitattributes`
（`git fetch --depth 1 origin +refs/heads/data:refs/remotes/origin/data` 之後 `git show origin/data:.gitattributes`）、
`tests/test_workflow_events.py`、`tests/test_workflow_longrange.py`、HD45／HD51／HD54 的提示詞。

## 背景

HD45／HD51／HD54 把流程拆成「有金鑰、只讀」的收集 job 與「沒金鑰、可寫」的發布 job。但發布 job 完全相信 artifact：`base`、patch、`tree`
三個都是收集端給的，彼此吻合就過。收集端要是被動了手腳（例如某個相依套件），可以刪改 `data` 上任意檔案、加 symlink、改 `.gitattributes`；
`build.yml` 的 Pages artifact 也是整個 `public/` 照收。

## 要做的

1. **`base` 要在 `data` 的歷史上**：發布 job 自己抓遠端 `data`，確認 `base` 是它的祖先（或就是它）；不是就失敗。
   淺抓取要抓夠深（或用 `gh api .../compare`）——選一個可靠的做法，並考慮 `data` 第一次建立（`base` 是空的）的情況
2. **每支流程一張允許清單**：套完 patch 之後、commit 之前，列出這次變更的每個路徑與狀態（`git diff --cached --name-status -z` 加檔案模式），
   用一支放在 `tools/` 的檢查腳本（shell 或只用標準函式庫的 Python；發布 job 照舊不裝套件、不跑 `src/` 的程式）比對：
   - 路徑要符合那支流程的清單（從 `data` 分支最近幾十個 commit 與程式寫檔的地方整理出來：`build`、`events`、`longrange` 各自寫哪些目錄與副檔名；
     清單寫在腳本或一個資料檔，測試要蓋到）
   - 只能是一般檔案（模式 `100644`）；symlink（`120000`）、可執行檔、submodule 一律拒絕
   - `.gitattributes` 不能動；真的需要動時改這張清單，不由 artifact 決定
   - 哪些路徑可以**刪除或修改**、哪些只能**新增**，照各流程實際的行為訂（例如 `.jsonl` 是往後加、歷史快照只新增）；
     拿不準的寫在 PR 說明讓我決定，先從嚴
   - 不合就失敗、不推、不發布 Pages；訊息只印路徑與原因
3. **Pages artifact**：`build.yml` 上傳前（build job）與發布前能檢查的地方，拒絕 `public/` 裡的 symlink 與清單外的檔案類型。
   發布 job 拿到的是已經打包的 artifact——能不能在發布端驗，查清楚再決定；做不到就在 build 端擋並寫明限制
4. **`push_data.sh` 重跑不重複加行**：`data` 已推上去、但後面的步驟（例如 Pages）失敗後重跑同一個 artifact 時，`.jsonl`（`merge=union`）可能多一份重複的行。
   commit 訊息加一個同一份 artifact 重跑時不變的識別（例如 `tree` 與 `base` 的雜湊，寫成 trailer）；推之前先看遠端 `data` 最近的 commit 有沒有同一個識別，
   有就當作已推、直接成功
5. **rebase 衝突不要整批丟掉**：兩邊同時新增同一個「已存在就跳過」的檔（颱風路徑檔，`src/hongthai/tracks.py` 的補抓與例行 build）時，
   現在會衝突、重試四次同樣的衝突、最後整批沒推。改成這類路徑衝突時保留遠端已發布的版本、其餘照推；只限允許清單裡標成「先到先贏」的路徑，別的衝突照舊失敗
6. **`events` 的 concurrency**：排隊中的 run 會被後到的取代（手動補抓最長 90 分鐘）。查 GitHub 現在的文件有沒有保留排隊的設定
   （R2 提到 `queue: max`，**先確認這個鍵真的存在再用**）；沒有就不改，在 PR 說明寫現況與風險

## 一定要保住的行為

- 正常的每一報、每小時觀測、遠期關注照常發布（用 `data` 分支最近的真實 commit 當測試案例：每一種流程至少一個要通過檢查）
- 發布 job 沒有 secrets（`GITHUB_TOKEN` 除外）、action 都釘 SHA、權限不加大
- 失敗時標紅

## 回報時要附

- 三張允許清單與依據、每一項的攻擊前後對照（原本會過、現在會擋的 patch 範例，用測試表示）
- 做不到或決定不做的項目與理由；和提示詞不一樣的地方；R2 講得不對的地方直接說

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
