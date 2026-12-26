"""HD67：AIFS、AIGFS、JMA GSM 沒有自己的陣風，側風用平均風算（陣風規則照舊用估算陣風）。"""

from datetime import UTC, datetime, timedelta

import pytest

from hongthai import assess, build
from hongthai.assess import GustFactor, estimated_for_slot, hourly_for_slot, refactor_estimated
from hongthai.config import MEAN_CROSSWIND_MODELS, MODELS, Runway, Thresholds
from hongthai.sources.aifs import AifsStep
from hongthai.sources.openmeteo import OmHour

START = datetime(2026, 12, 26, 0, tzinfo=UTC)
END = START + timedelta(hours=6)
RWY = (Runway("10/28", (100, 280)),)
G = GustFactor(1.5, "airport30d")


def test_which_models():
    assert MEAN_CROSSWIND_MODELS == ("aifs", "aigfs", "jma")
    # 都是沒有自己陣風的；WeatherNext 3 沒有列進來
    estimated = {m.id for m in MODELS if m.gust_estimated}
    assert set(MEAN_CROSSWIND_MODELS) <= estimated
    assert "wn3" not in MEAN_CROSSWIND_MODELS


def _steps(wind, wdir):
    return [AifsStep(t, wind, wdir, None, None) for t in (START, END)]


def test_estimated_slot_mean_vs_gust():
    # 正側風、平均風 20 節、G 1.5：估算陣風 30 節。側風用平均風 20，不是 30（≥ 27 會假的達中）
    old = estimated_for_slot(_steps(20.0, 10), START, END, RWY, G)
    new = estimated_for_slot(_steps(20.0, 10), START, END, RWY, G, mean_cross=True)
    assert (old["gustKt"], old["crosswindKt"]) == (30.0, 30.0)
    assert "crosswindBasis" not in old
    assert (new["gustKt"], new["crosswindKt"], new["crosswindBasis"]) == (30.0, 20.0, "mean")
    empty = estimated_for_slot(None, START, END, RWY, G, mean_cross=True)
    assert (empty["crosswindKt"], empty["crosswindBasis"]) == (None, None)


def test_hourly_slot_mean():
    hours = [
        OmHour(START + timedelta(hours=h), 24.0, 10, None, 0.0, None, None, None) for h in range(7)
    ]
    d = hourly_for_slot(hours, START, END, RWY, G, mean_cross=True)
    assert (d["gustKt"], d["crosswindKt"], d["crosswindBasis"]) == (36.0, 24.0, "mean")


@pytest.mark.parametrize(
    ("entry", "mean", "want", "basis"),
    [
        # HD67 以前的報（估算陣風、舊 G 1.4）→ 平均風
        ({"crosswindKt": 28.0}, True, 20.0, "mean"),
        # 已經是平均風的不再除一次
        ({"crosswindKt": 20.0, "crosswindBasis": "mean"}, True, 20.0, "mean"),
        # 改回去之後沿用 HD67 的報：平均風 × 這一報的 G
        ({"crosswindKt": 20.0, "crosswindBasis": "mean"}, False, 30.0, None),
        ({"crosswindKt": None, "crosswindBasis": None}, True, None, None),
    ],
)
def test_refactor(entry, mean, want, basis):
    e = {"windKt": 20.0, "gustKt": 28.0, "gustFactor": 1.4, **entry}
    refactor_estimated(e, G, mean)
    assert (e["gustKt"], e["crosswindKt"], e.get("crosswindBasis")) == (30.0, want, basis)


def test_reuse_copies_basis():
    """失敗沿用時連 `crosswindBasis` 一起抄，不然平均風會被當成估算陣風再除一次。"""
    for name in ("aifs", "aigfs", "openmeteo.forecast"):
        for key, _, fields in build.REUSE_FIELDS[name]:
            if key.removeprefix("models.") in MEAN_CROSSWIND_MODELS:
                assert "crosswindBasis" in fields
    assert "crosswindBasis" in build.STR_FIELDS


def test_slot_level_and_gust_rule_unchanged():
    """整格：只有 AIFS 有資料。側風 20 節不再達中；風夠大時陣風規則照舊用估算陣風。"""

    def level(wind):
        slots = assess.assess_slots(
            slots=[(START, END)],
            now=START,
            thresholds=Thresholds(),
            ec=None,
            gfs=None,
            taf_periods=None,
            warnings=[],
            confirmed=[],
            aifs=_steps(wind, 10),
            runways=RWY,
            gust_factor=G,
        )
        e = next(m for m in slots[0]["model"]["models"] if m["id"] == "aifs")
        others = [m for m in slots[0]["model"]["models"] if m["id"] not in MEAN_CROSSWIND_MODELS]
        assert all("crosswindBasis" not in m for m in others)
        return slots[0]["level"], e["crosswindKt"], e["crosswindBasis"]

    assert level(20.0) == ("low", 20.0, "mean")
    assert level(25.0) == ("medium", 25.0, "mean")  # 估算陣風 37.5 ≥ 37
