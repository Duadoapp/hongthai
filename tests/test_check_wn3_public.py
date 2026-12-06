"""HD56／HD59：`tools/check_wn3_public.py`（`build.yml` 上傳 artifact 之前的獨立檢查）。不連網。

測試資料全是手造的數字（不是 WN3 的輸出）。
"""

from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from datetime import UTC, datetime

import pytest
from conftest import ROOT

_spec = importlib.util.spec_from_file_location(
    "check_wn3_public", ROOT / "tools" / "check_wn3_public.py"
)
assert _spec is not None and _spec.loader is not None
chk = importlib.util.module_from_spec(_spec)
sys.modules["check_wn3_public"] = chk
_spec.loader.exec_module(chk)

NOW = datetime(2026, 12, 6, 0, 30, tzinfo=UTC)
NOW_ARG = "2026-12-06T00:30:00Z"
# 手造、認得出來的數字（印出來的訊息裡不能有）
FAKE = {"windKt": 12.34, "gustKt": 56.78, "crosswindKt": 9.87, "rain6hMm": 4.32}
NAME = {lang: "Google WeatherNext 3" for lang in ("zh-TW", "zh-HK", "zh-CN", "en")}
TOP = {
    "id": "wn3",
    "name": NAME,
    "voting": True,
    "votesOnlyHigh": False,
    "valuesHidden": True,
    "levelPublic": True,
}
PUBLIC_SLOT = {"id": "wn3", "valuesHidden": True, "level": "high"}
SOURCE = {
    "ok": True,
    "seconds": 68.0,
    "run": "2026-12-05T12:00:00Z",
    "stored": "written",
    "via": "zarr",
    "bytes": 1234567,
    "estimateBytes": None,
    "bytesProcessed": None,
    "bytesBilled": None,
    "bqError": "bq_bytes_limit",
    "rain": True,
    "attribution": "Google WeatherNext 3 via Google Cloud Storage. © 2024-6 Google LLC, whose "
    "machine learning models were used to create the experimental data …",
    "mode": "vote",
}
ATTR_CC = "Google WeatherNext 3, © 2026 Google LLC, CC BY 4.0"
ATTR_RT = "Google WeatherNext 3 via Google BigQuery. … experimental data … terms-of-use.pdf …"


