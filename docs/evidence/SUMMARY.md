# Real API call evidence (pro)

Plan reported by `/v1/key/info`: 15000 credits/month, 50 requests/minute (no plan name field in the response)

| Sample file | Endpoint | Result | HTTP | Credits |
|---|---|---|---|---|
| `key_info.json` | `/v1/key/info` | ok | 200 | 0 |
| `cryptocurrency_map_btc.json` | `/v1/cryptocurrency/map` | ok | 200 | 0 |
| `quotes_latest_usd.json` | `/v3/cryptocurrency/quotes/latest` | ok | 200 | 1 |
| `quotes_latest_idr.json` | `/v3/cryptocurrency/quotes/latest` | ok | 200 | 1 |
| `listings_latest_top10_usd.json` | `/v3/cryptocurrency/listings/latest` | ok | 200 | 1 |
| `gainers_losers_24h.json` | `/v1/cryptocurrency/trending/gainers-losers` | CMCPlanError | 403 | - |
| `trending_latest_24h.json` | `/v1/cryptocurrency/trending/latest` | CMCPlanError | 403 | - |
| `fear_and_greed_latest.json` | `/v3/fear-and-greed/latest` | ok | 200 | 1 |
| `global_metrics_latest_usd.json` | `/v1/global-metrics/quotes/latest` | ok | 200 | 1 |
| `altcoin_season_latest.json` | `/v1/altcoin-season-index/latest` | ok | 200 | 1 |
| `dex_search_pepe.json` | `/v1/dex/search` | ok | 200 | 1 |
| `dex_platform_list.json` | `/v1/dex/platform/list` | ok | 200 | 1 |
| `dex_token_pepe_eth.json` | `/v1/dex/token` | ok | 200 | 1 |
| `dex_security_detail_pepe_eth.json` | `/v1/dex/security/detail` | ok | 200 | 1 |
| `quotes_historical_1h_btc_sol.json` | `/v3/cryptocurrency/quotes/historical` | ok | 200 | 1 |
| `probe_content_latest.json` | `/v1/content/latest` | CMCPlanError | 403 | - |
| `probe_community_trending_token.json` | `/v1/community/trending/token` | CMCPlanError | 403 | - |
| `probe_ohlcv_v2_latest.json` | `/v2/cryptocurrency/ohlcv/latest` | CMCPlanError | 403 | - |
| `probe_ohlcv_v5_historical.json` | `/v5/cryptocurrency/ohlcv/historical` | CMCBadRequest | 400 | - |
| `probe_listings_new.json` | `/v1/cryptocurrency/listings/new` | CMCPlanError | 403 | - |
| `price_conversion_idr_to_btc.json` | `/v2/tools/price-conversion` | ok | 200 | 1 |
