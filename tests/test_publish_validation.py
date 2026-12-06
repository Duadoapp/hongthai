"""HD57：發布 job 不再照單全收收集端的 artifact——拿本機的 git repo 實際跑發布流程的前後對照。
不連網。

每個攻擊樣本跑兩次：`_old_publish` 是 HD57 之前 publish job 的做法（原樣留在這個檔裡當對照：只看
`base`／`tree` 的格式、patch 套不套得上、樹對不對），`_publish` 是現在的（`tools/restore_data.sh`＋
`tools/push_data.sh`）。以前會推上 `data` 的，現在要失敗、遠端不變、訊息只有路徑與原因。

1. `base` 要在遠端 `data` 的歷史上
2. 允許清單（路徑、狀態、檔案模式；清單本身的單元測試在 `tests/test_check_data_changes.py`）
4. 同一份 artifact 重跑不重推（`.jsonl` 不多出重複的行）
5. 颱風路徑檔兩邊同時新增：保留遠端那份、其餘照推；別的衝突照舊失敗
"""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
import test_workflow_build as wb
import test_workflow_events as we
import test_workflow_longrange as wl

pytestmark = wb.needs_git

PACK = we._step("collect", "包 data 分支的變更")["run"]
WORKFLOWS = {"data": wb, "events": we, "longrange": wl}

# HD57 之前三支 workflow 的「還原 data 分支的變更」（`build.yml` 的版本；另外兩支不收空的 base）
OLD_RESTORE = r"""
set -eu
base=$(cat "$IN/base")
tree=$(cat "$IN/tree")
if ! [[ "$tree" =~ ^[0-9a-f]{40}$ && "$base" =~ ^([0-9a-f]{40})?$ ]]; then
  echo "::error::artifact 的 base／tree 格式不對"
  exit 1
fi
if [ -n "$base" ]; then
  git fetch --depth=1 origin "$base"
  git worktree add -B data data "$base"
else
  git worktree add --orphan -b data data
fi
cd data
if [ -s "$IN/data.patch" ]; then
  git apply --index --binary --whitespace=nowarn "$IN/data.patch"
fi
if [ "$(git write-tree)" != "$tree" ]; then
  echo "::error::套用 patch 之後的樹和 build 的不一樣"
  exit 1
fi
"""

# HD57 之前的 `tools/push_data.sh`
OLD_PUSH = r"""
set -u
git add -A
if git diff --cached --quiet; then
  echo "沒有新檔案"
  exit 0
fi
git -c user.name="github-actions[bot]" \
    -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit -q -m "${1:-data}: $(date -u +%Y-%m-%dT%H:%MZ)"
for attempt in 1 2 3 4; do
  if git ls-remote --exit-code --heads origin data > /dev/null; then
    if ! git -c user.name="github-actions[bot]" \
        -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
        pull -q --rebase origin data; then
      git rebase --abort 2> /dev/null || true
      echo "::warning::第 $attempt 次 rebase 失敗"
    elif git push -q origin HEAD:data; then
      exit 0
    fi
  elif git push -q origin HEAD:data; then
    exit 0
  fi
  if [ "$attempt" -lt 4 ]; then
    echo "第 $attempt 次推失敗，20 秒後重試"
    sleep 20
  fi
done
echo "::error::data 分支推了 4 次都失敗"
exit 1
"""

SECRET = "不該出現在日誌的內容-7f3a"
TRACK = "history/events/29W/tracks/20261020T0000Z-ifs.json"
WN3_EVENT = "history/events/29W/wn3/20261020T0000Z.json"


def _collect(tmp: Path, bare: Path, mutate: Callable[[Path], None], name: str = "collect") -> Path:
    """收集端：取出 `data`、動手腳（`mutate`）、照 workflow 的那段 shell 包成 artifact。"""
    repo = wb._checkout(tmp, bare, name)
    wb._git(repo, "fetch", "-q", "--depth=1", "origin", "data:data")
    wb._git(repo, "worktree", "add", "-q", "data", "data")
    mutate(repo / "data")
    out = tmp / f"artifact-{name}"
    r = wb._bash(repo, PACK, OUT=str(out), GITHUB_OUTPUT=str(tmp / f"out-{name}.txt"))
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in out.iterdir()) == ["base", "data.patch", "tree"]
    return out