def _latest(wn3_slot: dict, wn3_top: dict | None = None) -> dict:
    return {
        "generatedAt": "2026-12-06T00:00:00Z",
        "runs": {"ecmwf": "2026-12-05T18:00:00Z", "wn3": "2026-12-05T12:00:00Z"},
        "sources": {"ecmwf": {"ok": True, "seconds": 1.0}, "wn3": dict(SOURCE)},
        "models": [{"id": "ifs", "name": {"en": "ECMWF IFS"}, "voting": True}, wn3_top or TOP],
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


def _airport_page(slot: dict) -> dict:
    """機場頁（3 小時格）：沒有頂層 `models`。"""
    return {
        "schema": 1,
        "icao": "RCTP",
        "slots3h": [{"from": "2026-12-06T00:00:00Z", "model": {"models": [slot]}}],
        "slots6h": [],
    }


def _history_snapshot() -> dict:
    """10 月的舊快照：頂層那筆沒有 `levelPublic`、每格那筆沒有 `level`、`runs.wn3` 是 null。"""
    top = {k: v for k, v in TOP.items() if k != "levelPublic"}
    doc = _latest({"id": "wn3", "valuesHidden": True}, top)
    doc["runs"]["wn3"] = None
    doc["sources"]["wn3"] = {"ok": False, "error": "http_403", "seconds": 3.2, "mode": "private"}
    return doc


def _event_file(run: str = "2026-11-28T00:00:00Z", **extra: object) -> dict:
    """`report-only` 的事件檔（`wn3report.report_doc`）：起報 + 120 小時已經過了 1 小時。"""
    doc = {
        "model": "wn3",
        "run": run,
        "mode": "report-only",
        "via": "zarr",
        "license": "CC BY 4.0",
        "attribution": ATTR_CC,
        "airports": {
            "RCTP": [
                {
                    "from": run,
                    "to": run.replace("T00", "T06"),
                    "leadHours": 6,
                    **FAKE,
                    "levels": {"wind": "low"},
                    "level": "low",
                }
            ]
        },
    }
    doc.update(extra)
    return doc


def _track_file(run: str = "2026-11-28T00:00:00Z") -> dict:
    return {
        "model": "wn3",
        "run": run,
        "seed": {"lat": 20.0, "lon": 125.0, "at": run, "source": "jtwc"},
        "points": [{"validAt": run, "lat": 20.1, "lon": 124.9, "mslpHpa": 990.5}],
        "stop": "end",
        "license": "CC BY 4.0",
        "attribution": ATTR_CC,
    }


def _archived(run: str = "2026-11-28T00:00:00Z") -> dict:
    """`wn3private.archive` 搬出來的 `history/wn3/`：`mode` 留著 `vote`，授權已經換成 CC BY。"""
    return _event_file(run, mode="vote")


def _write(p, doc) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")


def _p(doc: object) -> list[str]:
    return chk.problems(doc, NOW)


# ---- 正常的公開樣子 ----


def test_public_shapes_pass():
    assert _p(_latest(PUBLIC_SLOT)) == []
    assert _p(_latest({"id": "wn3", "valuesHidden": True})) == []  # HD43（沒有 level）
    assert _p(_latest({"id": "wn3", "valuesHidden": True, "level": None})) == []
    assert _p(_airport_page(PUBLIC_SLOT)) == []
    assert _p(_history_snapshot()) == []
    assert _p(_event_file()) == []
    clipped = _event_file("2026-12-04T00:00:00Z", clippedAt="2026-12-04T06:00:00Z")
    assert _p(clipped) == []
    assert _p(_track_file()) == []
    assert _p(_archived()) == []
    # build 寫的 `report-only` 路徑檔（`tracks.mslp_doc`）沒有 license／attribution
    bare = {k: v for k, v in _track_file().items() if k not in ("license", "attribution")}
    assert _p(bare) == []


# ---- id 是 wn3 的那筆 ----


@pytest.mark.parametrize("key", sorted(FAKE))
def test_slot_entry_with_values_fails(key):
    assert _p(_latest({**PUBLIC_SLOT, key: FAKE[key]})) == [f"wn3 那筆多了 {key}"]


def test_full_entry():
    full = {**PUBLIC_SLOT, **FAKE, "levels": {"wind": "high"}, "run": "x"}
    assert _p(_latest(full)) == ["wn3 那筆多了 crosswindKt, gustKt, levels, rain6hMm, run, windKt"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("level", 56.78),  # 數字
        ("level", "56.78"),  # 數字字串
        ("level", {"wind": "high"}),  # 巢狀 dict
        ("level", ["high"]),
        ("level", "HIGH"),
        ("valuesHidden", False),
        ("valuesHidden", 1),
        ("valuesHidden", "true"),
        ("valuesHidden", {"windKt": 12.34}),
    ],
)
def test_slot_entry_bad_values_fail(key, value):
    assert _p(_latest({**PUBLIC_SLOT, key: value})) == [f"wn3 那筆的值不對：{key}"]


def test_top_level_models_entry():
    assert _p(_latest(PUBLIC_SLOT, {**TOP, "windKt": 1.0})) == [
        "wn3 那筆（頂層 models）多了 windKt"
    ]
    # 頂層的鍵（name、voting…）放到每格那筆就不行
    assert _p(_latest({**PUBLIC_SLOT, "voting": True})) == ["wn3 那筆多了 voting"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("voting", 12.34),
        ("voting", "12.34"),
        ("votesOnlyHigh", [1]),
        ("levelPublic", {"windKt": 12.34}),
        ("valuesHidden", False),
        ("name", "Google WeatherNext 3"),
        ("name", {"en": 12.34}),
        ("name", {"en": "Google WeatherNext 3 (56.78 kt)"}),  # 名稱裡塞數字
        ("name", {"en": "12.34"}),
        ("name", {"en": {"windKt": 12.34}}),
        ("name", {"windKt": "Google WeatherNext 3"}),  # 不是四語的鍵
        ("id", "wn3 "),
    ],
)
def test_top_level_bad_values_fail(key, value):
    probs = _p(_latest(PUBLIC_SLOT, {**TOP, key: value}))
    want = "id 不是小寫的 wn3" if key == "id" else f"wn3 那筆（頂層 models）的值不對：{key}"
    assert probs == [want]


