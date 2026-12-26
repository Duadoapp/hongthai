"""第三家 OpenAI（HD63，預設關）：請求與回應、開關、名額各自算、關著時和以前一樣、戰績不動另外兩家。
不呼叫真的 API（`httpx.MockTransport`）。"""

from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest
from test_ai import (
    NOW,
    RUN,
    _resp,
    airport,
    doc,
    duel_doc,
    fake_model,
    lv,
    ok_result,
)

from hongthai import og
from hongthai.ai import config, openai_api, parse, prompt, schedule, usage
from hongthai.ai import run as ai_run
from hongthai.ai.parse import AiError

KEY = "sk-" + "proj-" + "Test1234"  # 假的；拆開寫
USAGE = {
    "prompt_tokens": 14000,
    "completion_tokens": 2500,
    "total_tokens": 16500,
    "prompt_tokens_details": {"cached_tokens": 4000, "cache_write_tokens": 0},
    "completion_tokens_details": {"reasoning_tokens": 1500},
}


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AI_OPENAI", "1")
    monkeypatch.setenv("OPENAI_API_KEY", KEY)


def _answer(content: str | None = None, reason: str = "stop", **message) -> dict:
    return {
        "choices": [
            {
                "index": 0,
                "finish_reason": reason,
                "message": {"role": "assistant", "content": content, **message},
            }
        ],
        "usage": USAGE,
    }


def _client(monkeypatch, status: int = 200, body: object = None, exc: Exception | None = None):
    """（client, 送出的請求）。"""
    monkeypatch.setenv("OPENAI_API_KEY", KEY)
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        if exc:
            raise exc
        if isinstance(body, str):
            return httpx.Response(status, text=body)
        return httpx.Response(status, json=body)

    return openai_api.make_client(httpx.MockTransport(handle)), sent


# ---- 請求與回應 ----


def test_request_and_parse(monkeypatch):
    client, sent = _client(monkeypatch, body=_answer(_resp()))
    text = prompt.airport_text(airport("RCTP", lv(3, "high")), RUN)
    res = openai_api.evaluate(text, client=client, timeout=42)
    assert res["level"] == "high" and set(res["comment"]) == set(config.LANGS)
    assert res["usage"] == {"input": 14000, "output": 2500, "cacheRead": 4000, "cacheWrite": 0}
    (req,) = sent
    assert str(req.url) == openai_api.URL and req.headers["authorization"] == f"Bearer {KEY}"
    assert req.extensions["timeout"]["read"] == 42
    body = json.loads(req.content)
    assert body["model"] == config.MODELS["openai"]
    assert body["store"] is False and "temperature" not in body
    assert body["reasoning_effort"] == "low"
    assert body["max_completion_tokens"] == config.OPENAI_MAX_TOKENS
    system, user = body["messages"]
    assert system["content"][0]["text"] == prompt.SYSTEM
    # 兩段接起來就是全文；斷點只放在共用前綴，機場資料那段不放
    assert "".join(p["text"] for p in user["content"]) == str(text)
    marks = ["prompt_cache_breakpoint" in p for p in (*system["content"], *user["content"])]
    assert marks == [True, True, False]
    assert KEY not in req.content.decode()


def test_schema_is_strict_everywhere():
    """strict 模式每個物件都要 `additionalProperties: false` 而且 `required` 列出全部的鍵。"""
    seen = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object":
                seen.append(node)
                assert node["additionalProperties"] is False
                assert node["required"] == list(node["properties"])
            for v in node.values():
                walk(v)

    walk(openai_api.SCHEMA)
    assert len(seen) == 2 + len(config.LANGS)
    # 沒給多模式綜合那段，就不能選它的代號
    assert config.BLEND_SOURCE not in openai_api.SRC and "taf" in openai_api.SRC


