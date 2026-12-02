"""Turn market objects into short bilingual answers (Telegram HTML subset: <b>, <i>).

This is the deterministic answer writer: it never calls an LLM and only prints values it was given.
Pass lang='id' or 'en'; the default is Indonesian so existing callers stay unchanged.
"""
from __future__ import annotations

from html import escape

from .fmt import compact_usd, money, num, pct, usd, wib, wib_hm
from .i18n import display_label, fng_label, help_text, risk_label, status_label, t
from .market import Coin, Conversion, Explanation, Sentiment
from .tokens import Candidate, TokenReport

# Backward-compatible Indonesian disclaimer (tests and alert fallbacks).
DISCLAIMER = t("id", "disclaimer")


def disclaimer(lang: str = "id") -> str:
    return t(lang, "disclaimer")


def footer(updated: str | None = None, extra: str = "", lang: str = "id") -> str:
    src = t(lang, "data_line", when=wib(updated, lang)) if updated else t(lang, "data_line_plain")
    return f"\n{disclaimer(lang)}\n<i>{src}{extra}</i>"


def _prices_line(c: Coin, cur: list[str]) -> str:
    return " • ".join(money(c.price.get(k), k) for k in cur)


def _latest(coins: list[Coin]) -> str | None:
    ts = [c.updated for c in coins if c.updated]
    return max(ts) if ts else None


def render_price(coins: list[Coin], missing: list[str], cur: list[str], lang: str = "id") -> str:
    lines: list[str] = []
    for c in coins:
        lines.append(f"<b>{escape(c.name)} ({escape(c.symbol)})</b> #{c.rank}" if c.rank else f"<b>{escape(c.name)} ({escape(c.symbol)})</b>")
        lines.append(f"💰 {_prices_line(c, cur)}")
        lines.append(t(lang, "chg_1h24h7d", h=pct(c.pct_1h), d=pct(c.pct_24h), w=pct(c.pct_7d)))
        if c.same_symbol_others >= 3:
            lines.append(t(lang, "lookalike", n=c.same_symbol_others, sym=escape(c.symbol), rank=c.rank))
        lines.append("")
    if missing:
        lines.append(t(lang, "missing_inline", syms=", ".join(escape(m) for m in missing)))
    return "\n".join(lines).rstrip() + footer(_latest(coins), lang=lang)


def render_top(coins: list[Coin], cur: list[str], lang: str = "id") -> str:
    lines = [f"<b>{t(lang, 'top_title', n=len(coins))}</b>"]
    for c in coins:
        lines.append(f"{c.rank}. <b>{escape(c.symbol)}</b> {_prices_line(c, cur)} ({pct(c.pct_24h, False)} {t(lang, 'label_24h')})")
    return "\n".join(lines) + footer(_latest(coins), t(lang, "pct_note"), lang)


def render_movers(coins: list[Coin], direction: str, source: str, cur: list[str], lang: str = "id") -> str:
    head = t(lang, "movers_up" if direction == "up" else "movers_down")
    lines = [f"<b>{head}</b>"]
    for i, c in enumerate(coins, 1):
        lines.append(f"{i}. <b>{escape(c.symbol)}</b> {pct(c.pct_24h)} — {_prices_line(c, cur)}")
    extra = t(lang, "movers_filter") if source == "listings-fallback" else ""
    if not coins:
        lines.append(t(lang, "movers_empty"))
    lines.append("\n" + t(lang, "movers_warn"))
    return "\n".join(lines) + footer(_latest(coins), extra, lang)


def render_trending(coins: list[Coin], cur: list[str], lang: str = "id") -> str:
    lines = [f"<b>{t(lang, 'trending_title')}</b>"]
    for i, c in enumerate(coins, 1):
        lines.append(f"{i}. <b>{escape(c.symbol)}</b> ({escape(c.name)}) {_prices_line(c, cur)} {pct(c.pct_24h)}")
    lines.append("\n" + t(lang, "trending_note"))
    return "\n".join(lines) + footer(_latest(coins), lang=lang)