def test_id_case_insensitive():
    """`WN3`、`Wn3` 也算 wn3：拼法本身就失敗，鍵照樣檢查。"""
    assert _p(_latest({"id": "WN3", "valuesHidden": True})) == ["id 不是小寫的 wn3"]
    probs = _p(_airport_page({"id": "Wn3", "valuesHidden": True, **FAKE}))
    assert probs == ["id 不是小寫的 wn3", "wn3 那筆多了 crosswindKt, gustKt, rain6hMm, windKt"]


# ---- 用 wn3 當鍵 ----


def test_wn3_as_key_fails():
    doc = _airport_page(PUBLIC_SLOT)
    doc["slots3h"][0]["byModel"] = {"wn3": {"windKt": 12.34}}
    assert _p(doc) == ["用 wn3 當鍵（byModel 底下）"]
    assert _p({"WN3": [12.34]}) == ["鍵 None.<wn3> 不是小寫的 wn3"]
    assert _p([{"wn3": 12.34}]) == ["用 wn3 當鍵（最外層／list 裡 底下）"]


@pytest.mark.parametrize(
    "value", [12.34, "12.34", {"windKt": 12.34}, ["2026-12-05T12:00:00Z"], True]
)
def test_runs_wn3_must_be_time(value):
    doc = _latest(PUBLIC_SLOT)
    doc["runs"]["wn3"] = value
    assert _p(doc) == ["runs.wn3 不是起報時間"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("rain", 4.32),  # 布林的鍵放數字
        ("stored", "56.78"),
        ("via", {"windKt": 12.34}),
        ("run", 12.34),
        ("bqError", "wind 56.78 kt"),  # 代碼不能有空白、小數點
        ("seconds", "12.34"),
        ("bytes", [1, 2]),
        ("mode", "observe"),
        ("attribution", 12.34),
    ],
)
def test_sources_wn3_bad_values_fail(key, value):
    doc = _latest(PUBLIC_SLOT)
    doc["sources"]["wn3"][key] = value
    assert _p(doc) == [f"sources.wn3 的值不對：{key}"]


def test_sources_wn3_extra_keys_fail():
    doc = _latest(PUBLIC_SLOT)
    doc["sources"]["wn3"].update(FAKE)
    assert _p(doc) == ["sources.wn3 多了 crosswindKt, gustKt, rain6hMm, windKt"]
    doc["sources"]["wn3"] = [12.34]
    assert _p(doc) == ["sources.wn3 不是物件"]
    # 失敗的那報（`_call` 的 ok／error／seconds＋`fields`）照樣過
    doc["sources"]["wn3"] = {
        "ok": False,
        "error": "OSError",
        "seconds": 210.0,
        "bqError": "http_403",
        "zarrError": "http_403",
        "mode": "vote",
    }
    assert _p(doc) == []


# ---- model 是 wn3 的資料 ----


def test_realtime_markers_fail():
    """即時版（私人 bucket 那份，`report_doc(mode="vote"/"private")`）的標記一出現就失敗，就算時間
    已經過了。"""
    rt = _event_file(mode="vote", license="https://example.invalid/terms-of-use.pdf")
    rt["attribution"] = ATTR_RT
    assert _p(rt) == [
        "wn3 資料的 license 不是 CC BY",
        "wn3 資料的 attribution 是即時版的",
        "wn3 資料的 mode 是即時版的（沒有 CC BY 的 license）",
    ]
    assert _p(_event_file(attribution=ATTR_RT)) == ["wn3 資料的 attribution 是即時版的"]
    no_license = {k: v for k, v in _event_file(mode="private").items() if k != "license"}
    assert _p(no_license) == ["wn3 資料的 mode 是即時版的（沒有 CC BY 的 license）"]
    assert _p(_event_file(mode="observe")) == ["wn3 資料的 mode 不認得"]
    assert _p(_event_file(license=None)) == ["wn3 資料的 license 不是 CC BY"]
    assert _p({**_event_file(), "model": "WN3"}) == ["model 不是小寫的 wn3"]


