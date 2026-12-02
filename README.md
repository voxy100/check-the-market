# Check The Market (CTM) 🇮🇩🇬🇧 — CoinMarketCap-powered Telegram copilot in Indonesian and English

> Tanya pasar kripto pakai bahasa biasa (**Indonesia atau English**). Harga dalam **Rupiah**, jawaban dengan **struk** (endpoint CMC + waktu), penjelasan
> **“kenapa naik/turun”** dari data CMC saja, cek token anti-scam, dan **Pasar Pagi** tiap pagi.

Entry for the **CMC API Hackathon, Round 2 — AI Agents and Automation** track, by Voxy ([@0xVoxy](https://x.com/0xVoxy)).
Python 3.10+, `requests` + `python-dotenv` only, no bot framework. **#BuildwithCMC**

## Why it is different

Most CMC bots answer “berapa harga X?”. This one is built around **trust for Indonesian retail users** ([details](docs/ANGLE.md)):

| | |
|---|---|
| 🇮🇩🇬🇧 **Bilingual, IDR first** | Indonesian and English (per-user `/lang` or `/bahasa`, auto-detected from the message and Telegram `language_code`, default Indonesian). Every price in Rupiah + USD; `500rb`, `1,2 miliar` understood. |
| 🧾 **Receipt per answer** | Each reply ends with the CMC endpoints and credits used. `/sumber` prints the exact `curl` (key shown as `$CMC_API_KEY`), CMC's server timestamp and a SHA-256 prefix of each response. |
| 🔍 **“Kenapa SOL turun?”** | One hourly `v3/quotes/historical` call (coin + BTC) → the coin's 24 h path, move vs BTC and vs the total market, biggest hourly move (WIB), volume change. **No news is invented**: it says causes outside CMC data are not guessed. |
| 🛡️ **Cek Token** | `/cek PEPE` or `/cek 0x…` → CMC DEX search + security scan: scanner level, buy/sell tax, honeypot/blacklist/rug findings in Indonesian or English, liquidity, age, lookalike-symbol warning. Never says “safe to buy”. |
| 🌅 **Pasar Pagi** | `/brief` now, `/langganan` for 07:00 WIB daily. |
| 🧩 **Honest** | Unlisted symbol → says so and suggests `/cek`. Plan-gated endpoint → says so, uses a documented fallback. Lookalike tickers (BTC has 13 impostors in CMC) → resolved by rank and flagged. |
| 🔌 **Plain fallback** | Everything works as `/commands` without any LLM. Optional LLM (OpenAI-compatible, swappable) only parses unknown questions or rephrases; a **number guard** rejects any rewrite containing a number not in the API data. |

## Try it in 60 seconds (no key, no login, no Telegram)

```bash
git clone <repo-url> && cd check-the-market
pip install -e ".[dev]"
ctm --fixtures "kenapa SOL turun?"     # recorded real CMC responses, labelled DEMO
ctm --fixtures --lang en "why did SOL drop?"
python scripts/judge_walkthrough.py    # Indonesian + English questions, offline; committed output: docs/judge-walkthrough-fixtures.txt
pytest -q                              # 153 tests, offline
```

Suggested GitHub repo name: `check-the-market`.

Live (your own key): `export CMC_API_KEY=...; ctm "harga BTC berapa?"`. Telegram: see [docs/BOTFATHER_SETUP.md](docs/BOTFATHER_SETUP.md),
then `export CMC_API_KEY=… TELEGRAM_BOT_TOKEN=…; ctm-bot`. (`askmarket` / `askmarket-bot` remain as CLI aliases.) Judge guide: [docs/JUDGE_WALKTHROUGH.md](docs/JUDGE_WALKTHROUGH.md).

## What it looks like (real answers, live Pro key, 3 Dec 2026 — [more](docs/evidence/bot_answers_live.md))

```
Bitcoin (BTC) #1
💰 Rp1.094.270.462 • $59.474,45
1j 🔴 -0,05% | 24j 🔴 -1,46% | 7h 🔴 -0,25%
ℹ️ Ada 13 token lain bersimbol BTC di CMC (bisa jadi tiruan). Ini yang asli: peringkat #1.
⚠️ NFA/DYOR. Bukan saran investasi.
Data: CoinMarketCap • 3 Des 2026 01:08 WIB
🧾 Sumber: CMC cryptocurrency/map, cryptocurrency/quotes/latest • 2 kredit API
```

## Commands

`/harga BTC ETH` · `/top 10` · `/naik` · `/turun` · `/trending` · `/sentimen` · `/bandingkan ETH SOL` · `/konversi 0.5 BTC IDR` ·
`/kenapa BTC` · `/cek PEPE` / `/cek 0x… [sol|bsc|base]` · `/brief` · `/langganan` · `/berhenti` · `/sumber` · `/lang en` ·
`/watch` · `/watchlist` · `/unwatch` · `/alert BTC > 1200000000` · `/alerts` · `/hapusalert 1`.
English aliases: `/price` · `/gainers` · `/losers` · `/sentiment` · `/compare` · `/convert` · `/why` · `/check` · `/subscribe` · `/unsubscribe` · `/source` · `/help` · `/lang id`.
Natural phrases map to the same intents (“apa yang lagi naik?”, “what is moving today?”, “how much is 2 BTC in IDR?”, “aman nggak token PEPE?”).

## CMC endpoints (verified live — see [docs/ENDPOINTS.md](docs/ENDPOINTS.md))

`v1/key/info`, `v1/cryptocurrency/map`, `v3/cryptocurrency/quotes/latest`, `v3/cryptocurrency/listings/latest`, `v3/cryptocurrency/quotes/historical`,
`v3/fear-and-greed/latest`, `v1/global-metrics/quotes/latest`, `v1/altcoin-season-index/latest`, `v2/tools/price-conversion`,
`v1/dex/search`, `v1/dex/token`, `v1/dex/security/detail`, `v1/dex/platform/list`; plus Startup+ `v1/cryptocurrency/trending/gainers-losers` and
`trending/latest` (**403 on our Basic-like key**, handled gracefully). Real redacted request/response samples for each: [docs/evidence/](docs/evidence/SUMMARY.md).

## Architecture

```
Telegram long-poll ─► handlers.Bot ─► intents.parse (rules; LLM only for "unknown") ─► MarketService / TokenChecker ─► CMCClient ─► CMC Pro API
                          │                                                              │ TTL cache, retries, typed errors, call_log
                          └─ render.py + i18n.py (ID/EN, IDR/USD, receipt) ◄────────────────┘ ↑ fixtures.py (offline, labelled DEMO)
 store.py (SQLite: watchlist, alerts, subscriptions, language prefs) · guard.py/llm.py (swappable provider, number guard)
```

Design rules learned from the live API ([docs/FEEDBACK.md](docs/FEEDBACK.md)): resolve symbol → id through `/map` (v3 `symbol=` returns lookalikes);
one `convert` per call (plan limit); % changes always from USD; never combine `sort=percent_change_24h` with `*_min` filters; retry 429/5xx with backoff but not
daily/monthly limit errors; detect errors even on HTTP 200.

## Security and privacy

The API key is read **only** from the `CMC_API_KEY` environment variable (also `CMC_PRO_API_KEY`), sent in a header, never logged or committed
(saved samples are redacted and leak-scanned). `.env` is git-ignored. Optional `ALLOWED_USER_IDS` allowlist and per-user rate limit protect API credits.
The bot stores only Telegram chat ids and the watchlists/alerts users create, in a local SQLite file.

## Status and honest risks

- **Verified live (Basic-like key, 2–3 Dec 2026):** all endpoints marked “yes” in ENDPOINTS.md.
- **Not verified live:** trending/gainers-losers (Startup+; synthetic fixtures + fallback). Startup-tier claims unverified.
- **Fixtures** are real recordings except `fixtures/synthetic/`, labelled as such. Fixture mode prints a DEMO banner in every answer.
- Not financial advice; Cek Token reflects CMC's scanner, which can miss things.
- Free-form questions beyond the supported intents are answered with the help text (or the optional LLM, if configured).
- Hackathon-grade polling bot: single process, SQLite, no horizontal scaling.

MIT licensed. Data: CoinMarketCap.
