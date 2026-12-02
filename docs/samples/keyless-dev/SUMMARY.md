# Real API call evidence (keyless)

Plan reported by `/v1/key/info`: n/a

| Sample file | Endpoint | Result | HTTP | Credits |
|---|---|---|---|---|
| `key_info.json` | `/v1/key/info` | CMCAuthError | 401 | - |
| `cryptocurrency_map_btc.json` | `/v1/cryptocurrency/map` | ok | 200 | 1 |
| `quotes_latest_usd.json` | `/v3/cryptocurrency/quotes/latest` | ok | 200 | 1 |
| `quotes_latest_idr.json` | `/v3/cryptocurrency/quotes/latest` | ok | 200 | 1 |
| `listings_latest_top10_usd.json` | `/v3/cryptocurrency/listings/latest` | ok | 200 | 1 |
| `gainers_losers_24h.json` | `/v1/cryptocurrency/trending/gainers-losers` | CMCPlanError | 403 | - |
| `trending_latest_24h.json` | `/v1/cryptocurrency/trending/latest` | CMCPlanError | 403 | - |
| `fear_and_greed_latest.json` | `/v3/fear-and-greed/latest` | ok | 200 | 1 |
| `global_metrics_latest_usd.json` | `/v1/global-metrics/quotes/latest` | ok | 200 | 1 |
| `altcoin_season_latest.json` | `/v1/altcoin-season-index/latest` | ok | 200 | 1 |
| `price_conversion_idr_to_btc.json` | `/v2/tools/price-conversion` | ok | 200 | 1 |