@pytest.mark.parametrize(
    ("answer", "code", "trace"),
    [
        (_answer('{"level": "hi', "length"), "bad_format", "bad_format:length:2500"),
        (_answer(None, refusal="不行"), "refusal", "refusal:stop:2500"),
        (_answer(None, "content_filter"), "refusal", "refusal:content_filter:2500"),
        (_answer("不是 JSON"), "bad_format", "bad_format:stop:2500:not_json"),
        (_answer(None), "bad_format", "bad_format:stop:2500:not_json"),
    ],
)
def test_unusable_answers_keep_usage(monkeypatch, answer, code, trace):
    """有回應的失敗要計費：`usage` 留著。"""
    client, _ = _client(monkeypatch, body=answer)
    with pytest.raises(AiError) as e:
        openai_api.evaluate("文字", client=client)
    assert e.value.code == code and e.value.trace() == trace
    assert e.value.usage["output"] == 2500


@pytest.mark.parametrize("body", [{}, [], {"choices": []}, {"choices": [None]}, "<html>"])
def test_odd_200_is_bad_format(monkeypatch, body):
    client, _ = _client(monkeypatch, body=body)
    with pytest.raises(AiError) as e:
        openai_api.evaluate("文字", client=client)
    assert e.value.code == "bad_format" and e.value.usage is None


def test_http_and_network_errors(monkeypatch):
    err = {"message": f"Incorrect API key provided: {KEY[:8]}****1234.", "code": "invalid_api_key"}
    cases = [
        ({"status": 401, "body": {"error": err}}, "http_401"),
        ({"status": 503, "body": "<html>bad gateway</html>"}, "http_503"),
        ({"exc": httpx.ReadTimeout("slow")}, "timeout"),
        ({"exc": httpx.ConnectError("down")}, "network"),
    ]
    for kw, code in cases:
        client, _ = _client(monkeypatch, **kw)
        with pytest.raises(AiError) as e:
            openai_api.evaluate("文字", client=client)
        assert e.value.code == code and e.value.usage is None and e.value.message
        assert "sk-" not in str(e.value) and "1234" not in str(e.value)  # 日誌是公開的


def test_429_quota_is_tagged(monkeypatch):
    for kind, tag in (("insufficient_quota", "quota"), ("rate_limit_exceeded", "")):
        client, _ = _client(monkeypatch, 429, {"error": {"message": "m", "code": kind}})
        with pytest.raises(AiError) as e:
            openai_api.evaluate("文字", client=client)
        assert e.value.code == "http_429" and e.value.tag == tag


@pytest.mark.parametrize("key", ["", "  ", "金鑰"])
def test_no_usable_key(monkeypatch, key):
    monkeypatch.setenv("OPENAI_API_KEY", key)
    with pytest.raises(AiError) as e:
        openai_api.make_client()
    assert e.value.code == "no_api_key" and "金鑰" not in str(e.value)


# ---- 開關 ----


@pytest.mark.parametrize(
    ("env", "opened"),
    [
        ({}, False),
        ({"OPENAI_API_KEY": KEY}, False),  # 只有金鑰
        ({"AI_OPENAI": "", "OPENAI_API_KEY": KEY}, False),  # Actions 沒設的 Variable 是空字串
        ({"AI_OPENAI": "0", "OPENAI_API_KEY": KEY}, False),
        ({"AI_OPENAI": "1"}, False),  # 只有開關
        ({"AI_OPENAI": "1", "OPENAI_API_KEY": " "}, False),
        ({"AI_OPENAI": " 1 ", "OPENAI_API_KEY": KEY}, True),
    ],
)
def test_active_keys(env, opened):
    want = ("claude", "gemini", "openai") if opened else ("claude", "gemini")
    assert config.active_keys(env) == want


def _models(**kw) -> dict:
    return {
        "claude": fake_model("high"),
        "gemini": fake_model("medium"),
        "openai": fake_model(**kw),
    }


def _duel(d, tmp_path, ev, prev=None, **kw):
    return ai_run.Duel(d, prev, NOW, tmp_path, evaluators=ev, **kw).run()


def _strip(x: object) -> object:
    """拿掉所有 `openai` 鍵與每次不同的秒數。"""
    if isinstance(x, dict):
        return {k: _strip(v) for k, v in x.items() if k not in ("openai", "seconds")}
    return [_strip(v) for v in x] if isinstance(x, list) else x


