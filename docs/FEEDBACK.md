# CMC API feedback — where it helped and where it got in the way (dated 3 Dec 2026)

Everything below was observed on **2–3 Dec 2026** against the live API, with a Pro key on a **Basic-like plan**
(`/v1/key/info`: 15,000 credits/month, 50 requests/minute) and, for a few points, the keyless public API.
Raw samples are in `docs/evidence/` (Pro key, redacted) and `docs/samples/`; recorded fixtures in
`src/ctm/fixtures/`.

**What the API made possible:** one HTTP host and one envelope gave us prices in IDR, the CMC Fear & Greed index,
global dominance, an Altcoin Season Index *and* on-chain DEX token security, liquidity and contract data. The DEX
security endpoint is what let a retail chat bot answer "aman nggak token ini?" at all. The 1.2 MB `openapi.json`
(linked from the docs) was the quickest way to find parameters and plan tiers.

## Friction, most important first

1. **`quotes/latest?symbol=BTC` returns every token that uses the symbol, not just the biggest.**
   `GET /v3/cryptocurrency/quotes/latest?symbol=BTC,ETH&convert=USD` returned 20 rows (14 for `symbol=BTC` alone):
   Bitcoin, plus lookalikes such as "Bitcoin Base", "Big Titty Coin", "Bridged BTC (NEAR Intents)", most with `cmc_rank: null`.
   The *Standards and conventions* page says a symbol lookup "will always default to the cryptocurrency with the
   highest market cap". For v3 it does not. Fix in the bot: resolve symbol → id via `/v1/cryptocurrency/map` (best `rank`),
   then query by `id` (which is also the best-practices advice). We turned it into a feature: price answers warn
   "Ada N token lain bersimbol BTC". Sample: `src/ctm/fixtures/real_keyless_2026-12-02/quotes_BTC_ETH_USD.json`.
2. **Only one `convert` currency per call on Basic/keyless.** `convert=IDR,USD` → HTTP 400
   `Your plan is limited to 1 convert options` (docs say "up to 120 currencies"). We make one call per currency and keep
   prices in both IDR and USD, spending extra credits (cached).
3. **`sort=percent_change_24h` combined with any `*_min` filter silently returns an empty list** (HTTP 200, `data: []`, 1 credit charged)
   on `/v3/cryptocurrency/listings/latest`. Each parameter works alone. The bot filters server-side
   (`market_cap_min`, `volume_24h_min`, `limit=300`, 187 rows) and sorts locally. No error tells you the combination is unsupported.
4. **The "what's moving" endpoints are Startup+.** `/v1/cryptocurrency/trending/gainers-losers` and `/trending/latest` returned
   403 / `1006` on the Basic key, although the overview page lists `trending/*` as a first-class pattern. The bot degrades to the
   listings approach in (3) and says so in the answer. Startup-tier behaviour is **not yet verified live** (see README "Status").
5. **Percent-change fields are wrong when `convert` is not USD on global metrics.**
   `GET /v1/global-metrics/quotes/latest?convert=IDR` → `total_market_cap_yesterday_percentage_change: -28637.03`,
   `defi_24h_percentage_change: -333906.4` (same call with `USD`: `-1.56`, `-18.15`). Sample:
   `docs/samples/keyless-dev_global-metrics_convert-IDR_percent-fields-broken.json`. The bot always takes % changes from a USD call.
6. **History is capped at 1 month on this plan.** `quotes/historical` and `price-conversion?time=` → 400
   `Your plan allows 1 months of historical access`; `ohlcv/historical` and `price-performance-stats` → 403. This ruled out a
   "kalau nabung rupiah tiap bulan" DCA simulator, which is the feature we most wanted for Indonesian users.
7. **DEX endpoints are hard to discover by documentation alone.** `dex/search` returns one- and two-letter field names
   (`liq`, `mc`, `pt`, `ssc`...) with no descriptions in the schema; `/v1/dex/token` expects a platform *short name*
   (`ethereum`, `bsc`), found only by trial (`platform=14` → `Parameter error` / HTTP 500 "The system is busy"; a bad
   parameter should be a 400). The right value is the `dn` field of `/v1/dex/platform/list`. `hld` (holder count) is `"0"` for
   PEPE, so the bot treats 0 as unknown. Timestamps are millisecond strings.
8. **Error handling gaps.** The keyless pool answers with HTTP 429 and error code `1022` ("limit for anonymous access"), a code missing from the
   errors table; some failures arrive as HTTP 200 with a non-zero `error_code`. The client treats both as errors and retries
   only the retryable ones.
9. **Plan gating is only visible by trying.** On the Basic-like key these returned HTTP 403 / `1006` (plan error, recorded in
   `docs/evidence/probe_*.json`): `/v1/content/latest`, `/v1/community/trending/token`, `/v2/cryptocurrency/ohlcv/latest`,
   `/v1/cryptocurrency/listings/new`, plus the trending/gainers endpoints in (4). `/v5/cryptocurrency/ohlcv/historical` returned
   HTTP 400 / `4001` (not a plan error, so it is easy to misread as a bad parameter). `/v1/content/posts/latest` returned 400
   "Unknown query parameter" for the parameters shown in the docs. A machine-readable "this endpoint needs plan X" flag in
   `openapi.json`, or a `GET /v1/key/info` field listing enabled endpoints, would save every builder an afternoon.
10. **What works well:** `GET /v3/cryptocurrency/quotes/historical` accepts several ids in one call
   (we use BTC + the asked coin, hourly, 25 points = 1 credit) and works within the 1-month window on this plan. That single call powers the
   "kenapa SOL turun?" answer. Sample: `docs/evidence/quotes_historical_1h_btc_sol.json`. `/v1/cryptocurrency/map` and `/v1/key/info` reported
   `credit_count: 0`.
11. **Small things.** Docs use `CMC_PRO_API_KEY`; the hackathon materials say `CMC_API_KEY` (the bot reads either).
   `credit_count` was `0` for a few repeated sentiment calls within seconds of each other, so the receipt line shows
   what the API reports rather than what we expect.

## Rate limits and caching

Basic: 15,000 credits/month, 50 requests/minute. Typical costs in this bot: price question = 2 credits (map + quotes, then 1 more
for the IDR leg, cached), `/cek` = 4 calls (search, platform list cached 24 h, security, token), sentiment = 3. Caching
(`src/ctm/cache.py`): quotes 30 s, listings/movers 60 s, trending and sentiment 5 min, symbol→id 6 h, platform list 24 h,
per-user limit 12 messages/minute.

## What we could NOT verify

The suggested Startup-tier behaviour (community/content endpoints unlocked, multi-currency `convert`, trending/gainers-losers) could not be
tested: our key is Basic-like. The bot is written to use those endpoints when available and degrade honestly when not (`FeatureUnavailable`
with a plain-language message); only recorded **synthetic** fixtures cover the Startup response shapes, and they are labelled as such
(`src/ctm/fixtures/synthetic/`).
