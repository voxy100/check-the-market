"""Market data service: turns CMC responses into small typed objects.

Rules of the house
* Every number in a ``Coin``/``Sentiment`` object comes straight from a CMC response field.
* Prices are fetched in the user's currencies with **one ``convert`` per call**: the free/keyless
  plans reject multiple converts ("Your plan is limited to 1 convert options"), and CMC's percent
  changes inside non-USD quotes are not always consistent, so % changes always come from the USD quote.
* Ranked lists are fetched in USD and the IDR price is attached with one ``quotes/latest?id=..`` call.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from .cache import TTLCache
from .cmc import CMCBadRequest, CMCError, CMCPlanError
from .config import Config

# Used only in the *fallback* movers query (plan without gainers-losers): hide dust coins.
FALLBACK_MIN_MCAP_USD = 50_000_000
FALLBACK_MIN_VOL_USD = 5_000_000


class CMCLike(Protocol):
    mode: str

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]: ...


class FeatureUnavailable(Exception):
    """The endpoint is not on the user's CMC plan (e.g. trending needs Startup+)."""

    def __init__(self, feature: str, detail: str = ""):
        super().__init__(f"{feature}: {detail}")
        self.feature = feature
        self.detail = detail


@dataclass
class Coin:
    id: int
    symbol: str
    name: str
    rank: int | None
    price: dict[str, float | None] = field(default_factory=dict)  # {"IDR":..., "USD":...}
    pct_1h: float | None = None
    pct_24h: float | None = None
    pct_7d: float | None = None
    pct_30d: float | None = None
    market_cap_usd: float | None = None
    volume_24h_usd: float | None = None
    updated: str | None = None  # ISO UTC from CMC
    same_symbol_others: int = 0  # other CMC-listed tokens using the same symbol (lookalike warning)


@dataclass
class Sentiment:
    fng_value: int | None = None
    fng_label: str | None = None
    fng_updated: str | None = None
    total_mcap_usd: float | None = None
    total_volume_usd: float | None = None
    mcap_change_24h: float | None = None  # total_market_cap_yesterday_percentage_change (USD call)
    btc_dominance: float | None = None
    eth_dominance: float | None = None
    altseason: int | None = None
    updated: str | None = None
    missing: list[str] = field(default_factory=list)


@dataclass
class Explanation:
    """Data-only account of a coin's last ~24h, built from /v3/cryptocurrency/quotes/historical (hourly)."""
    symbol: str
    name: str
    start_ts: str
    end_ts: str
    start_price: float
    end_price: float
    change_pct: float  # (end/start - 1) over the window, USD
    high: tuple[str, float]  # (timestamp, price)
    low: tuple[str, float]
    big_hour: tuple[str, float]  # (hour-end timestamp, % change vs previous hourly point) with the largest |move|
    btc_change_pct: float | None  # same window, BTC (None when the coin is BTC)
    volume_change_pct: float | None  # volume_24h at end vs start
    market_cap_change_pct: float | None  # CMC global total market cap vs yesterday
    pct_7d: float | None
    pct_30d: float | None
    rank: int | None


@dataclass
class Conversion:
    amount: float
    src: str
    dst: str
    value: float
    updated: str | None


# ---- parsing helpers -----------------------------------------------------------
def _pick_quote(item: dict[str, Any], cur: str) -> dict[str, Any]:
    """Handle both v3 (quote = list with 'symbol') and v1 (quote = object keyed by currency)."""
    q = item.get("quote")
    if isinstance(q, list):
        for row in q:
            if str(row.get("symbol", "")).upper() == cur:
                return row
        return q[0] if q else {}
    if isinstance(q, dict):
        return q.get(cur) or {}
    return {}


