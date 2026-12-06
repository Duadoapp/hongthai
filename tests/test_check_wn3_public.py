"""HD56：`tools/check_wn3_public.py`（`build.yml` 上傳 artifact 之前的獨立檢查）。不連網。

測試資料全是手造的數字（不是 WN3 的輸出）。
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys

import pytest
from conftest import ROOT

_spec = importlib.util.spec_from_file_location(
    "check_wn3_public", ROOT / "tools" / "check_wn3_public.py"
)
assert _spec is not None and _spec.loader is not None
chk = importlib.util.module_from_spec(_spec)
sys.modules["check_wn3_public"] = chk
_spec.loader.exec_module(chk)

# 手造、認得出來的數字（印出來的訊息裡不能有）
FAKE = {"windKt": 12.34, "gustKt": 56.78, "crosswindKt": 9.87, "rain6hMm": 4.32}


def _latest(wn3_slot: dict, wn3_top: dict | None = None) -> dict:
    top = wn3_top or {
        "id": "wn3",
        "name": {"en": "Google WeatherNext 3"},
        "voting": True,
        "votesOnlyHigh": False,
        "valuesHidden": True,
        "levelPublic": True,
    }
    return {
        "generatedAt": "2026-12-06T00:00:00Z",
        "models": [{"id": "ifs", "name": {"en": "ECMWF IFS"}, "voting": True}, top],
        "airports": [
            {
                "icao": "RCTP",
                "slots": [
                    {
                        "level": "high",
                        "model": {
                            "models": [{"id": "ifs", "windKt": 30.0, "level": "high"}, wn3_slot]
                        },
                    }
                ],
            }
        ],
    }


PUBLIC_SLOT = {"id": "wn3", "valuesHidden": True, "level": "high"}


def _write(p, doc) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")


def test_public_shape_passes():
    assert chk.problems(_latest(PUBLIC_SLOT)) == []
    assert chk.problems(_latest({"id": "wn3", "valuesHidden": True})) == []  # HD43（沒有 level）
    assert chk.problems(_latest({"id": "wn3", "valuesHidden": True, "level": None})) == []
    # 機場頁（3 小時格）：沒有頂層 models
    ap = {"slots3h": [{"model": {"models": [PUBLIC_SLOT]}}], "slots6h": []}
    assert chk.problems(ap) == []
    # 事件檔、路徑檔（`model: wn3`，沒有 `id`）不受這條規則管
    assert chk.problems({"model": "wn3", "airports": {"RCTP": [{"windKt": 1.0}]}}) == []


@pytest.mark.parametrize("key", sorted(FAKE))
def test_slot_entry_with_values_fails(key):
    probs = chk.problems(_latest({**PUBLIC_SLOT, key: FAKE[key]}))
    assert probs == [f"wn3 那筆多了 {key}"]


def test_full_entry_and_bad_level():
    full = {**PUBLIC_SLOT, **FAKE, "levels": {"wind": "high"}, "run": "x"}
    (p,) = chk.problems(_latest(full))
    assert p == "wn3 那筆多了 crosswindKt, gustKt, levels, rain6hMm, run, windKt"
    assert chk.problems(_latest({**PUBLIC_SLOT, "level": 56.78})) == ["wn3 那筆的 level 不是等級"]


def test_top_level_models_entry():
    top = {"id": "wn3", "name": {}, "voting": True, "valuesHidden": True, "windKt": 1.0}
    assert chk.problems(_latest(PUBLIC_SLOT, top)) == ["wn3 那筆多了 windKt"]
    # 頂層的鍵（name、voting…）放到每格那筆就不行
    probs = chk.problems(_latest({**PUBLIC_SLOT, "voting": True}))
    assert probs == ["wn3 那筆多了 voting"]


def test_main_scans_public_and_changed_files(tmp_path, capsys):
    public = tmp_path / "public"
    _write(public / "latest.json", _latest(PUBLIC_SLOT))
    _write(public / "airports" / "tpe.json", {"slots3h": [{"model": {"models": [PUBLIC_SLOT]}}]})
    (public / "og").mkdir()
    (public / "og" / "tpe.png").write_bytes(b"\x89PNG")
    # data 的 worktree：已經 commit 的舊檔就算有問題也不掃（只掃這次新增、修改的）
    data = tmp_path / "data"
    git = ["git", "-C", str(data), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    data.mkdir()
    subprocess.run([*git, "init", "-q"], check=True)
    _write(data / "history" / "old.json", _latest({**PUBLIC_SLOT, **FAKE}))
    _write(data / "history" / "gone.json", {})
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "init"], check=True)
    (data / "history" / "gone.json").unlink()
    _write(data / "history" / "20261206T0000Z.json", _latest(PUBLIC_SLOT))
    _write(data / "latest.json", _latest(PUBLIC_SLOT))
    (data / "history" / "timing").mkdir()
    (data / "history" / "timing" / "2026-12.jsonl").write_text("{}\n", encoding="utf-8")
    assert chk.main([str(public), "--changed", str(data), str(tmp_path / "nothing")]) == 0
    out = capsys.readouterr().out
    assert "4 個檔，沒問題" in out

    # 這次新增的快照帶了數值 → 失敗；訊息只有檔名與鍵名
    _write(data / "history" / "20261206T0600Z.json", _latest({**PUBLIC_SLOT, **FAKE}))
    # 修改過的舊檔也掃
    _write(
        public / "airports" / "tpe.json",
        {"slots3h": [{"model": {"models": [FAKE | {"id": "wn3"}]}}]},
    )
    assert chk.main([str(public), "--changed", str(data)]) == 1
    out = capsys.readouterr().out
    assert "20261206T0600Z.json：wn3 那筆多了 crosswindKt, gustKt, rain6hMm, windKt" in out
    assert "tpe.json：wn3 那筆多了" in out
    assert "有問題 2" in out
    for v in FAKE.values():
        assert str(v) not in out
    assert "old.json" not in out


def test_unreadable_json_fails(tmp_path, capsys):
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert chk.main([str(tmp_path)]) == 1
    assert "bad.json：讀不了" in capsys.readouterr().out


def test_missing_paths_are_skipped(tmp_path, capsys):
    """跳過的那報沒有 `public/`：沒有檔可掃，照樣過。"""
    assert chk.main([str(tmp_path / "public")]) == 0
    assert "0 個檔，沒問題" in capsys.readouterr().out


def test_real_build_output_passes(tmp_path):
    """`assess.public_entries` 的公開樣子過得了這個檢查（兩邊的鍵要一致）。"""
    from hongthai import assess

    full = {"id": "wn3", "run": "x", **FAKE, "levels": {}, "level": "medium"}
    pub = assess.public_entries([full], "taiwan")
    assert pub and chk.problems(_latest(pub[0])) == []
