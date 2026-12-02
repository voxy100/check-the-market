# Best Practices

This page covers the patterns that help CoinMarketCap API integrations stay stable, efficient, and cost-effective at scale. Follow these recommendations before shipping to production, especially if you serve a large user base.

## Use CoinMarketCap ID instead of cryptocurrency symbol

Utilizing common cryptocurrency symbols to reference cryptocurrencies on the API is easy and convenient but brittle. Many cryptocurrencies have the same symbol — for example, there are currently multiple cryptocurrencies that commonly refer to themselves by the symbol HOT. Cryptocurrency symbols also often change with cryptocurrency rebrands. When fetching cryptocurrency by a symbol that matches several active cryptocurrencies, the API returns the one with the highest market cap at the time of the query.

To ensure you always target the cryptocurrency you expect, use permanent CoinMarketCap IDs. These IDs are used reliably by numerous mission critical platforms and *never change*.

Call `/cryptocurrency/map` to receive a list of all active currencies mapped to the unique `id` property. This map also includes other typical identifying properties like `name`, `symbol` and platform `token_address` that can be cross referenced. In cryptocurrency calls you would then send, for example `id=1027`, instead of `symbol=ETH`.

> **Recommendation:** Any production code should use CoinMarketCap IDs for cryptocurrencies, exchanges, and markets to future-proof your integration.

## Use the right endpoints for the job

`/cryptocurrency/listings/latest` and `/cryptocurrency/quotes/latest` return the same crypto data but in different formats. The former is for requesting paginated and ordered lists of *all* cryptocurrencies while the latter is for selectively requesting only the specific cryptocurrencies you require. Many endpoints follow this pattern — let the design of these endpoints work for you.

| If you need... | Use this |
|----------------|----------|
| A ranked or filtered market list | `listings/latest` |
| Data for a known set of assets | `quotes/latest` |
| Stable IDs for downstream requests | `map` |
| Metadata such as logos and links | `info` |

## Implement a caching strategy if needed

There are standard legal data safeguards built into the [Commercial User Terms](https://pro.coinmarketcap.com/user-agreement-commercial) that application developers should keep in mind. These Terms help prevent unauthorized scraping and redistributing of CMC data but are intentionally worded to allow legitimate local caching of market data to support the operation of your application. If your application has a significant user base and you are concerned with staying within the call credit and API throttling limits of your subscription plan, consider implementing a data caching strategy.

For example, instead of making a `/cryptocurrency/quotes/latest` call every time one of your application's users needs to fetch market rates, you could pre-fetch and cache the market data your product actually needs on a schedule. If your app only shows a top-market view, a `/cryptocurrency/listings/latest?limit=5000` request may be enough. If you need broader market coverage, paginate through multiple listings requests or combine listings with targeted quotes requests. Then, anytime one of your application's users needs to load a custom list of cryptocurrencies, you could simply pull this cached market data from your local store without the overhead of additional calls.

## Code defensively for a robust integration

Since the API is versioned, any breaking request or response format change would only be introduced through new versions of each endpoint. However, existing endpoints may still introduce new convenience properties over time.

- Parse the API response as JSON using a proper JSON parser, not regular expressions or string matching.
- Explicitly parse only the response properties you require so that new fields returned in the future are ignored.
- Add robust field validation to your response parsing. Wrap complex field parsing (like dates) in try/catch statements to minimize the impact of unexpected values.
- Implement retry with exponential backoff for your REST API call logic. If your HTTP request is rate limited (HTTP 429) or encounters an unexpected server-side condition (HTTP 5xx), your code should automatically recover and try again. Libraries: [node-retry](https://github.com/tim-kos/node-retry) for Node, [backoff](https://github.com/litl/backoff) for Python.

## Reach out and upgrade your plan

If you're uncertain how to best implement the CoinMarketCap API in your application or your needs outgrow the current self-serve subscription tiers, contact api@coinmarketcap.com. The team can review your needs and budget and may be able to tailor a custom enterprise plan.
