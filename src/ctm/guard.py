"""'Never invent data' guard for LLM-written answers.

Every number in an LLM-rewritten answer must already appear in the deterministic answer (which is
built only from CMC response fields) or in the user's own question. Otherwise the rewrite is dropped
and the deterministic answer is sent instead.
"""
from __future__ import annotations

import re
from html import unescape

_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_TAG = re.compile(r"<(/?)(\w+)[^>]*>")
ALLOWED_TAGS = {"b", "i"}


def numbers(text: str) -> set[str]:
    """Normalise numbers to bare digit strings (drop separators and leading zeros)."""
    out = set()
    for m in _NUM.finditer(unescape(text)):
        digits = re.sub(r"[.,]", "", m.group()).lstrip("0")
        out.add(digits or "0")
    return out


def numbers_supported(candidate: str, *sources: str) -> bool:
    allowed: set[str] = set()
    for s in sources:
        allowed |= numbers(s)
    return numbers(candidate) <= allowed


def sanitize_html(text: str) -> str:
    """Keep only <b>/<i> tags (Telegram HTML subset we use); escape every other angle bracket."""
    def repl(m: re.Match) -> str:
        return m.group(0) if m.group(2).lower() in ALLOWED_TAGS and not re.search(r"\s", m.group(0)) else m.group(0).replace("<", "&lt;").replace(">", "&gt;")

    text = _TAG.sub(repl, text)
    # stray '<' or '>' that are not part of a tag
    return re.sub(r"<(?!/?[bi]>)", "&lt;", text)