def render_sentiment(s: Sentiment, lang: str = "id") -> str:
    lines = [f"<b>{t(lang, 'sent_title')}</b>"]
    if s.fng_value is not None:
        lines.append(f"Fear &amp; Greed: <b>{s.fng_value}/100</b> — {escape(fng_label(s.fng_label, lang))}")
    if s.total_mcap_usd is not None:
        chg = f" ({pct(s.mcap_change_24h)} {t(lang, 'sent_vs_yday')})" if s.mcap_change_24h is not None else ""
        lines.append(t(lang, "sent_mcap", val=compact_usd(s.total_mcap_usd, lang), chg=chg))
    if s.total_volume_usd is not None:
        lines.append(t(lang, "sent_vol", val=compact_usd(s.total_volume_usd, lang)))
    if s.btc_dominance is not None:
        eth = f" | ETH {num(s.eth_dominance, 1)}%" if s.eth_dominance is not None else ""
        lines.append(t(lang, "sent_dom", btc=num(s.btc_dominance, 1), eth=eth))
    if s.altseason is not None:
        lines.append(t(lang, "sent_alt", v=s.altseason))
    if s.missing:
        lines.append(t(lang, "sent_missing", items=", ".join(s.missing)))
    return "\n".join(lines) + footer(s.updated or s.fng_updated, lang=lang)


def render_compare(a: Coin, b: Coin, cur: list[str], lang: str = "id") -> str:
    def row(c: Coin) -> str:
        return (
            f"<b>{escape(c.symbol)}</b> #{c.rank}\n"
            f"  {t(lang, 'cmp_price')}: {_prices_line(c, cur)}\n"
            f"  {t(lang, 'chg_24h7d30d', d=pct(c.pct_24h), w=pct(c.pct_7d), m=pct(c.pct_30d))}\n"
            f"  Market cap: {compact_usd(c.market_cap_usd, lang)} | {t(lang, 'vol_24h')}: {compact_usd(c.volume_24h_usd, lang)}"
        )

    notes = []
    for key, x, y in (("p_24h", a.pct_24h, b.pct_24h), ("p_7d", a.pct_7d, b.pct_7d), ("p_30d", a.pct_30d, b.pct_30d)):
        if x is not None and y is not None and x != y:
            notes.append(f"{t(lang, key)}: {t(lang, 'cmp_stronger', sym=(a if x > y else b).symbol)}")
    out = f"<b>⚖️ {escape(a.symbol)} vs {escape(b.symbol)}</b>\n{row(a)}\n{row(b)}"
    if notes:
        out += f"\n<b>{t(lang, 'cmp_perf')}:</b> " + " • ".join(notes)
    return out + footer(_latest([a, b]), lang=lang)


def _amt(v: float, cur: str) -> str:
    if cur in ("IDR", "USD"):
        return money(v, cur)
    return f"{num(v, 8).rstrip('0').rstrip(',')} {cur}"


def render_conversion(c: Conversion, lang: str = "id") -> str:
    return f"💱 {_amt(c.amount, c.src)} ≈ <b>{_amt(c.value, c.dst)}</b>" + footer(c.updated, lang=lang)


def render_top_like(title: str, coins: list[Coin], cur: list[str], lang: str = "id") -> str:
    lines = [f"<b>{title}</b>"]
    for c in coins:
        lines.append(f"<b>{escape(c.symbol)}</b> {_prices_line(c, cur)} ({pct(c.pct_24h, False)} {t(lang, 'label_24h')})")
    return "\n".join(lines) + footer(_latest(coins), lang=lang)


def render_explain(e: Explanation, lang: str = "id") -> str:
    """Rule-based, data-only explanation. Every sentence is a comparison of numbers CMC returned."""
    arrow = t(lang, "why_up" if e.change_pct > 0 else "why_down")
    L = [
        f"<b>{t(lang, 'why_title', sym=escape(e.symbol), arrow=arrow)}</b>",
        t(lang, "why_range", a=usd(e.start_price), b=usd(e.end_price), pct=pct(e.change_pct),
          t0=wib(e.start_ts, lang), t1=wib(e.end_ts, lang)),
        t(lang, "why_hl", hi=usd(e.high[1]), hi_t=wib_hm(e.high[0], lang), lo=usd(e.low[1]), lo_t=wib_hm(e.low[0], lang)),
        t(lang, "why_big", pct=pct(e.big_hour[1]), when=wib(e.big_hour[0], lang)),
        "",
    ]
    if e.btc_change_pct is not None:
        gap = e.change_pct - e.btc_change_pct
        if abs(gap) < 1.5:
            rel = t(lang, "why_btc_similar", pct=pct(e.btc_change_pct))
        elif gap > 0:
            rel = t(lang, "why_btc_stronger", pct=pct(e.btc_change_pct), gap=num(gap, 1))
        else:
            rel = t(lang, "why_btc_weaker", pct=pct(e.btc_change_pct), gap=num(abs(gap), 1))
        L.append(t(lang, "why_vs_btc", rel=rel))
    else:
        L.append(t(lang, "why_btc_self"))
    if e.market_cap_change_pct is not None:
        L.append(t(lang, "why_mcap", pct=pct(e.market_cap_change_pct)))
    if e.volume_change_pct is not None:
        word = t(lang, "why_vol_up" if e.volume_change_pct > 0 else "why_vol_down")
        L.append(t(lang, "why_vol", word=word, n=num(abs(e.volume_change_pct), 1)))
    if e.pct_7d is not None and e.pct_30d is not None:
        L.append(t(lang, "why_ctx", w=pct(e.pct_7d), m=pct(e.pct_30d)))
    L.append("\n" + t(lang, "why_disclaimer"))
    return "\n".join(L) + footer(e.end_ts, lang=lang)


