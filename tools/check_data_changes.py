#!/usr/bin/env python3
"""發布 job 推 `data` 分支之前，逐一核對這次變更的路徑、狀態與檔案模式（HD57）。

只用標準函式庫、不 import 這個 repo 的程式；發布 job 用 `python3 -I` 跑（不讀環境變數、不把目前
目錄與腳本目錄放進 `sys.path`）。由 `tools/push_data.sh` 呼叫，在 `data` 分支的 worktree 裡執行：

    check_data_changes.py check <流程>              # index 對 HEAD（commit 之前）
    check_data_changes.py check <流程> <舊> <新>    # 兩個 commit（rebase 之後、推之前）
    check_data_changes.py first-wins                # stdin 的路徑（NUL 分隔）裡「先到先贏」的

`<流程>` 是 `push_data.sh` 的第一個參數：`data`（`build.yml`）、`events`、`longrange`。

收集端（build／collect job）給的 patch 只當資料：不在這張清單裡的變更一律拒絕，訊息只印路徑與
原因。

- 路徑要整條符合那支流程的清單（`RULES`）
- 只能是一般檔案（模式 `100644`）；symlink（`120000`）、可執行檔（`100755`）、
  submodule（`160000`）都拒絕
- 不能刪檔、不能換檔案類型（三支流程都不刪 `data` 上的檔；`data` 分支 655 個 commit 沒有
  一次刪除）
- 每條規則一種寫法：
  - `NEW`：只能新增（歷史快照、原始回應、路徑檔：已經發布的不再改）
  - `APPEND`：新增，或往後加（`.jsonl`：舊內容必須原封不動是新內容的開頭）
  - `REWRITE`：新增，或整份改寫（`latest.json` 這類每次重寫的檔、當天合併重寫的統計）
- `.gitattributes` 不能動。唯一的例外是新增 `history/tdx/.gitattributes`（`sources/tdx.py`
  第一次寫呼叫紀錄時建），而且內容必須和這裡釘的一模一樣（`PINNED`）——要改 attributes 就改
  這張清單，不由 artifact 決定
- `first_wins`：兩支流程都可能新增、而且「已存在就跳過」的檔（颱風路徑檔：例行 build 與
  `events` 的 backfill-tracks）。`push_data.sh` rebase 之前發現遠端已經有同一個檔，就保留
  遠端那份、其餘照推

清單的依據（`data` 分支到 2026-12-05 的 655 個 commit 逐一統計，加上程式寫檔的地方）寫在各條
規則旁邊。程式多寫一種檔時要來這裡加一條；`tests/test_check_data_changes.py` 會拿 `src/` 裡的
檔名樣式來對。
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from typing import NamedTuple

NEW, APPEND, REWRITE = "new", "append", "rewrite"
REGULAR = "100644"
ABSENT = "000000"

STAMP = r"\d{8}T\d{4}Z"  # 20261205T2115Z
DATE = r"\d{4}-\d{2}-\d{2}"
MONTH = r"\d{4}-\d{2}"
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
EVENT = r"history/events/[A-Za-z0-9_-]+"  # `config._EVENT_ID`
# 兩支流程都可能新增、已存在就跳過的路徑檔（`tracks._job`）。wn3 的路徑檔不在內：例行 build 在
# `vote`／`private` 模式不寫，只有 `events` 的補抓會寫（而且會覆寫）
SHARED_TRACKS = r"(?:ifs|ifs-ens|gfs|aigfs|aifs)"


class Rule(NamedTuple):
    pattern: str
    op: str
    first_wins: bool = False


# `sources/tdx.py` 的 `GITATTRIBUTES`；只有這個路徑、這個內容、這兩支流程可以新增
PINNED = {"history/tdx/.gitattributes": (b"*.jsonl merge=union\n", ("data", "events"))}

_TDX = [
    # `sources/tdx.py` `CallLog.record`：build 與 events 都往同一個月的檔追加（`merge=union`）
    Rule(rf"history/tdx/calls-{MONTH}\.jsonl", APPEND),
]
_TRACKS = Rule(rf"{EVENT}/tracks/{STAMP}-{SHARED_TRACKS}\.json", NEW, first_wins=True)

RULES: dict[str, list[Rule]] = {
    # build.yml（`python -m hongthai.build`；commit 訊息 `data: …`）
    "data": [
        Rule(r"latest\.json", REWRITE),  # `build.run` 每報重寫
        Rule(r"typhoons\.json", REWRITE),  # `build.write_typhoons`
        Rule(r"typhoon_names\.json", REWRITE),  # HD34d：名稱表查不到時自動更新
        Rule(rf"history/{STAMP}\.json", NEW),  # 每報的結果
        Rule(rf"history/raw/{DATE}/\d{{4}}Z-{SLUG}\.json", NEW),  # 各來源的原始回應
        Rule(rf"history/timing/{MONTH}\.jsonl", APPEND),  # `build.Timing`
        Rule(rf"history/gustfactor/{MONTH}\.jsonl", APPEND),  # `gustfactor.append_samples`
        Rule(r"history/gustfactor/latest\.json", REWRITE),
        Rule(rf"history/cancellations/{DATE}\.json", REWRITE),  # `cancellations.store` 合併重寫
        Rule(r"history/cancellations/unknown-statuses\.json", REWRITE),
        Rule(rf"history/ai/{DATE}\.json", REWRITE),  # `ai.run.store_records` 當天合併重寫
        Rule(rf"history/ai/calls-{DATE}\.json", REWRITE),
        Rule(rf"{EVENT}/{STAMP}\.json", NEW),  # `events.snapshot`
        _TRACKS,
        # `wn3report.write_event_files`（`report-only`：已經有就跳過）
        Rule(rf"{EVENT}/tracks/{STAMP}-wn3\.json", NEW),
        Rule(rf"{EVENT}/wn3/{STAMP}\.json", NEW),
        # HD66 `observations`：北方機場的 METAR 與往返航班
        Rule(rf"history/observations/(?:metar|flights)/{DATE}\.jsonl", APPEND),
        *_TDX,
    ],
    # events.yml（`python -m hongthai.events …`）
    "events": [
        Rule(rf"{EVENT}/{STAMP}\.json", NEW),  # `events.backfill`（已存在的跳過）
        Rule(rf"{EVENT}/metar/{DATE}\.jsonl", APPEND),
        Rule(rf"history/observations/metar/{DATE}\.jsonl", APPEND),  # HD66：`backfill-metar`
        Rule(rf"{EVENT}/position/(?:jma|jtwc)-{DATE}\.jsonl", APPEND),
        Rule(rf"{EVENT}/position/raw/jtwc-{STAMP}\.txt", NEW),  # JTWC 原文
        Rule(rf"{EVENT}/flights/{DATE}\.jsonl", APPEND),
        Rule(rf"{EVENT}/backfill/openmeteo-{SLUG}\.jsonl", APPEND),
        _TRACKS,
        # `wn3report.backfill`：過了 1 小時的格變多就重抓、覆寫事件檔與路徑檔；
        # `wn3private._event_copies`：搬家時把截過的那份換成完整的
        Rule(rf"{EVENT}/tracks/{STAMP}-wn3\.json", REWRITE),
        Rule(rf"{EVENT}/wn3/{STAMP}\.json", REWRITE),
        Rule(rf"history/wn3/{STAMP}\.json", NEW),  # `wn3private.archive`（搬過的不再搬）
        *_TDX,
    ],
    # longrange.yml（`python -m hongthai.longrange`）
    "longrange": [
        Rule(r"longrange\.json", REWRITE),
        # 手動按的一律照跑：同一個基準日再跑一次會重寫當天那份
        Rule(rf"history/longrange/{DATE}\.json", REWRITE),
    ],
}

_COMPILED = {
    flow: [(re.compile(r.pattern, re.ASCII), r) for r in rules] for flow, rules in RULES.items()
}
_FIRST_WINS = [
    re.compile(r.pattern, re.ASCII) for rules in RULES.values() for r in rules if r.first_wins
]


class Change(NamedTuple):
    old_mode: str
    new_mode: str
    old_sha: str
    new_sha: str
    status: str
    path: str


def show(path: str) -> str:
    """給日誌印的路徑：控制字元、非 ASCII 都跳脫（路徑是收集端給的，不能讓它印出 workflow
    指令）。"""
    text = path.encode("utf-8", "surrogateescape").decode("ascii", "backslashreplace")
    text = "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in text)
    text = text.replace("::", ":\\x3a")
    return text if len(text) <= 200 else text[:200] + "…"


def rule_for(flow: str, path: str) -> Rule | None:
    for pattern, rule in _COMPILED[flow]:
        if pattern.fullmatch(path):
            return rule
    return None


def is_first_wins(path: str) -> bool:
    return any(p.fullmatch(path) for p in _FIRST_WINS)


def git_blob_sha(content: bytes) -> str:
    return hashlib.sha1(b"blob %d\x00" % len(content) + content).hexdigest()


def parse_raw(out: bytes) -> list[Change]:
    """`git diff --raw -z --no-renames --no-abbrev` 的輸出。"""
    fields = out.split(b"\x00")
    if fields and fields[-1] == b"":
        fields.pop()
    if len(fields) % 2:
        raise ValueError("git diff --raw 的輸出不成對")
    changes = []
    for meta, path in zip(fields[::2], fields[1::2], strict=True):
        parts = meta.decode("ascii").split(" ")
        if len(parts) != 5 or not parts[0].startswith(":"):
            raise ValueError("git diff --raw 的輸出看不懂")
        changes.append(
            Change(
                parts[0][1:],
                parts[1],
                parts[2],
                parts[3],
                parts[4],
                path.decode("utf-8", "surrogateescape"),
            )
        )
    return changes


def is_append(old_sha: str, new_sha: str, cat) -> bool:
    old, new = cat(old_sha), cat(new_sha)
    return len(new) > len(old) and new.startswith(old)


def problem(flow: str, c: Change, cat) -> str | None:
    """這筆變更不合的原因；合就回 None。`cat(sha)` 讀 blob 的內容。"""
    name = c.path.rsplit("/", 1)[-1]
    if c.status == "D":
        return "不能刪除"
    if c.status == "T" or (c.old_mode not in (ABSENT, REGULAR)):
        return f"不能換檔案類型（模式 {c.old_mode} → {c.new_mode}）"
    if c.new_mode != REGULAR:
        kind = {"120000": "symlink", "100755": "可執行檔", "160000": "submodule"}
        return f"只能是一般檔案（模式 {c.new_mode}：{kind.get(c.new_mode, '不認得')}）"
    if c.status not in ("A", "M"):
        return f"不認得的變更狀態 {c.status}"
    if name == ".gitattributes":
        content, flows = PINNED.get(c.path, (None, ()))
        if content is None or flow not in flows:
            return ".gitattributes 不能動（要改請改 tools/check_data_changes.py 的清單）"
        if c.status != "A" or c.new_sha != git_blob_sha(content):
            return ".gitattributes 不能動（要改請改 tools/check_data_changes.py 的清單）"
        return None
    rule = rule_for(flow, c.path)
    if rule is None:
        return f"不在 {flow} 的允許清單裡"
    if c.status == "A":
        return None
    if rule.op == NEW:
        return "已經發布的檔只能新增、不能修改"
    if rule.op == APPEND and not is_append(c.old_sha, c.new_sha, cat):
        return "只能往後加（舊內容要原封不動留在開頭）"
    return None


def check(flow: str, changes: list[Change], cat) -> list[tuple[str, str]]:
    """回傳不合的 `(路徑, 原因)`；空的就是通過。"""
    if flow not in RULES:
        raise ValueError(f"不認得的流程 {flow!r}")
    return [(c.path, why) for c in changes if (why := problem(flow, c, cat)) is not None]


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def _cat(sha: str) -> bytes:
    if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
        raise ValueError("blob 的雜湊看不懂")
    return _git("cat-file", "blob", sha)


def main(argv: list[str]) -> int:
    if argv == ["first-wins"]:
        paths = [p for p in sys.stdin.buffer.read().split(b"\x00") if p]
        keep = [p for p in paths if is_first_wins(p.decode("utf-8", "surrogateescape"))]
        sys.stdout.buffer.write(b"".join(p + b"\x00" for p in keep))
        return 0
    if len(argv) not in (2, 4) or argv[0] != "check" or argv[1] not in RULES:
        print(
            "用法：check_data_changes.py check <data|events|longrange> [<舊> <新>]｜first-wins",
            file=sys.stderr,
        )
        return 2
    flow = argv[1]
    common = ["--raw", "-z", "--no-renames", "--no-abbrev", "--no-ext-diff", "--no-textconv"]
    if len(argv) == 4:
        out = _git("diff", *common, argv[2], argv[3], "--")
    else:
        out = _git("diff", "--cached", *common, "--")
    changes = parse_raw(out)
    bad = check(flow, changes, _cat)
    if not bad:
        print(f"允許清單（{flow}）：{len(changes)} 個變更都符合")
        return 0
    for path, why in bad[:50]:
        print(f"  {show(path)}：{why}")
    if len(bad) > 50:
        print(f"  …還有 {len(bad) - 50} 個")
    print(f"::error::data 的變更有 {len(bad)} 個不在 {flow} 的允許清單裡（共 {len(changes)} 個）")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