def _f(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def coin_from_item(item: dict[str, Any], cur: str = "USD") -> Coin:
    q = _pick_quote(item, cur)
    return Coin(
        id=int(item["id"]),
        symbol=str(item.get("symbol", "")).upper(),
        name=str(item.get("name", "")),
        rank=item.get("cmc_rank"),
        price={cur: _f(q.get("price"))},
        pct_1h=_f(q.get("percent_change_1h")),
        pct_24h=_f(q.get("percent_change_24h")),
        pct_7d=_f(q.get("percent_change_7d")),
        pct_30d=_f(q.get("percent_change_30d")),
        market_cap_usd=_f(q.get("market_cap")) if cur == "USD" else None,
        volume_24h_usd=_f(q.get("volume_24h")) if cur == "USD" else None,
        updated=q.get("last_updated") or item.get("last_updated"),
    )


class MarketService:
    def __init__(self, client: CMCLike, cfg: Config | None = None, cache: TTLCache | None = None):
        self.client = client
        self.cfg = cfg or Config()
        self.cache = cache or TTLCache()
        self.primary = self.cfg.fiat_primary
        self.secondary = self.cfg.fiat_secondary

    # ---- internals ----------------------------------------------------------------
    def _cached(self, key: tuple, ttl: int, path: str, params: dict[str, Any]) -> dict[str, Any]:
        return self.cache.get_or_set(key, ttl, lambda: self.client.get(path, params))

    def _attach_primary(self, coins: list[Coin]) -> None:
        """Attach the primary fiat (IDR) price to coins that only carry USD."""
        cur = self.primary
        if not coins or cur == self.secondary:
            return
        ids = ",".join(str(c.id) for c in coins)
        body = self._cached(("q-id", ids, cur), self.cfg.ttl_quotes, "/v3/cryptocurrency/quotes/latest",
                            {"id": ids, "convert": cur, "skip_invalid": "true"})
        by_id = {int(x["id"]): x for x in body.get("data", [])}
        for c in coins:
            item = by_id.get(c.id)
            if item:
                c.price[cur] = _f(_pick_quote(item, cur).get("price"))

    # ---- public API ---------------------------------------------------------------
    def resolve_ids(self, symbols: list[str]) -> dict[str, int]:
        """symbol -> CMC id via /v1/cryptocurrency/map, choosing the best-ranked match.

        Why not just call quotes/latest?symbol=BTC: in the v3 response that returns *every*
        cryptocurrency using the symbol (20 rows for BTC+ETH in our test, mostly unranked lookalike
        tokens), not only the biggest one as the docs' symbol note suggests. IDs are also what CMC's
        best-practices page recommends. Results are cached for 6 hours (symbol->id is stable).
        """
        out: dict[str, int] = {}
        todo = []
        for s in symbols:
            hit = self.cache.get(("id", s))
            if hit:
                out[s] = hit
            else:
                todo.append(s)
        if todo:
            body = self.client.get("/v1/cryptocurrency/map", {"symbol": ",".join(todo), "sort": "cmc_rank"})
            best: dict[str, tuple[int, int]] = {}
            dups: dict[str, int] = {}
            for row in body.get("data", []):
                sym, rank = str(row.get("symbol", "")).upper(), row.get("rank")
                if sym in todo:
                    dups[sym] = dups.get(sym, 0) + 1
                if sym in todo and isinstance(rank, (int, float)) and rank > 0:
                    if sym not in best or rank < best[sym][0]:
                        best[sym] = (int(rank), int(row["id"]))
            for sym, (_, cid) in best.items():
                out[sym] = cid
                self.cache.set(("id", sym), cid, 6 * 3600)
                self.cache.set(("dup", sym), max(dups.get(sym, 1) - 1, 0) or -1, 6 * 3600)  # -1 = none (falsy-safe)
        return out

    def quotes(self, symbols: list[str]) -> tuple[list[Coin], list[str]]:
        """Latest quotes for symbols. Returns (coins in request order, symbols not found)."""
        syms = list(dict.fromkeys(s.upper() for s in symbols if s))
        if not syms:
            return [], []
        ids = self.resolve_ids(syms)
        if not ids:
            return [], syms
        id_list = ",".join(str(i) for i in sorted(set(ids.values())))
        body = self._cached(("q-id", id_list, self.secondary), self.cfg.ttl_quotes, "/v3/cryptocurrency/quotes/latest",
                            {"id": id_list, "convert": self.secondary, "skip_invalid": "true"})
        by_id = {int(x["id"]): coin_from_item(x, self.secondary) for x in body.get("data", [])}
        coins = [by_id[ids[s]] for s in syms if s in ids and ids[s] in by_id]
        for c in coins:
            n = self.cache.get(("dup", c.symbol)) or 0
            c.same_symbol_others = max(n, 0)
        self._attach_primary(coins)
        return coins, [s for s in syms if s not in ids or ids[s] not in by_id]

    def top(self, n: int = 10) -> list[Coin]:
        n = max(1, min(n, 50))
        body = self._cached(("top", n, self.secondary), self.cfg.ttl_listings, "/v3/cryptocurrency/listings/latest",
                            {"start": 1, "limit": n, "convert": self.secondary})
        coins = [coin_from_item(x, self.secondary) for x in body.get("data", [])]
        self._attach_primary(coins)
        return coins

    def movers(self, direction: str = "up", n: int = 5) -> tuple[list[Coin], str]:
        """Biggest 24h gainers/losers. Returns (coins, source) where source is
        'gainers-losers' (/v1/cryptocurrency/trending/gainers-losers) or 'listings-fallback'."""
        n = max(1, min(n, 20))
        sort_dir = "desc" if direction == "up" else "asc"
        try:
            body = self._cached(("movers", direction, n, self.secondary), self.cfg.ttl_movers,
                                "/v1/cryptocurrency/trending/gainers-losers",
                                {"start": 1, "limit": n, "time_period": "24h", "convert": self.secondary,
                                 "sort": "percent_change_24h", "sort_dir": sort_dir})
            source = "gainers-losers"
        except CMCPlanError:
            # Plan without gainers-losers. Do NOT combine sort=percent_change_24h with *_min filters:
            # in our live tests that returns an empty `data` list (HTTP 200, credit charged). So filter
            # server-side, then sort the (<=300 row, 1 credit) page locally.
            body = self._cached(("movers-fb", self.secondary), self.cfg.ttl_movers,
                                "/v3/cryptocurrency/listings/latest",
                                {"start": 1, "limit": 300, "convert": self.secondary,
                                 "market_cap_min": FALLBACK_MIN_MCAP_USD, "volume_24h_min": FALLBACK_MIN_VOL_USD})
            rows = [x for x in body.get("data", []) if _f(_pick_quote(x, self.secondary).get("percent_change_24h")) is not None]
            rows.sort(key=lambda x: _pick_quote(x, self.secondary)["percent_change_24h"], reverse=(direction == "up"))
            body = {"data": rows[:n]}
            source = "listings-fallback"
        coins = [coin_from_item(x, self.secondary) for x in body.get("data", [])]
        # a "naik" list must only contain risers and a "turun" list only fallers (a thin day can have fewer than n)
        coins = [c for c in coins if c.pct_24h is not None and (c.pct_24h > 0 if direction == "up" else c.pct_24h < 0)]
        self._attach_primary(coins)
        return coins, source

    def trending(self, n: int = 5) -> list[Coin]:
        n = max(1, min(n, 20))
        try:
            body = self._cached(("trend", n, self.secondary), self.cfg.ttl_trending,
                                "/v1/cryptocurrency/trending/latest",
                                {"start": 1, "limit": n, "time_period": "24h", "convert": self.secondary})
        except CMCPlanError as e:
            raise FeatureUnavailable("trending", str(e)) from e
        coins = [coin_from_item(x, self.secondary) for x in body.get("data", [])]
        self._attach_primary(coins)
        return coins

    def sentiment(self) -> Sentiment:
        s = Sentiment()
        ttl = self.cfg.ttl_sentiment
        try:
            d = self._cached(("fng",), ttl, "/v3/fear-and-greed/latest", {}).get("data") or {}
            s.fng_value, s.fng_label, s.fng_updated = d.get("value"), d.get("value_classification"), d.get("update_time")
        except CMCError:
            s.missing.append("fear_greed")
        try:
            d = self._cached(("gm", "USD"), ttl, "/v1/global-metrics/quotes/latest", {"convert": "USD"}).get("data") or {}
            q = (d.get("quote") or {}).get("USD") or {}
            s.total_mcap_usd = _f(q.get("total_market_cap"))
            s.total_volume_usd = _f(q.get("total_volume_24h"))
            s.mcap_change_24h = _f(q.get("total_market_cap_yesterday_percentage_change"))
            s.btc_dominance, s.eth_dominance = _f(d.get("btc_dominance")), _f(d.get("eth_dominance"))
            s.updated = q.get("last_updated") or d.get("last_updated")
        except CMCError:
            s.missing.append("global_metrics")
        try:
            d = self._cached(("alt",), ttl, "/v1/altcoin-season-index/latest", {}).get("data") or {}
            s.altseason = d.get("altcoin_index")
        except CMCError:
            s.missing.append("altcoin_season")
        if len(s.missing) == 3:
            raise CMCError("sentiment data unavailable")
        return s

    def explain(self, symbol: str) -> Explanation:
        """Why did it move? Only what CMC data shows: own hourly path vs BTC vs total market. No news, no guessing."""
        symbol = symbol.upper()
        ids = self.resolve_ids([symbol])
        if symbol not in ids:
            raise CMCBadRequest(f"unknown symbol {symbol}", 400, 400)
        cid = ids[symbol]
        want = [cid] if cid == 1 else [cid, 1]
        from datetime import datetime, timezone

        end = datetime.now(timezone.utc).replace(microsecond=0, second=0)
        body = self._cached(("hist", tuple(want), end.strftime("%Y%m%d%H") + str(end.minute // 15)), self.cfg.ttl_quotes * 10,
                            "/v3/cryptocurrency/quotes/historical",
                            {"id": ",".join(map(str, want)), "interval": "1h", "count": 25, "convert": "USD",
                             "time_end": end.strftime("%Y-%m-%dT%H:%M:%SZ")})
        data = body.get("data") or {}
        row = data.get(str(cid)) or {}
        pts = [(q["timestamp"], q["quote"]["USD"]) for q in row.get("quotes", []) if (q.get("quote") or {}).get("USD", {}).get("price")]
        if len(pts) < 3:
            raise CMCBadRequest("not enough history", 400, 400)
        prices = [(t, u["price"]) for t, u in pts]
        start, last = prices[0], prices[-1]
        hi, lo = max(prices, key=lambda x: x[1]), min(prices, key=lambda x: x[1])
        moves = [(prices[i][0], (prices[i][1] / prices[i - 1][1] - 1) * 100) for i in range(1, len(prices))]
        big = max(moves, key=lambda x: abs(x[1]))
        btc = None
        if cid != 1:
            b = [u["price"] for _, u in [(q["timestamp"], q["quote"]["USD"]) for q in (data.get("1") or {}).get("quotes", [])] if u.get("price")]
            if len(b) >= 2:
                btc = (b[-1] / b[0] - 1) * 100
        v0, v1 = pts[0][1].get("volume_24h"), pts[-1][1].get("volume_24h")
        vol = ((v1 / v0 - 1) * 100) if v0 and v1 else None
        try:  # one cheap call (global metrics, USD), not the whole sentiment bundle
            g = self._cached(("gm", "USD"), self.cfg.ttl_sentiment, "/v1/global-metrics/quotes/latest", {"convert": "USD"})
            mcap = _f((((g.get("data") or {}).get("quote") or {}).get("USD") or {}).get("total_market_cap_yesterday_percentage_change"))
        except CMCError:
            mcap = None
        u = pts[-1][1]
        return Explanation(symbol, str(row.get("name", symbol)), start[0], last[0], start[1], last[1],
                           (last[1] / start[1] - 1) * 100, hi, lo, big, btc, vol, mcap,
                           _f(u.get("percent_change_7d")), _f(u.get("percent_change_30d")), None)

    def convert(self, amount: float, src: str, dst: str) -> Conversion:
        src, dst = src.upper(), dst.upper()
        body = self._cached(("conv", amount, src, dst), self.cfg.ttl_quotes, "/v2/tools/price-conversion",
                            {"amount": amount, "symbol": src, "convert": dst})
        row = (body.get("data") or [{}])[0]
        q = (row.get("quote") or {}).get(dst) or {}
        value = _f(q.get("price"))
        if value is None:
            raise CMCBadRequest(f"no conversion for {src}->{dst}")
        return Conversion(amount, src, dst, value, q.get("last_updated"))
