# Endpoints used and what the key could actually do

Verified live on 2–3 Dec 2026 with a Pro key reporting 15,000 credits/month and 50 requests/minute (Basic-like). Raw redacted
responses: `docs/evidence/`. “Startup+” means: returned 403 / `1006` on our key; not verified live.

| Feature | Endpoint | Plan | Verified live | Credits |
|---|---|---|---|---|
| Symbol → id (best rank) | `GET /v1/cryptocurrency/map` | Basic | yes | 0 reported |
| Price (IDR + USD), compare, watchlist, alerts | `GET /v3/cryptocurrency/quotes/latest` (by `id`, one `convert` per call) | Basic | yes | 1 / call |
| Top N, movers fallback | `GET /v3/cryptocurrency/listings/latest` | Basic | yes | 1 |
| “Kenapa X naik/turun?” | `GET /v3/cryptocurrency/quotes/historical` (hourly, `id=coin,1`) | Basic (1 month) | yes | 1 |
| Sentiment, Pasar Pagi | `GET /v3/fear-and-greed/latest`, `/v1/global-metrics/quotes/latest`, `/v1/altcoin-season-index/latest` | Basic | yes | 1 each |
| Rupiah ↔ coin | `GET /v2/tools/price-conversion` | Basic | yes | 1 |
| Cek Token: find | `GET /v1/dex/search` (`platform` filter) | Basic | yes | 1 |
| Cek Token: chain names | `GET /v1/dex/platform/list` | Basic | yes | 1 (cached 24 h) |
| Cek Token: detail | `GET /v1/dex/token` | Basic | yes | 1 |
| Cek Token: security scan | `GET /v1/dex/security/detail` | Basic | yes | 1 |
| Movers (true gainers/losers) | `GET /v1/cryptocurrency/trending/gainers-losers` | Startup+ | 403 on our key | – |
| Trending | `GET /v1/cryptocurrency/trending/latest` | Startup+ | 403 on our key | – |
| (not used) content / community / new listings / OHLCV v2 | see FEEDBACK.md #9 | Startup+ | 403 | – |

Every answer ends with a one-line receipt (endpoints and credits); `/sumber` prints the exact `curl` (key as the placeholder
`$CMC_API_KEY`), CMC's own server timestamp and a SHA-256 prefix of each response.
