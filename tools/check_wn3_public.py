"""公開的檔裡 WeatherNext 3 的獨立檢查（HD56，R2 審查；HD59 補強）。

`build.yml` 的 build job 在**上傳任何 artifact 之前**跑（data 分支的 patch 與 Pages 目錄都是公開
的）；這裡失敗 job 就失敗，兩個上傳都不跑。**不依賴 `WN3_MODE` 與程式裡的設定**（不 import
`hongthai`，只用標準函式庫）：就算設定被誤改、`hide_wn3` 漏了，數值也不會出去。

    python tools/check_wn3_public.py public --changed data [--now 2026-12-06T00:00:00Z]

- 位置參數：檔或目錄（目錄底下所有 `*.json`、`*.jsonl`）；不存在的跳過（跳過的那報沒有 `public/`）
- `--changed DIR`：DIR 是 git worktree（data 分支），掃這次新增或修改的 `*.json`、`*.jsonl`
  （`git status`，含還沒 add 的新檔；刪掉的不掃）
- `--now`：「現在」（ISO 8601，測試用）；沒給是執行當下
- `*.jsonl` 逐行當一份 JSON、走同一套規則；空白行跳過，讀不了的行算失敗

規則（Google 條款：有效時間 ≥ 現在 − 1 小時的 WN3 數值不能公開）。`wn3` 的比對不分大小寫與前後空白，
拼法不是小寫的 `wn3` 一律失敗（程式只寫小寫）：

1. `id` 是 `wn3` 的物件（`assess.public_entries` 的公開樣子）只能有 `id`、`valuesHidden`、
   `level`；`valuesHidden` 只能是 `true`，`level` 只能是 `low`／`medium`／`high`／null
2. 例外：檔案頂層 `models[]` 那筆（模式清單）只能有 `id`、`name`（`zh-TW`／`zh-HK`／`zh-CN`／
   `en` 的字串，除了「WeatherNext 3」不能有數字）、`voting`／`votesOnlyHigh`／`levelPublic`
   （布林）、`valuesHidden`（`true`）
3. 用 `wn3` 當鍵的只有兩種：`runs.wn3`（起報時間或 null）、`sources.wn3`（中繼資料，每個鍵的型別
   照 `build._wn3_extra`／`_wn3_private_extra`／`_call` 寫的：數字只有秒數與掃描量）；其他地方
   一律失敗
4. `model` 是 `wn3` 的資料（事件檔、路徑檔、`history/wn3/`）只能是已經過了時效的：
   - 即時版的標記一出現就失敗：`license` 不是 CC BY、`attribution` 是即時版那句
     （有 `experimental`／條款網址）、`mode` 是 `vote`／`private` 卻沒有 CC BY 的 `license`
     （`wn3private.archive` 搬出來的檔留著 `mode: vote`，但 `license` 已經換成 CC BY）、
     `mode` 不認得
   - `run` 一定要有而且讀得懂；最晚的有效時間（每列的 `from`／`to`、路徑點的 `validAt`、
     `clippedAt`，沒有 `clippedAt` 時再加 `run` ＋ 120 小時）要 ≤ 現在 − 1 小時
5. JSON 讀不了也算失敗（沒辦法確認）

錯誤訊息只印檔名、行號與鍵名，**不印值**（Actions 日誌是公開的）。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

WN3_ID = "wn3"
LEVELS = frozenset({"low", "medium", "high"})
LANGS = frozenset({"zh-TW", "zh-HK", "zh-CN", "en"})
NAME_TOKEN = "WeatherNext 3"
MODES = frozenset({"vote", "private", "report-only"})
REALTIME_MODES = frozenset({"vote", "private"})
CC_PREFIX = "CC BY"
# 即時版的 `attribution`（GDM 條款 Section 4(b)）才有的字
RT_MARKERS = ("experimental", "terms-of-use")
SPAN = timedelta(hours=120)  # 一報最長的預報時效（`sources/wn3.SPAN_H`）
LAG = timedelta(hours=1)  # 有效時間要過了這麼久才算 CC BY 4.0
TIME_KEYS = ("from", "to", "validAt", "clippedAt")
CODE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
SUFFIXES = (".json", ".jsonl")


# ---- 值的型別 ----


def _bool(v: object) -> bool:
    return type(v) is bool


def _true(v: object) -> bool:
    return v is True


def _level(v: object) -> bool:
    return v is None or (isinstance(v, str) and v in LEVELS)


def _num_or_none(v: object) -> bool:
    return v is None or (isinstance(v, int | float) and not isinstance(v, bool))


def _bool_or_none(v: object) -> bool:
    return v is None or _bool(v)


def _code_or_none(v: object) -> bool:
    return v is None or (isinstance(v, str) and CODE.fullmatch(v) is not None)


def _time_or_none(v: object) -> bool:
    return v is None or (isinstance(v, str) and parse_time(v) is not None)


def _one_of(*allowed: str) -> Callable[[object], bool]:
    return lambda v: v is None or (isinstance(v, str) and v in allowed)


def _name(v: object) -> bool:
    if not isinstance(v, dict) or not set(v) <= LANGS:
        return False
    for s in v.values():
        if not isinstance(s, str) or any(c.isdigit() for c in s.replace(NAME_TOKEN, "")):
            return False
    return True


def _source_attribution(v: object) -> bool:
    return v is None or (isinstance(v, str) and v.startswith("Google WeatherNext 3"))


def _any(v: object) -> bool:  # `id` 的拼法另外檢查（「id 不是小寫的 wn3」）
    return True


SLOT_TYPES: dict[str, Callable[[object], bool]] = {
    "id": _any,
    "valuesHidden": _true,
    "level": _level,
}
TOP_TYPES: dict[str, Callable[[object], bool]] = {
    "id": _any,
    "name": _name,
    "voting": _bool,
    "votesOnlyHigh": _bool,
    "valuesHidden": _true,
    "levelPublic": _bool,
}
# `sources.wn3`：`_call`（ok／error／seconds＋錯誤的 `fields`）、`_wn3_extra`、`_wn3_private_extra`
SOURCE_TYPES: dict[str, Callable[[object], bool]] = {
    "ok": _bool,
    "error": _code_or_none,
    "seconds": _num_or_none,
    "run": _time_or_none,
    "stored": _one_of("written", "exists", "previous"),
    "via": _one_of("bigquery", "zarr"),
    "mode": _one_of(*MODES),
    "bytes": _num_or_none,
    "estimateBytes": _num_or_none,
    "bytesProcessed": _num_or_none,
    "bytesBilled": _num_or_none,
    "bqError": _code_or_none,
    "zarrError": _code_or_none,
    "mslpError": _code_or_none,
    "rain": _bool_or_none,
    "rainError": _code_or_none,
    "latestError": _code_or_none,
    "attribution": _source_attribution,
}


def parse_time(s: object) -> datetime | None:
    """ISO 8601（`Z` 或有時區；沒有時區當 UTC）；讀不懂回 None。"""
    if not isinstance(s, str) or not s:
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def _is_wn3(v: object) -> bool:
    """不分大小寫、前後空白（`WN3`、` wn3`）；拼法不是 `wn3` 的另外算失敗。"""
    return isinstance(v, str) and v.strip().lower() == WN3_ID


def _typed(x: dict, types: dict[str, Callable[[object], bool]], label: str) -> list[str]:
    out = []
    extra = sorted(set(x) - set(types))
    if extra:
        out.append(f"{label}多了 " + ", ".join(map(str, extra)))
    bad = sorted(k for k in x if k in types and not types[k](x[k]))
    if bad:
        out.append(f"{label}的值不對：" + ", ".join(bad))
    return out


def _times(x: object, out: list[datetime | None]) -> None:
    """`x` 底下所有 `TIME_KEYS` 的值（讀不懂的放 None）。"""
    if isinstance(x, dict):
        for k, v in x.items():
            if k in TIME_KEYS and not isinstance(v, dict | list):
                out.append(parse_time(v))
            else:
                _times(v, out)
    elif isinstance(x, list):
        for v in x:
            _times(v, out)


def model_problems(x: dict, now: datetime) -> list[str]:
    """`model` 是 `wn3` 的資料：只能是已經過了時效的（CC BY 4.0）。"""
    out = []
    if x.get("model") != WN3_ID:
        out.append("model 不是小寫的 wn3")
    lic, attr, mode = x.get("license"), x.get("attribution"), x.get("mode")
    cc = isinstance(lic, str) and lic.startswith(CC_PREFIX)
    if "license" in x and not cc:
        out.append("wn3 資料的 license 不是 CC BY")
    if "attribution" in x and (
        not isinstance(attr, str) or any(m in attr.lower() for m in RT_MARKERS)
    ):
        out.append("wn3 資料的 attribution 是即時版的")
    if "mode" in x:
        if not (isinstance(mode, str) and mode in MODES):
            out.append("wn3 資料的 mode 不認得")
        elif mode in REALTIME_MODES and not cc:
            out.append("wn3 資料的 mode 是即時版的（沒有 CC BY 的 license）")
    run = parse_time(x.get("run"))
    if run is None:
        out.append("wn3 資料的 run 讀不了，沒辦法確認時效")
        return out
    times: list[datetime | None] = []
    _times(x, times)
    if any(t is None for t in times):
        out.append("wn3 資料有讀不了的時間（" + "／".join(TIME_KEYS) + "）")
    valid = [t for t in times if t is not None]
    if "clippedAt" not in x:
        valid.append(run + SPAN)
    if max(valid) > now - LAG:
        out.append("wn3 資料的有效時間還沒過 1 小時")
    return out


def problems(doc: object, now: datetime | None = None) -> list[str]:
    """一份 JSON 裡 WN3 的問題（只有鍵名，不含值）；沒問題回空的。"""
    now = now or datetime.now(UTC)
    out: list[str] = []
    top = doc.get("models") if isinstance(doc, dict) else None
    top_ids = {id(x) for x in top} if isinstance(top, list) else set()

    def walk(x: object, parent: str | None) -> None:
        if isinstance(x, dict):
            if _is_wn3(x.get("id")):
                if x["id"] != WN3_ID:
                    out.append("id 不是小寫的 wn3")
                if id(x) in top_ids:
                    out.extend(_typed(x, TOP_TYPES, "wn3 那筆（頂層 models）"))
                else:
                    out.extend(_typed(x, SLOT_TYPES, "wn3 那筆"))
            if _is_wn3(x.get("model")):
                out.extend(model_problems(x, now))
            for k, v in x.items():
                if _is_wn3(k):
                    if k != WN3_ID:
                        out.append(f"鍵 {parent}.<wn3> 不是小寫的 wn3")
                    elif parent == "runs":
                        if not _time_or_none(v):
                            out.append("runs.wn3 不是起報時間")
                    elif parent == "sources":
                        if isinstance(v, dict):
                            out.extend(_typed(v, SOURCE_TYPES, "sources.wn3 "))
                        else:
                            out.append("sources.wn3 不是物件")
                    else:
                        out.append(f"用 wn3 當鍵（{parent or '最外層／list 裡'} 底下）")
                walk(v, k if isinstance(k, str) else None)
        elif isinstance(x, list):
            for v in x:
                walk(v, None)

    walk(doc, None)
    return out


def data_files(paths: Iterable[Path]) -> Iterator[Path]:
    for p in paths:
        if p.is_dir():
            yield from sorted(q for q in p.rglob("*") if q.suffix in SUFFIXES and q.is_file())
        elif p.is_file():
            yield p


def changed_files(worktree: Path) -> list[Path]:
    """git worktree 這次新增或修改的 `*.json`、`*.jsonl`（含還沒 add 的新檔，不含刪掉的）。"""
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
        if "D" in xy or not name.endswith(SUFFIXES):
            continue
        out.append(worktree / name)
    return out


def file_problems(f: Path, now: datetime) -> list[str]:
    """一個檔的錯誤訊息（`檔名：…`、`.jsonl` 是 `檔名:行號：…`）。"""
    try:
        text = f.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [f"{f}：讀不了，沒辦法確認"]
    if f.suffix != ".jsonl":
        try:
            doc = json.loads(text)
        except ValueError:
            return [f"{f}：讀不了，沒辦法確認"]
        return [f"{f}：{p}" for p in dict.fromkeys(problems(doc, now))]
    out = []
    # 只照 \n 分行：splitlines() 還會在 U+2028、U+0085 這些字元切開，
    # 字串裡有它們的那行會被判成讀不了
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        try:
            doc = json.loads(line)
        except ValueError:
            out.append(f"{f}:{n}：讀不了，沒辦法確認")
            continue
        out += [f"{f}:{n}：{p}" for p in dict.fromkeys(problems(doc, now))]
    return out


def check(files: Iterable[Path], now: datetime | None = None) -> tuple[int, list[str]]:
    """→（掃了幾個檔, 錯誤訊息）。"""
    now = now or datetime.now(UTC)
    n = 0
    errors: list[str] = []
    seen: set[Path] = set()
    for f in files:
        key = f.resolve()
        if key in seen:
            continue
        seen.add(key)
        n += 1
        errors += file_problems(f, now)
    return n, errors


def _now_arg(s: str) -> datetime:
    t = parse_time(s)
    if t is None:
        raise argparse.ArgumentTypeError("--now 要是 ISO 8601 時間")
    return t


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", type=Path, help="檔或目錄（目錄底下所有 *.json、*.jsonl）")
    ap.add_argument("--changed", type=Path, action="append", default=[], help="git worktree")
    ap.add_argument("--now", type=_now_arg, default=None, help="現在（ISO 8601，測試用）")
    args = ap.parse_intermixed_args(argv)
    files = list(data_files(args.paths))
    for wt in args.changed:
        files += changed_files(wt)
    n, errors = check(files, args.now)
    for e in errors:
        print(f"::error::{e}", flush=True)
    print(
        f"WeatherNext 3 公開檢查：{n} 個檔，{'有問題 ' + str(len(errors)) if errors else '沒問題'}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
