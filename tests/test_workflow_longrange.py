"""HD54：`longrange.yml` 比照 HD45／HD51 拆成 collect／publish 兩個 job 之後的界線。不連網。

- collect：裝套件、跑 `python -m hongthai.longrange`，token 只能讀
  （沒有 `contents: write`、沒有 `git push`）
- publish：拿可寫的 token，不引用任何 `secrets.`、不裝套件、不跑 Python
- `--skip-done` 跳過（沒有變更）時不包、publish 不起來；手動按的一律照跑（不帶 `--skip-done`）
- python 失敗（改用上一份、標 stale）時照樣包、publish 照樣推，run 標紅
- 打包那段 shell 和 `events.yml` 的一樣、還原與推送用同兩支 `tools/` 腳本，拿本機的 git repo
  實際跑一遍（git 的輔助函式用 `test_workflow_build` 的）
- HD57：publish 不照單全收 artifact（允許清單、`base` 的祖先檢查；攻擊的前後對照在
  `tests/test_publish_validation.py`）

action 釘完整 commit SHA 的檢查在 `test_workflow_build.test_actions_are_pinned_to_full_sha`
（每支 workflow 都看）。
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
import test_workflow_build as wb
import test_workflow_events as we
import yaml

from hongthai import longrange

ROOT = wb.ROOT
DOC = yaml.safe_load((ROOT / ".github" / "workflows" / "longrange.yml").read_text(encoding="utf-8"))
ON = DOC[True]  # YAML 1.1 把 `on` 讀成 True
JOBS = DOC["jobs"]
TRIGGER = "${{ github.event_name == 'schedule' && 'schedule' || inputs.trigger || 'manual' }}"


def _step(job: str, name: str) -> dict:
    return next(s for s in JOBS[job]["steps"] if s.get("name", "").startswith(name))


def test_top_level_permissions_are_read_only():
    assert DOC["permissions"] == {"contents": "read"}
    assert DOC["concurrency"] == {"group": "longrange", "cancel-in-progress": False}
    assert list(JOBS) == ["collect", "publish"]
    for job in JOBS.values():  # concurrency 掛在整個 run，不是各 job 自己一組
        assert "concurrency" not in job


def test_triggers_and_inputs_unchanged():
    assert ON["schedule"] == [{"cron": "47 11 * * *"}]
    inputs = ON["workflow_dispatch"]["inputs"]
    assert list(inputs) == ["trigger"]
    assert inputs["trigger"]["type"] == "choice"
    assert inputs["trigger"]["options"] == ["manual", "cloudflare"]
    assert inputs["trigger"]["default"] == "manual"


def test_collect_job_has_read_only_token_and_only_openmeteo_secret():
    job = JOBS["collect"]
    assert job["permissions"] == {"contents": "read"}
    assert job["environment"] == "sources"
    assert job["timeout-minutes"] == 30
    assert job["env"] == {"PYTHONPATH": "src"}
    text = yaml.safe_dump(job, allow_unicode=True)
    assert re.findall(r"secrets\.([A-Z_]+)", text) == ["OPENMETEO_API_KEY"]
    assert "git push" not in text and "push_data.sh" not in text


def test_collect_steps_keep_their_behaviour():
    steps = JOBS["collect"]["steps"]
    by_if = {s["name"]: s.get("if") for s in steps if "name" in s}
    assert by_if == {
        "裝 eccodes": None,
        "裝套件": None,
        "取出 data 分支（上一份 longrange.json 與陣風係數）": None,
        "產生 longrange.json": None,
        # 原本「推 data 分支」是 if: always()：python 失敗時寫回的 stale 那份照樣推
        "包 data 分支的變更": "always()",
        "上傳 data 變更（artifact，留 1 天）": "always() && steps.pack.outputs.packed == 'true'",
        "流程失敗時標紅": "steps.longrange.outcome != 'success'",
    }
    gen = _step("collect", "產生 longrange.json")
    assert gen["id"] == "longrange"
    assert gen["continue-on-error"] is True
    # HD64：OPENMETEO_MODE 是 repo 的 Variable，沒設是空字串＝預設
    assert gen["env"] == {
        "TRIGGER": TRIGGER,
        "OPENMETEO_MODE": "${{ vars.OPENMETEO_MODE }}",
        "OPENMETEO_ENSEMBLE_BASE_URL": "${{ vars.OPENMETEO_ENSEMBLE_BASE_URL }}",
        "OPENMETEO_API_KEY": "${{ secrets.OPENMETEO_API_KEY }}",
    }
    assert [s.get("continue-on-error") for s in steps].count(True) == 1
    # 會改 data/ 的步驟都在打包之前；標紅在上傳之後（collect 紅了也已經上傳）
    names = [s.get("name", s.get("uses")) for s in steps]
    assert names[-3:] == [
        "包 data 分支的變更",
        "上傳 data 變更（artifact，留 1 天）",
        "流程失敗時標紅",
    ]
    assert "exit 1" in _step("collect", "流程失敗時標紅")["run"]
    pins = [s["uses"].split("@")[0] for s in steps if "uses" in s]
    assert pins == ["actions/checkout", "actions/setup-python", "actions/upload-artifact"]


@pytest.mark.parametrize(
    ("trigger", "skip"),
    [("manual", False), ("cloudflare", True), ("schedule", True)],
)
def test_only_manual_runs_without_skip_done(tmp_path: Path, trigger: str, skip: bool):
    # 把 python 換成只印參數的假程式，實際跑「產生 longrange.json」那段 shell
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    fake = bin_ / "python"
    fake.write_text('#!/bin/sh\necho "$@"\n')
    fake.chmod(0o755)
    r = wb._bash(
        tmp_path,
        _step("collect", "產生 longrange.json")["run"],
        TRIGGER=trigger,
        PATH=f"{bin_}{os.pathsep}{os.environ.get('PATH', '')}",
    )
    assert r.returncode == 0, r.stderr
    args = "-m hongthai.longrange --archive data"
    assert r.stdout.strip() == (f"{args} --skip-done" if skip else args)


def test_only_artifact_is_the_data_patch_and_expires_after_one_day():
    uploads = [s for s in JOBS["collect"]["steps"] if "upload" in s.get("uses", "")]
    assert len(uploads) == 1
    assert uploads[0]["with"] == {
        "name": "data-changes",
        "path": "${{ runner.temp }}/data-changes",
        "if-no-files-found": "error",
        "retention-days": 1,
    }
    assert _step("collect", "包 data 分支的變更")["env"] == {
        "OUT": "${{ runner.temp }}/data-changes"
    }


def test_pack_and_restore_are_the_same_as_events():
    # 同一種包法與還原：events.yml 那邊的實跑測試（壞掉的 artifact）也涵蓋這裡
    mine, theirs = _step("collect", "包 data 分支的變更"), we._step("collect", "包 data 分支的變更")
    assert mine["run"] == theirs["run"] and mine["env"] == theirs["env"]
    # 還原是同一支腳本，只差流程的名字（各用各的允許清單）
    mine, theirs = (
        _step("publish", "還原 data 分支的變更"),
        we._step("publish", "還原 data 分支的變更"),
    )
    assert mine["run"].strip() == 'tools/restore_data.sh longrange "$IN"'
    assert theirs["run"].strip() == 'tools/restore_data.sh events "$IN"'
    assert mine["env"] == theirs["env"]


def test_publish_job_has_no_secrets_and_runs_no_python():
    job = JOBS["publish"]
    assert job["needs"] == "collect"
    # 有 always()：python 失敗時 collect 標紅，publish 照樣推 stale 那份（原本「推 data 分支」的
    # if: always()）；沒有變更（--skip-done 跳過）不起來
    assert job["if"] == "always() && needs.collect.outputs.packed == 'true'"
    assert job["permissions"] == {"contents": "write"}
    assert "environment" not in job
    assert JOBS["collect"]["outputs"] == {"packed": "${{ steps.pack.outputs.packed }}"}
    text = yaml.safe_dump(job, allow_unicode=True)
    assert "secrets." not in text  # GITHUB_TOKEN 由 checkout 預設帶，不用寫出來
    assert "vars." not in text
    assert "env" not in job
    for step in job["steps"]:
        wb.assert_no_repo_python(step)
        assert "python" not in step.get("run", "")  # 檢查腳本由 tools/push_data.sh 呼叫
        assert "if" not in step and "continue-on-error" not in step
    uses = [s["uses"].split("@")[0] for s in job["steps"] if "uses" in s]
    assert uses == ["actions/checkout", "actions/download-artifact"]
    assert _step("publish", "推 data 分支")["run"].strip() == "../tools/push_data.sh longrange"
    assert job["timeout-minutes"] <= 10


def test_same_action_versions_as_events():
    def pins(doc: dict) -> dict[str, str]:
        uses = [s["uses"] for j in doc["jobs"].values() for s in j["steps"] if "uses" in s]
        return dict(u.split("@") for u in uses)

    events = pins(we.DOC)
    for name, sha in pins(DOC).items():
        assert events[name] == sha, name


# ---- 兩段 shell 實際跑一遍（longrange 的檔） ----

NOW = datetime(2026, 12, 6, 11, 47, tzinfo=UTC)
BASE = "2026-12-06"


def _remote(tmp: Path, *, done: dict | None) -> Path:
    """`data` 分支上另外放一份 `longrange.json`（`done`）與前一天的歷史檔。"""
    bare = wb._remote(tmp, with_data=True)
    seed = tmp / "seed-lr"
    wb._git(tmp, "clone", "-q", "-b", "data", bare.as_uri(), str(seed))
    hist = seed / "history" / "longrange"
    hist.mkdir(parents=True)
    (hist / "2026-12-05.json").write_text('{"base":"2026-12-05"}\n')
    if done is not None:
        (seed / "longrange.json").write_text(json.dumps({"schema": 1, **done}) + "\n")
    wb._commit_all(seed, "longrange: seed")
    wb._git(seed, "push", "-q", "origin", "data")
    return bare


def _collect_side(tmp: Path, bare: Path, write) -> tuple[Path, str]:
    repo = wb._checkout(tmp, bare, "collect")
    wb._git(repo, "fetch", "-q", "--depth=1", "origin", "data:data")  # 同「取出 data 分支」
    wb._git(repo, "worktree", "add", "-q", "data", "data")
    write(repo / "data")
    out = tmp / "artifact"
    r = wb._bash(
        repo,
        _step("collect", "包 data 分支的變更")["run"],
        OUT=str(out),
        GITHUB_OUTPUT=str(tmp / "out.txt"),
    )
    assert r.returncode == 0, r.stderr
    return out, r.stdout + (tmp / "out.txt").read_text()


def _publish_side(tmp: Path, bare: Path, artifact: Path) -> subprocess.CompletedProcess:
    repo = wb._checkout(tmp, bare, "publish")
    r = wb._bash(repo, _step("publish", "還原 data 分支的變更")["run"], IN=str(artifact))
    if r.returncode != 0:
        return r
    return wb._bash(repo / "data", _step("publish", "推 data 分支")["run"], PATH=wb._fast_path(tmp))


def _new_day(data: Path) -> None:
    doc = {"schema": 1, "generatedAt": "2026-12-06T11:49:00Z", "stale": False, "base": BASE}
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    (data / "longrange.json").write_text(text + "\n")
    (data / "history" / "longrange" / f"{BASE}.json").write_text(text + "\n")


@wb.needs_git
def test_longrange_changes_roundtrip_while_events_pushed(tmp_path: Path):
    bare = _remote(tmp_path, done={"base": "2026-12-05", "stale": False})
    artifact, out = _collect_side(tmp_path, bare, _new_day)
    assert "packed=true" in out
    assert sorted(p.name for p in artifact.iterdir()) == ["base", "data.patch", "tree"]
    # artifact 裡只有 longrange 的兩個檔
    patch = (artifact / "data.patch").read_text()
    assert re.findall(r"^diff --git a/(\S+)", patch, flags=re.M) == [
        f"history/longrange/{BASE}.json",
        "longrange.json",
    ]
    # collect 之後、publish 之前，events 推了 data：tdx 呼叫紀錄的 .jsonl 多一行、事件檔
    wb._other_push(tmp_path, bare, "events")

    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode == 0, r.stdout + r.stderr
    files = wb._files(bare)
    assert json.loads(files["longrange.json"])["base"] == BASE
    assert files[f"history/longrange/{BASE}.json"] == files["longrange.json"]
    assert files["history/longrange/2026-12-05.json"] == b'{"base":"2026-12-05"}\n'
    assert files[wb.OTHER_FILE] == b'{"icao":"RCTP"}\n'  # events 推的還在
    assert files[wb.CALLS] == b'{"n":1}\n{"n":"events"}\n'
    # data 0、seed、events、longrange（線性）
    assert wb._git(bare, "rev-list", "--count", "data") == "4"
    # 一次 run 一個 commit，訊息和以前一樣是 `longrange: <UTC 時間>`
    assert re.fullmatch(
        r"longrange: \d{4}-\d\d-\d\dT\d\d:\d\dZ",
        wb._git(bare, "log", "-1", "--format=%s", "data"),
    )


@wb.needs_git
def test_stale_previous_is_still_published(tmp_path: Path):
    # python 失敗、改用上一份（只改 longrange.json，不寫 history/）：照樣包、照樣推
    bare = _remote(tmp_path, done={"base": "2026-12-05", "stale": False})

    def stale(data: Path) -> None:
        prev = json.loads((data / "longrange.json").read_text())
        doc = longrange.mark_stale(prev, NOW, {"all": "KeyError"})
        (data / "longrange.json").write_text(json.dumps(doc) + "\n")

    artifact, out = _collect_side(tmp_path, bare, stale)
    assert "packed=true" in out
    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode == 0, r.stdout + r.stderr
    doc = json.loads(wb._files(bare)["longrange.json"])
    assert doc["stale"] is True and doc["base"] == "2026-12-05"


@wb.needs_git
def test_skip_done_packs_nothing(tmp_path: Path, monkeypatch):
    # 後到的那次（Worker 與 GitHub cron 都觸發）：真的跑 longrange 的 --skip-done，
    # data/ 一個字都不動
    bare = _remote(tmp_path, done={"base": BASE, "stale": False})
    monkeypatch.setattr(longrange, "utcnow", lambda: NOW)

    def run(*a, **k):
        raise AssertionError("這個基準日出過，不該跑")

    monkeypatch.setattr(longrange, "run", run)

    def skip(data: Path) -> None:
        assert longrange.main(["--archive", str(data), "--skip-done"]) == 0

    artifact, out = _collect_side(tmp_path, bare, skip)
    assert "沒有新檔案" in out
    assert "packed=false" in out and "packed=true" not in out
    assert not artifact.exists()  # 沒有東西可上傳；publish 的 if 不成立


@wb.needs_git
def test_publish_rejects_patch_that_does_not_match_tree(tmp_path: Path):
    bare = _remote(tmp_path, done=None)
    artifact, _ = _collect_side(tmp_path, bare, _new_day)
    patch = (artifact / "data.patch").read_bytes()
    assert BASE.encode() in patch
    (artifact / "data.patch").write_bytes(patch.replace(BASE.encode(), b"2099-01-01"))
    before = wb._git(bare, "rev-parse", "data")
    r = _publish_side(tmp_path, bare, artifact)
    assert r.returncode != 0
    assert wb._git(bare, "rev-parse", "data") == before