def test_valid_time_within_one_hour_fails():
    """起報 + 120 小時、每列的 `to`、路徑點的 `validAt`、`clippedAt` 晚於現在 − 1 小時 → 失敗。"""
    late = "wn3 資料的有效時間還沒過 1 小時"
    # 沒有 clippedAt：起報 + 120 小時 = 12/05 23:00，現在 − 1 小時 = 12/05 23:30 → 過
    assert _p(_event_file("2026-11-30T23:00:00Z")) == []
    # 12/01 00:00 + 120 小時 = 12/06 00:00 > 23:30 → 擋（就算標成 report-only、CC BY）
    assert _p(_event_file("2026-12-01T00:00:00Z")) == [late]
    assert _p(_archived("2026-12-01T00:00:00Z")) == [late]
    assert _p(_track_file("2026-12-01T00:00:00Z")) == [late]
    # 截過的（clippedAt）：看每列的 `to` 與 `clippedAt`
    ok = _event_file("2026-12-05T00:00:00Z", clippedAt="2026-12-05T06:00:00Z")
    assert _p(ok) == []
    row = ok["airports"]["RCTP"][0]
    assert _p({**ok, "airports": {"RCTP": [row, {**row, "to": "2026-12-06T00:00:00Z"}]}}) == [late]
    assert _p({**ok, "clippedAt": "2026-12-06T00:00:00Z"}) == [late]
    tr = {**_track_file("2026-12-05T00:00:00Z"), "clippedAt": "2026-12-05T06:00:00Z"}
    assert _p(tr) == []
    tr["points"] = [*tr["points"], {"validAt": "2026-12-06T00:00:00Z", "lat": 1, "lon": 2}]
    assert _p(tr) == [late]
    # 私人 bucket 的逐時檔（`points_doc`，只有 run）：最新一報 → 擋
    pts = {"model": "wn3", "run": "2026-12-05T18:00:00Z", "via": "zarr", "airports": {"RCTP": []}}
    assert _p(pts) == [late]


def test_model_doc_without_time_fails():
    assert _p({"model": "wn3", "airports": {"RCTP": [{"windKt": 1.0}]}}) == [
        "wn3 資料的 run 讀不了，沒辦法確認時效"
    ]
    doc = _event_file()
    doc["airports"]["RCTP"][0]["to"] = 12.34
    assert _p(doc) == ["wn3 資料有讀不了的時間（from／to／validAt／clippedAt）"]


# ---- 整支程式 ----


def test_main_scans_public_and_changed_files(tmp_path, capsys):
    public = tmp_path / "public"
    _write(public / "latest.json", _latest(PUBLIC_SLOT))
    _write(public / "airports" / "tpe.json", _airport_page(PUBLIC_SLOT))
    _write(public / "history" / "20261018T0422Z.json", _history_snapshot())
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
    ev = data / "history" / "events" / "29W"
    _write(ev / "wn3" / "20261128T0000Z.json", _event_file())
    _write(ev / "tracks" / "20261128T0000Z-wn3.json", _track_file())
    _write(data / "history" / "wn3" / "20261128T0000Z.json", _archived())
    timing = data / "history" / "timing" / "2026-12.jsonl"
    timing.parent.mkdir()
    line = {"run": NOW_ARG, "source": "wn3", "ok": True, "mode": "vote", "estimateBytes": None}
    timing.write_text(json.dumps(line) + "\n\n" + json.dumps({"source": "done"}) + "\n", "utf-8")
    args = [str(public), "--changed", str(data), str(tmp_path / "nothing"), "--now", NOW_ARG]
    assert chk.main(args) == 0
    assert "9 個檔，沒問題" in capsys.readouterr().out

    # 這次新增的快照帶了數值 → 失敗；訊息只有檔名與鍵名
    _write(data / "history" / "20261206T0600Z.json", _latest({**PUBLIC_SLOT, **FAKE}))
    # 修改過的舊檔也掃
    _write(public / "airports" / "tpe.json", _airport_page(FAKE | {"id": "wn3"}))
    # 即時版的事件檔
    _write(ev / "wn3" / "20261205T1800Z.json", _event_file("2026-12-05T18:00:00Z", mode="vote"))
    # `.jsonl` 裡一行有 WN3 數值、一行讀不了
    bad = {"source": "ai", "byModel": {"wn3": FAKE}}
    with timing.open("a", encoding="utf-8") as f:
        f.write(json.dumps(bad) + "\n{not json\n")
    assert chk.main([str(public), "--changed", str(data), "--now", NOW_ARG]) == 1
    out = capsys.readouterr().out
    assert "20261206T0600Z.json：wn3 那筆多了 crosswindKt, gustKt, rain6hMm, windKt" in out
    assert "tpe.json：wn3 那筆多了" in out
    assert "20261205T1800Z.json：wn3 資料的 mode 是即時版的（沒有 CC BY 的 license）" not in out
    assert "20261205T1800Z.json：wn3 資料的有效時間還沒過 1 小時" in out
    assert "2026-12.jsonl:4：用 wn3 當鍵（byModel 底下）" in out
    assert "2026-12.jsonl:5：讀不了，沒辦法確認" in out
    assert "有問題 5" in out
    for v in FAKE.values():
        assert str(v) not in out
    assert "old.json" not in out