def test_off_has_no_trace_of_openai(tmp_path):
    ev = _models()
    res = _duel(duel_doc(), tmp_path, ev)
    assert "openai" not in json.dumps(res) and ev["openai"].calls == []
    assert "openai" not in "".join(p.read_text("utf-8") for p in (tmp_path / "ai").glob("*.json"))
    assert "openai" not in json.dumps(ai_run.fallback(duel_doc(), "network"))


def test_on_adds_third_and_leaves_the_two_unchanged(tmp_path, monkeypatch, on):
    """開著而且 OpenAI 全部失敗：另外兩家的燈、戰績、名額和關著時一模一樣。"""
    d = duel_doc()
    three = _duel(d, tmp_path / "on", _models(exc="http_500"))
    monkeypatch.delenv("AI_OPENAI")
    two = _duel(d, tmp_path / "off", _models())
    assert three["ai"]["models"]["openai"] == config.MODELS["openai"]
    assert three["airports"]["RC00"]["openai"]["error"] == "http_500"
    assert three["airports"]["ZZ00"]["openai"]["status"] == "skipped"
    assert three["source"]["errors"] == {"openai": "http_500"}
    assert _strip(three["airports"]) == _strip(two["airports"])
    assert _strip(three["usage"]) == _strip(two["usage"])
    for name in ("2026-10-19.json", "calls-2026-10-19.json"):
        a, b = (json.loads((tmp_path / x / "ai" / name).read_text("utf-8")) for x in ("on", "off"))
        assert _strip(a) == b if name.startswith("calls") else _strip(a) == _strip(b)


def test_caps_are_separate(tmp_path, on):
    """每家各 10 次：OpenAI 用掉 9 次只影響它自己。"""
    path = ai_run.calls_path(tmp_path, NOW)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"claude": 0, "gemini": 0, "openai": 9}), "utf-8")
    res = _duel(duel_doc(3, 0), tmp_path, _models())
    got = [res["airports"][f"RC{i:02d}"]["openai"].get("error") for i in range(3)]
    assert got.count(None) == 1 and got.count("daily_cap") == 2
    assert all(res["airports"][f"RC{i:02d}"]["claude"]["status"] == "ok" for i in range(3))
    assert json.loads(path.read_text("utf-8")) == {"claude": 3, "gemini": 3, "openai": 10}


def test_switched_off_midday_keeps_count(tmp_path):
    """同一天關掉再打開，不會從 0 算。"""
    path = ai_run.calls_path(tmp_path, NOW)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"claude": 1, "gemini": 1, "openai": 7}), "utf-8")
    res = _duel(duel_doc(1, 0), tmp_path, _models())
    assert res["counted"] == {"claude": 1, "gemini": 1}
    assert json.loads(path.read_text("utf-8")) == {"claude": 2, "gemini": 2, "openai": 7}


@pytest.mark.parametrize(("tag", "sent"), [("quota", 1), ("", 3)])
def test_429_retry_but_not_when_quota_is_gone(tmp_path, monkeypatch, on, tag, sent):
    monkeypatch.setitem(ai_run.RETRY_429_WAIT_S, "openai", 0.0)
    ev = _models()

    def evaluate(text, *, client=None, timeout=60):
        raise AiError("http_429", tag=tag)

    ev["openai"] = SimpleNamespace(make_client=object, evaluate=evaluate)
    res = _duel(duel_doc(1, 0), tmp_path, ev)
    assert res["source"]["calls"]["openai"] == sent
    assert res["counted"]["openai"] == 0  # HD60：429 不算名額
    assert res["airports"]["RC00"]["openai"]["error"] == "http_429"


def test_openai_does_not_get_blend(tmp_path, monkeypatch, on):
    """多模式綜合那段（WeatherNext 3 的等級）只給 `BLEND_KEYS`。"""
    monkeypatch.setattr(prompt, "has_blend", lambda a: True)
    monkeypatch.setattr(prompt, "multi_lines", lambda a: ["[multi] 多模式綜合"])
    texts: dict[str, str] = {}

    def model(key):
        def evaluate(text, *, client=None, timeout=60):
            texts[key] = str(text)
            return ok_result()

        return SimpleNamespace(make_client=object, evaluate=evaluate)

    res = _duel(duel_doc(1, 0), tmp_path, {k: model(k) for k in config.ALL_KEYS})
    assert all(res["airports"]["RC00"][k]["status"] == "ok" for k in config.ALL_KEYS)
    assert "[multi]" in texts["claude"] and "[multi]" in texts["gemini"]
    assert "[multi]" not in texts["openai"]


