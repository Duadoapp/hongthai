# R2（唯讀，給 Codex 或 Antigravity）：三支 workflow 與推送腳本的第二意見審查

**唯讀：不改任何檔、不開 PR、不 commit。** 產出是一份 Markdown 回報（貼在對話裡）。

範圍：`.github/workflows/build.yml`、`events.yml`、`longrange.yml`、`ci.yml`、`tools/push_data.sh`、`tests/test_workflow_build.py`、`tests/test_workflow_events.py`、
`cloudflare/trigger/`。背景在 `docs/prompts/2026-11-10-HD45-build-publish-split.md`、`2026-11-13-HD51-events-publish-split.md`、
`docs/worklog/2026-11-14.md`（已知的小事：publish 已推上去卻標紅、又被「Re-run failed jobs」時 `.jsonl` 的 union 合併可能出現重複行）。

請找：

1. 權限與 secrets：有沒有哪個 job 同時拿得到來源／AI 的金鑰與可寫 repo 的 token；`pull_request` 觸發的 workflow 拿不拿得到 secrets；action 是不是都釘 commit SHA
2. patch artifact 這條路：build／collect job 被動手腳時，publish job 套 patch 能不能寫到 `data` 分支以外、能不能執行到程式（hook、filter、attributes、路徑穿越、symlink）
3. 並行與重試：`build`、`events`、`longrange` 同時推 `data` 的 rebase 重試有沒有會掉資料或卡死的順序；上面那個重複行的情況實際會怎麼發生、最小的修法
4. WeatherNext 3：未來時段的數值不能出現在公開的地方（Actions 日誌、artifact、`data` 分支、Pages）——workflow 層有沒有會漏的地方
5. Cloudflare Worker：PAT 的權限範圍、被重放或被第三方觸發的可能

每個發現寫：嚴重度（高／中／低）、檔名與行號、具體情境、建議的最小修改。沒有問題的項目也寫一句「看過、沒有」。
