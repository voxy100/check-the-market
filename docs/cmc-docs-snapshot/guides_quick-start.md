# Get Started with an API Key

> For the complete CoinMarketCap API documentation index, see [llms.txt](https://coinmarketcap.com/llms.txt). For a single-file dump of all documentation, see [llms-full.txt](https://coinmarketcap.com/llms-full.txt).

Use this page to set up your API key and make a successful authenticated request against the CoinMarketCap Pro API. You'll see the normal authentication flow and the real response shape used across every endpoint.

> **Want to try before signing up?** The [Keyless Public API](https://coinmarketcap.com/api/documentation/pro-api-reference/keyless-public-api) lets you call a curated set of endpoints with no key and no account. This guide sets you up with a key for higher rate limits and the full endpoint catalog.

## What you'll do

1. **Get an API key**

   Sign up for a free Developer Portal account at [pro.coinmarketcap.com/signup](https://pro.coinmarketcap.com/signup).

1. **Make one production request**

   Start with a simple request against the live `pro-api.coinmarketcap.com` domain.

1. **Choose the right next step**

   Use the rest of the docs to find the right endpoint family, workflow, and implementation guidance.

## 1. Get your API key

Create an account at [pro.coinmarketcap.com/signup](https://pro.coinmarketcap.com/signup) or sign in to your existing account in the Developer Portal. Your API key is available from the dashboard. If you are just getting started, the free `Basic` plan is the fastest way to evaluate the API.

## 2. Make your first production request

For a first request, start with `GET /v3/cryptocurrency/listings/latest`. It returns a ranked list of active cryptocurrencies and gives you a good first look at the standard response structure used across the API.

**cURL**

```bash
curl -G 'https://pro-api.coinmarketcap.com/v3/cryptocurrency/listings/latest' \
  --data-urlencode 'start=1' \
  --data-urlencode 'limit=10' \
  --data-urlencode 'convert=USD' \
  -H 'Accept: application/json' \
  -H 'X-CMC_PRO_API_KEY: YOUR_API_KEY'
```

**JavaScript / TypeScript**, with the official SDK [`@coinmarketcap/sdk`](https://www.npmjs.com/package/@coinmarketcap/sdk):

```bash
npm install @coinmarketcap/sdk
export CMC_PRO_API_KEY=YOUR_API_KEY
```

```typescript
import { CoinMarketCap } from "@coinmarketcap/sdk";

const cmc = new CoinMarketCap({ apiKey: process.env.CMC_PRO_API_KEY });

const { data, error } = await cmc.api.cryptocurrency.listingsLatest({
  query: { start: "1", limit: "10", convert: "USD" },
});
if (error) throw error;
console.log(data);
```

**Python**, with the official SDK [`coinmarketcap-sdk`](https://pypi.org/project/coinmarketcap-sdk/):

```bash
pip install coinmarketcap-sdk
export CMC_PRO_API_KEY=YOUR_API_KEY
```

```python
import os

from coinmarketcap import CoinMarketCap

cmc = CoinMarketCap(api_key=os.environ["CMC_PRO_API_KEY"])

result = cmc.cryptocurrency.listings_latest(start="1", limit="10", convert="USD")
print(result)
```

**Go**, with the official SDK [`github.com/OpenCMC/coinmarketcap-api-go/v5`](https://pkg.go.dev/github.com/OpenCMC/coinmarketcap-api-go/v5):

```bash
go get github.com/OpenCMC/coinmarketcap-api-go/v5
export CMC_PRO_API_KEY=YOUR_API_KEY
```

```go
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"

	"github.com/OpenCMC/coinmarketcap-api-go/v5"
)

func main() {
	cmc, err := coinmarketcap.New(coinmarketcap.WithAPIKey(os.Getenv("CMC_PRO_API_KEY")))
	if err != nil {
		log.Fatal(err)
	}

	listings, err := cmc.Cryptocurrency.ListingsLatest(context.Background(), &coinmarketcap.CryptocurrencyListingsLatestParams{
		Start:   coinmarketcap.String("1"),
		Limit:   coinmarketcap.String("10"),
		Convert: coinmarketcap.String("USD"),
	})
	if err != nil {
		log.Fatal(err)
	}

	out, _ := json.MarshalIndent(listings, "", "  ")
	fmt.Println(string(out))
}
```

The SDKs send your key with every request, retry rate-limited and failed requests with backoff, and give you typed responses. See the [TypeScript SDK](https://coinmarketcap.com/api/documentation/developer-tools/sdks/typescript), [Python SDK](https://coinmarketcap.com/api/documentation/developer-tools/sdks/python) and [Go SDK](https://coinmarketcap.com/api/documentation/developer-tools/sdks/go) pages for configuration and error handling.

There is no official Ruby SDK yet. The same request over plain HTTP:

### Ruby

```ruby
require "json"
require "net/http"
require "uri"

uri = URI("https://pro-api.coinmarketcap.com/v3/cryptocurrency/listings/latest")
uri.query = URI.encode_www_form(
  start: "1",
  limit: "10",
  convert: "USD",
)

request = Net::HTTP::Get.new(uri)
request["Accept"] = "application/json"
request["X-CMC_PRO_API_KEY"] = "YOUR_API_KEY"

response = Net::HTTP.start(uri.hostname, uri.port, use_ssl: true) do |http|
  http.request(request)
end

raise "Request failed: #{response.code} #{response.message}" unless response.is_a?(Net::HTTPSuccess)

data = JSON.parse(response.body)
puts JSON.pretty_generate(data)
```

## 3. Understand the response

Most CoinMarketCap API endpoints return:

- `data`: the records you asked for
- `status`: request metadata such as `timestamp`, `credit_count`, `elapsed`, and any error information

For this endpoint, `data` is a ranked list of cryptocurrencies, and each `quote` list has one entry per `convert` currency. A truncated response looks like this:

```json
{
  "status": {
    "timestamp": "2026-10-23T06:37:31.966Z",
    "error_code": "0",
    "error_message": "",
    "elapsed": 8,
    "credit_count": 1
  },
  "data": [
    {
      "id": 1,
      "name": "Bitcoin",
      "symbol": "BTC",
      "slug": "bitcoin",
      "cmc_rank": 1,
      "circulating_supply": 20102234,
      "total_supply": 20102234,
      "max_supply": 21000000,
      "last_updated": "2026-10-23T06:35:00.000Z",
      "quote": [
        {
          "id": 2781,
          "symbol": "USD",
          "price": 81736.12269058356,
          "volume_24h": 29505356812.305153,
          "percent_change_1h": 0.18473003,
          "percent_change_24h": -0.86862664,
          "percent_change_7d": -0.42606058,
          "market_cap": 1643078664578.8203,
          "fully_diluted_market_cap": 1716458576502.25,
          "last_updated": "2026-10-23T06:35:00.000Z"
        }
      ]
    }
  ]
}
```

Once you can successfully fetch and inspect that payload, you are ready to move deeper into the API.

> Important: Do not call the Pro API directly from client-side JavaScript in the browser. Your API key should stay on your backend or another trusted server-side environment.

## 4. Decide where to go next

Use the next page based on what you need:

- [Authentication](https://coinmarketcap.com/api/documentation/guides/authentication) if you want the full authentication model and API key handling details
- [Common workflows](https://coinmarketcap.com/api/documentation/guides/common-workflows) if you want to start from a use case such as latest prices, historical data, exchange data, or DEX data
- [Choose an endpoint](https://coinmarketcap.com/api/documentation/pro-api-reference/endpoint-overview) if you want to browse the API by task and category
- [API response format, IDs, and timestamps](https://coinmarketcap.com/api/documentation/guides/standards-and-conventions) if you want to understand identifiers, bundling, and response structure
- [Rate limits, errors, and troubleshooting](https://coinmarketcap.com/api/documentation/guides/errors-and-rate-limits) if you want to understand the main failure cases early

## Optional: Postman collection

To speed up evaluation and team sharing, you can also use the CoinMarketCap Postman collection. [Read more here](https://coinmarketcap.com/alexandria/article/register-for-coinmarketcap-api).
