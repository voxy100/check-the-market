"""Indonesian-locale number/time formatting (dot = thousands, comma = decimals)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

_MONTHS = {
    "id": ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}
WIB = timezone(timedelta(hours=7))

def _lang(lang: str | None) -> str:
    return lang if lang in _MONTHS else "id"


def _swap(s: str) -> str:
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def num(x: float, decimals: int = 2) -> str:
    return _swap(f"{x:,.{decimals}f}")


def _small(x: float) -> str:
    """Prices below 1: keep 4 significant digits (0,0000123 style) so tiny coins stay readable."""
    if x == 0:
        return "0"
    from math import floor, log10

    digits = max(2, 3 - floor(log10(abs(x))))
    digits = min(digits, 10)
    return _swap(f"{x:,.{digits}f}").rstrip("0").rstrip(",") or "0"


def idr(x: float | None) -> str:
    if x is None:
        return "n/a"
    if abs(x) >= 1000:
        return "Rp" + num(x, 0)
    if abs(x) >= 1:
        return "Rp" + num(x, 2)
    return "Rp" + _small(x)


def usd(x: float | None) -> str:
    if x is None:
        return "n/a"
    if abs(x) >= 1:
        return "$" + num(x, 2)
    return "$" + _small(x)


def money(x: float | None, cur: str) -> str:
    return idr(x) if cur.upper() == "IDR" else usd(x) if cur.upper() == "USD" else f"{num(x, 4) if x is not None else 'n/a'} {cur}"


def compact_usd(x: float | None, lang: str = "id") -> str:
    if x is None:
        return "n/a"
    units = {
        "id": ((1e12, "triliun"), (1e9, "miliar"), (1e6, "juta")),
        "en": ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")),
    }[_lang(lang)]
    for div, name in units:
        if abs(x) >= div:
            return f"${num(x / div, 2)} {name}"
    return usd(x)


def pct(x: float | None, emoji: bool = True) -> str:
    if x is None:
        return "n/a"
    flat = abs(x) < 0.005  # rounds to 0,00%
    sign = "+" if x > 0 and not flat else ""
    txt = f"{sign}{num(0.0 if flat else x, 2)}%"
    if not emoji:
        return txt
    return ("⚪ " if flat else "🟢 " if x > 0 else "🔴 ") + txt


def wib(iso: str | None, lang: str = "id") -> str:
    """'2026-12-02T17:47:02.000Z' -> '3 Des 2026 00:47 WIB' (English months when lang='en')."""
    if not iso:
        return "n/a"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(WIB)
    except ValueError:
        return "n/a"
    return f"{dt.day} {_MONTHS[_lang(lang)][dt.month - 1]} {dt.year} {dt:%H:%M} WIB"


def wib_hm(iso: str | None, lang: str = "id") -> str:
    """'2026-12-02T17:47:02.000Z' -> '00:47 WIB' (next day, WIB)."""
    full = wib(iso, lang)
    return full.rsplit(" ", 2)[-2] + " WIB" if full != "n/a" else "n/a"
