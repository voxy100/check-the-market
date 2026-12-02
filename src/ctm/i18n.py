"""Bilingual strings (Indonesian + English) and per-user language detection.

Pinned language lives in SQLite (`/lang` or `/bahasa`). If the user has not pinned one,
we look at the current message and (on Telegram) `from.language_code`, then fall back to
Indonesian. Number format stays Indonesian-locale in both languages (Rp1.094.270.462).
"""
from __future__ import annotations

import re

LANGS = ("id", "en")
DEFAULT_LANG = "id"

# Command names that strongly imply a language (shared commands like /top are ignored).
_ID_CMDS = {
    "harga", "kenapa", "knp", "cek", "sumber", "struk", "langganan", "berhenti", "bantuan",
    "sentimen", "bandingkan", "konversi", "naik", "turun", "hapusalert", "pagi", "ringkasan", "bahasa",
}
_EN_CMDS = {
    "price", "why", "check", "source", "subscribe", "unsubscribe", "help", "sentiment", "compare",
    "convert", "gainers", "gainer", "losers", "loser", "delalert", "language",
}

# Distinctive function words; shared terms (top, trending, market, bitcoin…) are omitted.
_ID_WORDS = {
    "yang", "lagi", "nggak", "gak", "ga", "berapa", "harga", "kenapa", "knp", "mengapa", "gimana",
    "bagaimana", "koin", "kripto", "rupiah", "bandingkan", "langganan", "berhenti", "sumber",
    "dong", "nih", "apakah", "belum", "sudah", "untuk", "dari", "aku", "kamu", "saya", "kita",
    "ini", "itu", "tidak", "bisa", "coba", "ketemu", "pagi", "ringkasan", "tolong", "kabari",
    "naik", "turun", "sentimen", "bantuan", "aman", "nggk", "paling", "hari", "jam", "buat",
    "jadi", "dapat", "dapet", "sama", "dengan", "atau", "ada", "mau", "lihat",
}
_EN_WORDS = {
    "what", "what's", "whats", "which", "how", "much", "many", "why", "the", "is", "are", "was",
    "were", "does", "did", "do", "today", "moving", "movers", "please", "current", "falling",
    "rising", "worth", "this", "that", "not", "don't", "dont", "safe", "source", "subscribe",
    "unsubscribe", "help", "price", "compare", "versus", "against", "brief", "morning", "dropped",
    "drop", "fell", "gainers", "losers", "sentiment", "check", "convert", "latest", "biggest",
}


def normalize(lang: str | None) -> str:
    return lang if lang in LANGS else DEFAULT_LANG


def from_telegram_code(code: str | None) -> str | None:
    """Map Telegram's language_code (en, en-US, id, in) to id/en; anything else is unknown."""
    if not code:
        return None
    c = code.replace("_", "-").lower().split("-")[0]
    if c == "en":
        return "en"
    if c in ("id", "in"):  # 'in' is the old ISO 639-1 code for Indonesian
        return "id"
    return None


def detect_text_lang(text: str) -> str | None:
    """Return 'id' or 'en' when the message clearly leans one way, else None."""
    raw = (text or "").strip()
    if not raw:
        return None
    m = re.match(r"^/(\w+)", raw)
    if m:
        cmd = m.group(1).lower()
        if cmd in _ID_CMDS:
            return "id"
        if cmd in _EN_CMDS:
            return "en"
        raw = raw[m.end():]  # shared commands (/brief, /top, /lang) do not imply a language
    words = set(re.findall(r"[a-zA-Z']+", raw.lower()))
    id_n = len(words & _ID_WORDS)
    en_n = len(words & _EN_WORDS)
    if id_n > en_n and id_n >= 1:
        return "id"
    if en_n > id_n and en_n >= 1:
        return "en"
    return None


def resolve_lang(stored: str | None, telegram_code: str | None, text: str) -> str:
    """Pinned setting wins; otherwise message language, then Telegram language_code, then Indonesian."""
    if stored in LANGS:
        return stored
    return detect_text_lang(text) or from_telegram_code(telegram_code) or DEFAULT_LANG


def t(lang: str, key: str, **kw: object) -> str:
    lang = normalize(lang)
    s = STR[key][lang]
    return s.format(**kw) if kw else s


