"""HD66：北方機場的 METAR 與往返航班存檔。"""

import json
from datetime import UTC, datetime, timedelta

import pytest

from hongthai import build, events, observations
from hongthai.config import load_airports
from hongthai.sources import SourceError

NOW = datetime(2026, 12, 26, 8, 26, tzinfo=UTC)


@pytest.fixture(scope="module")
def airports():
    from pathlib import Path

    return load_airports(Path(__file__).parents[1] / "airports.json")


def _metar(icao, t, raw="x"):
    return {
        "icaoId": icao,
        "obsTime": int(t.timestamp()),
        "wdir": 330,
        "wspd": 25,
        "wgst": 38,
        "visib": "6+",
        "wxString": "-SN",
        "clouds": [],
        "rawOb": raw,
        "metarType": "METAR",
    }


def _lines(p):
    return [json.loads(x) for x in p.read_text("utf-8").splitlines()]


def test_north_airports(airports):
    north = observations.airports_of(airports)
    assert len(north) == 28
    assert {"CTS", "CJU", "PEK", "NBS"} <= {a.iata for a in north}


@pytest.mark.parametrize(
    ("peer", "want"),
    [
        ("CTS", "CTS"),
        ("Beijing", "PEK"),
        ("Beijing-Daxing", "PKX"),
        ("Jeju", "CJU"),
        ("Taipei", None),
        ("", None),
        (None, None),
    ],
)
def test_peer(peer, want):
    assert observations.peer_iata(peer) == want


def _flight(peer, status="準時", cls="normal", **k):
    return {
        "t": "2026-12-26T08:26:00Z",
        "airport": "RCTP",
        "dir": "dep",
        "flight": "CI130",
        "codeshares": [],
        "peer": peer,
        "schedUtc": "2026-12-26T00:30:00Z",
        "estUtc": None,
        "actUtc": None,
        "status": status,
        "class": cls,
        "source": "taoyuan-airport",
        **k,
    }


def test_flights_only_north_and_only_changes(tmp_path, airports):
    rows = [
        _flight("CTS"),
        _flight("NRT", flight="CI100"),
        _flight("Beijing", airport="VMMC", flight="NX8", source="aacm"),
    ]
    assert observations.store_flights(tmp_path, rows, airports) == 2
    assert observations.store_flights(tmp_path, rows, airports) == 0  # 沒變就不寫
    later = [_flight("CTS", "取消", "cancelled")]
    assert observations.store_flights(tmp_path, later, airports) == 1
    got = _lines(tmp_path / "observations" / "flights" / "2026-12-26.jsonl")
    assert [(r["peer"], r["class"]) for r in got] == [
        ("CTS", "normal"),
        ("PEK", "normal"),
        ("CTS", "cancelled"),
    ]


def test_metar_keeps_every_observation(tmp_path, monkeypatch, airports):
    asked = []

    def aw(params):
        asked.append(params)
        if "RJCC" not in params["ids"].split(","):
            return []
        return [
            _metar("RJCC", NOW - timedelta(minutes=26)),
            _metar("RJCC", NOW - timedelta(minutes=56)),
            _metar("RCTP", NOW - timedelta(minutes=26)),  # 不是北方的不收
        ]

    monkeypatch.setattr(events, "_aw_metars", aw)
    assert observations.fetch_metar(tmp_path, airports, NOW) == 2
    ids = [i for p in asked for i in p["ids"].split(",")]
    assert len(ids) == len(set(ids)) == 28
    assert all(p["hours"] == 9 for p in asked) and len(asked) == 3
    assert observations.fetch_metar(tmp_path, airports, NOW) == 0  # 同一筆不重複
    got = _lines(tmp_path / "observations" / "metar" / "2026-12-26.jsonl")
    assert [r["observedAt"] for r in got] == ["2026-12-26T08:00:00Z", "2026-12-26T07:30:00Z"]
    assert (got[0]["gustKt"], got[0]["wx"]) == (38, ["-SN"])


def test_metar_partial_and_total_failure(tmp_path, monkeypatch, airports):
    def first_down(params):
        if "RJCC" in params["ids"].split(","):
            raise SourceError("down", "network")
        return []

    monkeypatch.setattr(events, "_aw_metars", first_down)
    assert observations.fetch_metar(tmp_path, airports, NOW) == 0

    def down(params):
        raise SourceError("down", "network")

    monkeypatch.setattr(events, "_aw_metars", down)
    with pytest.raises(SourceError):
        observations.fetch_metar(tmp_path, airports, NOW)


def test_backfill_stops_at_30_days(tmp_path, monkeypatch, airports):
    asked, pauses = [], []
    monkeypatch.setattr(events, "_aw_metars", lambda p: asked.append(p) or [])
    out = observations.backfill_metar(
        tmp_path, airports, datetime(2026, 10, 19, tzinfo=UTC), NOW, pauses.append
    )
    assert set(out.values()) == {0} and len(out) == 28
    assert len(asked) == 28 * 10 == len(pauses)  # 30 天 ÷ 72 小時
    assert min(p["date"] for p in asked) == "2026-11-29T08:26:00Z"


def test_build_survives_archive_failure(tmp_path, monkeypatch, airports):
    def boom(*a, **k):
        raise RuntimeError("壞了")

    monkeypatch.setattr(observations, "store_flights", boom)
    build.store_north_flights(tmp_path, [_flight("CTS")], airports)  # 只記 log
