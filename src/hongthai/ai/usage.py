"""每次呼叫的 token 數（HD26）：合計、快取命中率、估計費用。`run.py`（`timing/` 的 `ai` 那行）與
`tools/ai_cost.py` 共用；從回應取數字在 `claude.usage_of`、`gemini.usage_of`。

一次呼叫的 `usage`（戰績 `history/ai/<日期>.json` 那筆；沒拿到回應是 `null`，缺的欄位是 `null`）：
- Claude：`{"input", "output", "cacheRead", "cacheWrite"}`＝`input_tokens`、`output_tokens`
  （含思考）、`cache_read_input_tokens`、`cache_creation_input_tokens`。`input_tokens` **不含**
  快取讀寫的部分
- OpenAI（HD63）：`{"input", "output", "cacheRead", "cacheWrite"}`＝`prompt_tokens`（**含**快取
  讀寫的部分）、`completion_tokens`（含推理）、`prompt_tokens_details` 的 `cached_tokens`、
  `cache_write_tokens`
- Gemini：`{"input", "output", "thinking", "cacheRead"}`＝`prompt_token_count`（**含**快取命中的
  部分）、`candidates_token_count`、`thoughts_token_count`、`cached_content_token_count`

命中率（`hit_rate`）：Claude 是 `cacheRead ÷ (input + cacheRead + cacheWrite)`、Gemini、OpenAI
是 `cacheRead ÷ input`，都是「整個輸入裡有多少是從快取讀的」。Gemini 沒命中時回應不帶
`cached_content_token_count`、沒思考時不帶 `thoughts_token_count`（proto 的 0 不輸出），
所以算命中率與費用時 `cacheRead`、`cacheWrite`、`thinking` 缺的當 0；`input`、`output` 缺的整筆不算
（費用、命中率是 `None`）。
"""

from __future__ import annotations

from collections.abc import Iterable

from .config import PRICES, UNLABELED_MODELS

FIELDS = {
    "claude": ("input", "output", "cacheRead", "cacheWrite"),
    "gemini": ("input", "output", "thinking", "cacheRead"),
    "openai": ("input", "output", "cacheRead", "cacheWrite"),
}
# 缺了當 0 的欄位（見上面）
OPTIONAL = ("cacheRead", "cacheWrite", "thinking")


def as_count(v: object) -> int | None:
    """SDK 給的數字 → `int`；沒有或不是整數是 `None`（不寫 0）。"""
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def total(key: str, usages: Iterable[dict | None]) -> dict:
    """多次呼叫加總：每個欄位只加有數字的，全部都缺是 `None`；`calls` 是有 `usage`（有回應）的
    次數。"""
    out: dict[str, int | None] = dict.fromkeys(FIELDS[key])
    calls = 0
    for u in usages:
        if not isinstance(u, dict):
            continue
        calls += 1
        for f in FIELDS[key]:
            if (v := as_count(u.get(f))) is not None:
                out[f] = (out[f] or 0) + v
    return {**out, "calls": calls}


def model_of(key: str, light: object, day: str) -> str:
    """戰績或 `latest.json` 的一顆燈（`light`）是哪個模型評的：有 `model` 就是它；沒有（HD69 以前的
    戰績）照 `day` 查 `config.UNLABELED_MODELS`。"""
    name = light.get("model") if isinstance(light, dict) else None
    if isinstance(name, str) and name:
        return name
    return next(m for last, m in UNLABELED_MODELS[key] if last is None or day <= last)


def price(model: str, day: str) -> dict[str, float | None] | None:
    """模型 `model`（id）在 `day`（`YYYY-MM-DD`，UTC）那天的單價（美元／百萬 token）；沒有是
    `None`。"""
    for last, p in PRICES.get(model, []):
        if last is None or day <= last:
            return p
    return None


def _n(u: dict, f: str) -> int | None:
    v = as_count(u.get(f))
    return 0 if v is None and f in OPTIONAL else v


def cost_usd(key: str, usage: dict | None, day: str, model: str | None = None) -> float | None:
    """一次（或同一個模型加總後）的估計費用（美元，6 位小數）；`model` 沒給照沒寫模型的舊紀錄算
    （`model_of`）。`usage` 是 `None`、`input`／`output` 缺、
    或用到的單價是 `None` 都回 `None`。"""
    p = price(model or model_of(key, None, day), day)
    if not isinstance(usage, dict) or p is None:
        return None
    n = {f: _n(usage, f) for f in FIELDS[key]}
    if n["input"] is None or n["output"] is None:
        return None
    if key == "claude":
        parts = {f: n[f] for f in ("input", "output", "cacheRead", "cacheWrite")}
    elif key == "openai":  # `input` 含快取讀寫的部分；推理已經在 `output` 裡
        cached, written = n["cacheRead"] or 0, n["cacheWrite"] or 0
        parts = {
            "input": max(0, n["input"] - cached - written),
            "cacheRead": cached,
            "cacheWrite": written,
            "output": n["output"],
        }
    else:  # Gemini：`input` 含快取命中的部分；思考算 output
        cached = n["cacheRead"] or 0
        parts = {
            "input": n["input"] - cached,
            "cacheRead": cached,
            "output": n["output"] + (n["thinking"] or 0),
        }
    total_usd = 0.0
    for f, tokens in parts.items():
        if not tokens:
            continue
        if (rate := p.get(f)) is None:
            return None
        total_usd += tokens * rate / 1_000_000
    return round(total_usd, 6)


def cost_of_calls(key: str, calls: Iterable[tuple[str, dict | None]], day: str) -> float | None:
    """`[(模型, usage)]` 的估計費用合計：每個模型各自加總、照自己的單價算（HD69）。都沒有回應、或
    任一個模型算不出來是 `None`。"""
    by: dict[str, list[dict]] = {}
    for model, u in calls:
        if isinstance(u, dict):
            by.setdefault(model, []).append(u)
    costs = [cost_usd(key, total(key, us), day, m) for m, us in by.items()]
    if not costs or any(c is None for c in costs):
        return None
    return round(sum(c for c in costs if c is not None), 6)


def hit_rate(key: str, usage: dict | None) -> float | None:
    """快取命中率（0–1）；分母是 0 或 `input` 缺時 `None`。公式見模組說明。"""
    if not isinstance(usage, dict) or (inp := as_count(usage.get("input"))) is None:
        return None
    read = _n(usage, "cacheRead") or 0
    whole = inp + read + (_n(usage, "cacheWrite") or 0) if key == "claude" else inp
    return read / whole if whole else None