# --- string catalog (HTML allowed; callers escape user-supplied values before interpolating) ---
STR: dict[str, dict[str, str]] = {
    "disclaimer": {
        "id": "⚠️ NFA/DYOR. Bukan saran investasi.",
        "en": "⚠️ NFA/DYOR. Not financial advice.",
    },
    "data_line": {
        "id": "Data: CoinMarketCap • {when}",
        "en": "Data: CoinMarketCap • {when}",
    },
    "data_line_plain": {
        "id": "Data: CoinMarketCap",
        "en": "Data: CoinMarketCap",
    },
    "demo_banner": {
        "id": "🧪 <b>DEMO</b>: data rekaman (fixture), bukan harga live.\n\n",
        "en": "🧪 <b>DEMO</b>: recorded fixture data, not a live price.\n\n",
    },
    "pct_note": {
        "id": "\n<i>% perubahan dihitung dalam USD</i>",
        "en": "\n<i>% changes are calculated in USD</i>",
    },
    "lookalike": {
        "id": "ℹ️ Ada {n} token lain bersimbol {sym} di CMC (bisa jadi tiruan). Ini yang asli: peringkat #{rank}.",
        "en": "ℹ️ CMC lists {n} other tokens with the symbol {sym} (they may be lookalikes). This is the real one: rank #{rank}.",
    },
    "missing_inline": {
        "id": "Nggak ketemu di CMC: {syms}",
        "en": "Not found on CMC: {syms}",
    },
    "top_title": {"id": "🏆 Top {n} market cap", "en": "🏆 Top {n} by market cap"},
    "movers_up": {"id": "🚀 Lagi naik paling kenceng (24 jam)", "en": "🚀 Biggest gainers (24 hours)"},
    "movers_down": {"id": "📉 Lagi turun paling dalam (24 jam)", "en": "📉 Biggest losers (24 hours)"},
    "movers_empty": {"id": "Belum ada data yang cocok saat ini.", "en": "No matching data right now."},
    "movers_warn": {
        "id": "Waspada pump &amp; dump, koin kecil bisa balik arah cepat.",
        "en": "Watch out for pump-and-dumps — small coins can reverse quickly.",
    },
    "movers_filter": {
        "id": "\n<i>Filter: market cap ≥ $50 juta & volume 24j ≥ $5 juta (koin receh disaring)</i>",
        "en": "\n<i>Filter: market cap ≥ $50 million & 24h volume ≥ $5 million (tiny coins excluded)</i>",
    },
    "trending_title": {
        "id": "🔥 Lagi trending di CoinMarketCap (24 jam)",
        "en": "🔥 Trending on CoinMarketCap (24 hours)",
    },
    "trending_note": {
        "id": "Trending = banyak dicari, bukan berarti bagus. Cek proyeknya dulu.",
        "en": "Trending means widely searched, not necessarily good. Check the project first.",
    },
    "unavailable_trending": {
        "id": "🔥 Fitur trending butuh paket CMC API Startup ke atas, dan key bot ini belum punya akses itu. Coba <b>/naik</b> buat lihat koin yang lagi bergerak.",
        "en": "🔥 Trending needs a CMC Startup plan or higher, and this bot's key doesn't have access yet. Try <b>/gainers</b> to see coins that are moving.",
    },
    "unavailable_generic": {
        "id": "Fitur ini belum tersedia di paket API saat ini.",
        "en": "This feature isn't available on the current API plan.",
    },
    "sent_title": {"id": "🧭 Sentimen pasar kripto", "en": "🧭 Crypto market sentiment"},
    "sent_vs_yday": {"id": "vs kemarin", "en": "vs yesterday"},
    "sent_mcap": {"id": "Total market cap: {val}{chg}", "en": "Total market cap: {val}{chg}"},
    "sent_vol": {"id": "Volume 24j: {val}", "en": "24h volume: {val}"},
    "sent_dom": {"id": "Dominasi BTC: {btc}%{eth}", "en": "BTC dominance: {btc}%{eth}"},
    "sent_alt": {"id": "Altcoin Season Index: {v}/100", "en": "Altcoin Season Index: {v}/100"},
    "sent_missing": {
        "id": "<i>(sebagian data lagi nggak tersedia: {items})</i>",
        "en": "<i>(some data is unavailable right now: {items})</i>",
    },
    "cmp_price": {"id": "Harga", "en": "Price"},
    "cmp_perf": {"id": "Performa", "en": "Performance"},
    "cmp_stronger": {"id": "{sym} lebih kuat", "en": "{sym} stronger"},
    "p_24h": {"id": "24 jam", "en": "24 hours"},
    "p_7d": {"id": "7 hari", "en": "7 days"},
    "p_30d": {"id": "30 hari", "en": "30 days"},
    "chg_1h24h7d": {
        "id": "1j {h} | 24j {d} | 7h {w}",
        "en": "1h {h} | 24h {d} | 7d {w}",
    },
    "chg_24h7d30d": {
        "id": "24j {d} | 7h {w} | 30h {m}",
        "en": "24h {d} | 7d {w} | 30d {m}",
    },
    "vol_24h": {"id": "Vol 24j", "en": "24h vol"},
    "label_24h": {"id": "24j", "en": "24h"},
    "why_up": {"id": "naik", "en": "go up"},
    "why_down": {"id": "turun", "en": "go down"},
    "why_title": {
        "id": "🔍 Kenapa {sym} {arrow}? (24 jam terakhir)",
        "en": "🔍 Why did {sym} {arrow}? (last 24 hours)",
    },
    "why_range": {"id": "{a} → {b} ({pct}) • {t0} s/d {t1}", "en": "{a} → {b} ({pct}) • {t0} to {t1}"},
    "why_hl": {
        "id": "Tertinggi {hi} ({hi_t}) • Terendah {lo} ({lo_t})",
        "en": "High {hi} ({hi_t}) • Low {lo} ({lo_t})",
    },
    "why_big": {
        "id": "Gerakan 1 jam terbesar: {pct} sampai {when}",
        "en": "Biggest 1-hour move: {pct} until {when}",
    },
    "why_btc_similar": {
        "id": "gerakannya <b>searah & mirip BTC</b> ({pct}), jadi lebih banyak ikut pasar",
        "en": "it moved <b>in line with BTC</b> ({pct}), so this looks more like a market move",
    },
    "why_btc_stronger": {
        "id": "<b>lebih kuat dari BTC</b> ({pct}), selisih {gap} poin",
        "en": "<b>stronger than BTC</b> ({pct}), a gap of {gap} points",
    },
    "why_btc_weaker": {
        "id": "<b>lebih lemah dari BTC</b> ({pct}), selisih {gap} poin",
        "en": "<b>weaker than BTC</b> ({pct}), a gap of {gap} points",
    },
    "why_vs_btc": {"id": "• Dibanding BTC: {rel}.", "en": "• Versus BTC: {rel}."},
    "why_btc_self": {
        "id": "• BTC adalah penggerak utama pasar, jadi gerakannya ikut menentukan arah altcoin.",
        "en": "• BTC is the market's main driver, so its move sets the direction for altcoins.",
    },
    "why_mcap": {
        "id": "• Total market cap kripto vs kemarin: {pct}.",
        "en": "• Total crypto market cap vs yesterday: {pct}.",
    },
    "why_vol": {
        "id": "• Volume 24j {word} {n}% dibanding 24 jam lalu.",
        "en": "• 24h volume {word} {n}% compared with 24 hours earlier.",
    },
    "why_vol_up": {"id": "naik", "en": "is up"},
    "why_vol_down": {"id": "turun", "en": "is down"},
    "why_ctx": {
        "id": "• Konteks lebih panjang: 7 hari {w}, 30 hari {m}.",
        "en": "• Longer context: 7 days {w}, 30 days {m}.",
    },
    "why_disclaimer": {
        "id": "Penyebab pasti (berita, listing, aksi whale) <b>nggak ada di data CMC</b>, jadi nggak aku tebak. Cek sumber resmi proyeknya.",
        "en": "The actual cause (news, a listing, whale activity) is <b>not in the CMC data</b>, so I won't guess. Check the project's official sources.",
    },
    "receipt_line": {"id": "\n<i>🧾 Sumber: CMC {paths}{cost}</i>", "en": "\n<i>🧾 Source: CMC {paths}{cost}</i>"},
    "receipt_credits": {"id": " • {n} kredit API", "en": " • {n} API credits"},
    "receipt_cache": {
        "id": "\n<i>🧾 Sumber: cache bot (data CMC ≤ beberapa menit)</i>",
        "en": "\n<i>🧾 Source: bot cache (CMC data ≤ a few minutes old)</i>",
    },
    "receipt_empty": {
        "id": "Jawaban terakhir dari cache bot — nggak ada request baru ke CMC.",
        "en": "The last answer came from the bot cache — no new request was made to CMC.",
    },
    "receipt_title": {
        "id": "🧾 Struk: request ke CoinMarketCap untuk jawaban terakhir",
        "en": "🧾 Receipt: CoinMarketCap requests for the last answer",
    },
    "receipt_item": {
        "id": "{i}. HTTP {http} • kredit {credits}{proof}\n   <code>{curl}</code>",
        "en": "{i}. HTTP {http} • credits {credits}{proof}\n   <code>{curl}</code>",
    },
    "receipt_proof": {
        "id": "\n   server CMC: {ts} • sha256 {sha}…",
        "en": "\n   CMC server: {ts} • sha256 {sha}…",
    },
    "receipt_hint": {
        "id": "Jalankan curl di atas dengan key kamu sendiri untuk cek angkanya.",
        "en": "Run the curl above with your own key to verify the numbers.",
    },
    "brief_title": {"id": "🌅 Pasar Pagi", "en": "🌅 Morning Brief"},
    "brief_dom": {
        "id": "Dominasi BTC: {btc}% | Total market cap {mcap}",
        "en": "BTC dominance: {btc}% | Total market cap {mcap}",
    },
    "brief_movers": {"id": "Paling naik 24j:", "en": "Top gainers 24h:"},
    "brief_filter": {
        "id": "<i>(market cap ≥ $50 juta, volume ≥ $5 juta)</i>",
        "en": "<i>(market cap ≥ $50 million, volume ≥ $5 million)</i>",
    },
    "brief_cta": {
        "id": "Ada token yang mau dibeli? Cek dulu: <b>/cek NAMA_ATAU_KONTRAK</b>",
        "en": "About to buy a token? Check it first: <b>/check NAME_OR_CONTRACT</b>",
    },
    "tok_not_found": {
        "id": "Nggak ketemu token <b>{q}</b> di data DEX CoinMarketCap. Coba tempel alamat kontraknya, atau tambah nama chain: <b>/cek PEPE sol</b>.",
        "en": "No token <b>{q}</b> in CoinMarketCap's DEX data. Try pasting the contract address, or add a chain name: <b>/check PEPE sol</b>.",
    },
    "tok_title": {"id": "🔎 Cek Token: {name} ({sym})", "en": "🔎 Token check: {name} ({sym})"},
    "tok_contract": {"id": "Kontrak: {addr}", "en": "Contract: {addr}"},
    "tok_scan_none": {
        "id": "Scanner keamanan: ❓ belum ada hasil untuk token ini",
        "en": "Security scanner: ❓ no result for this token yet",
    },
    "tok_level": {"id": "Level scanner CMC: <b>{head}</b>{src}", "en": "CMC scanner level: <b>{head}</b>{src}"},
    "tok_src": {"id": " (sumber: {src})", "en": " (source: {src})"},
    "tok_tax": {"id": "Pajak beli/jual: {buy}% / {sell}%", "en": "Buy/sell tax: {buy}% / {sell}%"},
    "tok_flagged": {
        "id": "🔴 Token ini ditandai/dilaporkan oleh vendor keamanan atau pengguna",
        "en": "🔴 This token has been flagged or reported by a security vendor or users",
    },
    "tok_findings": {
        "id": "Temuan ({n} dari {total} pengecekan):",
        "en": "Findings ({n} of {total} checks):",
    },
    "tok_no_findings": {
        "id": "Temuan: tidak ada dari {total} pengecekan",
        "en": "Findings: none out of {total} checks",
    },
    "tok_liq": {"id": "Likuiditas: {liq} | Market cap: {mc}", "en": "Liquidity: {liq} | Market cap: {mc}"},
    "tok_age": {"id": "Umur token: {age} (publish {when})", "en": "Token age: {age} (published {when})"},
    "tok_age_ymd": {"id": "{y} tahun {mo} bulan", "en": "{y} years {mo} months"},
    "tok_age_d": {"id": "{d} hari", "en": "{d} days"},
    "tok_renounced": {
        "id": "Kepemilikan kontrak: sudah dilepas (renounced)",
        "en": "Contract ownership: renounced",
    },
    "tok_owned": {
        "id": "Kepemilikan kontrak: masih ada pemilik ({owner})",
        "en": "Contract ownership: still has an owner ({owner})",
    },
    "tok_cex": {"id": "Listing di CEX: {names}{more}", "en": "CEX listings: {names}{more}"},
    "tok_more": {"id": " +{n} lagi", "en": " +{n} more"},
    "tok_same_addr": {
        "id": "\n⚠️ <b>Alamat yang sama juga muncul di chain lain: {chains}</b>. Itu token berbeda (bisa tiruan). Pastikan chain-nya benar sebelum beli.",
        "en": "\n⚠️ <b>The same address also appears on other chains: {chains}</b>. Those are different tokens (and may be fakes). Check the chain before buying.",
    },
    "tok_same_sym": {
        "id": "\n⚠️ <b>Ada {n} token bersimbol {sym}</b> di hasil pencarian (beda chain/kontrak). Yang dicek di atas = likuiditas terdalam. Pastikan alamat kontraknya sama dengan yang kamu mau beli.",
        "en": "\n⚠️ <b>{n} tokens share the symbol {sym}</b> in the search results (different chain/contract). The one above has the deepest liquidity. Make sure the contract matches the one you intend to buy.",
    },
    "tok_others": {"id": "Kandidat lain:", "en": "Other candidates:"},
    "tok_cand": {
        "id": "• {name} ({sym}) — {chain} {addr}, likuiditas {liq}",
        "en": "• {name} ({sym}) — {chain} {addr}, liquidity {liq}",
    },
    "tok_nfa": {
        "id": "Scanner = alat bantu, <b>bukan jaminan aman</b>. Rug pull bisa terjadi kapan saja. Jangan klik link klaim/airdrop dari DM.",
        "en": "The scanner is a helper, <b>not a guarantee of safety</b>. A rug pull can happen at any time. Don't click claim/airdrop links from DMs.",
    },
    "status_no": {"id": "tidak terdeteksi", "en": "not detected"},
    "status_yes": {"id": "TERDETEKSI 🔴", "en": "DETECTED 🔴"},
    "status_unknown": {"id": "belum ada data", "en": "no data yet"},
    "disp_honeypot": {"id": "Honeypot", "en": "Honeypot"},
    "disp_rug": {"id": "Rug pull", "en": "Rug pull"},
    "disp_fake": {"id": "Token palsu", "en": "Fake token"},
    "disp_mint": {"id": "Mintable", "en": "Mintable"},
    "disp_freeze": {"id": "Freezable", "en": "Freezable"},
    "disp_unverified": {"id": "Kontrak belum terverifikasi", "en": "Contract not verified"},
    "err_rate": {
        "id": "⏳ Lagi ramai nih, data CMC kena batas request. Coba lagi 1 menit ya.",
        "en": "⏳ Things are busy — CMC hit a rate limit. Try again in a minute.",
    },
    "err_plan": {
        "id": "Fitur ini belum tersedia di paket API bot ini.",
        "en": "This feature isn't available on this bot's API plan.",
    },
    "err_auth": {
        "id": "Bot lagi ada masalah akses data. Coba lagi nanti ya.",
        "en": "The bot is having trouble accessing data. Please try again later.",
    },
    "err_bad": {
        "id": "Nggak ketemu datanya. Cek lagi ticker/koinnya ya.",
        "en": "Couldn't find that data. Check the ticker and try again.",
    },
    "err_cmc": {
        "id": "Data CoinMarketCap lagi gangguan. Coba lagi sebentar ya.",
        "en": "CoinMarketCap data is having issues. Please try again shortly.",
    },
    "err_boom": {
        "id": "Ups, ada error di sisi bot. Coba lagi ya.",
        "en": "Sorry, something went wrong on the bot's side. Please try again.",
    },
    "err_private": {"id": "Bot ini privat 🔒", "en": "This bot is private 🔒"},
    "err_slow": {
        "id": "Pelan-pelan ya 😅 maksimal beberapa pertanyaan per menit.",
        "en": "Slow down 😅 there's a limit on questions per minute.",
    },
    "not_found": {
        "id": "Nggak ketemu di daftar koin CMC: {syms}.\nBisa salah ketik, atau ini token baru di DEX yang <b>belum terdaftar</b> (hati-hati, token baru sering dipakai scam). Coba cek keamanannya: <b>/cek {first}</b>",
        "en": "Not on CoinMarketCap's coin list: {syms}.\nIt may be a typo, or a new DEX token that <b>isn't listed yet</b> (be careful — new tokens are often used in scams). Try a safety check: <b>/check {first}</b>",
    },
    "unknown": {
        "id": "Hmm, aku belum paham maksudnya 🤔 Aku jago soal harga, top market cap, yang lagi naik/turun, trending, sentimen, dan bandingin koin. Coba: <b>harga BTC</b> atau ketik /bantuan.",
        "en": "Hmm, I didn't catch that 🤔 I can help with prices, top market cap, gainers/losers, trending, sentiment, and comparing coins. Try: <b>price of BTC</b> or type /help.",
    },
    "watch_added": {"id": "✅ Ditambahkan ke watchlist: {syms}", "en": "✅ Added to your watchlist: {syms}"},
    "watch_already": {
        "id": "Sudah ada di watchlist (atau watchlist penuh).",
        "en": "Already on the watchlist (or the watchlist is full).",
    },
    "watch_missing": {"id": "\nNggak ketemu: {syms}", "en": "\nNot found: {syms}"},
    "watch_removed": {"id": "🗑️ {n} koin dihapus dari watchlist.", "en": "🗑️ {n} coin(s) removed from the watchlist."},
    "watch_not_there": {"id": "Koin itu nggak ada di watchlist.", "en": "That coin isn't on the watchlist."},
    "watch_empty": {
        "id": "Watchlist kosong. Tambah dengan <b>/watch BTC ETH</b>",
        "en": "Watchlist is empty. Add coins with <b>/watch BTC ETH</b>",
    },
    "watch_title": {"id": "👀 Watchlist kamu", "en": "👀 Your watchlist"},
    "alert_empty": {
        "id": "Belum ada alert. Contoh: <b>/alert BTC &gt; 1200000000</b>",
        "en": "No alerts yet. Example: <b>/alert BTC &gt; 1200000000</b>",
    },
    "alert_title": {"id": "🔔 Alert aktif", "en": "🔔 Active alerts"},
    "alert_removed": {"id": "🗑️ Alert dihapus.", "en": "🗑️ Alert deleted."},
    "alert_missing": {"id": "Alert itu nggak ketemu.", "en": "That alert wasn't found."},
    "alert_cur": {"id": "Alert cuma bisa dalam IDR atau USD.", "en": "Alerts can only be in IDR or USD."},
    "alert_full": {
        "id": "Alert kamu sudah penuh (maks 10). Hapus dulu dengan /hapusalert.",
        "en": "Your alerts are full (max 10). Delete one with /delalert first.",
    },
    "alert_ok": {
        "id": "🔔 Oke! Aku kabari kalau {sym} {word} {price}. (Sekarang {now})",
        "en": "🔔 Okay! I'll notify you if {sym} {word} {price}. (Now {now})",
    },
    "alert_above": {"id": "naik di atas", "en": "rises above"},
    "alert_below": {"id": "turun di bawah", "en": "falls below"},
    "alert_fired": {
        "id": "🔔 <b>{sym}</b> {word} {price}!\nSekarang: {now}\n{disc}",
        "en": "🔔 <b>{sym}</b> {word} {price}!\nNow: {now}\n{disc}",
    },
    "sub_new": {
        "id": "✅ Oke! Aku kirim <b>Pasar Pagi</b> tiap 07.00 WIB. Berhenti: /berhenti",
        "en": "✅ Done! I'll send the <b>Morning Brief</b> every day at 07:00 WIB. Stop: /unsubscribe",
    },
    "sub_already": {
        "id": "Kamu sudah berlangganan Pasar Pagi (07.00 WIB). Berhenti: /berhenti",
        "en": "You're already subscribed to the Morning Brief (07:00 WIB). Stop: /unsubscribe",
    },
    "sub_stopped": {"id": "🛑 Langganan Pasar Pagi dihentikan.", "en": "🛑 Morning Brief subscription stopped."},
    "sub_none": {"id": "Kamu belum berlangganan.", "en": "You're not subscribed."},
    "lang_set_id": {
        "id": "✅ Bahasa diatur ke <b>Indonesia</b>. Ganti: /lang en atau /bahasa en. Kembali otomatis: /lang auto.",
        "en": "✅ Language set to <b>Indonesian</b>. Switch: /lang en or /bahasa en. Auto-detect: /lang auto.",
    },
    "lang_set_en": {
        "id": "✅ Language set to <b>English</b>. I'll reply in English from now on. Switch back: /lang id or /bahasa id.",
        "en": "✅ Language set to <b>English</b>. I'll reply in English from now on. Switch back: /lang id or /bahasa id.",
    },
    "lang_auto": {
        "id": "✅ Bahasa mengikuti isi pesan dan bahasa Telegram kamu (default: Indonesia). Pin dengan /lang id atau /lang en.",
        "en": "✅ Language will follow your messages and Telegram language (default: Indonesian). Pin one with /lang id or /lang en.",
    },
    "lang_status": {
        "id": "Bahasa saat ini: <b>{label}</b> ({src}). Ubah: /lang id, /lang en, atau /lang auto.",
        "en": "Current language: <b>{label}</b> ({src}). Change with /lang id, /lang en, or /lang auto.",
    },
    "lang_label_id": {"id": "Indonesia", "en": "Indonesian"},
    "lang_label_en": {"id": "English", "en": "English"},
    "lang_src_pinned": {"id": "dipilih manual", "en": "pinned"},
    "lang_src_auto": {"id": "otomatis", "en": "auto-detected"},
    "hint_harga": {"id": "Contoh: <b>/harga BTC ETH</b>", "en": "Example: <b>/price BTC ETH</b>"},
    "hint_bandingkan": {"id": "Contoh: <b>/bandingkan ETH SOL</b>", "en": "Example: <b>/compare ETH SOL</b>"},
    "hint_konversi": {
        "id": "Contoh: <b>/konversi 0.5 BTC IDR</b> atau <b>/konversi 1000000 IDR BTC</b>",
        "en": "Example: <b>/convert 0.5 BTC IDR</b> or <b>/convert 1000000 IDR BTC</b>",
    },
    "hint_watch": {"id": "Contoh: <b>/watch BTC ETH SOL</b>", "en": "Example: <b>/watch BTC ETH SOL</b>"},
    "hint_unwatch": {"id": "Contoh: <b>/unwatch SOL</b>", "en": "Example: <b>/unwatch SOL</b>"},
    "hint_kenapa": {
        "id": "Contoh: <b>/kenapa BTC</b> atau <b>kenapa SOL turun?</b>",
        "en": "Example: <b>/why BTC</b> or <b>why did SOL drop?</b>",
    },
    "hint_alert": {
        "id": "Contoh: <b>/alert BTC &gt; 1200000000</b> (Rupiah) atau <b>/alert BTC &lt; 60000 usd</b>",
        "en": "Example: <b>/alert BTC &gt; 1200000000</b> (rupiah) or <b>/alert BTC &lt; 60000 usd</b>",
    },
    "hint_cek": {
        "id": "Contoh: <b>/cek PEPE</b>, <b>/cek PEPE sol</b> atau <b>/cek 0x6982508145454ce325ddbe47a25d4ec3d2311933</b>",
        "en": "Example: <b>/check PEPE</b>, <b>/check PEPE sol</b> or <b>/check 0x6982508145454ce325ddbe47a25d4ec3d2311933</b>",
    },
    "hint_hapusalert": {
        "id": "Contoh: <b>/hapusalert 3</b> (lihat nomor di /alerts)",
        "en": "Example: <b>/delalert 3</b> (see the number in /alerts)",
    },
    "hint_lang": {
        "id": "Contoh: <b>/lang id</b>, <b>/lang en</b>, atau <b>/lang auto</b> (juga /bahasa).",
        "en": "Example: <b>/lang id</b>, <b>/lang en</b>, or <b>/lang auto</b> (also /bahasa).",
    },
}

