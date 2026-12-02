# DoraHacks submission text (paste into the BUIDL form)

**Name:** Check The Market (CTM) — bilingual CMC copilot (Indonesian + English)
**Track:** AI Agents and Automation
**Tagline:** Tanya pasar kripto dalam Rupiah, Indonesia atau English. Setiap jawaban ada struk dari CoinMarketCap, dan bot nggak ngarang penyebab.

## Description

Check The Market (CTM) is a public Telegram bot that answers crypto-market questions in **Indonesian and English** from live CoinMarketCap Pro API data,
in IDR and USD. Language is per-user (`/lang` or `/bahasa`), auto-detected from the message and Telegram `language_code`, and defaults to Indonesian.
It is built for retail users who mostly meet crypto through chat and scams, so it optimises for trust over cleverness:

- **Receipt per answer** — every reply names the CMC endpoints and credits used; `/sumber` prints the exact re-runnable `curl`, CMC's server timestamp and a response hash.
- **Kenapa naik/turun, data only** — one hourly `quotes/historical` call (coin + BTC) gives the move versus BTC and the market, the biggest hourly move and volume change. The bot states that news and whale activity are not in CMC data and does not guess.
- **Cek Token** — CMC DEX search + security scan, translated into plain Indonesian or English (honeypot, blacklist, tax, liquidity, age) and lookalike-symbol warnings; never says “aman dibeli” / “safe to buy”.
- **Pasar Pagi / Morning Brief** — daily 07:00 WIB brief in each subscriber's language (sentiment, dominance, BTC/ETH in IDR, movers).
- **Honest degradation** — unlisted symbols point to `/cek`; plan-gated endpoints are explained and replaced by a documented fallback.
- **Agent layer** — rule-based intent parser with an optional, swappable OpenAI-compatible LLM that is whitelist-validated, cannot trigger state-changing actions, and whose rewrites are rejected if they contain a number not in the API data.

## CMC API endpoints

`/v1/cryptocurrency/map`, `/v3/cryptocurrency/quotes/latest`, `/v3/cryptocurrency/listings/latest`, `/v3/cryptocurrency/quotes/historical`,
`/v3/fear-and-greed/latest`, `/v1/global-metrics/quotes/latest`, `/v1/altcoin-season-index/latest`, `/v2/tools/price-conversion`,
`/v1/dex/search`, `/v1/dex/token`, `/v1/dex/security/detail`, `/v1/dex/platform/list`, `/v1/key/info`
(+ `/v1/cryptocurrency/trending/gainers-losers` and `/trending/latest`, Startup+, used when the plan allows).

## What the API enabled / where it got in the way

Enabled: one envelope for prices, sentiment, dominance, historical hourly points and DEX security made “aman nggak token ini?” and “kenapa turun?” possible in a chat bot.
Friction (full dated note in `docs/FEEDBACK.md`): v3 `symbol=` lookups return lookalike tokens; one `convert` per call on our plan; `sort` + `*_min` returns an empty list silently;
percent fields wrong for non-USD global metrics; plan gating is only discoverable by trial (403 `1006`); DEX field names are undocumented abbreviations.

## Links to fill in

Repo: `<github-url>` (suggested name: `check-the-market`) · Demo video: `<url>` · Live bot: `https://t.me/<BotUsername>` (suggested: CheckTheMarketBot or CTMmarketbot; availability only known at creation) · X post: `<url>` · Team: Voxy (@0xVoxy)

Evidence: `docs/evidence/` (redacted real request/response per endpoint) · Tests: `pytest -q` (153, offline) · No-login walkthrough: `docs/JUDGE_WALKTHROUGH.md`
