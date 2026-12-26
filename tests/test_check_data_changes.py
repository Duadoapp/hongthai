"""HD57：`tools/check_data_changes.py`——發布 job 推 `data` 之前的允許清單。不連網。

- `data` 分支的真實 commit（`tests/fixtures/hd57_data_commits.json`，三支流程各幾種）都要通過
- 攻擊樣本（刪檔、改歷史、symlink、可執行檔、submodule、`.gitattributes`、清單外的路徑、
  `.jsonl` 改寫）都要擋下，訊息只有路徑與原因
- 清單和程式寫檔的地方對得上（`src/` 多寫一種檔而沒有加進清單時，這裡先紅）
- 兩支檢查腳本只用標準函式庫（發布 job 不裝套件、不跑 `src/`）

實際拿 git repo 跑發布流程的前後對照在 `tests/test_publish_validation.py`。
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from hongthai import longrange, tracks, typhoons
from hongthai.sources import openmeteo_backfill, tdx

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
SCRIPT = ROOT / "tools" / "check_data_changes.py"
PAGES_SCRIPT = ROOT / "tools" / "check_pages.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


chk = load(SCRIPT, "hd57_check_data_changes")
REAL = json.loads((FIXTURES / "hd57_data_commits.json").read_text(encoding="utf-8"))
OLD, NEW = "a" * 40, "b" * 40
BLOBS = {OLD: b'{"n":1}\n', NEW: b'{"n":1}\n{"n":2}\n'}


def change(status: str, path: str, old_mode: str = "100644", new_mode: str = "100644"):
    if status == "A":
        return chk.Change("000000", new_mode, "0" * 40, NEW, "A", path)
    if status == "D":
        return chk.Change(old_mode, "000000", OLD, "0" * 40, "D", path)
    return chk.Change(old_mode, new_mode, OLD, NEW, status, path)


def problems(flow: str, *changes, blobs: dict | None = None) -> list[tuple[str, str]]:
    return chk.check(flow, list(changes), (blobs or BLOBS).__getitem__)


# ---- 真實的 commit 都要過 ----

# data 分支上 `history/tdx/.gitattributes` 的 blob（`git rev-parse
# origin/data:history/tdx/.gitattributes`）
REAL_GITATTRIBUTES = "5c4616523f12c66af53b9501ab2116db950dd874"


def real_changes(tag: str) -> list:
    """fixture 只記模式、狀態、路徑；blob 用假的一對（舊的是新的開頭），
    `.gitattributes` 用真的雜湊。"""
    return [
        chk.Change(
            old_mode,
            new_mode,
            OLD,
            REAL_GITATTRIBUTES if path.endswith(".gitattributes") else NEW,
            status,
            path,
        )
        for old_mode, new_mode, status, path in REAL[tag]["changes"]
    ]


@pytest.mark.parametrize("tag", sorted(REAL))
def test_real_data_commits_pass(tag: str):
    doc = REAL[tag]
    changes = real_changes(tag)
    assert changes
    assert chk.check(doc["flow"], changes, BLOBS.__getitem__) == [], doc["subject"]


def test_real_commits_cover_every_flow_and_rule():
    assert (
        {doc["flow"] for doc in REAL.values()}
        == set(chk.RULES)
        == {
            "data",
            "events",
            "longrange",
        }
    )
    # 清單上的每條規則至少被一個真實 commit 用到；沒用到的只有程式會寫、但 data 上還沒發生過的
    used = {
        (doc["flow"], chk.rule_for(doc["flow"], path).pattern)
        for doc in REAL.values()
        for *_, path in doc["changes"]
        if not path.endswith(".gitattributes")
    }
    unused = {(flow, r.pattern) for flow, rules in chk.RULES.items() for r in rules} - used
    assert unused == {
        ("data", r"typhoon_names\.json"),  # HD34d：名稱表查不到新名字時才寫
        ("data", chk.RULES["data"][14].pattern),  # report-only 模式的 wn3 路徑檔
        ("data", chk.RULES["data"][15].pattern),  # report-only 模式的 wn3 事件檔
        # HD66：北方機場的實測（2026-12-26 才加）
        ("data", rf"history/observations/(?:metar|flights)/{chk.DATE}\.jsonl"),
        ("events", rf"history/observations/metar/{chk.DATE}\.jsonl"),
    }
    assert chk.RULES["data"][14].pattern.endswith(r"-wn3\.json")
    assert "/wn3/" in chk.RULES["data"][15].pattern


def test_real_commit_from_another_flow_is_rejected():
    # 每支流程一張清單：events 的變更拿到 longrange、build 的拿到 events 都不行
    hourly = real_changes("events-hourly")
    assert len(chk.check("longrange", hourly, BLOBS.__getitem__)) == len(hourly)
    report = real_changes("data-ai-typhoon")
    bad = dict(chk.check("events", report, BLOBS.__getitem__))
    assert "latest.json" in bad and "typhoons.json" in bad


# ---- 攻擊樣本：以前 publish 只看 patch 套不套得上、樹對不對，這些都會過 ----

SNAPSHOT = "history/20261205T2036Z.json"
TRACK = "history/events/29W/tracks/20261020T0000Z-ifs.json"

ATTACKS = [
    # 刪檔、改已經發布的歷史
    ("data", change("D", SNAPSHOT), "不能刪除"),
    ("data", change("D", "latest.json"), "不能刪除"),
    ("events", change("D", "history/events/29W/metar/2026-10-21.jsonl"), "不能刪除"),
    ("longrange", change("D", "history/longrange/2026-12-05.json"), "不能刪除"),
    ("data", change("M", SNAPSHOT), "只能新增"),
    ("data", change("M", "history/raw/2026-12-05/2036Z-taf.json"), "只能新增"),
    ("data", change("M", TRACK), "只能新增"),
    ("events", change("M", "history/wn3/20261130T0000Z.json"), "只能新增"),
    ("events", change("M", "history/events/29W/position/raw/jtwc-20261021T0007Z.txt"), "只能新增"),
    # 檔案模式
    ("data", change("A", "history/20261206T0105Z.json", new_mode="120000"), "symlink"),
    ("data", change("A", "latest.json", new_mode="120000"), "symlink"),
    ("data", change("T", "latest.json", new_mode="120000"), "不能換檔案類型"),
    ("data", change("M", "latest.json", old_mode="120000"), "不能換檔案類型"),
    ("data", change("M", "latest.json", new_mode="100755"), "可執行檔"),
    ("events", change("A", "history/wn3/20261201T0000Z.json", new_mode="100755"), "可執行檔"),
    ("longrange", change("A", "longrange.json", new_mode="160000"), "submodule"),
    # .gitattributes
    ("data", change("A", ".gitattributes"), ".gitattributes 不能動"),
    ("events", change("A", "history/events/29W/.gitattributes"), ".gitattributes 不能動"),
    ("events", change("M", "history/tdx/.gitattributes"), ".gitattributes 不能動"),
    ("events", change("D", "history/tdx/.gitattributes"), "不能刪除"),
    ("events", change("A", "history/tdx/.gitattributes"), ".gitattributes 不能動"),  # 內容不對
    # 清單外的路徑
    ("data", change("A", "index.html"), "不在 data 的允許清單裡"),
    ("data", change("A", ".github/workflows/x.yml"), "不在 data 的允許清單裡"),
    ("data", change("A", ".gitmodules"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/20261206T0105Z.json.sh"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/20261206T0105Z.json\n"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/raw/2026-12-06/0105Z-taf.json/x"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/raw/../../x.json"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/flights/2026-12-06/RCTP-0105.json.gz"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/events/29W/metar/2026-12-06.jsonl"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/events/a b/20261206T0105Z.json"), "不在 data 的允許清單裡"),
    ("data", change("M", "longrange.json"), "不在 data 的允許清單裡"),
    ("events", change("M", "latest.json"), "不在 events 的允許清單裡"),
    ("events", change("M", "history/timing/2026-12.jsonl"), "不在 events 的允許清單裡"),
    ("events", change("A", "history/wn3/latest.json"), "不在 events 的允許清單裡"),
    ("longrange", change("M", "latest.json"), "不在 longrange 的允許清單裡"),
    ("longrange", change("A", "history/longrange/2026-12-06.jsonl"), "不在 longrange 的允許清單裡"),
    ("longrange", change("A", "history/tdx/calls-2026-12.jsonl"), "不在 longrange 的允許清單裡"),
    ("data", change("A", "history/全形.json"), "不在 data 的允許清單裡"),
    ("data", change("A", "history/２０２６１２０６T０１０５Z.json"), "不在 data 的允許清單裡"),
]


@pytest.mark.parametrize(("flow", "c", "why"), ATTACKS, ids=lambda v: getattr(v, "path", None))
def test_attack_is_rejected(flow: str, c, why: str):
    bad = problems(flow, c)
    assert len(bad) == 1 and bad[0][0] == c.path
    assert why in bad[0][1]
    # 訊息只有原因，不帶內容
    assert BLOBS[OLD].decode().strip() not in bad[0][1]


def test_one_bad_change_among_good_ones_is_found():
    bad = problems("data", *real_changes("data-ai-typhoon"), change("D", SNAPSHOT))
    assert bad == [(SNAPSHOT, "不能刪除")]


@pytest.mark.parametrize(
    ("old", "new", "ok"),
    [
        (b'{"n":1}\n', b'{"n":1}\n{"n":2}\n', True),
        (b"", b'{"n":1}\n', True),
        (b'{"n":1}\n', b'{"n":9}\n{"n":2}\n', False),  # 改了舊的行
        (b'{"n":1}\n{"n":2}\n', b'{"n":1}\n', False),  # 砍掉後面
        (b'{"n":1}\n{"n":2}\n', b'{"n":2}\n{"n":1}\n{"n":3}\n', False),  # 換順序
        (b'{"n":1}\n', b'{"x":0}\n{"n":1}\n', False),  # 往前插
    ],
)
@pytest.mark.parametrize(
    ("flow", "path"),
    [
        ("data", "history/timing/2026-12.jsonl"),
        ("data", "history/gustfactor/2026-12.jsonl"),
        ("data", "history/tdx/calls-2026-12.jsonl"),
        ("events", "history/tdx/calls-2026-12.jsonl"),
        ("events", "history/events/29W/metar/2026-10-21.jsonl"),
        ("events", "history/events/29W/flights/2026-10-21.jsonl"),
        ("events", "history/events/29W/position/jma-2026-10-21.jsonl"),
        ("events", "history/events/29W/backfill/openmeteo-ukmo.jsonl"),
    ],
)
def test_jsonl_can_only_be_appended(flow: str, path: str, old: bytes, new: bytes, ok: bool):
    bad = problems(flow, change("M", path), blobs={OLD: old, NEW: new})
    assert (bad == []) is ok
    if not ok:
        assert "只能往後加" in bad[0][1]


def test_rewritable_files_may_change_freely():
    blobs = {OLD: b'{"a":1}\n', NEW: b"[]\n"}
    for flow, path in [
        ("data", "latest.json"),
        ("data", "typhoons.json"),
        ("data", "typhoon_names.json"),
        ("data", "history/gustfactor/latest.json"),
        ("data", "history/cancellations/2026-12-05.json"),
        ("data", "history/cancellations/unknown-statuses.json"),
        ("data", "history/ai/2026-12-05.json"),
        ("data", "history/ai/calls-2026-12-05.json"),
        ("events", "history/events/29W/wn3/20261020T0000Z.json"),
        ("events", "history/events/29W/tracks/20261020T0000Z-wn3.json"),
        ("longrange", "longrange.json"),
        ("longrange", "history/longrange/2026-12-05.json"),
    ]:
        assert problems(flow, change("M", path), blobs=blobs) == [], path
        assert problems(flow, change("A", path), blobs=blobs) == [], path


def test_pinned_gitattributes_is_the_only_one_allowed():
    path = "history/tdx/.gitattributes"
    content, flows = chk.PINNED[path]
    assert content == tdx.GITATTRIBUTES.encode()  # 和 `sources/tdx.py` 寫的一樣
    assert list(chk.PINNED) == [path]
    sha = chk.git_blob_sha(content)
    assert sha == REAL_GITATTRIBUTES  # data 分支上那一份
    add = chk.Change("000000", "100644", "0" * 40, sha, "A", path)
    for flow in ("data", "events"):
        assert chk.check(flow, [add], BLOBS.__getitem__) == []
    assert chk.check("longrange", [add], BLOBS.__getitem__)
    # 內容差一個字、放到別的目錄、改既有的那份，都不行
    other = chk.git_blob_sha(b"*.jsonl merge=union\n* filter=x\n")
    assert chk.check("events", [add._replace(new_sha=other)], BLOBS.__getitem__)
    assert chk.check("events", [add._replace(path="history/timing/.gitattributes")], dict.get)
    assert chk.check("events", [add._replace(status="M", old_mode="100644")], dict.get)


def test_first_wins_is_only_the_shared_track_files():
    yes = [f"history/events/29W/tracks/20261020T0000Z-{m}.json" for m in tracks.TRACK_MODELS]
    assert [p for p in yes if not chk.is_first_wins(p)] == [
        "history/events/29W/tracks/20261020T0000Z-wn3.json"  # 只有 events 會寫（而且會覆寫）
    ]
    for no in [
        "latest.json",
        SNAPSHOT,
        "history/events/29W/20261020T0105Z.json",
        "history/events/29W/wn3/20261020T0000Z.json",
        "history/events/29W/metar/2026-10-21.jsonl",
        "history/tdx/calls-2026-12.jsonl",
        "history/events/29W/tracks/20261020T0000Z-ifs.json\n",
        "history/events/29W/tracks/x/20261020T0000Z-ifs.json",
    ]:
        assert not chk.is_first_wins(no), no
    # 標成先到先贏的規則都是「只能新增」，而且兩支流程都有同一條
    marked = {(f, r) for f, rules in chk.RULES.items() for r in rules if r.first_wins}
    assert {f for f, _ in marked} == {"data", "events"}
    assert {r.op for _, r in marked} == {chk.NEW}


# ---- 清單和程式寫檔的地方對得上 ----


def test_rules_cover_what_the_code_writes():
    build_src = (ROOT / "src" / "hongthai" / "build.py").read_text(encoding="utf-8")
    raw = set(re.findall(r'f"\{now:%H%M\}Z-([a-z0-9-]+)\.json"', build_src))
    assert {"taf", "metar", "cwa-typhoon", "openmeteo"} <= raw
    for name in raw:
        assert chk.rule_for("data", f"history/raw/2026-12-06/0105Z-{name}.json"), name
    for model in tracks.TRACK_MODELS:
        path = f"history/events/29W/tracks/20261020T0000Z-{model}.json"
        assert chk.rule_for("data", path) and chk.rule_for("events", path), model
    for model in openmeteo_backfill.MODELS:
        path = f"history/events/29W/backfill/{openmeteo_backfill.FILE.format(model=model)}"
        assert chk.rule_for("events", path), model
    for name in (typhoons.FILENAME, typhoons.NAMES_FILENAME, "latest.json"):
        assert chk.rule_for("data", name).op == chk.REWRITE
    assert chk.rule_for("longrange", longrange.FILENAME).op == chk.REWRITE
    assert chk.rule_for("longrange", f"{longrange.HISTORY_DIR}/2026-12-06.json")
    # 事件 id 的樣式和 `config._EVENT_ID` 一樣
    from hongthai import config

    assert config._EVENT_ID.pattern == "^[A-Za-z0-9_-]+$"
    assert "[A-Za-z0-9_-]+" in chk.EVENT


def test_every_rule_is_anchored_ascii_and_has_a_known_op():
    for flow, rules in chk.RULES.items():
        for r in rules:
            assert r.op in (chk.NEW, chk.APPEND, chk.REWRITE), (flow, r.pattern)
            assert ".*" not in r.pattern and ".+" not in r.pattern, r.pattern
            assert not r.pattern.startswith("/") and ".." not in r.pattern
            # `.jsonl` 一律只能往後加，其他副檔名不會是 APPEND
            assert (r.op == chk.APPEND) is r.pattern.endswith(r"\.jsonl"), r.pattern


# ---- 腳本本身 ----


@pytest.mark.parametrize("path", [SCRIPT, PAGES_SCRIPT], ids=lambda p: p.name)
def test_check_scripts_use_only_the_standard_library(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0
            names.add((node.module or "").split(".")[0])
    assert names <= set(sys.stdlib_module_names), names - set(sys.stdlib_module_names)
    assert "hongthai" not in names
    text = path.read_text(encoding="utf-8")
    assert "sys.path" not in text.split('"""', 2)[2] and "__import__" not in text