def _publish(
    tmp: Path, bare: Path, artifact: Path, flow: str, name: str = "publish"
) -> subprocess.CompletedProcess:
    """現在的 publish job：workflow 裡那兩步原樣跑。"""
    mod = WORKFLOWS[flow]
    repo = wb._checkout(tmp, bare, name)
    r = wb._bash(repo, mod._step("publish", "還原 data 分支的變更")["run"], IN=str(artifact))
    if r.returncode != 0:
        return r
    push = wb._bash(
        repo / "data", mod._step("publish", "推 data 分支")["run"], PATH=wb._fast_path(tmp)
    )
    push.stdout = r.stdout + push.stdout
    return push


def _old_publish(
    tmp: Path, bare: Path, artifact: Path, flow: str, name: str = "old"
) -> tuple[subprocess.CompletedProcess, Path]:
    """HD57 之前的 publish job，推到遠端的一份複本（不動 `bare`）。回傳結果與那份複本。"""
    copy = tmp / f"{name}-remote.git"
    if not copy.exists():
        shutil.copytree(bare, copy)
    repo = wb._checkout(tmp, copy, name)
    r = wb._bash(repo, OLD_RESTORE, IN=str(artifact))
    if r.returncode == 0:
        r = wb._bash(repo / "data", f"set -- {flow}\n{OLD_PUSH}", PATH=wb._fast_path(tmp))
    return r, copy


def _tip(bare: Path) -> str:
    return wb._git(bare, "rev-parse", "data")