def test_jsonl_line_with_values_fails(tmp_path, capsys):
    f = tmp_path / "positions.jsonl"
    rows = [{"id": "jtwc", "lat": 20.0}, {"id": "wn3", "valuesHidden": True, **FAKE}]
    f.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert chk.main([str(tmp_path), "--now", NOW_ARG]) == 1
    out = capsys.readouterr().out
    assert "positions.jsonl:2：wn3 那筆多了 crosswindKt, gustKt, rain6hMm, windKt" in out
    assert ":1：" not in out


def test_unreadable_json_fails(tmp_path, capsys):
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert chk.main([str(tmp_path)]) == 1
    assert "bad.json：讀不了" in capsys.readouterr().out


def test_missing_paths_are_skipped(tmp_path, capsys):
    """跳過的那報沒有 `public/`：沒有檔可掃，照樣過。"""
    assert chk.main([str(tmp_path / "public")]) == 0
    assert "0 個檔，沒問題" in capsys.readouterr().out


def test_bad_now_arg(capsys):
    with pytest.raises(SystemExit):
        chk.main(["--now", "yesterday"])


def test_real_build_output_passes():
    """`assess.public_entries` 的公開樣子過得了這個檢查（兩邊的鍵要一致）。"""
    from hongthai import assess

    full = {"id": "wn3", "run": "x", **FAKE, "levels": {}, "level": "medium"}
    pub = assess.public_entries([full], "taiwan")
    assert pub and _p(_latest(pub[0])) == []


def test_real_report_doc_passes(airports):
    """`wn3report.report_doc` 的兩種樣子：`report-only`（CC BY、已過時效）過；即時版（`vote`）
    擋。"""
    from hongthai import wn3report
    from hongthai.sources import wn3

    run = datetime(2026, 11, 28, tzinfo=UTC)
    data = wn3.Wn3Data(run, {}, "zarr")
    aps = airports[:1]
    doc = json.loads(json.dumps(wn3report.report_doc(data, aps, {}, "report-only")))
    assert _p(doc) == []
    rt = json.loads(json.dumps(wn3report.report_doc(data, aps, {}, "vote")))
    assert "wn3 資料的 license 不是 CC BY" in _p(rt)
    assert "wn3 資料的 attribution 是即時版的" in _p(rt)
    # 起報是最新一報的（還沒過時效）：就算是 report-only 也擋
    late = wn3.Wn3Data(datetime(2026, 12, 5, 18, tzinfo=UTC), {}, "zarr")
    doc = json.loads(json.dumps(wn3report.report_doc(late, aps, {}, "report-only")))
    assert _p(doc) == ["wn3 資料的有效時間還沒過 1 小時"]


def test_copy_is_not_mutated():
    """檢查不改輸入。"""
    doc = _latest(PUBLIC_SLOT)
    before = copy.deepcopy(doc)
    _p(doc)
    assert doc == before


def test_jsonl_line_separator_inside_a_string_is_not_a_bad_line(tmp_path, capsys):
    # ensure_ascii=False 寫出來的字串可能有 U+2028／U+0085：那一行還是完整的一行 JSON
    f = tmp_path / "timing.jsonl"
    line = json.dumps({"source": "taf", "note": "a\u2028b\u0085c"}, ensure_ascii=False)
    f.write_text(line + "\r\n" + line + "\n", encoding="utf-8")
    assert chk.main([str(tmp_path)]) == 0
    assert "讀不了" not in capsys.readouterr().out