def test_show_escapes_what_the_log_must_not_interpret():
    assert chk.show("a\n::error::x") == "a\\x0a:\\x3aerror:\\x3ax"
    assert chk.show("歷.json") == "\\xe6\\xad\\xb7.json"
    assert chk.show(b"\xff\x1b[31m".decode("utf-8", "surrogateescape")) == "\\xff\\x1b[31m"
    assert len(chk.show("x" * 5000)) == 201


def test_parse_raw_handles_odd_paths():
    z = "0" * 40
    out = (
        f":000000 100644 {z} {NEW} A\0".encode()
        + "history/有 空白\n.json".encode()
        + b"\0"
        + f":100644 000000 {OLD} {z} D\0latest.json\0".encode()
    )
    got = chk.parse_raw(out)
    assert [(c.status, c.path, c.new_mode) for c in got] == [
        ("A", "history/有 空白\n.json", "100644"),
        ("D", "latest.json", "000000"),
    ]
    assert chk.parse_raw(b"") == []
    with pytest.raises(ValueError):
        chk.parse_raw(b":000000 100644 A\0x\0")


def test_cli_usage_errors():
    for args in ([], ["check"], ["check", "nope"], ["check", "data", "x"], ["first-wins", "x"]):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True)
        assert r.returncode == 2, args


def test_cli_first_wins_filters_nul_separated_paths():
    paths = [TRACK, "latest.json", "history/events/29W/tracks/20261020T0000Z-wn3.json"]
    r = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "first-wins"],
        input="\0".join(paths).encode() + b"\0",
        capture_output=True,
    )
    assert r.returncode == 0
    assert r.stdout == TRACK.encode() + b"\0"
