"""Swappable LLM layer: intent parsing + (optional) answer rewriting.

The bot works with ``LLM_PROVIDER=none``. To add a provider implement ``LLMProvider.complete`` and
register it in ``PROVIDERS``. The LLM never fetches data and never supplies numbers: it only
(1) maps a messy message to one of our intents, and (2) rephrases an already-built answer, and the
rephrase is rejected if it contains a number that is not in the source answer (see guard.py).
"""
from __future__ import annotations

import json
import logging
import re
from typing import Protocol

import requests

from .config import Config
from .guard import numbers_supported, sanitize_html
from .intents import INTENTS, Intent

log = logging.getLogger("ctm.llm")


class LLMUnavailable(Exception):
    pass


class LLMProvider(Protocol):
    name: str

    def complete(self, system: str, user: str, *, json_mode: bool = False, max_tokens: int = 400) -> str: ...


class NullProvider:
    name = "none"

    def complete(self, system: str, user: str, *, json_mode: bool = False, max_tokens: int = 400) -> str:
        raise LLMUnavailable("no LLM configured")


class OpenAICompatProvider:
    """Any OpenAI-compatible ``/chat/completions`` endpoint (OpenAI, xAI, Groq, OpenRouter, Ollama, vLLM...)."""

    name = "openai_compat"

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 20.0, session: requests.Session | None = None):
        if not model:
            raise ValueError("LLM_MODEL is required for openai_compat")
        self.base_url, self.api_key, self.model, self.timeout = base_url.rstrip("/"), api_key, model, timeout
        self.session = session or requests.Session()

    def complete(self, system: str, user: str, *, json_mode: bool = False, max_tokens: int = 400) -> str:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0,
            "max_tokens": max_tokens,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            r = self.session.post(f"{self.base_url}/chat/completions", json=body, headers=headers, timeout=self.timeout)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"] or ""
        except (requests.RequestException, KeyError, IndexError, ValueError) as e:
            raise LLMUnavailable(f"LLM call failed: {e.__class__.__name__}") from e


PROVIDERS = {"none": lambda cfg: NullProvider(), "openai_compat": lambda cfg: OpenAICompatProvider(cfg.llm_base_url, cfg.llm_api_key, cfg.llm_model)}


def build_llm(cfg: Config) -> LLMProvider:
    factory = PROVIDERS.get(cfg.llm_provider)
    if not factory:
        raise ValueError(f"unknown LLM_PROVIDER {cfg.llm_provider!r}; choose from {sorted(PROVIDERS)}")
    return factory(cfg)


INTENT_SYSTEM = """You route messages for an Indonesian crypto-market Telegram bot. Reply with ONE JSON object only.
Schema: {"intent": one of %s, "symbols": ["BTC", ...], "limit": int|null, "amount": number|null, "src": "BTC|IDR|USD|..."|null, "dst": "..."|null}
Rules: symbols are uppercase tickers the user mentioned (max 5). Use "movers_up"/"movers_down" for what is rising/falling,
"trending" for what people are searching, "sentiment" for Fear&Greed / market mood, "top" for market-cap ranking,
"compare" for two coins, "convert" for amount conversions (amount/src/dst), "price" for a coin price.
Never answer the question yourself. If the message is not about crypto markets, use "unknown".""" % sorted(INTENTS - {"watch_add", "watch_list", "watch_remove", "alert_add", "alert_list", "alert_remove", "set_lang", "subscribe", "unsubscribe"})

_SYM = re.compile(r"^[A-Z0-9]{2,10}$")


def validate_intent(data: dict) -> Intent | None:
    """Accept only whitelisted intents and sane parameters from the model output."""
    name = str(data.get("intent", "")).strip()
    if name not in INTENTS or name in {"watch_add", "watch_remove", "alert_add", "alert_remove", "set_lang", "subscribe", "unsubscribe"}:
        return None  # state-changing intents are never taken from the LLM
    syms = [str(s).upper().lstrip("$") for s in (data.get("symbols") or [])][:5]
    syms = [s for s in syms if _SYM.match(s)]
    params: dict = {}
    if isinstance(data.get("limit"), int) and not isinstance(data.get("limit"), bool):
        params["limit"] = max(1, min(int(data["limit"]), 50))
    if name == "convert":
        try:
            params["amount"] = float(data["amount"])
        except (KeyError, TypeError, ValueError):
            return None
        src, dst = str(data.get("src") or "").upper(), str(data.get("dst") or "").upper()
        if not (_SYM.match(src) and _SYM.match(dst)):
            return None
        params.update(src=src, dst=dst)
        syms = [x for x in (src, dst) if x not in ("IDR", "USD")][:1]
    if name in ("price", "compare") and not syms:
        return None
    if name == "compare" and len(syms) < 2:
        return None
    return Intent(name, syms, params, source="llm")


def parse_intent_llm(llm: LLMProvider, text: str) -> Intent | None:
    try:
        raw = llm.complete(INTENT_SYSTEM, text[:500], json_mode=True, max_tokens=200)
        m = re.search(r"\{.*\}", raw, re.S)
        return validate_intent(json.loads(m.group())) if m else None
    except (LLMUnavailable, ValueError) as e:
        log.info("LLM intent parse skipped: %s", e)
        return None


REWRITE_SYSTEM = """You rewrite a crypto market answer for Indonesian retail users on Telegram.
Write in casual, simple Indonesian (use familiar community terms like pump, dump, FOMO, DYOR when natural).
HARD RULES: keep every number, price, percentage and time EXACTLY as given; add no new numbers, coins or facts;
no price predictions or buy/sell advice; keep the line starting with the warning sign (NFA/DYOR) unchanged;
keep it shorter than or equal to the original; only <b> and <i> tags allowed. Output the answer text only."""


def rewrite_answer(llm: LLMProvider, question: str, answer_html: str) -> str | None:
    """Return a verified rewrite, or None to keep the deterministic answer."""
    try:
        raw = llm.complete(REWRITE_SYSTEM, f"Question: {question[:300]}\n\nAnswer to rewrite:\n{answer_html}", max_tokens=500)
    except LLMUnavailable as e:
        log.info("LLM rewrite skipped: %s", e)
        return None
    cand = sanitize_html(raw.strip())
    if not cand or "NFA/DYOR" not in cand or len(cand) > len(answer_html) * 1.3:
        return None
    if not numbers_supported(cand, answer_html, question):
        log.warning("LLM rewrite rejected: contains numbers not in the data")
        return None
    return cand
