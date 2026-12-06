#!/usr/bin/env python3
"""GitHub Pages 要發布的內容只能是清單上的檔（HD57）。只用標準函式庫，用 `python3 -I` 跑。

    check_pages.py dir <public 目錄>     # build job：上傳 Pages artifact 之前
    check_pages.py tar <artifact.tar>    # publish job：下載 artifact 之後、deploy-pages 之前

清單（`build.publish`、`build.draw_og` 寫的；其他一律拒絕）：

- `latest.json`（一定要有）、`typhoons.json`、`longrange.json`
- `airports/<iata 小寫>.json`、`history/<YYYYMMDDTHHMM>Z.json`、`og/<iata 小寫>.png`

兩種模式都檢查：路徑在清單上、只能是一般檔案與目錄、`.json` 要是合法的 UTF-8 JSON、`.png` 要有
PNG 的檔頭、單檔不超過 `MAX_BYTES`。訊息只印路徑與原因，不印內容。

- `dir`（build job）：用 `lstat` 看，symlink、裝置檔、socket 都拒絕。這一步和產生 `public/`
  的程式在同一個 job，build job 整個被動手腳時擋不住（檢查完到上傳之間還能改），所以發布端
  另外再驗一次
- `tar`（publish job）：`actions/upload-pages-artifact` 用 `tar --dereference
  --hard-dereference` 打包，symlink 在 build 端就被換成它指到的檔案內容——發布端看不出某個檔
  原本是不是 symlink，只能看 tar 裡每一筆的類型（只收一般檔案與目錄）、路徑與內容的格式。
  指到非 JSON／PNG 的 symlink 會被內容檢查擋下；指到一份合法 JSON 的擋不住（收集端本來就能
  直接把同樣的內容寫進 `latest.json`）
"""

from __future__ import annotations

import json
import os
import re
import stat
import sys
import tarfile

STAMP = r"\d{8}T\d{4}Z"
IATA = r"[a-z0-9]{3}"
FILES = [
    re.compile(p, re.ASCII)
    for p in (
        r"latest\.json",
        r"typhoons\.json",
        r"longrange\.json",
        rf"airports/{IATA}\.json",
        rf"history/{STAMP}\.json",
        rf"og/{IATA}\.png",
    )
]
DIRS = {"", "airports", "history", "og"}
REQUIRED = "latest.json"
MAX_BYTES = 32 * 1024 * 1024  # 2026-12 `latest.json` 約 5 MB；Pages 整站上限 1 GB
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def show(path: str) -> str:
    """給日誌印的路徑：控制字元、非 ASCII 都跳脫（不能讓檔名印出 workflow 指令）。"""
    text = path.encode("utf-8", "surrogateescape").decode("ascii", "backslashreplace")
    text = "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in text)
    text = text.replace("::", ":\\x3a")
    return text if len(text) <= 200 else text[:200] + "…"


def allowed_file(path: str) -> bool:
    return any(p.fullmatch(path) for p in FILES)


def content_problem(path: str, data: bytes) -> str | None:
    if path.endswith(".png"):
        return None if data.startswith(PNG_MAGIC) else "不是 PNG"
    try:
        json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        return "不是合法的 UTF-8 JSON"
    return None


def scan_dir(root: str) -> tuple[list[tuple[str, str]], set[str]]:
    bad: list[tuple[str, str]] = []
    seen: set[str] = set()

    def walk(rel: str) -> None:
        with os.scandir(os.path.join(root, rel)) as it:
            entries = sorted(it, key=lambda e: e.name)
        for e in entries:
            path = f"{rel}/{e.name}" if rel else e.name
            mode = e.stat(follow_symlinks=False).st_mode
            if stat.S_ISLNK(mode):
                bad.append((path, "symlink"))
            elif stat.S_ISDIR(mode):
                if path in DIRS:
                    walk(path)
                else:
                    bad.append((path, "不在 Pages 的清單裡（目錄）"))
            elif not stat.S_ISREG(mode):
                bad.append((path, "不是一般檔案"))
            elif not allowed_file(path):
                bad.append((path, "不在 Pages 的清單裡"))
            elif e.stat(follow_symlinks=False).st_size > MAX_BYTES:
                bad.append((path, "檔案太大"))
            else:
                seen.add(path)
                with open(os.path.join(root, path), "rb") as f:
                    why = content_problem(path, f.read(MAX_BYTES + 1))
                if why:
                    bad.append((path, why))

    if stat.S_ISLNK(os.lstat(root).st_mode) or not os.path.isdir(root):
        return [(root, "發布目錄不是一般目錄")], seen
    walk("")
    return bad, seen


def scan_tar(tar_path: str) -> tuple[list[tuple[str, str]], set[str]]:
    bad: list[tuple[str, str]] = []
    seen: set[str] = set()
    with tarfile.open(tar_path, mode="r:") as tar:  # 不解壓縮、不解開到磁碟，只讀清單與內容
        for m in tar:
            path = m.name
            while path.startswith("./"):
                path = path[2:]
            if path == ".":
                path = ""
            if m.isdir():
                if path.rstrip("/") not in DIRS:
                    bad.append((path, "不在 Pages 的清單裡（目錄）"))
            elif m.issym() or m.islnk():
                bad.append((path, "symlink 或 hard link"))
            elif not m.isreg():
                bad.append((path, "不是一般檔案"))
            elif not allowed_file(path):
                bad.append((path, "不在 Pages 的清單裡"))
            elif path in seen:
                bad.append((path, "同一個路徑出現兩次"))
            elif m.size > MAX_BYTES:
                bad.append((path, "檔案太大"))
            else:
                seen.add(path)
                f = tar.extractfile(m)
                why = content_problem(path, f.read(MAX_BYTES + 1) if f else b"")
                if why:
                    bad.append((path, why))
    return bad, seen


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("dir", "tar"):
        print("用法：check_pages.py dir <目錄>｜tar <artifact.tar>", file=sys.stderr)
        return 2
    try:
        bad, seen = (scan_dir if argv[0] == "dir" else scan_tar)(argv[1])
    except (OSError, tarfile.TarError) as e:
        print(f"::error::Pages 的內容讀不了（{type(e).__name__}）")
        return 1
    if REQUIRED not in seen and not any(p == REQUIRED for p, _ in bad):
        bad.append((REQUIRED, "沒有這個檔"))
    if not bad:
        print(f"Pages 清單：{len(seen)} 個檔都符合")
        return 0
    for path, why in bad[:50]:
        print(f"  {show(path)}：{why}")
    if len(bad) > 50:
        print(f"  …還有 {len(bad) - 50} 個")
    print(f"::error::Pages 要發布的內容有 {len(bad)} 個不在清單裡或格式不對，不發布")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
