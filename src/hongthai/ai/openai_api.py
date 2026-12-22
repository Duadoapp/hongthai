"""OpenAI（Chat Completions，HD63）。預設關；開關與金鑰見 `config.active_keys`。

用 `httpx` 直接送一個 POST，不裝官方 SDK（這個 job 拿得到所有金鑰，少一個套件）。欄位照官方
Python SDK 3.74.1 的型別說明（2026-12-22 讀；`developers.openai.com` 的頁面內文當天讀不到）：

- `max_completion_tokens`（含推理）、`reasoning_effort` low；**不送 `temperature`**
  （這個模型收不收沒查到）
- `response_format` 用 `json_schema`＋`strict`：形狀同系統提示寫的 `{"level", "sentences"}`，
  之後照樣過 `parse_response`
- 系統提示用 `developer` 角色（推理模型改用這個，取代 `system`）
- `store: false`：不留在 OpenAI 的紀錄。金鑰只放標頭；不跟隨重新導向（`httpx` 預設）
- 快取：`prompt_cache_options.mode: "explicit"`＋兩個斷點（系統提示、`Prompt.shared` 規則燈說明，同
  `claude.py`）。預設的 implicit 只放一個斷點，機場資料每次不同、前綴對不上，所以自己放
- `finish_reason`：`length`（被截斷）→ `bad_format`；`content_filter` 或有 `refusal` → `refusal`
- 429 分兩種：錯誤的 `code`／`type` 是 `insufficient_quota`（額度用完；這個代碼官方文件沒讀到，
  待實測）時 `tag` 記 `quota`，`run.py` 不重試；對不上就照一般的 429 重試，不會壞
- 逾時、網路、HTTP 錯誤與 `usage` 的規則同另外兩家
"""

from __future__ import annotations

import os

import httpx

from .config import (
    BLEND_KEYS,
    BLEND_SOURCES,
    LANGS,
    LEVELS,
    MODELS,
    OPENAI_EFFORT,
    OPENAI_MAX_TOKENS,
    QUOTA_TAG,
    SOURCES,
    TIMEOUT_S,
)
from .parse import AiError, exception_text, parse_response, transport_error, with_response
from .prompt import SYSTEM, Prompt
from .usage import as_count

URL = "https://api.openai.com/v1/chat/completions"
TIMEOUT = TIMEOUT_S["openai"]
QUOTA_CODE = "insufficient_quota"
# 沒給多模式綜合那段（`BLEND_KEYS`）時，`src` 也不能列它的代號
SRC = [s for s in SOURCES if "openai" in BLEND_KEYS or s not in BLEND_SOURCES]


def _object(properties: dict) -> dict:
    """strict 模式：每個物件都要列出全部的鍵、不准多。"""
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_SENTENCES = {
    "type": "array",
    "items": _object(
        {
            "text": {"type": "string"},
            "src": {"type": "array", "items": {"type": "string", "enum": SRC}},
        }
    ),
}
SCHEMA = _object(
    {
        "level": {"type": "string", "enum": list(LEVELS)},
        "sentences": _object({lang: _SENTENCES for lang in LANGS}),
    }
)


def _cached(text: str) -> dict:
    return {"type": "text", "text": text, "prompt_cache_breakpoint": {"mode": "explicit"}}


def user_content(text: str) -> str | list[dict]:
    """`Prompt` → 共用前綴（後面放快取斷點）＋機場資料兩段；一般字串照送。"""
    if not isinstance(text, Prompt):
        return text
    return [_cached(f"{text.shared}\n"), {"type": "text", "text": text.own}]


def request_body(text: str) -> dict:
    return {
        "model": MODELS["openai"],
        "store": False,
        "messages": [
            {"role": "developer", "content": [_cached(SYSTEM)]},
            {"role": "user", "content": user_content(text)},
        ],
        "reasoning_effort": OPENAI_EFFORT,
        "max_completion_tokens": OPENAI_MAX_TOKENS,
        "prompt_cache_options": {"mode": "explicit"},
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "airport_risk", "strict": True, "schema": SCHEMA},
        },
    }


def make_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """`transport` 只給測試用。"""
    key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    if not key:
        raise AiError("no_api_key")
    try:
        headers = httpx.Headers({"Authorization": f"Bearer {key}"})
    except UnicodeEncodeError as e:  # 貼錯內容（例如全形字）；訊息裡不放金鑰
        raise AiError("no_api_key", "OPENAI_API_KEY 有不能放進標頭的字") from e
    return httpx.Client(headers=headers, timeout=TIMEOUT, transport=transport)


def evaluate(text: str, *, client: httpx.Client | None = None, timeout: float = TIMEOUT) -> dict:
    """一個機場的精簡文字 → `{"level", "comment", "sentences", "usage"}`；失敗丟 `AiError`，
    這裡不重試（`run.py` 決定）。"""
    client = client or make_client()
    try:
        res = client.post(URL, json=request_body(text), timeout=timeout)
    except httpx.TimeoutException as e:
        raise transport_error("timeout", exception_text(e)) from e
    except httpx.HTTPError as e:
        raise transport_error("network", exception_text(e)) from e
    body = _json(res)
    if res.status_code != 200:
        raise _http_error(res.status_code, body)
    choices = body.get("choices")
    choice = choices[0] if isinstance(choices, list) and choices else None
    choice = choice if isinstance(choice, dict) else {}
    message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
    reason, used = choice.get("finish_reason"), usage_of(body)
    try:
        if reason == "content_filter" or message.get("refusal"):
            raise AiError("refusal")
        if reason == "length":
            raise AiError("bad_format", "超過 max_completion_tokens 被截斷")
        content = message.get("content")
        result = parse_response(content if isinstance(content, str) else "")
    except AiError as e:
        with_response(e, reason, (used or {}).get("output"), used)
        raise
    return {**result, "usage": used}


def _json(res: httpx.Response) -> dict:
    try:
        body = res.json()
    except ValueError:  # 閘道回的 HTML 之類
        return {}
    return body if isinstance(body, dict) else {}


def _http_error(status: int, body: dict) -> AiError:
    """`{"error": {"message", "type", "code"}}` → `"<code 或 type>: <message>"`；取不到只寫
    狀態碼。"""
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    kind = err.get("code") or err.get("type") or "error"
    message = err.get("message")
    e = transport_error(f"http_{status}", f"{kind}: {message}" if message else f"HTTP {status}")
    if status == 429 and QUOTA_CODE in (err.get("code"), err.get("type")):
        e.tag = QUOTA_TAG
    return e


def usage_of(body: dict) -> dict | None:
    """回應的 token 數（`ai/usage.py`）；沒有 `usage` 是 `None`，缺的欄位是 `None`（不寫 0）。"""
    u = body.get("usage")
    if not isinstance(u, dict):
        return None
    details = u.get("prompt_tokens_details")
    details = details if isinstance(details, dict) else {}
    return {
        "input": as_count(u.get("prompt_tokens")),
        "output": as_count(u.get("completion_tokens")),
        "cacheRead": as_count(details.get("cached_tokens")),
        "cacheWrite": as_count(details.get("cache_write_tokens")),
    }
