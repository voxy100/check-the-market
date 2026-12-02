import pytest

from ctm import render
from ctm.cache import TTLCache
from ctm.cmc import CMCBadRequest
from ctm.fixtures import FixtureCMC
from ctm.intents import parse
from ctm.tokens import TokenChecker, is_address

ETH = "0x6982508145454ce325ddbe47a25d4ec3d2311933"


@pytest.fixture
def checker():
    return TokenChecker(FixtureCMC(), TTLCache())


def test_is_address():
    assert is_address(ETH) and is_address("PEPEqnuuCDbBC89p1u9vpnP1KQ2oj1xTcQBsjt9X55m")
    assert not is_address("PEPE") and not is_address("0x123")


def test_name_query_picks_deepest_liquidity_and_lists_lookalikes(checker):
    r = checker.check("pepe")
    assert r.chosen.chain == "Ethereum" and r.chosen.address == ETH
    assert r.same_symbol_total == 5  # 5 different 'PEPE' tokens on 4 chains in the recorded search
    assert {o.chain for o in r.others} <= {"Solana", "TRON", "Base"} and len(r.others) == 3


def test_address_query_exact_match_only_and_flags_same_address_other_chains(checker):
    r = checker.check(ETH)
    assert r.chosen.address == ETH and set(r.same_addr_chains) == {"PulseChain", "Unichain"}
    assert checker.check("0xdeadbeef00000000000000000000000000000000").chosen is None


def test_security_and_token_fields_parsed(checker):
    r = checker.check(ETH)
    assert r.security_level == "safe" and r.scanner_source == "BINANCE" and (r.buy_tax, r.sell_tax) == ("0", "0")
    assert r.checks_total == 16 and [f.risk_code for f in r.findings] == ["blacklist_function"]
    assert r.renounced is True and r.holders is None  # API returns '0' holders for PEPE -> unknown, not 0
    assert "Binance" in r.cex_listings and r.explorer_url.startswith("https://etherscan.io/token/")
    assert r.chosen.liquidity_usd > 1e7


def test_solana_security_display_flags(checker):
    r = checker.check("pepe", chain="sol")
    assert r.chosen.chain == "Solana" and r.display["rugPullStatus"] == "No"


def test_partial_failure_degrades_instead_of_crashing():
    class NoTok(FixtureCMC):
        def get(self, path, params=None):
            if path == "/v1/dex/token":
                raise CMCBadRequest("nope", 400, 400)
            return super().get(path, params)

    r = TokenChecker(NoTok(), TTLCache()).check(ETH)
    assert r.unavailable == ["token"] and r.security_level == "safe"
    assert "Level scanner" in render.render_token(r)


def test_render_never_says_safe_to_buy_and_has_disclaimer(checker):
    out = render.render_token(checker.check("pepe"), now_ms=1_796_000_000_000)
    assert "bukan jaminan aman" in out and "NFA/DYOR" in out and "3 tahun" in out
    assert "aman untuk dibeli" not in out.lower()
    assert "Kandidat lain" in out and "5 token bersimbol PEPE" in out


def test_render_not_found(checker):
    assert "Nggak ketemu token" in render.render_token(checker.check("zzzznothing"))


def test_each_scanner_level_has_a_label():
    from ctm.tokens import TokenReport, Candidate

    c = Candidate("Ethereum", 1, "X", "X", "0x" + "1" * 40, 1.0, 1.0, 1.0)
    out = render.render_token(TokenReport("x", chosen=c, security_level="high_risk", checks_total=3))
    assert "⚠️ high_risk" in out
    out = render.render_token(TokenReport("x", chosen=c, security_level="unknown"))
    assert "❓ unknown" in out


@pytest.mark.parametrize("text,query,chain", [
    ("aman nggak token PEPE?", "PEPE", None),
    ("/cek pepe sol", "pepe", "sol"),
    (f"cek kontrak {ETH}", ETH, None),
    (f"/cek {ETH} bsc", ETH, "bsc"),
    ("apakah $WIF scam?", "WIF", None),
])
def test_token_intent_parsing(text, query, chain):
    it = parse(text)
    assert it.name == "token_check" and it.params == {"query": query, "chain": chain}


def test_token_intent_does_not_hijack_prices():
    assert parse("harga btc").name == "price"
    assert parse("/cek").name == "unknown"
