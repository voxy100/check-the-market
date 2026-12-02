# Which CoinMarketCap API Endpoint Should I Use?

> For the complete CoinMarketCap API documentation index, see [llms.txt](https://coinmarketcap.com/llms.txt). For a single-file dump of all documentation, see [llms-full.txt](https://coinmarketcap.com/llms-full.txt).

Use this page when you know what you want to build, but you are not yet sure which part of the API to start with. The task chooser below points you to the right API family first. The full category tables remain below if you prefer to browse the API by section.

## Start with your goal

| If you want to...                                          | Start here                                                                                                                                                                           | Typical endpoint patterns                                         |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| Get the latest prices for assets you already know          | [Cryptocurrency](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency)                                                                                                                                  | `quotes/latest`, `price-performance-stats/latest`                 |
| Get a ranked list of top assets by market cap              | [Cryptocurrency](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency)                                                                                                                                  | `listings/latest`, `trending/*`                                   |
| Fetch historical prices or candlestick data                | [Cryptocurrency](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency) and [OHLCV](https://coinmarketcap.com/api/documentation/pro-api-reference/ohlcv)                                                                                            | `quotes/historical`, `ohlcv/historical`                           |
| Look up metadata, IDs, logos, or mappings                  | [Cryptocurrency](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency), [Exchange](https://coinmarketcap.com/api/documentation/pro-api-reference/exchange), and [Tools](https://coinmarketcap.com/api/documentation/pro-api-reference/tools)                                                  | `info`, `map`, `price-conversion`                                 |
| Analyze centralized exchanges and market pairs             | [Exchange](https://coinmarketcap.com/api/documentation/pro-api-reference/exchange)                                                                                                                                              | `info`, `listings/latest`, `market-pairs/latest`, `assets`        |
| Work with DEX tokens, pairs, and on-chain trading activity | [Token](https://coinmarketcap.com/api/documentation/pro-api-reference/token), [Platform](https://coinmarketcap.com/api/documentation/pro-api-reference/platform), and [OHLCV](https://coinmarketcap.com/api/documentation/pro-api-reference/ohlcv)                                                                    | token lookup, pair quotes, pool/liquidity data, OHLCV             |
| Understand the broader market and sentiment                | [Global Metrics](https://coinmarketcap.com/api/documentation/pro-api-reference/global-metrics), [CMC Index](https://coinmarketcap.com/api/documentation/pro-api-reference/cmc-index), [CMC AI](https://coinmarketcap.com/api/documentation/pro-api-reference/cmc-ai), [Content](https://coinmarketcap.com/api/documentation/pro-api-reference/content), and [Community](https://coinmarketcap.com/api/documentation/pro-api-reference/community) | market cap, dominance, indices, AI insights, headlines, trending topics |
| Convert prices or export a Postman helper                  | [Tools](https://coinmarketcap.com/api/documentation/pro-api-reference/tools)                                                                                                                                                    | `price-conversion`, `postman`                                     |

## Quick rules that save time

- Use `listings` endpoints when you want sorted, paginated lists.
- Use `quotes`, `info`, and `market-pairs` endpoints when you already know which assets or exchanges you care about.
- Use `*/latest` for current market data and `*/historical` for time-series data.
- Use `*/info` for descriptive metadata and `*/map` for stable identifiers.
- Use CoinMarketCap IDs when possible; they are more stable than symbols.
- Use the guides for [authentication](https://coinmarketcap.com/api/documentation/guides/authentication), [response format and IDs](https://coinmarketcap.com/api/documentation/guides/standards-and-conventions), and [rate limits and troubleshooting](https://coinmarketcap.com/api/documentation/guides/errors-and-rate-limits).

---

## Browse all API families

The CoinMarketCap API reference is organized into four groups: market data, DEX data, utilities, and legacy endpoints.

### Market Data

Core centralized market data for cryptocurrency prices, exchange volumes, global metrics, news, and community trends.

| Category                                            | Use it for                                                                                          |
| --------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| [Cryptocurrency](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency) | Quotes, listings, OHLCV, market pairs, trending, categories, airdrops, and price performance stats. |
| [Exchange](https://coinmarketcap.com/api/documentation/pro-api-reference/exchange)             | Exchange metadata, rankings, volume quotes, market pairs, and proof-of-reserves assets.             |
| [Real World Assets](https://coinmarketcap.com/api/documentation/pro-api-reference/real-world-assets) | Tokenized equities, commodities, currencies, government securities, ETFs, and real estate — IDs, static metadata, market data, latest and historical quotes, market pairs, and token issuers. |
| [Derivatives](https://coinmarketcap.com/api/documentation/pro-api-reference/derivatives)       | Perpetual and futures market pairs by exchange, with open interest, index price, and funding rate; plus latest liquidations globally, by exchange, and by cryptocurrency.  |
| [CMC AI](https://coinmarketcap.com/api/documentation/pro-api-reference/cmc-ai)                 | Homepage and Coin Detail Page CMC AI questions, answers, and top news, plus a coverage map of which coins currently have content. |
| [Global Metrics](https://coinmarketcap.com/api/documentation/pro-api-reference/global-metrics) | Aggregate market cap, BTC/ETH dominance, total market volume, and historical market-wide views.     |
| [Content](https://coinmarketcap.com/api/documentation/pro-api-reference/content)               | News headlines, Alexandria content, community posts, and post comments.                             |
| [Community](https://coinmarketcap.com/api/documentation/pro-api-reference/community)           | Trending topics and trending tokens driven by community activity.                                   |
| [CMC Index](https://coinmarketcap.com/api/documentation/pro-api-reference/cmc-index)           | CoinMarketCap indices such as CMC 100 and CMC 20.                                                   |
| [Crypto Others](https://coinmarketcap.com/api/documentation/pro-api-reference/crypto-others)   | Latest blockchain statistics for Bitcoin, Litecoin, and Ethereum.                                   |

---

### DEX Data

On-chain DEX trading data across hundreds of decentralized exchanges on Ethereum, Solana, BNB Chain, and more.

| Category                                | Use it for                                                                                                                                                                   |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Token](https://coinmarketcap.com/api/documentation/pro-api-reference/token)       | Token lookup, batch queries, price, liquidity, pools, transactions, trending lists, new tokens, meme tokens, gainers/losers, and security analysis.                         |
| [Platform](https://coinmarketcap.com/api/documentation/pro-api-reference/platform) | Supported blockchain networks and DEX platform details.                                                                                                                      |
| [Holder](https://coinmarketcap.com/api/documentation/pro-api-reference/holder)     | Token holder analytics and distribution data.                                                                                                                                |
| [OHLCV](https://coinmarketcap.com/api/documentation/pro-api-reference/ohlcv)       | Candlestick data and OHLCV price history for DEX pairs.                                                                                                                      |

---

### Utilities

| Category                          | Use it for                                                                         |
| --------------------------------- | ---------------------------------------------------------------------------------- |
| [Tools](https://coinmarketcap.com/api/documentation/pro-api-reference/tools) | Fiat ID maps, API key usage info, price conversion, and Postman collection export. |

---

### Legacy

| Category                                    | Description                                                                                                                             |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| [Deprecated](https://coinmarketcap.com/api/documentation/pro-api-reference/deprecated) | Legacy endpoints retained for backward compatibility. Includes ERC-8056 UI multiplier endpoints, older quote versions, and other archived surfaces. |
