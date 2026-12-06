"""HD57：`tools/check_pages.py`——GitHub Pages 要發布的內容只能是清單上的檔。不連網。

- `dir`（build job，上傳之前）：symlink、清單外的檔案類型、格式不對的內容都拒絕
- `tar`（publish job，發布之前）：用 `actions/upload-pages-artifact` v5 同一個 `tar` 指令打包再驗；
  tar 裡的 symlink／hard link／裝置檔、清單外的路徑、重複的路徑都拒絕
- 限制也寫成測試：打包時 symlink 會被換成內容（`--dereference`），發布端只能靠內容格式擋
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
from test_check_data_changes import PAGES_SCRIPT, load

from hongthai import build

pages = load(PAGES_SCRIPT, "hd57_check_pages")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
SECRET = "不該出現在日誌的內容-51c2"
TAR = shutil.which("tar")
needs_tar = pytest.mark.skipif(TAR is None, reason="要 GNU tar")


def site(root: Path) -> Path:
    """`build.publish`＋`build.draw_og` 寫出來的樣子。"""
    out = root / "public"
    for sub in ("airports", "history", "og"):
        (out / sub).mkdir(parents=True)
    doc = json.dumps({"generatedAt": "2026-12-05T20:36:00Z", "名": "值"}, ensure_ascii=False)
    (out / "latest.json").write_text(doc)
    (out / "typhoons.json").write_text("{}\n")
    (out / "longrange.json").write_text("{}\n")
    (out / "airports" / "tpe.json").write_text("{}\n")
    (out / "history" / "20261205T2036Z.json").write_text(doc + "\n")
    (out / "og" / "tpe.png").write_bytes(PNG)
    return out


def run(mode: str, target: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", str(PAGES_SCRIPT), mode, str(target)],
        capture_output=True,
        text=True,
    )


def pack(out: Path, tar_path: Path) -> Path:
    """`actions/upload-pages-artifact` v5.0.0 的 `Archive artifact`（Linux）原樣。"""
    r = subprocess.run(
        [
            TAR,
            "--dereference",
            "--hard-dereference",
            "--directory",
            str(out),
            "-cvf",
            str(tar_path),
            "--exclude=.git",
            "--exclude=.github",
            "--exclude=.[^/]*",
            ".",
        ],
        capture_output=True,
    )
    assert r.returncode == 0, r.stderr
    return tar_path


# ---- 正常的樣子要過 ----


def test_real_layout_passes_in_both_modes(tmp_path: Path):
    out = site(tmp_path)
    r = run("dir", out)
    assert r.returncode == 0, r.stdout
    assert "Pages 清單：6 個檔都符合" in r.stdout
    if TAR:
        r = run("tar", pack(out, tmp_path / "artifact.tar"))
        assert r.returncode == 0, r.stdout
        assert "Pages 清單：6 個檔都符合" in r.stdout


def test_what_build_publish_writes_is_on_the_list(tmp_path: Path):
    # 真的跑 `build.publish`（不連網）：寫出來的每個檔都在清單上
    archive = tmp_path / "data"
    (archive / "history").mkdir(parents=True)
    now = build.utcnow().replace(second=0, microsecond=0)
    stamp = f"{now:%Y%m%dT%H%M}Z"
    latest = {"generatedAt": build.iso(now), "airports": []}
    (archive / "history" / f"{stamp}.json").write_text(json.dumps(latest))
    (archive / "typhoons.json").write_text("{}")
    (archive / "longrange.json").write_text("{}")
    out = tmp_path / "public"
    build.publish(out, archive, latest, now, {"tpe": {"iata": "TPE"}, "hkg": {}})
    (out / "og").mkdir()
    (out / "og" / "tpe.png").write_bytes(PNG)
    written = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    assert written == [
        "airports/hkg.json",
        "airports/tpe.json",
        f"history/{stamp}.json",
        "latest.json",
        "longrange.json",
        "og/tpe.png",
        "typhoons.json",
    ]
    assert all(pages.allowed_file(p) for p in written)
    assert run("dir", out).returncode == 0
    assert build.AIRPORT_DIR == "airports"


@pytest.mark.parametrize(
    ("path", "ok"),
    [
        ("latest.json", True),
        ("airports/tpe.json", True),
        ("airports/TPE.json", False),
        ("airports/tpe.html", False),
        ("airports/x/tpe.json", False),
        ("history/20261205T2036Z.json", True),
        ("history/raw/2026-12-05/2036Z-taf.json", False),
        ("history/timing/2026-12.jsonl", False),
        ("og/tpe.png", True),
        ("og/tpe.svg", False),
        ("index.html", False),
        ("latest.json\n", False),
        ("../latest.json", False),
        ("/latest.json", False),
        ("CNAME", False),
        ("_headers", False),
        ("typhoon_names.json", False),
    ],
)
def test_allowed_paths(path: str, ok: bool):
    assert pages.allowed_file(path) is ok


# ---- build 端：dir ----


def test_dir_rejects_symlinks(tmp_path: Path):
    out = site(tmp_path)
    (tmp_path / "secret.json").write_text(json.dumps({"k": SECRET}))
    os.symlink(tmp_path / "secret.json", out / "history" / "20261205T0105Z.json")
    os.symlink("/etc", out / "etc")
    os.symlink(out / "latest.json", out / "airports" / "hkg.json")
    r = run("dir", out)
    assert r.returncode == 1
    assert "  history/20261205T0105Z.json：symlink" in r.stdout
    assert "  etc：symlink" in r.stdout
    assert "  airports/hkg.json：symlink" in r.stdout
    assert "::error::Pages 要發布的內容有 3 個不在清單裡或格式不對，不發布" in r.stdout
    assert SECRET not in r.stdout + r.stderr


def test_dir_rejects_a_symlinked_root(tmp_path: Path):
    out = site(tmp_path)
    os.symlink(out, tmp_path / "link")
    assert run("dir", tmp_path / "link").returncode == 1
    assert run("dir", tmp_path / "nope").returncode == 1


def test_dir_rejects_unlisted_files_and_bad_content(tmp_path: Path):
    out = site(tmp_path)
    (out / "index.html").write_text(f"<script>{SECRET}</script>")
    (out / "og" / "x.js").write_text("alert(1)")
    (out / "assets").mkdir()
    (out / "assets" / "a.json").write_text("{}")
    (out / ".hidden").write_text("x")
    (out / "airports" / "hkg.json").write_text(f"root:x:0:0 {SECRET}\n")  # 不是 JSON
    (out / "og" / "hkg.png").write_text("<svg/>")  # 副檔名是 png、內容不是
    (out / "history" / "20261205T0105Z.json").write_bytes(b'{"a":"\xff"}')  # 不是 UTF-8
    r = run("dir", out)
    assert r.returncode == 1
    for line in [
        "  index.html：不在 Pages 的清單裡",
        "  og/x.js：不在 Pages 的清單裡",
        "  assets：不在 Pages 的清單裡（目錄）",
        "  .hidden：不在 Pages 的清單裡",
        "  airports/hkg.json：不是合法的 UTF-8 JSON",
        "  og/hkg.png：不是 PNG",
        "  history/20261205T0105Z.json：不是合法的 UTF-8 JSON",
    ]:
        assert line in r.stdout.splitlines(), line
    assert "有 7 個" in r.stdout
    assert SECRET not in r.stdout + r.stderr


def test_missing_latest_json_is_rejected(tmp_path: Path):
    out = site(tmp_path)
    (out / "latest.json").unlink()
    r = run("dir", out)
    assert r.returncode == 1 and "  latest.json：沒有這個檔" in r.stdout


def test_dir_rejects_special_files_and_oversized(tmp_path: Path, monkeypatch):
    out = site(tmp_path)
    os.mkfifo(out / "og" / "hkg.png")
    bad, _ = pages.scan_dir(str(out))
    assert bad == [("og/hkg.png", "不是一般檔案")]
    (out / "og" / "hkg.png").unlink()
    monkeypatch.setattr(pages, "MAX_BYTES", 10)
    bad, _ = pages.scan_dir(str(out))
    assert ("latest.json", "檔案太大") in bad


# ---- publish 端：tar ----


def _tar(tmp: Path, members: list[tuple[tarfile.TarInfo, bytes | None]]) -> Path:
    path = tmp / "crafted.tar"
    with tarfile.open(path, "w") as tar:
        for info, data in members:
            tar.addfile(info, io.BytesIO(data) if data is not None else None)
    return path


def _file(name: str, data: bytes) -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    return info, data


def _special(name: str, kind: bytes, target: str = "") -> tuple[tarfile.TarInfo, None]:
    info = tarfile.TarInfo(name)
    info.type = kind
    info.linkname = target
    return info, None


GOOD = _file("./latest.json", b"{}")


@pytest.mark.parametrize(
    ("member", "path", "why"),
    [
        (
            _special("./history/20261205T0105Z.json", tarfile.SYMTYPE, "/etc/passwd"),
            None,
            "symlink",
        ),
        (_special("./og/hkg.png", tarfile.LNKTYPE, "./latest.json"), None, "hard link"),
        (_special("./og/tpe.png", tarfile.CHRTYPE), None, "不是一般檔案"),
        (_special("./og/tpe.png", tarfile.FIFOTYPE), None, "不是一般檔案"),
        (_special("./assets", tarfile.DIRTYPE), "assets", "不在 Pages 的清單裡（目錄）"),
        (_file("./index.html", b"<html>"), "index.html", "不在 Pages 的清單裡"),
        (_file("../latest.json", b"{}"), "../latest.json", "不在 Pages 的清單裡"),
        (_file("/etc/cron.d/x", b"x"), "/etc/cron.d/x", "不在 Pages 的清單裡"),
        (_file("./history/../latest.json", b"{}"), "history/../latest.json", "不在 Pages 的清單裡"),
        (_file("./latest.json", b"{}"), "latest.json", "同一個路徑出現兩次"),
        (
            _file("./airports/tpe.json", b"root:x:0:0\n"),
            "airports/tpe.json",
            "不是合法的 UTF-8 JSON",
        ),
        (_file("./og/tpe.png", b"GIF89a"), "og/tpe.png", "不是 PNG"),
        (_file("./typhoons.json", b"[" * 100000), "typhoons.json", "不是合法的 UTF-8 JSON"),
    ],
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_tar_rejects(tmp_path: Path, member, path: str | None, why: str):
    path = path or member[0].name.removeprefix("./")
    bad, _ = pages.scan_tar(str(_tar(tmp_path, [GOOD, member])))
    assert bad == [(path, why)] or (len(bad) == 1 and bad[0][0] == path and why in bad[0][1])
    r = run("tar", tmp_path / "crafted.tar")
    assert r.returncode == 1 and "::error::Pages 要發布的內容有 1 個" in r.stdout


def test_tar_that_is_not_a_tar_is_rejected(tmp_path: Path):
    (tmp_path / "artifact.tar").write_bytes(b"PK\x03\x04 not a tar")
    r = run("tar", tmp_path / "artifact.tar")
    assert r.returncode == 1 and "::error::Pages 的內容讀不了" in r.stdout
    assert run("tar", tmp_path / "missing.tar").returncode == 1


def test_tar_names_cannot_inject_workflow_commands(tmp_path: Path):
    r = run("tar", _tar(tmp_path, [GOOD, _file("./x\n::error::boom%0A", b"{}")]))
    assert r.returncode == 1
    assert [ln for ln in r.stdout.splitlines() if ln.startswith("::")] == [
        "::error::Pages 要發布的內容有 1 個不在清單裡或格式不對，不發布"
    ]
    assert r"  x\x0a:\x3aerror:\x3aboom%0A：不在 Pages 的清單裡" in r.stdout


@needs_tar
def test_packed_symlink_is_caught_by_content_or_by_the_build_side(tmp_path: Path):
    # 限制：upload-pages-artifact 用 --dereference 打包，symlink 在 tar 裡變成一般檔案
    # （內容是它指到的檔）。
    # 發布端看不出原本是 symlink：指到非 JSON 的靠內容格式擋下；指到合法 JSON 的擋不住，
    # 那種只有 build 端的 `dir` 檢查看得到（而且 build job 整個被動手腳時也擋不住）
    out = site(tmp_path)
    (tmp_path / "passwd").write_text(f"root:x:0:0 {SECRET}\n")
    os.symlink(tmp_path / "passwd", out / "airports" / "hkg.json")
    (tmp_path / "other.json").write_text('{"k":1}')
    os.symlink(tmp_path / "other.json", out / "airports" / "kix.json")
    tar_path = pack(out, tmp_path / "artifact.tar")
    with tarfile.open(tar_path) as tar:
        assert all(m.isreg() or m.isdir() for m in tar)  # 已經沒有 symlink 了
    bad, seen = pages.scan_tar(str(tar_path))
    assert bad == [("airports/hkg.json", "不是合法的 UTF-8 JSON")]
    assert "airports/kix.json" in seen
    r = run("tar", tar_path)
    assert r.returncode == 1 and SECRET not in r.stdout + r.stderr
    # build 端兩個都看得到
    bad, _ = pages.scan_dir(str(out))
    assert bad == [("airports/hkg.json", "symlink"), ("airports/kix.json", "symlink")]


@needs_tar
def test_hidden_files_are_not_packed(tmp_path: Path):
    # upload-pages-artifact 預設不打包點開頭的檔；build 端的 dir 檢查照樣拒絕（清單外）
    out = site(tmp_path)
    (out / ".env").write_text(SECRET)
    assert run("tar", pack(out, tmp_path / "artifact.tar")).returncode == 0
    assert run("dir", out).returncode == 1


def test_cli_usage():
    for args in ([], ["dir"], ["zip", "x"], ["dir", "a", "b"]):
        r = subprocess.run([sys.executable, "-I", str(PAGES_SCRIPT), *args], capture_output=True)
        assert r.returncode == 2, args