_FNG = {
    "id": {
        "extreme fear": "Ketakutan Ekstrem",
        "fear": "Takut",
        "neutral": "Netral",
        "greed": "Serakah",
        "extreme greed": "Keserakahan Ekstrem",
    },
    "en": {
        "extreme fear": "Extreme Fear",
        "fear": "Fear",
        "neutral": "Neutral",
        "greed": "Greed",
        "extreme greed": "Extreme Greed",
    },
}

_RISK = {
    "blacklist_function": {"id": "Kontrak bisa memblokir (blacklist) alamat tertentu", "en": "The contract can block (blacklist) specific addresses"},
    "whitelist_function": {"id": "Hanya alamat whitelist yang bisa transaksi", "en": "Only whitelisted addresses can transact"},
    "cooldown_function": {"id": "Ada jeda wajib antar transaksi", "en": "A mandatory cooldown between transactions"},
    "sell_all_forbidden": {"id": "Ada batasan jual semua token sekaligus", "en": "Selling the entire balance at once is restricted"},
    "antiwhale": {"id": "Ada batas anti-whale", "en": "An anti-whale limit is in place"},
    "contract_not_renounced": {"id": "Pemilik kontrak belum dilepas (renounce)", "en": "Contract ownership has not been renounced"},
    "selfdestruct": {"id": "Kontrak bisa dihancurkan (self-destruct)", "en": "The contract can be destroyed (self-destruct)"},
    "mintable": {"id": "Token bisa dicetak tambahan (mintable)", "en": "More tokens can be minted"},
    "upgradeable": {"id": "Kontrak bisa di-upgrade oleh pemiliknya", "en": "The owner can upgrade the contract"},
    "tax_modifiable": {"id": "Pajak beli/jual bisa diubah", "en": "Buy/sell tax can be changed"},
    "malicious_creator": {"id": "Creator terkait kontrak berbahaya", "en": "The creator is linked to a malicious contract"},
    "hack": {"id": "Ada risiko peretasan", "en": "There is a hacking risk"},
    "unverified_contract": {"id": "Kode kontrak belum terverifikasi", "en": "Contract code is not verified"},
}

