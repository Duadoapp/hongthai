# HD54：`longrange.yml` 比照 HD45／HD51 拆成 collect／publish 兩個 job

模型：Opus，強度高。只改 `.github/workflows/longrange.yml`、新增 `tests/test_workflow_longrange.py`、`docs/cloudflare-trigger.md` 的說明。
**README 不要改**（同時在跑的 HD52 會大改 README；要補的說明寫在 PR 說明，主對話之後補）。不改 Python 程式、排程、觸發方式與 `trigger` 輸入。
`build.yml`、`events.yml`、`airports.json`、`src/` 都不要碰。

先讀：`.github/workflows/longrange.yml`、**HD51 的做法**（`events.yml`、`tests/test_workflow_events.py`、PR #187 的說明：
`gh api repos/Duadoapp/hongthai/pulls/187 --jq .body`）、`tools/push_data.sh`、`docs/prompts/2026-11-13-HD51-events-publish-split.md`。

## 目標

和 HD51 同一個形狀：collect job 只讀（`contents: read`、沒有可寫的 token）、跑 `python -m hongthai.longrange`、把 `data` worktree 的變更包成 patch artifact
（1 天到期）；publish job 沒有 secrets、不裝 Python 套件、不跑這個 repo 的 Python，套 patch、核對 tree、照 `push_data.sh` 推 `data`。

## 一定要保住的行為

1. `--skip-done`（Cloudflare Worker 與 GitHub cron 都觸發時，後到的那次這個基準日出過就跳過）：跳過時沒有變更、publish 不跑
2. 手動按（`trigger: manual`）一律照跑
3. `longrange` 不讀 WeatherNext 3，artifact 裡只有 `longrange.json` 這類本來就要公開的檔——確認並寫在 PR 說明
4. `concurrency`、失敗時標紅、`timeout-minutes` 的效果照舊；action 釘完整 commit SHA（沿用 `events.yml` 釘的版本）
5. 測試比照 `tests/test_workflow_events.py`：collect 沒有 `contents: write`、publish 沒有引用 `secrets.`（除了 `GITHUB_TOKEN`）、action 都釘 SHA

## 回報時要附

- 權限與 secrets 的前後對照、合併後第一次 run（19:47 Worker 觸發那次）要看什麼的清單、README 要補的句子
- 和提示詞不一樣的地方

本機 `ruff check .`、`ruff format --check .`、`pytest -q` 全過才推，盡量一次推完。
開 PR 之後：`gh pr checks --watch` 等 CI，紅了自己修並推到同一個分支（最多三輪），全綠時告訴我；
不要自己合併，我會先請主對話審查。
