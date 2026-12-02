"""Rule-based intent parser (Indonesian + English). Works with no LLM at all.

``parse(text)`` returns an :class:`Intent`. Slash commands are parsed exactly; free text uses
keyword rules. If the rules return ``unknown`` the router may ask an LLM (see llm.py).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

INTENTS = {
    "price", "top", "movers_up", "movers_down", "trending", "sentiment", "compare", "convert",
    "watch_add", "watch_list", "watch_remove", "alert_add", "alert_list", "alert_remove", "token_check", "explain", "brief", "subscribe", "unsubscribe", "receipt", "set_lang", "help", "unknown",
}


@dataclass
class Intent:
    name: str
    symbols: list[str] = field(default_factory=list)
    params: dict[str, Any] = field(default_factory=dict)
    source: str = "rules"  # 'rules' | 'command' | 'llm'


# Common names/tickers Indonesian users type. Anything else is only treated as a ticker when it is
# $-prefixed, ALL-CAPS in the original text, or follows a trigger word such as "harga".
ALIASES: dict[str, str] = {
    "btc": "BTC", "bitcoin": "BTC", "eth": "ETH", "ethereum": "ETH", "ether": "ETH", "sol": "SOL", "solana": "SOL",
    "bnb": "BNB", "xrp": "XRP", "ripple": "XRP", "doge": "DOGE", "dogecoin": "DOGE", "ada": "ADA", "cardano": "ADA",
    "usdt": "USDT", "tether": "USDT", "usdc": "USDC", "trx": "TRX", "tron": "TRX", "ton": "TON", "toncoin": "TON",
    "avax": "AVAX", "avalanche": "AVAX", "link": "LINK", "chainlink": "LINK", "dot": "DOT", "polkadot": "DOT",
    "pol": "POL", "matic": "POL", "shib": "SHIB", "ltc": "LTC", "litecoin": "LTC", "bch": "BCH", "sui": "SUI",
    "pepe": "PEPE", "hype": "HYPE", "near": "NEAR", "apt": "APT", "arb": "ARB", "op": "OP", "inj": "INJ",
    "atom": "ATOM", "xlm": "XLM", "etc": "ETC", "fil": "FIL", "uni": "UNI", "aave": "AAVE", "wld": "WLD",
    "trump": "TRUMP", "zec": "ZEC", "xmr": "XMR", "bonk": "BONK", "floki": "FLOKI",
}

# Words that must never be mistaken for tickers when we do the "after harga/vs" lookup.
STOPWORDS = {
    "apa", "yang", "lagi", "hari", "ini", "itu", "dan", "atau", "sama", "dengan", "berapa", "harga", "price",
    "sekarang", "saat", "nih", "dong", "ya", "kah", "coin", "koin", "kripto", "crypto", "pasar", "market",
    "top", "naik", "turun", "vs", "versus", "bandingkan", "banding", "compare", "mana", "lebih", "bagus",
    "the", "of", "is", "what", "how", "much", "to", "in", "rupiah", "idr", "usd", "dolar", "ke", "jadi",
    "dapat", "dapet", "beli", "jual", "watch", "alert", "di", "atas", "bawah", "kalau", "kabari", "tolong",
    "gimana", "gmn", "bagaimana", "sentimen", "trending", "cap", "besar", "teratas", "kemarin", "minggu",
    "moving", "movers", "today", "did", "does", "are", "was", "were", "why", "safe", "check", "brief",
    "please", "tell", "me", "about", "current", "now", "latest", "biggest", "gainer", "loser", "drop",
    "fell", "fall", "down", "up", "going", "coins", "token", "tokens", "a", "an", "for", "from", "my",
    "your", "its", "be", "been", "being", "can", "could", "would", "should", "just", "still",
}

NUM = r"\d[\d.,]*"
UNIT_MULT = {"k": 1e3, "rb": 1e3, "ribu": 1e3, "jt": 1e6, "juta": 1e6, "m": 1e9, "miliar": 1e9, "milyar": 1e9, "t": 1e12, "triliun": 1e12}


def parse_number(tok: str) -> float | None:
    """Parse '1.000.000', '0,5', '0.5', '1,250.75', '1.250,75' (Indonesian or English separators)."""
    tok = tok.strip().rstrip(".,")
    if not tok or not tok[0].isdigit():
        return None
    has_dot, has_comma = "." in tok, "," in tok
    try:
        if has_dot and has_comma:
            dec = "." if tok.rfind(".") > tok.rfind(",") else ","
            thou = "," if dec == "." else "."
            return float(tok.replace(thou, "").replace(dec, "."))
        if has_dot or has_comma:
            sep = "." if has_dot else ","
            parts = tok.split(sep)
            if len(parts) > 2 or (len(parts[-1]) == 3 and 1 <= len(parts[0]) <= 3 and parts[0] != "0"):
                return float("".join(parts))  # thousands separators
            return float(parts[0] + "." + parts[1])
        return float(tok)
    except ValueError:
        return None


_AMOUNT_RE = re.compile(rf"(?P<rp>rp\.?\s*)?(?P<n>{NUM})\s*(?P<u>triliun|miliar|milyar|juta|ribu|rb|jt|k|m|t)?(?![a-z0-9])", re.I)


def find_amount(text: str) -> tuple[float, tuple[int, int], bool] | None:
    """Return (value, (start, end), had_rp_prefix) for the first amount like '500rb', 'Rp1.000.000', '0,5'."""
    for m in _AMOUNT_RE.finditer(text):
        n = parse_number(m.group("n"))
        if n is None:
            continue
        u = (m.group("u") or "").lower()
        # 'm'/'t'/'k' directly followed by letters would be a word; regex lookahead already guards that
        return n * UNIT_MULT.get(u, 1.0), m.span(), bool(m.group("rp"))
    return None


def _symbols_in(text: str) -> list[str]:
    out: list[str] = []

    def add(s: str) -> None:
        if s not in out:
            out.append(s)

    for m in re.finditer(r"\$([A-Za-z][A-Za-z0-9]{1,9})\b", text):
        add(m.group(1).upper())
    for m in re.finditer(r"\b[A-Za-z][A-Za-z0-9]*\b", text):
        w = m.group(0)
        lw = w.lower()
        if lw in ALIASES:
            add(ALIASES[lw])
        elif w.isupper() and 2 <= len(w) <= 6 and lw not in STOPWORDS and w not in {"IDR", "USD", "NFA", "DYOR"}:
            add(w)
    # tickers right after trigger words, e.g. "harga pengu", "bandingkan abc dan xyz"
    for m in re.finditer(r"\b(?:harga|price|cek|bandingkan|compare|watch|pantau|unwatch|kenapa|knp|mengapa|why)\s+((?:[a-z0-9]{2,10}(?:\s*(?:,|dan|and|vs|sama)\s*)?)+)", text.lower()):
        for w in re.findall(r"[a-z0-9]{2,10}", m.group(1)):
            if w not in STOPWORDS and w not in {"dan", "and"} and not w.isdigit():
                add(ALIASES.get(w, w.upper()))
    return out


def _cur_word(text: str) -> str | None:
    t = text.lower()
    if re.search(r"\b(rupiah|idr|rp)\b|rp\s*\d", t):
        return "IDR"
    if re.search(r"\b(usd|dolar|dollar)\b|\$\s*\d", t):
        return "USD"
    return None


def parse_command(text: str) -> Intent | None:
    m = re.match(r"^/(\w+)(?:@\w+)?\s*(.*)$", text.strip(), re.S)
    if not m:
        return None
    cmd, rest = m.group(1).lower(), m.group(2).strip()
    syms = _symbols_in_args(rest)
    if cmd in ("start", "help", "bantuan", "menu"):
        return Intent("help", source="command")
    if cmd in ("lang", "bahasa", "language"):
        return _parse_lang(rest)
    if cmd in ("cek", "check", "scan", "token"):
        return _parse_token(rest) or Intent("unknown", params={"hint": "cek"}, source="command")
    if cmd in ("kenapa", "why", "knp"):
        return Intent("explain", syms[:1], source="command") if syms else Intent("unknown", params={"hint": "kenapa"}, source="command")
    if cmd in ("brief", "pagi", "ringkasan"):
        return Intent("brief", source="command")
    if cmd in ("langganan", "subscribe"):
        return Intent("subscribe", source="command")
    if cmd in ("berhenti", "unsubscribe", "stop"):
        return Intent("unsubscribe", source="command")
    if cmd in ("sumber", "struk", "receipt", "source"):
        return Intent("receipt", source="command")
    if cmd in ("harga", "price", "p"):
        return Intent("price", syms, source="command") if syms else Intent("unknown", params={"hint": "harga"}, source="command")
    if cmd == "top":
        n = re.search(r"\d+", rest)
        return Intent("top", params={"limit": int(n.group()) if n else 10}, source="command")
    if cmd in ("naik", "gainers", "gainer"):
        return Intent("movers_up", params={"limit": 5}, source="command")
    if cmd in ("turun", "losers", "loser"):
        return Intent("movers_down", params={"limit": 5}, source="command")
    if cmd == "trending":
        return Intent("trending", params={"limit": 5}, source="command")
    if cmd in ("sentimen", "sentiment", "fng"):
        return Intent("sentiment", source="command")
    if cmd in ("bandingkan", "compare", "vs"):
        return Intent("compare", syms, source="command") if len(syms) >= 2 else Intent("unknown", params={"hint": "bandingkan"}, source="command")
    if cmd in ("konversi", "convert"):
        return _parse_convert(rest, force=True) or Intent("unknown", params={"hint": "konversi"}, source="command")
    if cmd == "watch":
        return Intent("watch_add", syms, source="command") if syms else Intent("unknown", params={"hint": "watch"}, source="command")
    if cmd == "unwatch":
        return Intent("watch_remove", syms, source="command") if syms else Intent("unknown", params={"hint": "unwatch"}, source="command")
    if cmd == "watchlist":
        return Intent("watch_list", source="command")
    if cmd == "alert":
        return _parse_alert(rest) or Intent("unknown", params={"hint": "alert"}, source="command")
    if cmd == "alerts":
        return Intent("alert_list", source="command")
    if cmd in ("hapusalert", "delalert"):
        n = re.search(r"\d+", rest)
        return Intent("alert_remove", params={"id": int(n.group())}, source="command") if n else Intent("unknown", params={"hint": "hapusalert"}, source="command")
    return Intent("unknown", source="command")



def _parse_lang(rest: str) -> Intent:
    r = (rest or "").strip().lower()
    if r in ("en", "eng", "english", "inggris"):
        return Intent("set_lang", params={"lang": "en"}, source="command")
    if r in ("id", "in", "indonesia", "indonesian", "indo", "bahasa"):
        return Intent("set_lang", params={"lang": "id"}, source="command")
    if r in ("auto", "detect", "otomatis", "default"):
        return Intent("set_lang", params={"lang": "auto"}, source="command")
    return Intent("set_lang", params={}, source="command")


_TOKEN_CHAIN_WORDS = set()  # filled after CHAIN_ALIASES import below


def _parse_token(text: str) -> Intent | None:
    """'/cek PEPE', '/cek 0x69.. bsc', 'aman nggak token pepe sol' -> token_check(query, chain)."""
    from .tokens import CHAIN_ALIASES, is_address

    toks = [t.strip("?!.,") for t in text.split() if t.strip("?!.,")]
    chain = next((t.lower() for t in toks if t.lower() in CHAIN_ALIASES and t.lower() not in ("op", "trx")), None)
    addr = next((t for t in toks if is_address(t)), None)
    if addr:
        return Intent("token_check", params={"query": addr, "chain": chain})
    skip = {"cek", "token", "kontrak", "coin", "koin", "aman", "nggak", "gak", "ga", "nggk", "apakah", "apa", "itu", "ini", "scam", "rugpull",
            "rug", "pull", "honeypot", "atau", "bahaya", "terpercaya", "legit", "di", "pada", "chain", "dong", "ya", "tolong", "check", "is", "safe",
            "this", "the", "a", "an", "to", "buy", "please", "scan", "contract", "address"}
    words = [t for t in toks if t.lower() not in skip and t.lower() != chain and not t.isdigit()]
    return Intent("token_check", params={"query": words[0].lstrip("$"), "chain": chain}) if words else None


def _symbols_in_args(rest: str) -> list[str]:
    """Command arguments: every alphanumeric token is a ticker/name (no stopword guessing needed)."""
    out: list[str] = []
    for w in re.findall(r"\$?([A-Za-z][A-Za-z0-9]{1,9})", rest):
        s = ALIASES.get(w.lower(), w.upper())
        if w.lower() in {"dan", "and", "vs", "idr", "usd"}:
            continue
        if s not in out:
            out.append(s)
    return out


def _parse_alert(rest: str) -> Intent | None:
    m = re.search(r"\$?([A-Za-z][A-Za-z0-9]{1,9})\s*(>=?|<=?|above|below|di\s*atas|di\s*bawah|naik\s*ke|turun\s*ke|tembus)\s*(.+)$", rest, re.I)
    if not m:
        return None
    sym = ALIASES.get(m.group(1).lower(), m.group(1).upper())
    op = m.group(2).lower().replace(" ", "")
    direction = "above" if op in (">", ">=", "above", "diatas", "naikke", "tembus") else "below"
    tail = m.group(3)
    amt = find_amount(tail)
    if not amt:
        return None
    cur = _cur_word(tail) or "IDR"
    return Intent("alert_add", [sym], {"direction": direction, "price": amt[0], "currency": cur})


def _parse_convert(text: str, force: bool = False) -> Intent | None:
    """'0,5 BTC berapa rupiah' (coin -> fiat) or '500rb dapat berapa SOL' / 'Rp1.000.000 jadi BTC' (fiat -> coin)."""
    amt = find_amount(text)
    if not amt:
        return None
    value, (s, e), had_rp = amt
    syms = [x for x in _symbols_in(text) if x not in ("IDR", "USD")]
    after = text[e:].lower().strip()
    fiat_after = re.match(r"(rupiah|idr|rp)\b", after) or re.match(r"(usd|dolar|dollar)\b", after)
    unit_idr = bool(re.search(r"(rb|ribu|jt|juta|miliar|milyar)$", text[s:e], re.I))  # 500rb, 1 juta => rupiah
    if had_rp or unit_idr or fiat_after:
        src = "USD" if (fiat_after and re.match(r"(usd|dolar|dollar)", after)) else "IDR"
        dst = syms[0] if syms else ("USD" if src == "IDR" else "IDR")
        return Intent("convert", syms[:1], {"amount": value, "src": src, "dst": dst})
    if syms:
        dst = "USD" if _cur_word(text) == "USD" else "IDR"
        return Intent("convert", syms[:1], {"amount": value, "src": syms[0], "dst": dst})
    return None


_RE = {
    "compare": re.compile(r"\b(bandingkan|banding|compare|vs|versus|lawan|bagusan|lebih bagus)\b", re.I),
    "sentiment": re.compile(r"sentimen|sentiment|fear|greed|serakah|ketakutan|\bmood\b|suasana pasar|kondisi pasar|pasar (lagi )?(gimana|bagaimana|apa kabar)|gimana (kondisi )?pasar|dominasi|dominance|altcoin season", re.I),
    "trending": re.compile(r"trending|\btren\b|viral|lagi hot|ramai dicari|rame dicari|populer|banyak dicari", re.I),
    "up": re.compile(r"\bnaik\b|pump|gainer|melonjak|meroket|terbang|\bmoon|hijau|top gain|lagi kenceng|naik paling|up the most|rising|what(?:['’]s| is|s)? moving|movers|biggest gains|top movers|who(?:['’]s| is)? up|which coins? (?:are )?(?:up|gaining)|going up", re.I),
    "down": re.compile(r"\bturun\b|dump|loser|anjlok|merah|\bjatuh|crash|nyungsep|top loss|falling|drop|what(?:['’]s| is|s)? (?:falling|dropping|down)|biggest (?:losses|drops)|top losers|which coins? (?:are )?(?:down|falling)", re.I),
    "top": re.compile(r"\btop\s*\d*|market ?cap|peringkat|ranking|rangking|teratas|\d+\s*besar|terbesar", re.I),
    "watchlist": re.compile(r"watchlist|daftar pantau|pantauan", re.I),
    "alert": re.compile(r"\b(alert|kabari|ingatkan|notif|notifikasi|kasih tau|kasih tahu|beritahu)\b", re.I),
    "token": re.compile(r"\b(cek|check|scan)\b.*\b(token|kontrak|contract)\b|\b(aman|legit|scam|rug ?pull|honeypot|bahaya|terpercaya)\b|\bis\s+\$?[A-Za-z0-9]{2,10}\s+safe\b|safe to buy|\bcek kontrak|0x[0-9a-fA-F]{40}", re.I),
    "why": re.compile(r"\b(kenapa|knp|mengapa|why|penyebab|gara-?gara)\b", re.I),
    "help": re.compile(r"^(start|help|bantuan|menu|halo|hai|hi|hello|hey|p)\b|apa yang bisa|bisa apa|cara pakai|fitur|what can you do|how (do I|to) use", re.I),
    "price": re.compile(r"harga|price|berapa|kurs|\bnilai\b|cek ", re.I),
}


def parse(text: str) -> Intent:
    text = (text or "").strip()
    if not text:
        return Intent("unknown")
    cmd = parse_command(text)
    if cmd:
        return cmd
    if _RE["token"].search(text):
        ti = _parse_token(text)
        if ti:
            return ti
    syms = _symbols_in(text)
    coin_syms = [s for s in syms if s not in ("IDR", "USD")]
    if _RE["why"].search(text) and coin_syms:
        return Intent("explain", coin_syms[:1])
    if _RE["compare"].search(text) and len(coin_syms) >= 2:
        return Intent("compare", coin_syms[:2])
    if _RE["alert"].search(text) and coin_syms:
        al = _parse_alert(" ".join(["", text]))
        if al:
            return al
    conv = _parse_convert(text)
    if conv and (re.search(r"berapa|jadi|ke\b|dapat|dapet|konversi|convert|setara|=|nilai|sama dengan|equal|worth|\bin\b", text, re.I) or conv.params["src"] in ("IDR",)):
        return conv
    if re.search(r"pasar pagi|ringkasan (pagi|hari ini|pasar)|morning brief|brief hari ini|daily brief|morning (market )?update", text, re.I):
        return Intent("brief")
    if _RE["watchlist"].search(text):
        return Intent("watch_list")
    if _RE["sentiment"].search(text):
        return Intent("sentiment")
    if _RE["trending"].search(text):
        return Intent("trending", params={"limit": 5})
    if not coin_syms:
        if _RE["up"].search(text):
            return Intent("movers_up", params={"limit": 5})
        if _RE["down"].search(text):
            return Intent("movers_down", params={"limit": 5})
        if _RE["top"].search(text):
            n = re.search(r"(\d+)", text)
            return Intent("top", params={"limit": min(int(n.group(1)), 50) if n else 10})
    if coin_syms:
        return Intent("price", coin_syms[:5])
    if _RE["help"].search(text):
        return Intent("help")
    return Intent("unknown")