_DISPLAY_KEY = {
    "honeypotStatus": "disp_honeypot",
    "rugPullStatus": "disp_rug",
    "fakeTokenStatus": "disp_fake",
    "mintableStatus": "disp_mint",
    "freezableStatus": "disp_freeze",
    "unverifiedContractStatus": "disp_unverified",
}


def fng_label(raw: str | None, lang: str) -> str:
    if not raw:
        return ""
    return _FNG[normalize(lang)].get(raw.lower(), raw)


def risk_label(code: str | None, fallback: str, lang: str) -> str:
    row = _RISK.get(code or "")
    return row[normalize(lang)] if row else fallback


def display_label(key: str, lang: str) -> str | None:
    k = _DISPLAY_KEY.get(key)
    return t(lang, k) if k else None


def status_label(value: str, lang: str) -> str:
    v = (value or "").lower()
    if v in ("no", "yes", "unknown"):
        return t(lang, f"status_{v}")
    return value


HINT_KEYS = {
    "harga": "hint_harga",
    "bandingkan": "hint_bandingkan",
    "konversi": "hint_konversi",
    "watch": "hint_watch",
    "unwatch": "hint_unwatch",
    "kenapa": "hint_kenapa",
    "alert": "hint_alert",
    "cek": "hint_cek",
    "hapusalert": "hint_hapusalert",
    "lang": "hint_lang",
}