# ---- 不評的那報 ----

SCHED = {"evaluated": False, "reason": "off_schedule", "nextSlot": None}


def _light(level="high") -> dict:
    return {**ai_run.ok("claude", ok_result(level))}


def test_carry_only_after_first_evaluation(monkeypatch, on):
    """剛打開、上一份還沒有 `openai`：不放這個鍵；評過以後照樣沿用；關掉就不帶。"""
    cur = doc(airport("RC00"))
    before = {**cur, "airports": [{**airport("RC00"), "ai": {"evaluatedAt": RUN}}]}
    ai = before["airports"][0]["ai"]
    ai.update(claude=_light(), gemini=_light())
    res = schedule.skipped_result(cur, before, SCHED)
    assert set(res["airports"]["RC00"]) == {"evaluatedAt", "claude", "gemini"}
    assert "openai" not in json.dumps(res)
    ai["openai"] = {**_light(), "model": config.MODELS["openai"]}
    res = schedule.skipped_result(cur, before, SCHED)
    assert res["airports"]["RC00"]["openai"] == ai["openai"]
    assert set(res["ai"]["models"]) == set(res["source"]["calls"]) == set(config.ALL_KEYS)
    monkeypatch.delenv("AI_OPENAI")
    assert "openai" not in json.dumps(schedule.skipped_result(cur, before, SCHED))


# ---- 費用 ----


def test_cost_counts_cache_inside_input(monkeypatch):
    prices = {"input": 10.0, "output": 50.0, "cacheRead": 1.0, "cacheWrite": 12.5}
    monkeypatch.setitem(usage.PRICES, config.MODELS["openai"], [(None, prices)])
    u = {"input": 14000, "output": 2500, "cacheRead": 4000, "cacheWrite": 1000}
    # (14000−4000−1000)×10 + 4000×1 + 1000×12.5 + 2500×50
    assert usage.cost_usd("openai", u, "2026-12-25") == pytest.approx(0.2315)
    assert usage.hit_rate("openai", u) == pytest.approx(4 / 14)


def test_real_prices_hd70():
    """官方價目頁 2026-12-26 的 Standard 單價；便宜一級的 Sol 是四分之一。"""
    u = {"input": 14000, "output": 2500, "cacheRead": 4000, "cacheWrite": 1000}
    # (14000−4000−1000)×8 + 4000×0.4 + 1000×10 + 2500×40
    assert usage.cost_usd("openai", u, "2026-12-27") == pytest.approx(0.1836)
    assert usage.cost_usd("openai", u, "2026-12-27", "gpt-6.2-sol") == pytest.approx(0.0459)


def test_clean_message_masks_openai_keys():
    for k in (KEY, "sk-" + "abc***xyz", "sk-" + "svcacct-1_2-3"):
        assert parse.clean_message(f"key {k} bad") == "key *** bad"


# ---- 分享圖 ----


def test_og_fourth_light_only_with_openai():
    a = {**airport("RCTP", lv(3, "high")), "iata": "TPE"}
    ai = {"evaluatedAt": RUN, "claude": _light("high"), "gemini": _light("low")}
    assert [x.label for x in og.lights_for({**a, "ai": ai})] == ["規則", "Claude", "Gemini"]
    four = og.lights_for({**a, "ai": {**ai, "openai": _light("medium")}})
    assert [x.label for x in four] == ["規則", "Claude", "Gemini", "GPT"]
    assert four[3].level == "medium"
    _, lay = og._draw({**a, "ai": ai}, RUN, four)
    assert lay.lights[2] <= og.WIDTH - og.MARGIN and lay.timeline[1] > lay.lights[3]
