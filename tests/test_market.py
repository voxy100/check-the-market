import pytest

from ctm.cache import TTLCache
from ctm.cmc import CMCPlanError
from ctm.config import Config
from ctm.fixtures import FixtureCMC
from ctm.market import FeatureUnavailable, MarketService

from conftest import StrictFixture


def test_symbol_resolves_to_best_ranked_not_lookalike(market):
    # fixtures include 18 real lookalike tokens that share the BTC/ETH symbols
    ids = market.resolve_ids(["BTC", "ETH"])
    assert ids == {"BTC": 1, "ETH": 1027}


def test_quotes_have_idr_and_usd_and_only_one_convert_per_call(market, client):
    coins, missing = market.quotes(["btc", "eth", "nopecoin"])
    assert [c.symbol for c in coins] == ["BTC", "ETH"] and missing == ["NOPECOIN"]
    btc = coins[0]
    assert btc.price["USD"] > 1000 and btc.price["IDR"] > 1e8 and btc.rank == 1
    converts = [c["params"].get("convert") for c in client.call_log if "convert" in c["params"]]
    assert set(converts) == {"USD", "IDR"} and all("," not in x for x in converts)


def test_quotes_cached_second_call_makes_no_requests(market, client):
    market.quotes(["BTC"])
    n = len(client.call_log)
    market.quotes(["BTC"])
    assert len(client.call_log) == n


def test_all_unknown_symbols(market):
    coins, missing = market.quotes(["zzzz"])
    assert coins == [] and missing == ["ZZZZ"]


def test_top_returns_ranked_with_both_currencies(market):
    top = market.top(10)
    assert [c.rank for c in top] == list(range(1, 11))
    assert all(c.price["IDR"] and c.price["USD"] for c in top)


def test_movers_uses_gainers_losers_endpoint():
    cl = StrictFixture()
    m = MarketService(cl, Config(), TTLCache())
    coins, source = m.movers("up", 3)
    assert source == "gainers-losers" and coins[0].symbol == "ALPH" and coins[0].pct_24h == 31.5
    assert "/v1/cryptocurrency/trending/gainers-losers" in [c["path"] for c in cl.call_log]
    down, _ = m.movers("down", 1)
    assert down[0].symbol == "GAM"


def test_movers_fall_back_to_listings_when_plan_lacks_endpoint():
    cl = StrictFixture(trending_available=False)
    m = MarketService(cl, Config(), TTLCache())
    coins, source = m.movers("up", 3)
    assert source == "listings-fallback"
    fb = [c for c in cl.call_log if c["path"] == "/v3/cryptocurrency/listings/latest"][0]["params"]
    # never combine sort=percent_change_24h with *_min filters (returns empty data live); sort locally
    assert "sort" not in fb and fb["market_cap_min"] and fb["volume_24h_min"]
    pcts = [c.pct_24h for c in coins]
    assert pcts == sorted(pcts, reverse=True)


def test_trending_plan_error_becomes_feature_unavailable():
    m = MarketService(StrictFixture(trending_available=False), Config(), TTLCache())
    with pytest.raises(FeatureUnavailable):
        m.trending()


def test_trending_v1_quote_object_parsed(market):
    coins = market.trending(3)
    assert coins[0].symbol == "TRN1" and coins[0].price["USD"] == 2.5 and coins[0].price["IDR"] > 1000


def test_sentiment_all_fields(market):
    s = market.sentiment()
    assert s.fng_value == 11 and s.fng_label == "Extreme fear"
    assert 50 < s.btc_dominance < 70 and s.altseason == 62 and s.total_mcap_usd > 1e12


def test_sentiment_partial_failure_degrades():
    class Flaky(FixtureCMC):
        def get(self, path, params=None):
            if "fear" in path:
                raise CMCPlanError("no", 403, 1006)
            return super().get(path, params)

    s = MarketService(Flaky(), Config(), TTLCache()).sentiment()
    assert s.fng_value is None and s.missing == ["fear_greed"] and s.btc_dominance


def test_convert_both_directions(market):
    c = market.convert(1_000_000, "IDR", "BTC")
    assert c.value > 0 and c.dst == "BTC"
    d = market.convert(1, "BTC", "IDR")
    assert d.value > 1e8




def test_movers_never_mix_directions(market):
    up, _ = market.movers("up", 5)
    down, _ = market.movers("down", 5)
    assert up and all(c.pct_24h > 0 for c in up)
    assert all(c.pct_24h < 0 for c in down)


def test_explain_numbers_come_from_the_history_series(market):
    e = market.explain("sol")
    assert e.symbol == "SOL" and e.btc_change_pct is not None
    assert e.low[1] <= e.start_price <= e.high[1] and e.low[1] <= e.end_price <= e.high[1]
    assert abs(e.change_pct - (e.end_price / e.start_price - 1) * 100) < 1e-9
    b = market.explain("btc")
    assert b.btc_change_pct is None  # BTC is the benchmark itself
