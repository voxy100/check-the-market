# CoinMarketCap API Version History

The CoinMarketCap API utilizes [Semantic Versioning](https://semver.org/) in the format `major.minor.patch`. The API request path includes a major version such as `/v1/`, `/v2/`, or `/v3/`. Non-breaking `minor` and `patch` updates are released regularly and may include new endpoints, data points, and API plan features. _This means you can expect new properties to become available in existing endpoints, while any breaking change will be introduced under a new major version with legacy versions supported unless otherwise stated._

<h3 id="v3-0-9-on-nov-18-2026">v3.0.9 on Nov 18, 2026</h3>

- `/v5/real-world-assets/quotes/historical` now available to return a time series of average tokenized price, tokenized market cap, and 24h tokenized volume for one or more RWA assets, with intervals from `5m` to `365d` and history from January 1, 2020.
- `/v5/real-world-assets/market-pairs/list` now returns the quote currency of each market pair as `market_pair_quote`, the name the other market pair endpoints use. The previous name, `market_pair_quotes`, was removed on Nov 11, 2026.

<h3 id="v3-0-8-on-nov-12-2026">v3.0.8 on Nov 12, 2026</h3>

- `/v5/cryptocurrency/ohlcv/historical` now available to return historical OHLCV candles for one cryptocurrency as compact 10-value rows, with `15m`, `1h`, `4h`, `1d`, calendar-week (`1w`) and calendar-month (`1M`) intervals. When `time_start`, `time_end` and `count` are all sent, `time_start` and `count` set the window. `/v1/cryptocurrency/ohlcv/historical` and `/v2/cryptocurrency/ohlcv/historical` are now deprecated.

<h3 id="v3-0-7-on-nov-02-2026">v3.0.7 on Nov 2, 2026</h3>

- Faster refresh rates on Cryptocurrency endpoints:
  - `/v3/cryptocurrency/listings/latest`, `/v1/cryptocurrency/listings/new`, and the cryptocurrency quotes in `/v1/cryptocurrency/category` now update every 15 seconds.
  - `/v3/cryptocurrency/quotes/latest`, `/v2/simple/price`, the `close` value in `/v2/cryptocurrency/ohlcv/latest`, and the quotes in `/v1/cryptocurrency/trending/latest`, `/v1/cryptocurrency/trending/gainers-losers`, and `/v1/cryptocurrency/trending/most-visited` now update every 15 to 25 seconds.
- Corrected documented update frequencies to match the API:
  - The `/v1/cryptocurrency/trending/gainers-losers` list updates every 60 seconds, the `/v1/cryptocurrency/trending/most-visited` list every 4 hours, and the 30d list in `/v1/cryptocurrency/trending/latest` every 12 hours.
  - `open`, `high`, `low`, and `volume` in `/v2/cryptocurrency/ohlcv/latest` update every 5 to 7 minutes.
  - Category statistics in `/v1/cryptocurrency/category` and `/v1/cryptocurrency/categories` update every 5 to 15 minutes.
  - Newly added cryptocurrencies usually appear in `/v1/cryptocurrency/listings/new` within 10 minutes.
- See each endpoint's **Cache / Update frequency** note for details.

<h3 id="v3-0-6-on-sep-09-2026">v3.0.6 on Sep 9, 2026</h3>

- `/v5/cmc-ai/latest` now available to return the CMC AI questions, answers, and top news shown on the CoinMarketCap homepage.
- `/v5/cmc-ai/coins/latest` now available to return per-coin CMC AI questions and answers from Coin Detail Pages.
- `/v5/cmc-ai/coins/map` now available to list which cryptocurrencies currently have Coin Detail Page CMC AI coverage.

<h3 id="v3-0-5-on-aug-07-2026">v3.0.5 on Aug 7, 2026</h3>

- Increased the credit batch to **250 items per call credit** (previously 100 or 200) on the endpoints below, so the same request now consumes the same number of credits or fewer. Default `limit` values are unchanged.
  - **Cryptocurrency:** `/v1/cryptocurrency/category` (also no longer charges an extra base credit per request), `/v1/cryptocurrency/listings/new`, `/v1/cryptocurrency/trending/gainers-losers`, `/v1/cryptocurrency/trending/latest`, `/v1/cryptocurrency/trending/most-visited`, `/v2/cryptocurrency/info`, `/v2/cryptocurrency/market-pairs/latest`, `/v2/cryptocurrency/ohlcv/latest`, `/v2/cryptocurrency/price-performance-stats/latest`, `/v3/cryptocurrency/listings/latest`, `/v3/cryptocurrency/quotes/latest`
  - **Exchange:** `/v1/exchange/info`, `/v1/exchange/listings/latest`, `/v1/exchange/market-pairs/latest`, `/v1/exchange/quotes/latest`
  - **Derivatives:** `/v5/cryptocurrency/derivatives/market-pairs/list/latest`, `/v5/derivatives/liquidations/cryptocurrency/list/latest`, `/v5/derivatives/liquidations/exchange/list/latest`, `/v5/exchange/derivatives/list`, `/v5/exchange/derivatives/market-pairs/list/latest`

<h3 id="jul-29-2026-simple-price">Simple Price v2 on Jul 29, 2026</h3>

- `/v2/simple/price` now available to return a lightweight latest price by `id`, `slug`, or `symbol`, with optional market cap, 24h volume, 24h change, and last-updated timestamp. `/v1/simple/price` is deprecated.

<h3 id="jul-29-2026-liquidations">Derivatives liquidations on Jul 29, 2026</h3>

- `/v5/derivatives/liquidations/quotes/latest` now available to return latest aggregate long, short, and total liquidations.
- `/v5/derivatives/liquidations/exchange/list/latest` now available to return latest liquidations by exchange.
- `/v5/derivatives/liquidations/cryptocurrency/list/latest` now available to return latest liquidations by cryptocurrency.

<h3 id="jul-07-2026">Real World Assets on Jul 7, 2026</h3>

- A new Real World Assets category is now available for tokenized equities, commodities, currencies, government securities, ETFs, and real estate:
  - `/v5/real-world-assets/map` now available to map RWA assets to stable `rwa_id`s.
  - `/v5/real-world-assets/info` now available to return static RWA metadata.
  - `/v5/real-world-assets/issuers/list` now available to list token issuers CoinMarketCap tracks for RWA assets.
  - `/v5/real-world-assets/issuers` now available to return a single issuer with its linked tokens.
  - `/v5/real-world-assets/assets/list` now available to return a paginated list of tracked RWA assets with tokenized quotes.
  - `/v5/real-world-assets/market-pairs/list` now available to return market pairs for a given RWA asset.
  - `/v5/real-world-assets/quotes/latest` now available to return latest tokenized quotes for one or more RWA assets.

<h3 id="v3-0-3-on-jun-04-2026">v3.0.3 on Jun 4, 2026</h3>

- `/v5/exchange/derivatives/list` now available to list derivatives exchanges, sorted by 24-hour derivative volume, with open interest, derivative volume, maker/taker fees, and exchange & liquidity scores.
- `/v5/exchange/derivatives/market-pairs/list/latest` now available to get all active derivative market pairs for a given exchange, including open interest, index price, index basis, and funding rate per market.
- `/v5/cryptocurrency/derivatives/market-pairs/list/latest` now available to get all active derivative market pairs for a given cryptocurrency across exchanges, including open interest, index price, index basis, and funding rate per market.

**WebSocket API (Beta)**

Real-time streaming is available at a single endpoint: `wss://pro-stream.coinmarketcap.com/v1` (authenticate with `X-CMC_PRO_API_KEY` or `CMC_PRO_API_KEY` query param).

- **Protocol (v2):** JSON frames use `type` dispatch (`welcome`, `ack`, `data`, `error`, `pong`). Data pushes include `channel`, `params`, `data`, and `ts` (epoch ms). Client methods: `subscribe`, `unsubscribe`, `unsubscribe_all`, `ping`.
- **Market (CEX):** `market@crypto_latest_price` — subscribe with `crypto_ids`. Pushes 14 fields ~5s for the top 500 by rank and ~15s for all other cryptocurrencies. Available on Startup and above.
- **On-chain (DEX):** `onchain@token_agg_event`, `onchain@transaction`, `onchain@liquidity_event`, `onchain@kline`, `onchain@token_metric`, `onchain@pool_metric` (`pool_address`), `onchain@unique_trader`, `onchain@holders_metrics`, `onchain@holder_wallet_update` (`wallet_address`). Subscribe with numeric `platform_id` plus channel-specific params.
- **Chains:** Ethereum, BSC, Solana, Base, and other EVM-compatible chains (holder channels also support additional EVM networks, Solana, and Tron20).
- **Documentation:** [WebSocket Overview](https://coinmarketcap.com/api/documentation/pro-api-websocket/overview), interactive **WebSocket Playground** on the overview page, and full channel schemas under [WebSocket API Reference](https://coinmarketcap.com/api/documentation/pro-api-websocket/cryptocurrency).

<h3 id="v3-0-2-on-apr-30-2026">v3.0.2 on Apr 30, 2026</h3>

- **Keyless Public API** — A new keyless access mode lets developers prototype and evaluate API response shapes without signing up: prefix any supported path with `/public-api`, e.g. `curl "https://pro-api.coinmarketcap.com/public-api/v2/simple/price?symbol=BTC,ETH&convert=USD"`. Includes 19 Standard API endpoints (listings, quotes, fear & greed, indices, etc.).
- **Documentation Improvements** — AI-friendly enhancements including `llms.txt` / `llms-full.txt` support, JSON-LD structured data, `sitemap.md`, improved heading hierarchy, response examples in guides, and MDX-to-Markdown post-processing for LLM readability.

<h3 id="v3-0-1-on-mar-19-2026">v3.0.1 on Mar 19, 2026</h3>

- Migrated the CoinMarketCap Pro API docs to the new documentation site with updated navigation, onboarding guides, workflow pages, and reference entry points.

<h3 id="v2-0-10-on-oct-14-2024">v2.0.10 on Oct 14, 2024</h3>

- `/v3/fear-and-greed/latest` and `/v3/fear-and-greed/historical` now available to get CMC Fear and Greed Index

<h3 id="v2-0-9-on-june-1-2023">v2.0.9 on June 1, 2023</h3>

- `/v1/community/trending/topic` now available to get community trending topics.
- `/v1/community/trending/token` now available to get community trending tokens.

<h3 id="v2-0-8-on-november-25-2022">v2.0.8 on November 25, 2022</h3>

- `/v1/exchange/assets` now available to get exchange assets in the form of token holdings.

<h3 id="v2-0-7-on-september-19-2022">v2.0.7 on September 19, 2022</h3>

- `/v1/content/posts/top` now available to get cryptocurrency-related top posts.
- `/v1/content/posts/latest` now available to get cryptocurrency-related latest posts.
- `/v1/content/posts/comments` now available to get comments of the post.

<h3 id="v2-0-6-on-augest-18-2022">v2.0.6 on Augest 18, 2022</h3>

- `/v1/content/latest` now available to get news/headlines and Alexandria articles.

<h3 id="v2-0-5-on-augest-4-2022">v2.0.5 on Augest 4, 2022</h3>

- `/v1/tools/postman` now API postman collection is available.

<h3 id="v2-0-4-on-october-11-2021">v2.0.4 on October 11, 2021</h3>

- `/v1/cryptocurrency/listings/latest` now includes `volume_change_24h`.
- `/v2/cryptocurrency/quotes/latest` now includes `volume_change_24h`.

<h3 id="v2-0-3-on-october-6-2021">v2.0.3 on October 6, 2021</h3>

- `/v1/cryptocurrency/trending/latest` now supports `time_period` as an optional parameter.

<h3 id="v2-0-2-on-september-13-2021">v2.0.2 on September 13, 2021</h3>

- `/exchange/map` now available to Free tier users.
- `/exchange/info` now available to Free tier users.

<h3 id="v2-0-1-on-september-8-2021">v2.0.1 on September 8, 2021</h3>

- `/exchange/market-pairs/latest` now includes `volume_24h`, `depth_negative_two`, `depth_positive_two` and `volume_percentage`.
- `/exchange/listings/latest` now includes `open_interest`.

<h3 id="v2-0-0-on-august-17-2021">v2.0.0 on August 17, 2021</h3>

- By popular request we have added a number of new useful endpoints !
- `/v1/cryptocurrency/categories` can be used to access a list of categories and their associated coins. You can also filter the list of categories by one or more cryptocurrencies.
- `/v1/cryptocurrency/category` can be used to load only a single category of coins, listing the coins within that category.
- `/v1/cryptocurrency/airdrops` can be used to access a list of CoinMarketCap's free airdrops. This defaults to a status of `ONGOING` but can be filtered to `UPCOMING` or `ENDED`. You can also query for a list of airdrops by cryptocurrency.
- `/v1/cryptocurrency/airdrop` can be used to load a single airdrop and its associated cryptocurrency.
- `/v1/cryptocurrency/trending/latest` can be used to load the most searched for cryptocurrencies within a period of time. This defaults to a `time_period` of the previous `24h`, but can be changed to `30d`, or `7d` for a larger window of time.
- `/v1/cryptocurrency/trending/most-visited` can be used to load the most visited cryptocurrencies within a period of time. This defaults to a `time_period` of the previous `24h`, but can be changed to `30d`, or `7d` for a larger window of time.
- `/v1/cryptocurrency/trending/gainers-losers` can be used to load the biggest gainers & losers within a period of time. This defaults to a `time_period` of the previous `24h`, but can be changed to `30d`, or `7d` for a larger window of time.

<h3 id="v1-28-0-on-august-9-2021">v1.28.0 on August 9, 2021</h3>

- `/v1/cryptocurrency/listings/latest` now includes `market_cap_dominance` and `fully_diluted_market_cap`.
- `/v1/cryptocurrency/quotes/latest` now includes `market_cap_dominance` and `fully_diluted_market_cap`.

<h3 id="v1-27-0-on-january-27-2021">v1.27.0 on January 27, 2021</h3>

- `/v2/cryptocurrency/info` response format changed to allow for multiple coins per symbol.
- `/v2/cryptocurrency/market-pairs/latest` response format changed to allow for multiple coins per symbol.
- `/v2/cryptocurrency/quotes/historical` response format changed to allow for multiple coins per symbol.
- `/v2/cryptocurrency/ohlcv/historical` response format changed to allow for multiple coins per symbol.
- `/v2/tools/price-conversion` response format changed to allow for multiple coins per symbol.
- `/v2/cryptocurrency/ohlcv/latest` response format changed to allow for multiple coins per symbol.
- `/v2/cryptocurrency/price-performance-stats/latest` response format changed to allow for multiple coins per symbol.

<h3 id="v1-26-0-on-january-21-2021">v1.26.0 on January 21, 2021</h3>

- `/v2/cryptocurrency/quotes/latest` response format changed to allow for multiple coins per symbol.

<h3 id="v1-25-0-on-april-17-2020">v1.25.0 on April 17, 2020</h3>

- `/v1.1/cryptocurrency/listings/latest` now includes a more robust `tags` response with slug, name, and category.
- `/cryptocurrency/quotes/historical` and `/cryptocurrency/quotes/latest` now include `is_active` and `is_fiat` in the response.

<h3 id="v1-24-0-on-feb-24-2020">v1.24.0 on Feb 24, 2020</h3>

- `/cryptocurrency/ohlcv/historical` has been modified to include the high and low timestamps.
- `/exchange/market-pairs/latest` now includes `category` and `fee_type` market pair filtering options.
- `/cryptocurrency/listings/latest` now includes `category` and `fee_type` market pair filtering options.

<h3 id="v1-23-0-on-feb-3-2020">v1.23.0 on Feb 3, 2020</h3>

- `/fiat/map` is now available to fetch the latest mapping of supported fiat currencies to CMC IDs.
- `/exchange/market-pairs/latest` now includes `matched_id` and `matched_symbol` market pair filtering options.
- `/cryptocurrency/listings/latest` now provides filter parameters `price_min`, `price_max`, `market_cap_min`, `market_cap_max`, `percent_change_24h_min`, `percent_change_24h_max`, `volume_24h_max`, `circulating_supply_min` and `circulating_supply_max` in addition to the existing `volume_24h_min` filter.

<h3 id="v1-22-0-on-oct-16-2019">v1.22.0 on Oct 16, 2019</h3>

- `/global-metrics/quotes/latest` now additionally returns `total_cryptocurrencies` and `total_exchanges` counts which include inactive projects who's data is still available via API.

<h3 id="v1-21-0-on-oct-1-2019">v1.21.0 on Oct 1, 2019</h3>

- `/exchange/map` now includes `sort` options including `volume_24h`.
- `/cryptocurrency/map` fix for a scenario where `first_historical_data` and `last_historical_data` may not be populated.
- Additional improvements to alphanumeric sorts.

<h3 id="v1-20-0-on-sep-25-2019">v1.20.0 on Sep 25, 2019</h3>

- By popular request you may now configure API plan usage notifications and email alerts in the [Developer Portal](https://pro.coinmarketcap.com/account/notifications).
- `/cryptocurrency/map` now includes `sort` options including `cmc_rank`.

<h3 id="v1-19-0-on-sep-19-2019">v1.19.0 on Sep 19, 2019</h3>

- A new `/blockchain/` category of endpoints is now available with the introduction of our new `/v1/blockchain/statistics/latest` endpoint. This endpoint can be used to poll blockchain statistics data as seen in our [Blockchain Explorer](https://blockchain.coinmarketcap.com/chain/bitcoin).
- Additional platform error codes are now surfaced during HTTP Status Code 401, 402, 403, and 429 scenarios as documented in [Rate limits, errors, and troubleshooting](https://coinmarketcap.com/api/documentation/guides/errors-and-rate-limits).
- OHLCV endpoints using the `convert` option now match historical UTC open period exchange rates with greater accuracy.
- `/cryptocurrency/info` and `/exchange/info` now include the optional `aux` parameter where listing `status` can be requested in the list of supplemental properties.
- `/cryptocurrency/listings/latest` and `/cryptocurrency/quotes/latest`: The accuracy of `percent_change_` conversions was improved when passing non-USD fiat `convert` options.
- `/cryptocurrency/ohlcv/historical` and `/cryptocurrency/quotes/latest` now support relaxed request validation rules via the `skip_invalid` request parameter.
- We also now return a helpful `notice` warning when API key usage is above 95% of daily and monthly API credit usage limits.

<h3 id="v1-18-0-on-aug-28-2019">v1.18.0 on Aug 28, 2019</h3>

- `/key/info` has been added as a new endpoint. It may be used programmatically monitor your key usage compared to the rate limit and daily/monthly credit limits available to your API plan as an alternative to using the [Developer Portal Dashboard](https://pro.coinmarketcap.com/account).
- `/cryptocurrency/quotes/historical` and `/v1/global-metrics/quotes/historical` have new options to make charting tasks easier and more efficient. Use the new `aux` parameter to cut out response properties you don't need and include the new `search_interval` timestamp to normalize disparate historical records against the same `interval` time periods.
- A 4 hour interval option `4h` was added to all historical time series data endpoints.

<h3 id="v1-17-0-on-aug-22-2019">v1.17.0 on Aug 22, 2019</h3>

- `/cryptocurrency/price-performance-stats/latest` has been added as our 21st endpoint! It returns launch price ROI, all-time high / all-time low, and other price stats over several supported time periods.
- `/cryptocurrency/market-pairs/latest` now has the ability to filter all active markets for a cryptocurrency to specific base/quote pairs. Want to return only `BTC/USD` and `BTC/USDT` markets? Just pass `?symbol=BTC&matched_symbol=USD,USDT` or `?id=1&matched_id=2781,825`.
- `/cryptocurrency/market-pairs/latest` now features `sort` options including `cmc_rank` to reproduce the [methodology](https://coinmarketcap.com/methodology/) based sort on pages like [Bitcoin Markets](https://coinmarketcap.com/currencies/bitcoin/#markets).
- `/cryptocurrency/market-pairs/latest` can now return any exchange level CMC notices affecting a market via the new `notice` `aux` parameter.
- `/cryptocurrency/quotes/latest` will now continue to return the last updated price data for cryptocurrency that have transitioned to an `inactive` state instead of returning an HTTP 400 error. These active coins that have gone inactive can easily be identified as having a `num_market_pairs` of `0` and a stale `last_updated` date.
- `/exchange/info` now includes a brief text summary for most exchanges as `description`.

<h3 id="v1-16-0-on-aug-9-2019">v1.16.0 on Aug 9, 2019</h3>

- We've introduced a new partners category of endpoints for convenient access to 3rd party crypto data. [FlipSide Crypto](https://www.flipsidecrypto.com/)'s [Fundamental Crypto Asset Score](https://www.flipsidecrypto.com/fcas-explained) (FCAS) is now available as the first partner integration.
- `/cryptocurrency/listings/latest` now provides a `volume_24h_min` filter parameter. It can be used when a threshold of volume is required like in our [Biggest Gainers and Losers](https://coinmarketcap.com/gainers-losers/) lists.
- `/cryptocurrency/listings/latest` and `/cryptocurrency/quotes/latest` can now return rolling `volume_7d` and `volume_30d` via the supplemental `aux` parameter and sort options by these fields.
- `volume_24h_reported`, `volume_7d_reported`, `volume_30d_reported`, and `market_cap_by_total_supply` are also now available through the `aux` parameter with an additional sort option for the latter.
- `/cryptocurrency/market-pairs/latest` can now provide market price relative to the quote currency. Just pass `price_quote` to the supplemental `aux` parameter. This can be used to display consistent price data for a cryptocurrency across several markets no matter if it is the base or quote in each pair as seen in our [Bitcoin markets](https://coinmarketcap.com/currencies/bitcoin/#markets) price column.
- When requesting a custom `sort` on our list based endpoints, numeric fields like `percent_change_7d` now conveniently return non-applicable `null` values last regardless of sort order.

<h3 id="v1-15-0-on-jul-10-2019">v1.15.0 on Jul 10, 2019</h3>

- `/cryptocurrency/map` and `/v1/exchange/map` now expose a 3rd listing state of `untracked` between `active` and `inactive` as outlined in our [methodology](https://coinmarketcap.com/methodology/). See endpoint documentation for additional details.
- `/cryptocurrency/quotes/historical`, `/cryptocurrency/ohlcv/historical`, and `/exchange/quotes/latest` now support fetching multiple cryptocurrencies and exchanges in the same call.
- `/global-metrics/quotes/latest` now updates more frequently, every minute. It aslo now includes `total_volume_24h_reported`, `altcoin_volume_24h`, `altcoin_volume_24h_reported`, and `altcoin_market_cap`.
- `/global-metrics/quotes/historical` also includes these new dimensions along with historical `active_cryptocurrencies`, `active_exchanges`, and `active_market_pairs` counts.
- We've also added a new `aux` auxiliary parameter to many endpoints which can be used to customize your request. You may request new supplemental data properties that are not returned by default or slim down your response payload by excluding default `aux` fields you don't need in endpoints like `/cryptocurrency/listings/latest`. `/cryptocurrency/market-pairs/latest` and `/exchange/market-pairs/latest` can now supply `market_url`, `currency_name`, and `currency_slug` for each market using this new parameter. `/exchange/listings/latest` can now include the exchange `date_launched`.

<h3 id="v1-14-1-on-jun-14-2019-data-phase-1-methodology-updates">
  v1.14.1 on Jun 14, 2019 - DATA: Phase 1 methodology updates
</h3>

Per our [May 1 announcement](https://blog.coinmarketcap.com/2019/05/01/happy-6th-birthday-data-alliance-block-explorers-and-more/) of the Data Accountability & Transparency Alliance ([DATA](https://coinmarketcap.com/data-transparency-alliance/)), a platform [methodology](https://coinmarketcap.com/methodology/) update was published. No API changes are required but users should take note:

- Exchanges that are not compliant with mandatory transparency requirements (Ability to surface live trade and order book data) will be excluded from VWAP price and volume calculations returned from our `/cryptocurrency/` and `/global-metrics/` endpoints going forward.
- These exchanges will also return a `volume_24h_adjusted` value of 0 from our `/exchange/` endpoints like the exclusions based on market category and fee type. Stale markets (24h or older) will also be excluded. All exchanges will continue to return `exchange_reported` values as reported.
- We welcome you to [learn more about the DATA alliance and become a partner](https://coinmarketcap.com/data-transparency-alliance/).

<h3 id="v1-14-0-on-jun-3-2019">v1.14.0 on Jun 3, 2019</h3>

- `/cryptocurrency/info` now include up to 5 block explorer URLs for each cryptocurrency including our brand new [Bitcoin and Ethereum Explorers](https://blockchain.coinmarketcap.com).
- `/cryptocurrency/info` now provides links to most cryptocurrency white papers and technical documentation! Just reference the `technical_doc` array.
- `/cryptocurrency/info` now returns a `notice` property that may highlight a significant event or condition that is impacting the cryptocurrency or how it is displayed. See the endpoint property description for more details.
- `/exchange/info` also includes a `notice` property. This one may highlight a condition that is impacting the availability of an exchange's market data or the use of the exchange. See the endpoint property description for more details.
- `/exchange/info` now includes the official launch date for each exchange as `date_launched`.
- `/cryptocurrency/market-pairs/latest` and `/exchange/market-pairs/latest` now include market `category` (Spot, Derivatives, or OTC) and `fee_type` (Percentage, No Fees, Transactional Mining, or Unknown) for every market returned.
- `/cryptocurrency/market-pairs/latest` now supports querying by cryptocurrency `slug`.
- `/cryptocurrency/listings/latest` now includes a `market_cap_strict` sort option to apply a strict numeric sort on this field.

<h3 id="v1-13-0-on-may-17-2019">v1.13.0 on May 17, 2019</h3>

- You may now leverage CoinMarketCap IDs for currency `quote` conversions across all endpoints! Just utilize the new `convert_id` parameter instead of the `convert` parameter. Learn more about creating robust integrations with CMC IDs in our [Best practices](https://coinmarketcap.com/api/documentation/guides/best-practices).
- We've updated requesting cryptocurrencies by `slug` to support legacy names from past cryptocurrency rebrands. For example, a request to `/cryptocurrency/quotes/latest?slug=antshares` successfully returns the cryptocurrency by current slug `neo`.
- We've extended the brief text summary included as `description` in `/cryptocurrency/info` to now cover all cryptocurrencies!
- We've added the fetch-by-slug option to `/cryptocurrency/ohlcv/historical`.
- Premium subscription users: On your next billing period we'll conveniently switch to displaying monthly/daily credit usage relative to your monthly billing period instead of calendar month and UTC midnight. Click the `?` on our updated [API Key Usage](https://pro.coinmarketcap.com/account) panel for more details.

<h3 id="v1-12-1-on-may-1-2019">v1.12.1 on May 1, 2019</h3>

- To celebrate CoinMarketCap's 6th anniversary we've upgraded the crypto API to make more of our data available at each tier!
- Our free Basic tier may now access live price conversions via `/tools/price-conversion`.
- Our Builder tier now supports a month of historical price conversions with `/tools/price-conversion` using the `time` parameter. We've also made this plan 12% cheaper at $29/mo with a yearly subscription or $35/mo month-to-month.
- Our Startup tier can now access a month of cryptocurrency OHLCV data via `/cryptocurrency/ohlcv/historical` along with `/tools/price-conversion`.
- Our Growth tier has been upgraded from 1 month to now 3 months of historical market data access across all historical endpoints.
- Our Enterprise, Professional, and Growth tiers now get access to a new #18th endpoint `/cryptocurrency/listings/historical`! Utilize this endpoint to fetch daily historical crypto rankings from the past. We've made historical ranking snapshots available all the way back to 2013!
- All existing accounts and subscribers may take advantage of these updates. If you haven't signed up yet you can check out our updated plans on our [feature comparison page](https://coinmarketcap.com/api/).

<h3 id="v1-12-0-on-apr-28-2019">v1.12.0 on Apr 28, 2019</h3>

- Our API docs now supply API request examples in 7 languages for every endpoint: cURL, Node.js, Python, PHP, Java, C#, and Go.
- Many customer sites format cryptocurrency data page URLs by SEO friendly names like we do here: [coinmarketcap.com/currencies/binance-coin](https://coinmarketcap.com/currencies/binance-coin/). We've made it much easier for these kinds of pages to dynamically reference data from our API. You may now request cryptocurrencies from our `/cryptocurrency/info` and `/cryptocurrency/quotes/latest` endpoints by `slug` as an alternative to `symbol` or `id`. As always, you can retrieve a quick list of every cryptocurrency we support and it's `id`, `symbol`, and `slug` via our `/cryptocurrency/map` endpoint.
- We've increased `convert` limits on historical endpoints once more. You can now request historical market data in up to 3 conversion options at a time like we do internally to display line charts [like this](https://coinmarketcap.com/currencies/0x/#charts). You can now fetch market data converted into your primary cryptocurrency, fiat currency, and a parent platform cryptocurrency (Ethereum in this case) all in one call!

<h3 id="v1-11-0-on-mar-25-2019">v1.11.0 on Mar 25, 2019</h3>

- We now supply a brief text summary for each cryptocurrency in the `description` field of `/cryptocurrency/info`. The majority of top cryptocurrencies include this field with more coming in the future.
- We've made `convert` limits on some endpoints and plans more flexible. Historical endpoints are now allowed 2 price conversion options instead of 1. Professional plan convert limit has doubled from 40 to 80. Enterprise has tripled from 40 to 120.
- CoinMarketCap Market ID: We now return `market_id` in /market-pairs/latest endpoints. Like our cryptocurrency and exchange IDs, this ID can reliably be used to uniquely identify each market _permanently_ as this ID never changes.
- Market symbol overrides: We now supply an `exchange_symbol` in addition to `currency_symbol` for each market pair returned in our /market-pairs/latest endpoints. This allows you to reference the currency symbol provided by the exchange in case it differs from the CoinMarketCap identified symbol that the majority of markets use.

<h3 id="v1-10-1-on-jan-30-2019">v1.10.1 on Jan 30, 2019</h3>

- Our API health status dashboard is now public at http://status.coinmarketcap.com.
- We now conveniently return `market_cap` in our `/cryptocurrency/ohlcv/historical` endpoint so you don't have to make a separately query when fetching historic OHLCV data.
- We've improved the accuracy of percent_change_1h / 24h / 7d calculations when using the `convert` option with our latest cryptocurrency endpoints.
- `/cryptocurrency/market-pairs/latest` now updates more frequently, every 1 minute.
- Contract Address and parent platform metadata changes are reflected on the API much more quickly.

<h3 id="v1-9-0-on-jan-8-2019">v1.9.0 on Jan 8, 2019</h3>

- Did you know there are currently 684 active USD market pairs tracked by CoinMarketCap? You can now pass any [fiat CoinMarketCap ID](https://coinmarketcap.com/api/documentation/guides/standards-and-conventions) to the `/cryptocurrency/market-pairs/latest` `id` parameter to list all active markets across all exchanges for a given fiat currency.
- We've added a new dedicated migration FAQ page for users migrating from our old Public API to the new API [here](https://pro.coinmarketcap.com/migrate). It includes a helpful tutorial link for Excel and Google Sheets users who need help migrating.
- Cryptocurrency and exchange symbol and name rebrands are now reflected in the API much more quickly.

<h3 id="v1-8-0-on-dec-27-2018">v1.8.0 on Dec 27, 2018</h3>

- We now supply the contract address for all cryptocurrencies on token platforms like Ethereum! Look for `token_address` in the `platform` property of our cryptocurrency endpoints like `/cryptocurrency/map` and `/cryptocurrency/listings/latest`.
- All 96 non-USD fiat conversion rates now update every 1 minute like our USD rates! This includes using the `convert` option for all /latest market data endpoints as well as our `/tools/price-conversion` endpoint.

<h3 id="v1-7-0-on-dec-18-2018">v1.7.0 on Dec 18, 2018</h3>

- We've upgraded our fiat (government) currency conversion support from our original 32 to now cover 93 fiat currencies!
- We've also introduced currency conversions for four precious metals: Gold, Silver, Platinum, and Palladium!
- You may pass all 97 fiat currency options to our `/tools/price-conversion` endpoint using either the `symbol` or `id` parameter. Using CMC `id` is always the most robust option. CMC IDs are now included in the [API response format, IDs, and timestamps guide](https://coinmarketcap.com/api/documentation/guides/standards-and-conventions).
- All historical endpoints including our price conversion endpoint with "time" parameter now support historical fiat conversions back to 2013!

<h3 id="v1-6-0-on-dec-4-2018">v1.6.0 on Dec 4, 2018</h3>

- We've rolled out another top requested feature, giving you access to platform metadata for cryptocurrencies that are tokens built on other cryptocurrencies like Ethereum. Look for the new `platform` property on our cryptocurrency endpoints like `/cryptocurrency/listings/latest` and `/cryptocurrency/map`.
- We've also added a **CMC equivalent pages** section to our endpoint docs so you can easily determine which endpoints to use to reproduce functionality on the main coinmarketcap.com website.
- Welcome Public API users! With the migration of our legacy Public API into the Professional API we now have 1 unified API at CMC. This API is now known as the CoinMarketCap API and can always be accessed at [coinmarketcap.com/api](https://coinmarketcap.com/api).

<h3 id="v1-5-0-on-nov-28-2018">v1.5.0 on Nov 28, 2018</h3>

- `/cryptocurrency/ohlcv/historical` now supports hourly OHLCV! Use time_period="hourly" and don't forget to set the "interval" parameter to "hourly" or one of the new hourly interval options.
- `/tools/price-conversion` now supports historical USD conversions.
- We've increased the minute based rate limits for several plans. Growth plan has been upgraded from 30 to 60 calls per minute. Professional from 60 to 90. Enterprise from 90 to 120.
- We now include some customer and data partner logos and testimonials on the CoinMarketCap API site. Visit pro.coinmarketcap.com to check out what our enterprise customers are saying and contact us at api@coinmarketcap.com if you'd like to get added to the list!

<h3 id="v1-4-0-on-nov-20-2018">v1.4.0 on Nov 20, 2018</h3>

- `/tools/price-conversion` can now provide the latest crypto-to-crypto conversions at 1 minute accuracy with extended decimal precision upwards of 8 decimal places.
- `/tools/price-conversion` now supports historical crypto-to-crypto conversions leveraging our closest averages to the specified "time" parameter.
- All of our historical data endpoints now support historical cryptocurrency conversions using the "convert" parameter. The closest reference price for each "convert" option against each historical datapoint is used for each conversion.
- `/global-metrics/quotes/historical` now supports the "convert" parameter.

<h3 id="v1-3-0-on-nov-9-2018">v1.3.0 on Nov 9, 2018</h3>

- The latest UTC day's OHLCV record is now available sooner. 5-10 minutes after each UTC midnight.
- We're now returning a new `vol_24h_adjusted` property on `/exchange/quotes/latest` and `/exchange/listings/latest` and a sort option for the latter so you may now list exchange rankings by CMC adjusted volume as well as exchange reported.
- We are now returning a `tags` property with `/cryptocurrency/listings/latest` with our first tag `mineable` so you know which currencies are mineable. Additional tags will be introduced in the future.
- We've increased the "convert" parameter limit from 32 to 40 for plans that support max conversion limits.

<h3 id="v1-2-0-on-oct-30-2018">v1.2.0 on Oct 30, 2018</h3>

- Our exchange `listing` and `quotes` endpoints now update much more frequently! Every 1 minute instead of every 5 minutes.
- These latest exchange data endpoints also now return `volume_7d / 30d` and `percent_change_volume_24h / 7d / 30d` along with existing data.
- We've updated our documentation for `/exchange/market-pairs/latest` to reflect that it receives updates every 1 minute, not 5, since June.

<h3 id="v1-1-4-on-oct-19-2018">v1.1.4 on Oct 19, 2018</h3>

- We've improved our tiered support inboxes by plan type to answer support requests even faster.
- You may now opt-in to our API mailing list on signup. If you haven't signed up you can [create an account](https://pro.coinmarketcap.com/signup).

<h3 id="v1-1-3-on-oct-12-2018">v1.1.3 on Oct 12, 2018</h3>

- We've increased the rate limit of our free Basic plan from 10 calls a minute to 30.
- We've increased the rate limit of our Builder plan from 15 to 30.

<h3 id="v1-1-2-on-oct-5-2018">v1.1.2 on Oct 5, 2018</h3>

- We've updated our most popular /cryptocurrency/listings/latest endpoint to cost 1 credit per 200 data points instead of 100 to give customers more flexibility.
- By popular request we've introduced a new $33 personal use Builder tier with access to our currency conversion calculator endpoint.
- Our existing commercial use Builder tier has been renamed to Startup. Our free Starter tier has been renamed to Basic.

<h3 id="v1-1-1-on-sept-28-2018">v1.1.1 on Sept 28, 2018</h3>

- We've increased our monthly credit limits for our smaller plans! Existing customers plans have also been updated.
- Our free Starter plan has been upgraded from 6 to 10k monthly credits (66% increase).
- Our Builder plan has been upgraded from 60k to 120k monthly credits (100% increase).
- Our Growth plan has been upgraded from 300 to 500k monthly credits (66% increase).

<h3 id="v1-1-0-on-sept-14-2018">v1.1.0 on Sept 14, 2018</h3>

- We've introduced our first new endpoint since rollout, active day OHLCV for Growth plan and above with `/v1/cryptocurrency/ohlcv/latest`

<h3 id="v1-0-4-on-sept-7-2018">v1.0.4 on Sept 7, 2018</h3>

- Subscription customers with billing renewal issues now receive an alert from our API during usage and an unpublished grace period before access is restricted.
- API Documentation has been improved including an outline of credit usage cost outlined on each endpoint documentation page.

<h3 id="v1-0-3-on-aug-24-2018">v1.0.3 on Aug 24, 2018</h3>- /v1/tools/price-conversion floating
point conversion accuracy was improved. - Added ability to query for non-alphanumeric crypto symbols
like $PAC - Customers may now update their billing card on file with an active Stripe subscription
at pro.coinmarketcap.com/account/plan