def render_unavailable(feature: str, lang: str = "id") -> str:
    if feature == "trending":
        return t(lang, "unavailable_trending")
    return t(lang, "unavailable_generic")


_LEVEL_ICON = {"g": "🟢", "y": "🟡", "r": "🔴"}


def short_addr(a: str) -> str:
    return f"{a[:6]}…{a[-4:]}" if len(a) > 14 else a


def _cand_line(c: Candidate, lang: str) -> str:
    liq = compact_usd(c.liquidity_usd, lang) if c.liquidity_usd else "n/a"
    return t(lang, "tok_cand", name=escape(c.name), sym=escape(c.symbol), chain=escape(c.chain),
             addr=short_addr(c.address), liq=liq)


def render_token(r: TokenReport, now_ms: int | None = None, lang: str = "id") -> str:
    c = r.chosen
    if not c:
        return t(lang, "tok_not_found", q=escape(r.query)) + footer(lang=lang)
    L = [f"<b>{t(lang, 'tok_title', name=escape(c.name), sym=escape(c.symbol))}</b> — {escape(c.chain)}"]
    addr = f'<a href="{escape(r.explorer_url)}">{short_addr(c.address)}</a>' if r.explorer_url else short_addr(c.address)
    L.append(t(lang, "tok_contract", addr=addr))
    lvl = (r.security_level or "").lower()
    if "security" in r.unavailable or not lvl:
        L.append(t(lang, "tok_scan_none"))
    else:
        head = {"safe": "✅ safe", "unknown": "❓ unknown"}.get(lvl, f"⚠️ {escape(lvl)}")
        src = t(lang, "tok_src", src=escape(r.scanner_source)) if r.scanner_source else ""
        L.append(t(lang, "tok_level", head=head, src=src))
        if r.buy_tax is not None or r.sell_tax is not None:
            L.append(t(lang, "tok_tax", buy=escape(str(r.buy_tax)), sell=escape(str(r.sell_tax))))
        for k, v in r.display.items():
            label = display_label(k, lang)
            if label:
                L.append(f"{label}: {status_label(v, lang) if isinstance(v, str) else escape(str(v))}")
        if r.flagged_by_vendor or r.reported:
            L.append(t(lang, "tok_flagged"))
        if r.findings:
            L.append(f"<b>{t(lang, 'tok_findings', n=len(r.findings), total=r.checks_total)}</b>")
            for f in sorted(r.findings, key=lambda f: {"r": 0}.get(f.level, 1)):
                L.append(f"{_LEVEL_ICON.get(f.level, '🟠')} {escape(risk_label(f.risk_code, f.code, lang))}")
        else:
            L.append(t(lang, "tok_no_findings", total=r.checks_total))
    liq = compact_usd(c.liquidity_usd, lang) if c.liquidity_usd else "n/a"
    L.append(t(lang, "tok_liq", liq=liq, mc=compact_usd(c.market_cap_usd, lang) if c.market_cap_usd else "n/a"))
    if r.published_ms:
        import time as _t
        from datetime import datetime, timezone

        now = now_ms if now_ms is not None else int(_t.time() * 1000)
        days = max(0, (now - r.published_ms) // 86_400_000)
        age = t(lang, "tok_age_ymd", y=days // 365, mo=days % 365 // 30) if days >= 365 else t(lang, "tok_age_d", d=days)
        L.append(t(lang, "tok_age", age=age, when=wib(datetime.fromtimestamp(r.published_ms / 1000, timezone.utc).isoformat(), lang).rsplit(" ", 2)[0]))
    if r.renounced is True:
        L.append(t(lang, "tok_renounced"))
    elif r.renounced is False:
        L.append(t(lang, "tok_owned", owner=short_addr(r.owner or "")))
    if r.cex_listings:
        shown = ", ".join(escape(x) for x in r.cex_listings[:3])
        more = t(lang, "tok_more", n=len(r.cex_listings) - 3) if len(r.cex_listings) > 3 else ""
        L.append(t(lang, "tok_cex", names=shown, more=more))
    if r.same_addr_chains:
        L.append(t(lang, "tok_same_addr", chains=", ".join(escape(x) for x in r.same_addr_chains)))
    elif r.same_symbol_total > 1:
        L.append(t(lang, "tok_same_sym", n=r.same_symbol_total, sym=escape(c.symbol)))
    if r.others:
        L.append(f"<b>{t(lang, 'tok_others')}</b>")
        L += [_cand_line(o, lang) for o in r.others]
    L.append("\n" + t(lang, "tok_nfa"))
    return "\n".join(L) + footer(lang=lang)


def receipt_line(calls: list[dict], lang: str = "id") -> str:
    """One-line proof of where the numbers came from: endpoints hit, credits spent (or 'cache')."""
    if not calls:
        return t(lang, "receipt_cache")
    paths = []
    for c in calls:
        short = c["path"].split("/", 2)[2] if c["path"].count("/") >= 2 else c["path"]
        if short not in paths:
            paths.append(short)
    credits = [c.get("credit_count") for c in calls if c.get("credit_count") is not None]
    cost = t(lang, "receipt_credits", n=sum(int(x) for x in credits)) if credits else ""
    return t(lang, "receipt_line", paths=escape(", ".join(paths)), cost=cost)


def curl_line(c: dict) -> str:
    """Re-runnable curl for a logged call. The key is always the placeholder $CMC_API_KEY."""
    from urllib.parse import urlencode

    qs = urlencode({k: v for k, v in (c.get("params") or {}).items()})
    base = "https://pro-api.coinmarketcap.com" + ("/public-api" if c.get("mode") == "keyless" else "")
    hdr = "" if c.get("mode") == "keyless" else " -H 'X-CMC_PRO_API_KEY: $CMC_API_KEY'"
    return f"curl -s '{base}{c['path']}{'?' + qs if qs else ''}'{hdr}"


def receipt_detail(calls: list[dict], lang: str = "id") -> str:
    if not calls:
        return t(lang, "receipt_empty")
    lines = [f"<b>{t(lang, 'receipt_title')}</b>"]
    for i, c in enumerate(calls, 1):
        proof = t(lang, "receipt_proof", ts=escape(str(c["server_time"])), sha=escape(c["sha256"][:12])) if c.get("sha256") else ""
        lines.append(t(lang, "receipt_item", i=i, http=c.get("http_status", 200),
                       credits=c.get("credit_count", "n/a"), proof=proof, curl=escape(curl_line(c))))
    lines.append(t(lang, "receipt_hint"))
    return "\n".join(lines)


def render_brief(sent: Sentiment, btc_eth: list[Coin], movers: list[Coin], cur: list[str], source: str, lang: str = "id") -> str:
    lines = [f"<b>{t(lang, 'brief_title')}</b>"]
    for c in btc_eth:
        lines.append(f"<b>{escape(c.symbol)}</b> {_prices_line(c, cur)} ({pct(c.pct_24h)} {t(lang, 'label_24h')})")
    if sent.fng_value is not None:
        lines.append(f"Fear &amp; Greed: <b>{sent.fng_value}/100</b> — {escape(fng_label(sent.fng_label, lang))}")
    if sent.btc_dominance is not None:
        lines.append(t(lang, "brief_dom", btc=num(sent.btc_dominance, 1), mcap=compact_usd(sent.total_mcap_usd, lang)))
    if movers:
        lines.append(f"<b>{t(lang, 'brief_movers')}</b> " + ", ".join(f"{escape(c.symbol)} {pct(c.pct_24h, False)}" for c in movers[:3]))
        if source == "listings-fallback":
            lines.append(t(lang, "brief_filter"))
    lines.append(t(lang, "brief_cta"))
    return "\n".join(lines) + footer(sent.updated or sent.fng_updated, lang=lang)


# Backward-compatible Indonesian help text.
HELP = help_text("id")

__all__ = [
    "DISCLAIMER", "HELP", "curl_line", "disclaimer", "footer", "help_text", "receipt_detail",
    "receipt_line", "render_brief", "render_compare", "render_conversion", "render_explain",
    "render_movers", "render_price", "render_sentiment", "render_token", "render_top",
    "render_top_like", "render_trending", "render_unavailable", "short_addr",
]
