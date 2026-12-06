"""公開的檔裡 WeatherNext 3 那筆的獨立檢查（HD56，R2 審查）。

`build.yml` 的 build job 在**上傳任何 artifact 之前**跑（data 分支的 patch 與 Pages 目錄都是公開
的）；這裡失敗 job 就失敗，兩個上傳都不跑。**不依賴 `WN3_MODE` 與程式裡的設定**（不 import
`hongthai`，只用標準函式庫）：就算設定被誤改、`hide_wn3` 漏了，數值也不會出去。

    python tools/check_wn3_public.py public --changed data

- 位置參數：檔或目錄（目錄底下所有 `*.json`）；不存在的跳過（跳過的那報沒有 `public/`）
- `--changed DIR`：DIR 是 git worktree（data 分支），掃這次新增或修改的 `*.json`
  （`git status`，含還沒 add 的新檔；刪掉的不掃）

規則（Google 條款：有效時間 ≥ 現在 − 1 小時的 WN3 數值不能公開）：

- 每個 `id` 是 `wn3` 的物件只能有 `id`、`valuesHidden`、`level`（`assess.public_entries` 的公開
  樣子），`level` 只能是 `low`／`medium`／`high`／null
- 例外：檔案頂層 `models[]` 那筆（模式清單）照現在公開的鍵：`id`、`name`、`voting`、
  `votesOnlyHigh`、`valuesHidden`、`levelPublic`
- JSON 讀不了也算失敗（沒辦法確認）

錯誤訊息只印檔名與多出來的鍵名，**不印值**（Actions 日誌是公開的）。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

WN3_ID = "wn3"
SLOT_KEYS = frozenset({"id", "valuesHidden", "level"})
TOP_KEYS = frozenset({"id", "name", "voting", "votesOnlyHigh", "valuesHidden", "levelPublic"})
LEVELS = (None, "low", "medium", "high")


def problems(doc: object) -> list[str]:
    """一份 JSON 裡 `wn3` 那筆的問題（只有鍵名，不含值）；沒問題回空的。"""
    out: list[str] = []
    top = doc.get("models") if isinstance(doc, dict) else None
    top_ids = {id(x) for x in top} if isinstance(top, list) else set()

    def walk(x: object) -> None:
        if isinstance(x, dict):
            if x.get("id") == WN3_ID:
                allowed = TOP_KEYS if id(x) in top_ids else SLOT_KEYS
                extra = sorted(set(x) - allowed)
                if extra:
                    out.append("wn3 那筆多了 " + ", ".join(extra))
                if id(x) not in top_ids and x.get("level") not in LEVELS:
                    out.append("wn3 那筆的 level 不是等級")
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(doc)
    return out


def json_files(paths: Iterable[Path]) -> Iterator[Path]:
    for p in paths:
        if p.is_dir():
            yield from sorted(q for q in p.rglob("*.json") if q.is_file())
        elif p.is_file():
            yield p


def changed_files(worktree: Path) -> list[Path]:
    """git worktree 這次新增或修改的 `*.json`（含還沒 add 的新檔，不含刪掉的）。"""
    res = subprocess.run(
        ["git", "-C", str(worktree), "status", "--porcelain=v1", "-z"]
        + ["--untracked-files=all", "--no-renames"],
        check=True,
        capture_output=True,
    )
    out = []
    for entry in res.stdout.decode("utf-8", "surrogateescape").split("\0"):
        if len(entry) < 4:
            continue
        xy, name = entry[:2], entry[3:]
        if "D" in xy or not name.endswith(".json"):
            continue
        out.append(worktree / name)
    return out


def check(files: Iterable[Path]) -> tuple[int, list[str]]:
    """→（掃了幾個檔, 錯誤訊息）。"""
    n = 0
    errors: list[str] = []
    seen: set[Path] = set()
    for f in files:
        key = f.resolve()
        if key in seen:
            continue
        seen.add(key)
        n += 1
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            errors.append(f"{f}：讀不了，沒辦法確認")
            continue
        errors += [f"{f}：{p}" for p in dict.fromkeys(problems(doc))]
    return n, errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", type=Path, help="檔或目錄（目錄底下所有 *.json）")
    ap.add_argument("--changed", type=Path, action="append", default=[], help="git worktree")
    args = ap.parse_intermixed_args(argv)
    files = list(json_files(args.paths))
    for wt in args.changed:
        files += changed_files(wt)
    n, errors = check(files)
    for e in errors:
        print(f"::error::{e}", flush=True)
    print(
        f"WeatherNext 3 公開檢查：{n} 個檔，{'有問題 ' + str(len(errors)) if errors else '沒問題'}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