def _append(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(text)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


# ---- 2. 允許清單：以前會推上去的，現在擋 ----


def _delete_history(data: Path) -> None:
    (data / wb.KEEP).unlink()


def _wipe_everything(data: Path) -> None:
    for p in data.iterdir():
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    _write(data / "latest.json", "{}\n")


def _rewrite_history(data: Path) -> None:
    _write(data / wb.KEEP, f'{{"keep":"{SECRET}"}}\n')


def _symlink(data: Path) -> None:
    os.symlink("/etc/passwd", data / wb.NEW_SNAPSHOT)


def _symlink_latest(data: Path) -> None:
    (data / "latest.json").unlink()
    os.symlink(wb.KEEP, data / "latest.json")


def _executable(data: Path) -> None:
    _write(data / wb.NEW_SNAPSHOT, f"#!/bin/sh\necho {SECRET}\n")
    (data / wb.NEW_SNAPSHOT).chmod(0o755)


def _root_gitattributes(data: Path) -> None:
    _write(data / ".gitattributes", "*.json merge=union\n*.jsonl -merge\n")
    _append(data / wb.TIMING, '{"n":"x"}\n')


def _change_gitattributes(data: Path) -> None:
    _write(data / "history" / "tdx" / ".gitattributes", "*.jsonl merge=ours\n")


def _new_gitattributes(data: Path) -> None:
    _write(data / "history" / "timing" / ".gitattributes", "*.jsonl merge=union\n")


def _unlisted_file(data: Path) -> None:
    _write(data / "index.html", f"<script>{SECRET}</script>\n")


def _unlisted_dir(data: Path) -> None:
    _write(data / ".github" / "workflows" / "x.yml", f"on: push # {SECRET}\n")


def _odd_name(data: Path) -> None:
    _write(data / "history" / "x\n::error::有 空白.json", f'"{SECRET}"\n')


def _truncate_jsonl(data: Path) -> None:
    _write(data / wb.TIMING, f'{{"n":"{SECRET}"}}\n')


def _edit_jsonl_line(data: Path) -> None:
    _write(data / wb.CALLS, '{"n":0}\n{"n":2}\n')


def _other_flows_file(data: Path) -> None:
    _write(data / "latest.json", f'{{"generatedAt":"{SECRET}"}}\n')


ATTACKS = [
    ("data", _delete_history, wb.KEEP, "不能刪除"),
    ("data", _wipe_everything, wb.KEEP, "不能刪除"),
    ("data", _rewrite_history, wb.KEEP, "只能新增"),
    ("data", _symlink, wb.NEW_SNAPSHOT, "symlink"),
    ("data", _symlink_latest, "latest.json", "不能換檔案類型"),
    ("data", _executable, wb.NEW_SNAPSHOT, "可執行檔"),
    ("data", _root_gitattributes, ".gitattributes", ".gitattributes 不能動"),
    ("events", _change_gitattributes, "history/tdx/.gitattributes", ".gitattributes 不能動"),
    ("data", _new_gitattributes, "history/timing/.gitattributes", ".gitattributes 不能動"),
    ("data", _unlisted_file, "index.html", "不在 data 的允許清單裡"),
    ("longrange", _unlisted_dir, ".github/workflows/x.yml", "不在 longrange 的允許清單裡"),
    ("events", _odd_name, r"history/x\x0a:\x3aerror:\x3a", "不在 events 的允許清單裡"),
    ("data", _truncate_jsonl, wb.TIMING, "只能往後加"),
    ("events", _edit_jsonl_line, wb.CALLS, "只能往後加"),
    ("events", _other_flows_file, "latest.json", "不在 events 的允許清單裡"),
    ("longrange", _other_flows_file, "latest.json", "不在 longrange 的允許清單裡"),
]


@pytest.mark.parametrize(
    ("flow", "mutate", "path", "why"), ATTACKS, ids=[f"{a[0]}-{a[1].__name__}" for a in ATTACKS]
)
def test_attack_used_to_be_pushed_and_is_now_rejected(
    tmp_path: Path, flow: str, mutate, path: str, why: str
):
    bare = wb._remote(tmp_path, with_data=True)
    before = _tip(bare)
    artifact = _collect(tmp_path, bare, mutate)

    # 以前：patch 套得上、樹對得上就推
    old, old_remote = _old_publish(tmp_path, bare, artifact, flow)
    assert old.returncode == 0, old.stdout + old.stderr
    assert _tip(old_remote) != before

    # 現在：失敗、沒推、訊息只有路徑與原因
    r = _publish(tmp_path, bare, artifact, flow)
    assert r.returncode == 1, r.stdout + r.stderr
    assert _tip(bare) == before
    line = next(ln for ln in r.stdout.splitlines() if ln.startswith(f"  {path}"))
    assert line.endswith(f"：{why}") or why in line
    assert "::error::data 的變更有" in r.stdout and f"不在 {flow} 的允許清單裡" in r.stdout
    assert SECRET not in r.stdout + r.stderr
    # 檔名裡的換行與 `::` 不會變成另一行 workflow 指令
    assert [ln for ln in r.stdout.splitlines() if ln.startswith("::")] == [
        r.stdout.splitlines()[-1]
    ]


def test_good_and_bad_changes_together_push_nothing(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    before = _tip(bare)

    def mutate(data: Path) -> None:
        _write(data / wb.NEW_SNAPSHOT, '{"new":true}\n')
        _write(data / "latest.json", '{"generatedAt":"new"}\n')
        _delete_history(data)

    r = _publish(tmp_path, bare, _collect(tmp_path, bare, mutate), "data")
    assert r.returncode == 1
    assert f"  {wb.KEEP}：不能刪除" in r.stdout
    assert "有 1 個不在 data 的允許清單裡（共 3 個）" in r.stdout
    assert _tip(bare) == before


# ---- 1. base 要在 data 的歷史上 ----


def _clean_change(data: Path) -> None:
    _append(data / wb.TIMING, '{"n":"build"}\n')


def _artifact_on(tmp: Path, bare: Path, base: str, name: str) -> Path:
    """收集端自己挑 `base`（不是取出 `data` 得到的那個），在上面做一個清單內的小變更。"""
    repo = wb._checkout(tmp, bare, name)
    wb._git(repo, "fetch", "-q", "--depth=1", "origin", base)
    wb._git(repo, "worktree", "add", "-q", "-B", "data", "data", base)
    _write(repo / "data" / wb.NEW_SNAPSHOT, '{"new":true}\n')
    out = tmp / f"artifact-{name}"
    r = wb._bash(repo, PACK, OUT=str(out), GITHUB_OUTPUT=str(tmp / f"out-{name}.txt"))
    assert r.returncode == 0, r.stderr
    assert (out / "base").read_text().strip() == base
    return out


def _side_branch(tmp: Path, bare: Path, *, orphan: bool) -> str:
    """repo 裡另一個不在 `data` 上的 commit（別的分支、或 fork 的 PR：用 SHA 都抓得到）。"""
    side = tmp / "side"
    wb._git(tmp, "clone", "-q", "-b", "data", bare.as_uri(), str(side))
    if orphan:
        wb._git(side, "checkout", "-q", "--orphan", "evil")
        wb._git(side, "rm", "-rfq", ".")
    _write(side / "index.html", "<script>evil</script>\n")
    _write(side / ".github" / "workflows" / "evil.yml", "on: push\n")
    wb._commit_all(side, "evil")
    wb._git(side, "push", "-q", "origin", "HEAD:refs/heads/evil")
    return wb._git(side, "rev-parse", "HEAD")


@pytest.mark.parametrize("orphan", [False, True], ids=["child-of-data", "unrelated"])
def test_base_outside_data_history_is_rejected(tmp_path: Path, orphan: bool):
    bare = wb._remote(tmp_path, with_data=True)
    before = _tip(bare)
    evil = _side_branch(tmp_path, bare, orphan=orphan)
    assert _tip(bare) == before
    artifact = _artifact_on(tmp_path, bare, evil, "collect")
    # patch 本身很乾淨（只新增一份歷史快照）：允許清單看 patch 看不出問題
    assert (artifact / "data.patch").read_text().count("diff --git") == 1

    # 以前：base 是什麼就從什麼開始，rebase 時把 evil 那個 commit 新增的檔一起帶上 data
    old, old_remote = _old_publish(tmp_path, bare, artifact, "data")
    assert old.returncode == 0, old.stdout + old.stderr
    files = wb._files(old_remote)
    assert "index.html" in files and ".github/workflows/evil.yml" in files

    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "::error::artifact 的 base 不在 data 分支的歷史上" in r.stdout
    assert _tip(bare) == before


def test_older_ancestor_base_is_accepted(tmp_path: Path):
    # 收集期間別的流程推了兩次：base 是遠端 data 往回第二個，照常發布
    bare = wb._remote(tmp_path, with_data=True)
    base = _tip(bare)
    artifact = _collect(tmp_path, bare, _clean_change)
    wb._other_push(tmp_path, bare, "events")
    wb._other_push(tmp_path, bare, "longrange")
    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 0, r.stdout + r.stderr
    assert wb._git(bare, "rev-list", "--count", f"{base}..data") == "3"
    assert wb._files(bare)[wb.TIMING] == b'{"n":1}\n{"n":"build"}\n'


def test_base_that_does_not_exist_is_rejected(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    before = _tip(bare)
    artifact = _collect(tmp_path, bare, _clean_change)
    (artifact / "base").write_text("0123456789abcdef0123456789abcdef01234567\n")
    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 1
    assert "::error::抓不到 artifact 的 base" in r.stdout
    assert _tip(bare) == before


def test_empty_base_is_rejected_once_data_exists(tmp_path: Path):
    # 還沒有 data 分支時 build 的 base 是空的（`test_workflow_build` 的第一次發布）；
    # 已經有 data 時空的 base 等於拿一棵全新的樹去接，以前只要沒有衝突就推得上去
    bare = wb._remote(tmp_path, with_data=True)
    before = _tip(bare)
    repo = wb._checkout(tmp_path, bare, "collect")
    wb._git(repo, "worktree", "add", "-q", "--orphan", "-b", "data", "data")
    _write(repo / "data" / wb.NEW_SNAPSHOT, '{"new":true}\n')
    artifact = tmp_path / "artifact"
    pack = wb._step("build", "包 data 分支的變更")["run"]
    r = wb._bash(repo, pack, OUT=str(artifact), HAS_PAGES="false", GITHUB_OUTPUT=os.devnull)
    assert r.returncode == 0 and (artifact / "base").read_text() == ""

    old, old_remote = _old_publish(tmp_path, bare, artifact, "data")
    assert old.returncode == 0 and _tip(old_remote) != before

    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 1
    assert "::error::遠端已經有 data 分支，artifact 的 base 卻是空的" in r.stdout
    assert _tip(bare) == before


def test_base_without_remote_data_is_rejected(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, _clean_change)
    wb._git(bare, "branch", "-m", "data", "elsewhere")  # base 還抓得到，但遠端沒有 data 分支了
    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 1
    assert "::error::遠端沒有 data 分支，artifact 卻有 base" in r.stdout
    assert wb._git(bare, "branch", "--list", "data") == ""


# ---- 4. 同一份 artifact 重跑不重推 ----


def _events_hour(data: Path) -> None:
    _append(data / wb.CALLS, '{"n":"events"}\n')
    _append(data / "history" / "events" / "29W" / "metar" / "2026-11-10.jsonl", '{"m":1}\n')


def test_rerun_of_same_artifact_does_not_push_again(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, _events_hour)
    # 收集之後、第一次發布之前 build 推了（同一個 union 的 .jsonl 多一行）
    _build_push(tmp_path, bare, "b1", '{"n":"build1"}\n')
    r = _publish(tmp_path, bare, artifact, "events", "publish1")
    assert r.returncode == 0, r.stdout + r.stderr
    expected = b'{"n":1}\n{"n":"build1"}\n{"n":"events"}\n'
    assert wb._files(bare)[wb.CALLS] == expected
    pushed = _tip(bare)

    # 馬上重跑（遠端最新的就是剛才推的那個 commit）
    r = _publish(tmp_path, bare, artifact, "events", "publish2")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "這份 artifact 已經推過" in r.stdout
    assert _tip(bare) == pushed

    # 之後別的流程又推了，再重跑一次（例如 Pages 那一步失敗、隔一陣子按 Re-run failed jobs）
    _build_push(tmp_path, bare, "b2", '{"n":"build2"}\n')
    later = _tip(bare)
    r = _publish(tmp_path, bare, artifact, "events", "publish3")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "這份 artifact 已經推過" in r.stdout
    assert _tip(bare) == later
    assert wb._files(bare)[wb.CALLS] == expected + b'{"n":"build2"}\n'


def test_rerun_used_to_duplicate_union_lines(tmp_path: Path):
    # 對照：HD57 之前同樣的順序（別的流程在第一次發布之前、之後各推一行，這次的行被夾在中間），
    # 重跑會再 rebase 一次，union 合併把這次的行又加了一份。只有一邊有別人的行（或馬上重跑）時
    # git 自己合得乾淨、不會重複（git 2.43 實測）——所以以前很少見，但不是不會發生
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, _events_hour)
    _build_push(tmp_path, bare, "b1", '{"n":"build1"}\n')
    old1, remote = _old_publish(tmp_path, bare, artifact, "events", "old1")
    assert old1.returncode == 0
    _build_push(tmp_path, remote, "b2", '{"n":"build2"}\n')
    repo = wb._checkout(tmp_path, remote, "old2")
    assert wb._bash(repo, OLD_RESTORE, IN=str(artifact)).returncode == 0
    old2 = wb._bash(repo / "data", OLD_PUSH, PATH=wb._fast_path(tmp_path))
    assert old2.returncode == 0, old2.stdout + old2.stderr
    assert wb._files(remote)[wb.CALLS].decode().splitlines() == [
        '{"n":1}',
        '{"n":"build1"}',
        '{"n":"events"}',
        '{"n":"build2"}',
        '{"n":"events"}',  # 重複的那一行
    ]


def test_different_artifact_with_same_base_is_still_pushed(tmp_path: Path):
    # 識別是 tree＋base：同一個 base 上不同的變更不會被當成已經推過
    bare = wb._remote(tmp_path, with_data=True)
    a1 = _collect(tmp_path, bare, _events_hour, "c1")
    a2 = _collect(tmp_path, bare, lambda d: _append(d / wb.CALLS, '{"n":"other"}\n'), "c2")
    assert (a1 / "base").read_text() == (a2 / "base").read_text()
    assert _publish(tmp_path, bare, a1, "events", "p1").returncode == 0
    r = _publish(tmp_path, bare, a2, "events", "p2")
    assert r.returncode == 0 and "已經推過" not in r.stdout
    assert wb._files(bare)[wb.CALLS] == b'{"n":1}\n{"n":"events"}\n{"n":"other"}\n'


def _build_push(tmp: Path, bare: Path, name: str, line: str) -> None:
    other = tmp / f"direct-{name}"
    wb._git(tmp, "clone", "-q", "-b", "data", bare.as_uri(), str(other))
    _append(other / wb.CALLS, line)
    wb._commit_all(other, f"data: {name}")
    wb._git(other, "push", "-q", "origin", "data")


# ---- 5. 先到先贏：颱風路徑檔兩邊同時新增 ----


def _direct_push(tmp: Path, bare: Path, name: str, files: dict[str, str]) -> None:
    other = tmp / f"direct-{name}"
    wb._git(tmp, "clone", "-q", "-b", "data", bare.as_uri(), str(other))
    for path, text in files.items():
        _write(other / path, text)
    wb._commit_all(other, f"events: {name}")
    wb._git(other, "push", "-q", "origin", "data")


def _build_report(data: Path) -> None:
    _write(data / "latest.json", '{"generatedAt":"new"}\n')
    _write(data / wb.NEW_SNAPSHOT, '{"new":true}\n')
    _write(data / TRACK, '{"model":"ifs","by":"build"}\n')
    _append(data / wb.TIMING, '{"n":"build"}\n')


def test_track_added_on_both_sides_keeps_the_published_one(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, _build_report)
    # build 收集期間，events 的 backfill-tracks 先推了同一個路徑檔（內容不同：抽的時間點不一樣）
    _direct_push(tmp_path, bare, "backfill", {TRACK: '{"model":"ifs","by":"events"}\n'})
    before = _tip(bare)

    # 以前：四次都是同一個衝突，整批沒推（那一報的 latest.json 與歷史都沒上去）
    old, old_remote = _old_publish(tmp_path, bare, artifact, "data")
    assert old.returncode == 1
    assert old.stdout.count("rebase 失敗") == 4
    assert _tip(old_remote) == before

    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"遠端已經有（先到先贏，保留遠端那份）：{TRACK}" in r.stdout
    assert "rebase 失敗" not in r.stdout
    files = wb._files(bare)
    assert files[TRACK] == b'{"model":"ifs","by":"events"}\n'  # 遠端那份
    assert files["latest.json"] == b'{"generatedAt":"new"}\n'  # 其餘照推
    assert files[wb.NEW_SNAPSHOT] == b'{"new":true}\n'
    assert files[wb.TIMING] == b'{"n":1}\n{"n":"build"}\n'
    assert wb._git(bare, "rev-list", "--count", f"{before}..data") == "1"
    assert wb._git(bare, "show", "--format=", "--name-only", "data").splitlines() == sorted(
        [wb.NEW_SNAPSHOT, wb.TIMING, "latest.json"]
    )


def test_only_the_track_and_remote_already_has_it(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, lambda d: _write(d / TRACK, '{"by":"events"}\n'))
    _direct_push(tmp_path, bare, "build", {TRACK: '{"by":"build"}\n'})
    before = _tip(bare)
    r = _publish(tmp_path, bare, artifact, "events")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "這次的變更遠端都已經有了，沒有東西要推" in r.stdout
    assert _tip(bare) == before
    assert wb._files(bare)[TRACK] == b'{"by":"build"}\n'


def test_other_conflicts_still_fail(tmp_path: Path):
    # 不是「先到先贏」的路徑（WN3 事件檔：events 的補抓會覆寫）兩邊內容不同：
    # 照舊四次都失敗、整批不推
    bare = wb._remote(tmp_path, with_data=True)

    def mutate(data: Path) -> None:
        _write(data / WN3_EVENT, '{"by":"events"}\n')
        _write(data / TRACK, '{"by":"events"}\n')

    artifact = _collect(tmp_path, bare, mutate)
    _direct_push(
        tmp_path, bare, "build", {WN3_EVENT: '{"by":"build"}\n', TRACK: '{"by":"build"}\n'}
    )
    before = _tip(bare)
    r = _publish(tmp_path, bare, artifact, "events")
    assert r.returncode == 1
    assert r.stdout.count("rebase 失敗") == 4
    assert "::error::data 分支推了 4 次都失敗" in r.stdout
    assert _tip(bare) == before


def test_rewrite_of_a_file_the_remote_also_rewrote_still_fails(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, lambda d: _write(d / "latest.json", '{"by":"a"}\n'))
    _direct_push(tmp_path, bare, "b", {"latest.json": '{"by":"b"}\n'})
    before = _tip(bare)
    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 1 and r.stdout.count("rebase 失敗") == 4
    assert _tip(bare) == before


def test_rebased_result_is_checked_again_before_push(tmp_path: Path):
    # 收集時 base 上沒有這個檔（新增，清單允許）；發布前遠端已經有一份一樣路徑、內容相同的歷史快照，
    # rebase 之後等於沒有變更——推上去的東西相對於遠端最新的 data 仍然符合清單
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, lambda d: _write(d / wb.NEW_SNAPSHOT, '{"new":true}\n'))
    _direct_push(tmp_path, bare, "same", {wb.NEW_SNAPSHOT: '{"new":true}\n'})
    before = _tip(bare)
    r = _publish(tmp_path, bare, artifact, "data")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.count("個變更都符合") == 2  # commit 之前、rebase 之後各一次
    assert "允許清單（data）：0 個變更都符合" in r.stdout
    assert wb._files(bare)[wb.NEW_SNAPSHOT] == b'{"new":true}\n'
    assert wb._git(bare, "rev-list", "--count", f"{before}..data") in ("0", "1")


def _restore_then(tmp: Path, bare: Path, artifact: Path, between: Callable[[], None]):
    """還原之後、推之前讓遠端變一下（`between`），再跑推的那一步。"""
    mod = WORKFLOWS["data"]
    repo = wb._checkout(tmp, bare, "publish")
    r = wb._bash(repo, mod._step("publish", "還原 data 分支的變更")["run"], IN=str(artifact))
    assert r.returncode == 0, r.stdout + r.stderr
    between()
    return wb._bash(
        repo / "data", mod._step("publish", "推 data 分支")["run"], PATH=wb._fast_path(tmp)
    )


def test_remote_rewritten_after_restore_is_not_pushed(tmp_path: Path):
    # 還原（祖先檢查過了）之後遠端的 data 被改寫成不含 base 的歷史：不能把舊歷史 rebase 回去
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, _clean_change)
    other = _side_branch(tmp_path, bare, orphan=True)

    def rewrite() -> None:
        wb._git(bare, "update-ref", "refs/heads/data", other)

    r = _restore_then(tmp_path, bare, artifact, rewrite)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "被改寫" in r.stdout
    assert _tip(bare) == other


def test_remote_branch_deleted_after_restore_is_not_recreated(tmp_path: Path):
    bare = wb._remote(tmp_path, with_data=True)
    artifact = _collect(tmp_path, bare, _clean_change)

    def delete() -> None:
        wb._git(bare, "update-ref", "-d", "refs/heads/data")

    r = _restore_then(tmp_path, bare, artifact, delete)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "不見了" in r.stdout
    assert wb._git(bare, "for-each-ref", "refs/heads/data") == ""