HELP = {
    "id": (
        "<b>Check The Market (CTM) 🇮🇩🇬🇧</b> — tanya pasar kripto pakai bahasa biasa (Indonesia atau English).\n\n"
        "<b>Contoh:</b>\n"
        "• apa yang lagi naik hari ini?\n"
        "• harga BTC berapa?\n"
        "• kenapa SOL turun?\n"
        "• gimana sentimen pasar?\n"
        "• bandingkan ETH dan SOL\n"
        "• 500rb dapat berapa SOL?\n"
        "• aman nggak token PEPE?\n\n"
        "<b>Perintah:</b>\n"
        "/harga BTC ETH • /top 10 • /naik • /turun • /trending • /sentimen\n"
        "/bandingkan ETH SOL • /konversi 0.5 BTC IDR\n"
        "/kenapa BTC (kenapa naik/turun, murni dari data CMC)\n"
        "/brief (ringkasan pagi) • /langganan (kirim tiap 07.00 WIB) • /berhenti • /sumber (struk request)\n"
        "<b>/cek PEPE</b> atau <b>/cek 0x…alamat</b> [sol|bsc|base] — cek keamanan token DEX (anti-scam)\n"
        "/watch BTC ETH • /watchlist • /unwatch BTC\n"
        "/alert BTC &gt; 1200000000 (IDR) • /alert BTC &lt; 60000 usd • /alerts • /hapusalert 1\n"
        "/lang en atau /bahasa id — pilih bahasa (default: otomatis)\n\n"
        "Harga dalam Rupiah &amp; USD. % perubahan dihitung dalam USD. j=jam, h=hari.\n"
        "⚠️ NFA/DYOR. Bukan saran investasi."
    ),
    "en": (
        "<b>Check The Market (CTM) 🇮🇩🇬🇧</b> — ask about the crypto market in plain language (English or Indonesian).\n\n"
        "<b>Examples:</b>\n"
        "• what is moving today?\n"
        "• how much is BTC?\n"
        "• why did SOL drop?\n"
        "• how is market sentiment?\n"
        "• compare ETH and SOL\n"
        "• how much is 2 BTC in IDR?\n"
        "• is PEPE safe?\n\n"
        "<b>Commands:</b>\n"
        "/price BTC ETH • /top 10 • /gainers • /losers • /trending • /sentiment\n"
        "/compare ETH SOL • /convert 0.5 BTC IDR\n"
        "/why BTC (why it moved, from CMC data only)\n"
        "/brief (morning snapshot) • /subscribe (daily at 07:00 WIB) • /unsubscribe • /source (request receipt)\n"
        "<b>/check PEPE</b> or <b>/check 0x…address</b> [sol|bsc|base] — DEX token safety check\n"
        "/watch BTC ETH • /watchlist • /unwatch BTC\n"
        "/alert BTC &gt; 1200000000 (IDR) • /alert BTC &lt; 60000 usd • /alerts • /delalert 1\n"
        "/lang id or /bahasa en — set the language (default: auto-detect)\n\n"
        "Prices are in rupiah &amp; USD. % changes are calculated in USD.\n"
        "⚠️ NFA/DYOR. Not financial advice."
    ),
}


def help_text(lang: str) -> str:
    return HELP[normalize(lang)]
