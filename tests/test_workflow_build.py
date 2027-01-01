"""S1 L25（HD45）：`build.yml` 拆成 build／publish 兩個 job 之後的界線。不連網。

- build：拿來源與 AI 的 secrets，token 只能讀（沒有 `contents: write`、`pages`、`id-token`）
- publish：拿可寫的 token 與 Pages 的 OIDC token，不引用任何 `secrets.`、不裝套件、不跑 Python
- 每個 action 都釘完整 commit SHA（M6）
- 兩個 job 之間傳 `data` 分支變更的那兩段（build 的打包、publish 的 `tools/restore_data.sh` 與
  `tools/push_data.sh`），拿本機的 git repo 實際跑一遍：結尾沒換行、CRLF、非 ASCII 的內容、
  build 期間 `events` 先推了同一個 `.jsonl`（`merge=union`）都要對
- HD57：publish 不照單全收 artifact——允許清單、`base` 的祖先檢查、Pages artifact 發布前檢查的
  接線在這裡，攻擊的前後對照在 `tests/test_publish_validation.py`、清單本身在
  `tests/test_check_data_changes.py`
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
DOC = yaml.safe_load((ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8"))
JOBS = DOC["jobs"]
_SHA = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")


def _step(job: str, name: str) -> dict:
    return next(s for s in JOBS[job]["steps"] if s.get("name", "").startswith(name))


def test_top_level_permissions_are_read_only():
    assert DOC["permissions"] == {"contents": "read"}
    assert DOC["concurrency"] == {"group": "build", "cancel-in-progress": False}
    assert set(JOBS) == {"build", "publish"}


def test_build_job_has_secrets_but_read_only_token():
    job = JOBS["build"]
    assert job["permissions"] == {"contents": "read"}
    # 金鑰的 environment（只准 main 分支用）；github-pages 環境（與它的保護規則、OIDC）只在 publish
    assert job["environment"] == "sources"
    text = yaml.safe_dump(job)
    assert "secrets.ANTHROPIC_API_KEY" in text
    # HD63：OpenAI 的金鑰是 secret、開關是 Variable，只給「產生 latest.json」那一步
    env = next(s for s in job["steps"] if s.get("id") == "build")["env"]
    assert env["OPENAI_API_KEY"] == "${{ secrets.OPENAI_API_KEY }}"
    assert env["OPENMETEO_API_KEY"] == "${{ secrets.OPENMETEO_API_KEY }}"
    for name in ("OPENMETEO_FORECAST_BASE_URL", "OPENMETEO_ENSEMBLE_BASE_URL"):
        assert env[name] == "${{ vars." + name + " }}"
    assert env["AI_OPENAI"] == "${{ vars.AI_OPENAI }}"
    assert text.count("OPENAI_API_KEY") == 2 and text.count("AI_OPENAI") == 2
    assert "git push" not in text and "push_data.sh" not in text
    assert "deploy-pages" not in text


def test_publish_job_has_no_secrets_and_runs_no_python():
    job = JOBS["publish"]
    assert job["needs"] == "build"
    assert job["permissions"] == {"contents": "write", "pages": "write", "id-token": "write"}
    assert job["environment"]["name"] == "github-pages"
    text = yaml.safe_dump(job, allow_unicode=True)
    assert "secrets." not in text  # GITHUB_TOKEN 由 checkout 預設帶，不用寫出來
    assert "vars." not in text
    assert "env" not in job
    for step in job["steps"]:
        assert_no_repo_python(step)
    uses = [s["uses"].split("@")[0] for s in job["steps"] if "uses" in s]
    assert uses == [
        "actions/checkout",
        "actions/download-artifact",  # data-changes
        "actions/download-artifact",  # github-pages（HD57：發布前檢查）
        "actions/deploy-pages",
    ]


# HD57：publish 可以跑的 Python 只有 tools/ 的兩支檢查腳本（只用標準函式庫，
# `test_check_data_changes.test_check_scripts_use_only_the_standard_library`），而且一定帶 -I
ALLOWED_PYTHON = re.compile(r'python3 -I (?:"\$tools"|tools)/check_(?:data_changes|pages)\.py\b')


def assert_no_repo_python(step: dict) -> None:
    """publish 的步驟：不裝套件、不跑 `src/` 的程式（`events`、`longrange` 的測試也用）。"""
    run = step.get("run", "")
    rest = ALLOWED_PYTHON.sub("", run)
    assert not re.search(r"\b(python3?|pip3?|pytest)\b", rest), step.get("name")
    assert "setup-python" not in step.get("uses", "")
    assert "PYTHONPATH" not in step.get("env", {})
    assert "src/" not in run and "hongthai" not in run


@pytest.mark.parametrize("name", ["push_data.sh", "restore_data.sh"])
def test_publish_scripts_run_only_the_check_scripts(name: str):
    text = (ROOT / "tools" / name).read_text(encoding="utf-8")
    code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    rest = ALLOWED_PYTHON.sub(
        "", code.replace('"$tools/check_data_changes.py"', '"$tools"/check_data_changes.py')
    )
    assert not re.search(r"\b(python3?|pip3?|pytest|curl|wget|eval|source)\b", rest)
    assert "src/" not in code and "PYTHONPATH" not in code


def test_publish_validates_before_it_pushes_or_deploys():
    # HD57：還原（祖先檢查）→ Pages artifact 檢查 → 推 data（允許清單在 push_data.sh 裡）→ 發布
    job = JOBS["publish"]
    names = [s.get("name", s.get("uses")) for s in job["steps"]]
    order = [
        "還原 data 分支的變更",
        "下載 Pages artifact（發布前檢查用）",
        "檢查 Pages artifact",
        "推 data 分支",
        "發布到 GitHub Pages",
    ]
    assert [n for n in names if n in order] == order
    restore = _step("publish", "還原 data 分支的變更")
    assert restore["run"].strip() == 'tools/restore_data.sh data "$IN"'
    assert restore["env"] == {"IN": "${{ runner.temp }}/data-changes"}
    pages = "needs.build.outputs.pages == 'true'"
    dl = _step("publish", "下載 Pages artifact")
    assert dl["if"] == pages
    assert dl["with"] == {"name": "github-pages", "path": "${{ runner.temp }}/pages-artifact"}
    chk = _step("publish", "檢查 Pages artifact")
    assert chk["if"] == pages and "continue-on-error" not in chk
    assert chk["run"].strip() == 'python3 -I tools/check_pages.py tar "$IN/artifact.tar"'
    assert chk["env"] == {"IN": "${{ runner.temp }}/pages-artifact"}
    # deploy-pages 沒有另外指定 artifact：用預設的名稱 github-pages，就是上面驗過的那一份
    assert "with" not in _step("publish", "發布到 GitHub Pages")
    # build 端：上傳之前先擋（同一個條件），失敗就不上傳
    b = [s.get("name", s.get("uses")) for s in JOBS["build"]["steps"]]
    assert b.index("檢查 Pages 目錄") + 1 == b.index("上傳 Pages artifact（留 1 天）")
    pre = _step("build", "檢查 Pages 目錄")
    assert pre["if"] == _step("build", "上傳 Pages artifact")["if"]
    assert pre["run"].strip() == "python3 -I tools/check_pages.py dir public"
    assert "continue-on-error" not in pre


def test_publish_keeps_old_conditions():
    # 原本「推 data 分支」是 if: always()；Pages 只在有 public/latest.json 時發布、排在推 data 之後
    job = JOBS["publish"]
    assert job["if"] == "always() && needs.build.outputs.packed == 'true'"
    names = [s.get("name", s.get("uses")) for s in job["steps"]]
    assert names.index("推 data 分支") < names.index("發布到 GitHub Pages")
    assert _step("publish", "發布到 GitHub Pages")["if"] == "needs.build.outputs.pages == 'true'"
    assert "if" not in _step("publish", "推 data 分支")
    assert _step("publish", "推 data 分支")["run"].strip() == "../tools/push_data.sh data"
    build = JOBS["build"]
    assert _step("build", "產生 latest.json")["continue-on-error"] is True
    assert _step("build", "產生 latest.json")["timeout-minutes"] == 45
    assert (
        _step("build", "包 data 分支的變更")["if"] == "always() && steps.guard.outcome == 'success'"
    )
    assert _step("build", "流程失敗時標紅")["if"] == "steps.build.outcome != 'success'"
    assert build["steps"][0]["name"] == "記開始時間"
    assert build["timeout-minutes"] + job["timeout-minutes"] <= 70


def test_artifacts_expire_after_one_day():
    for name in ("上傳 data 變更", "上傳 Pages artifact"):
        assert _step("build", name)["with"]["retention-days"] == 1, name
    # artifact 只有 data 的 patch 與 public/：都是本來就要公開的
    assert _step("build", "上傳 data 變更")["with"]["path"] == "${{ runner.temp }}/data-changes"
    assert _step("build", "上傳 Pages artifact")["with"]["path"] == "public"


def test_wn3_guard_runs_before_any_artifact():
    """HD56：WN3 公開檢查在包 patch 與兩個上傳之前；檢查失敗時三步都不跑。"""
    steps = JOBS["build"]["steps"]
    names = [s.get("name", s.get("uses")) for s in steps]
    guard = _step("build", "檢查公開的檔沒有 WeatherNext 3 數值")
    assert guard["id"] == "guard" and guard["if"] == "always()"
    assert guard["run"].strip() == "python tools/check_wn3_public.py public --changed data"
    assert "continue-on-error" not in guard
    at = names.index(guard["name"])
    assert names.index("產生 latest.json") < at
    for name in (
        "包 data 分支的變更",
        "上傳 data 變更（artifact，留 1 天）",
        "上傳 Pages artifact（留 1 天）",
    ):
        assert at < names.index(name), name
        assert "steps.guard.outcome == 'success'" in _step("build", name)["if"], name
    uploads = [i for i, s in enumerate(steps) if "upload" in s.get("uses", "")]
    assert uploads and min(uploads) > at


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_actions_are_pinned_to_full_sha(path: Path):
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    uses = [s["uses"] for j in doc["jobs"].values() for s in j["steps"] if "uses" in s]
    assert uses
    for u in uses:
        assert _SHA.match(u), f"{path.name}: {u} 沒有釘完整 commit SHA"
    # 後面要註解版本（Dependabot 靠它更新）
    for line in path.read_text(encoding="utf-8").splitlines():
        if re.search(r"uses:\s", line):
            assert re.search(r"@[0-9a-f]{40} # v\d+\.\d+\.\d+$", line), line


# ---- 兩段 shell 實際跑一遍 ----

# publish 的 checkout 會用到的 tools/（測試的假遠端 main 上也放一份）
PUBLISH_TOOLS = ("push_data.sh", "restore_data.sh", "check_data_changes.py", "check_pages.py")
# 測試用的 data 分支：路徑都是允許清單上的（`tools/check_data_changes.py`）
KEEP = "history/20261110T0105Z.json"
TIMING = "history/timing/2026-11.jsonl"  # 只有 build 寫，沒有 union
CALLS = "history/tdx/calls-2026-11.jsonl"  # build 與 events 都寫，union
NEW_SNAPSHOT = "history/20261110T0705Z.json"
NEW_RAW = "history/raw/2026-11-10/0705Z-taf.json"
NEW_STATS = "history/cancellations/2026-11-10.json"

GIT = shutil.which("git")
BOT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
ENV = {
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}


def _git(cwd: Path, *args: str) -> str:
    r = subprocess.run([GIT, *BOT, *args], cwd=cwd, env=ENV, capture_output=True, text=True)
    assert r.returncode == 0, f"git {' '.join(args)}\n{r.stdout}\n{r.stderr}"
    return r.stdout.strip()


def _bash(cwd: Path, script: str, **env: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", "-c", script], cwd=cwd, env={**ENV, **env}, capture_output=True, text=True
    )


def _commit_all(cwd: Path, msg: str) -> None:
    _git(cwd, "add", "-A")
    _git(cwd, "commit", "-q", "-m", msg)


def _remote(tmp: Path, *, with_data: bool) -> Path:
    """像 GitHub 的遠端：`main`（有 tools/push_data.sh）與 `data`；可以用 SHA 抓舊的 commit。"""
    bare = tmp / "remote.git"
    _git(tmp, "init", "-q", "--bare", "-b", "main", str(bare))
    _git(bare, "config", "uploadpack.allowAnySHA1InWant", "true")
    seed = tmp / "seed"
    _git(tmp, "init", "-q", "-b", "main", str(seed))
    (seed / "tools").mkdir()
    for name in PUBLISH_TOOLS:
        shutil.copy2(ROOT / "tools" / name, seed / "tools" / name)
    _commit_all(seed, "main")
    _git(seed, "push", "-q", str(bare), "main")
    if with_data:
        _git(seed, "checkout", "-q", "--orphan", "data")
        _git(seed, "rm", "-rfq", ".")
        (seed / "history" / "timing").mkdir(parents=True)
        (seed / "history" / "tdx").mkdir()
        (seed / "latest.json").write_text('{"generatedAt":"old","x":"' + "a" * 5000 + '"}\n')
        (seed / KEEP).write_text('{"keep":true}\n')
        (seed / TIMING).write_text('{"n":1}\n')
        # 真的 data 分支只有這個目錄有 union 合併（`sources/tdx.py`：build 與 events
        # 都往同一個檔追加）
        (seed / "history" / "tdx" / ".gitattributes").write_text("*.jsonl merge=union\n")
        (seed / CALLS).write_text('{"n":1}\n')
        _commit_all(seed, "data 0")
        _git(seed, "push", "-q", str(bare), "data")
    return bare


def _checkout(tmp: Path, bare: Path, name: str) -> Path:
    """`actions/checkout` 預設的樣子：main、深度 1。"""
    repo = tmp / name
    _git(tmp, "clone", "-q", "--depth=1", "-b", "main", bare.as_uri(), str(repo))
    return repo


def _build_side(tmp: Path, bare: Path, with_data: bool) -> Path:
    repo = _checkout(tmp, bare, "build")
    if with_data:  # 同「取出 data 分支」那一步
        _git(repo, "fetch", "-q", "--depth=1", "origin", "data:data")
        _git(repo, "worktree", "add", "-q", "data", "data")
    else:
        _git(repo, "worktree", "add", "-q", "--orphan", "-b", "data", "data")
    data = repo / "data"
    for sub in ("timing", "tdx", "raw/2026-11-10", "cancellations"):
        (data / "history" / sub).mkdir(parents=True, exist_ok=True)
    (data / "latest.json").write_text(
        '{"generatedAt":"new","x":"' + "b" * 5000 + '"}'
    )  # 結尾沒換行
    (data / NEW_SNAPSHOT).write_text('{"new":true}\n')
    (data / NEW_RAW).write_bytes('{"名":"值"}\r\n'.encode())  # CRLF、非 ASCII
    (data / NEW_STATS).write_bytes(b"[\n  " + bytes(range(32, 127)) * 40 + b"\n]")
    if not with_data:  # `sources/tdx.py` 第一次寫呼叫紀錄時建
        (data / "history" / "tdx" / ".gitattributes").write_text("*.jsonl merge=union\n")
    for name in (TIMING, CALLS):
        with (data / name).open("a") as f:
            f.write('{"n":"build"}\n')
    out = tmp / "artifact"
    r = _bash(
        repo,
        _step("build", "包 data 分支的變更")["run"],
        OUT=str(out),
        HAS_PAGES="true",
        GITHUB_OUTPUT=str(tmp / "out.txt"),
    )
    assert r.returncode == 0, r.stderr
    assert "packed=true" in (tmp / "out.txt").read_text()
    assert "pages=true" in (tmp / "out.txt").read_text()
    assert sorted(p.name for p in out.iterdir()) == ["base", "data.patch", "tree"]
    return out


def _publish_side(tmp: Path, bare: Path, artifact: Path) -> subprocess.CompletedProcess:
    repo = _checkout(tmp, bare, "publish")
    r = _bash(repo, _step("publish", "還原 data 分支的變更")["run"], IN=str(artifact))
    if r.returncode != 0:
        return r
    return _bash(repo / "data", _step("publish", "推 data 分支")["run"], PATH=_fast_path(tmp))


def _fast_path(tmp: Path) -> str:
    """`push_data.sh` 重試之間的 `sleep 20` 換成不等的（測失敗的情況時不用真的等一分鐘）。"""
    bin_ = tmp / "fastbin"
    if not bin_.exists():
        bin_.mkdir()
        (bin_ / "sleep").write_text("#!/bin/sh\nexit 0\n")
        (bin_ / "sleep").chmod(0o755)
    return f"{bin_}{os.pathsep}{os.environ.get('PATH', '')}"


def _files(bare: Path) -> dict[str, bytes]:
    names = _git(bare, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "data")
    out = {}
    for n in names.splitlines():
        r = subprocess.run([GIT, "show", f"data:{n}"], cwd=bare, env=ENV, capture_output=True)
        out[n] = r.stdout
    return out


OTHER_FILE = "history/events/29W/metar/2026-11-10.jsonl"


def _other_push(tmp: Path, bare: Path, who: str) -> None:
    """另一支流程在收集之後、發布之前先推了 `data`：tdx 的呼叫紀錄多一行、另外一個新檔。"""
    other = tmp / f"other-{who}"
    _git(tmp, "clone", "-q", "-b", "data", bare.as_uri(), str(other))
    with (other / CALLS).open("a") as f:
        f.write(f'{{"n":"{who}"}}\n')
    (other / OTHER_FILE).parent.mkdir(parents=True, exist_ok=True)
    (other / OTHER_FILE).write_text('{"icao":"RCTP"}\n')
    _commit_all(other, f"{who}: x")
    _git(other, "push", "-q", "origin", "data")


needs_git = pytest.mark.skipif(GIT is None or shutil.which("bash") is None, reason="要 git 與 bash")


@needs_git
def test_data_changes_roundtrip_while_events_pushed(tmp_path: Path):
    bare = _remote(tmp_path, with_data=True)
    artifact = _build_side(tmp_path, bare, with_data=True)
    # build 之後、publish 之前，events 推了 data：同一個 .jsonl 多一行、另外一個新檔
    _other_push(tmp_path, bare, "events")

    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "允許清單（data）：6 個變更都符合" in r.stdout
    files = _files(bare)
    assert files[KEEP] == b'{"keep":true}\n'
    assert files[NEW_SNAPSHOT] == b'{"new":true}\n'
    assert files[NEW_RAW] == '{"名":"值"}\r\n'.encode()
    assert files[NEW_STATS] == b"[\n  " + bytes(range(32, 127)) * 40 + b"\n]"
    assert files[OTHER_FILE] == b'{"icao":"RCTP"}\n'  # events 推的還在
    assert files["latest.json"] == b'{"generatedAt":"new","x":"' + b"b" * 5000 + b'"}'
    assert files[TIMING] == b'{"n":1}\n{"n":"build"}\n'
    # union：遠端（events）的行在前、這次的在後，都只有一份
    assert files[CALLS] == b'{"n":1}\n{"n":"events"}\n{"n":"build"}\n'
    assert _git(bare, "rev-list", "--count", "data") == "3"  # data 0、events、build（線性）
    # 訊息的第一行和以前一樣；HD57 多一個同一份 artifact 重跑時不變的識別
    base, tree = (artifact / "base").read_text().strip(), (artifact / "tree").read_text().strip()
    body = _git(bare, "log", "-1", "--format=%B", "data").splitlines()
    assert re.fullmatch(r"data: \d{4}-\d\d-\d\dT\d\d:\d\dZ", body[0])
    assert body[-1] == f"Artifact: {tree}@{base}"


@needs_git
def test_data_changes_roundtrip_first_run_without_data_branch(tmp_path: Path):
    bare = _remote(tmp_path, with_data=False)
    artifact = _build_side(tmp_path, bare, with_data=False)
    assert (artifact / "base").read_text() == ""
    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode == 0, r.stdout + r.stderr
    files = _files(bare)
    assert set(files) == {
        "latest.json",
        NEW_SNAPSHOT,
        NEW_RAW,
        NEW_STATS,
        TIMING,
        CALLS,
        "history/tdx/.gitattributes",  # 內容和清單釘的一樣才收
    }
    tree = (artifact / "tree").read_text().strip()
    assert _git(bare, "log", "-1", "--format=%B", "data").splitlines()[-1] == (
        f"Artifact: {tree}@none"
    )


@needs_git
def test_no_changes_pushes_nothing(tmp_path: Path):
    bare = _remote(tmp_path, with_data=True)
    repo = _checkout(tmp_path, bare, "build")
    _git(repo, "fetch", "-q", "--depth=1", "origin", "data:data")
    _git(repo, "worktree", "add", "-q", "data", "data")
    out = tmp_path / "artifact"
    script = _step("build", "包 data 分支的變更")["run"]
    r = _bash(repo, script, OUT=str(out), HAS_PAGES="false", GITHUB_OUTPUT=str(tmp_path / "o"))
    assert r.returncode == 0, r.stderr
    assert (out / "data.patch").read_bytes() == b""
    before = _git(bare, "rev-parse", "data")
    r = _publish_side(tmp_path, bare, out)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "沒有新檔案" in r.stdout
    assert _git(bare, "rev-parse", "data") == before


@needs_git
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("base", "main\n"),
        ("base", "--upload-pack=x\n"),
        ("base", "x\n" + "0" * 40 + "\n"),
        ("tree", "0" * 39 + "\n"),
        ("tree", ""),
    ],
)
def test_publish_rejects_malformed_artifact(tmp_path: Path, name: str, value: str):
    bare = _remote(tmp_path, with_data=True)
    artifact = _build_side(tmp_path, bare, with_data=True)
    (artifact / name).write_text(value)
    before = _git(bare, "rev-parse", "data")
    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode != 0
    assert "格式不對" in r.stdout
    assert _git(bare, "rev-parse", "data") == before


@needs_git
def test_publish_rejects_patch_that_does_not_match_tree(tmp_path: Path):
    bare = _remote(tmp_path, with_data=True)
    artifact = _build_side(tmp_path, bare, with_data=True)
    patch = (artifact / "data.patch").read_bytes()
    assert b'{"new":true}' in patch
    (artifact / "data.patch").write_bytes(patch.replace(b'{"new":true}', b'{"new":fals}'))
    before = _git(bare, "rev-parse", "data")
    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode != 0
    assert _git(bare, "rev-parse", "data") == before
