import pytest

from ctm.cmc import CMCAuthError, CMCRateLimitError, CMCServerError
from ctm.handlers import Bot
from ctm.config import Config
from ctm.store import Store
from ctm.render import DISCLAIMER

Q = ["apa yang lagi naik hari ini?", "harga BTC berapa?", "gimana sentimen pasar?", "coin apa yang baru trending?",
     "bandingkan ETH dan SOL", "top 10 market cap", "500rb dapat berapa SOL?", "/harga btc eth", "/turun"]


@pytest.mark.parametrize("q", Q)
def test_every_price_answer_has_disclaimer_and_source(bot, q):
    out = bot.reply(1, q)
    assert DISCLAIMER in out and "CoinMarketCap" in out


def test_help_and_unknown(bot):
    assert "Contoh" in bot.reply(1, "/start")
    assert "belum paham" in bot.reply(1, "ngopi dulu")
    assert "Contoh" in bot.reply(1, "/harga")


def test_price_shows_idr_and_usd(bot):
    out = bot.reply(1, "harga BTC")
    assert "Rp1.093.496.837" in out and "$59.461,46" in out


def test_unknown_symbol_message(bot):
    assert "Nggak ketemu" in bot.reply(1, "harga zzzz")


def test_demo_banner_in_fixture_mode(bot):
    assert "DEMO" in bot.reply(1, "harga btc")


def test_trending_unavailable_message():
    from conftest import StrictFixture
    from ctm.market import MarketService

    b = Bot(MarketService(StrictFixture(trending_available=False), Config()), Store(":memory:"))
    assert "Startup" in b.reply(1, "lagi trending apa")
    assert "alert" not in b.reply(1, "apa yang naik")  # fallback path works, no crash


@pytest.mark.parametrize("exc,needle", [(CMCRateLimitError("x", 429, 1008), "1 menit"), (CMCAuthError("x", 401, 1001), "akses data"),
                                        (CMCServerError("x", 500, 500), "gangguan"), (RuntimeError("boom"), "error")])
def test_errors_are_friendly_and_leak_nothing(market, exc, needle):
    class Boom:
        mode = "pro"

        def get(self, *a, **k):
            raise exc

    from ctm.market import MarketService

    out = Bot(MarketService(Boom(), Config()), Store(":memory:")).reply(1, "harga btc")
    assert needle in out and "boom" not in out.lower().replace("error", "")


def test_watchlist_flow(bot):
    assert "kosong" in bot.reply(7, "/watchlist")
    assert "Ditambahkan" in bot.reply(7, "/watch btc eth")
    out = bot.reply(7, "/watchlist")
    assert "BTC" in out and "ETH" in out and "Rp" in out
    assert "dihapus" in bot.reply(7, "/unwatch eth")
    assert "ETH" not in bot.reply(7, "/watchlist")
    assert "kosong" in bot.reply(8, "/watchlist")  # per-chat


def test_alert_flow_fires_once(bot, client):
    out = bot.reply(5, "/alert BTC > 1000000000")  # IDR, BTC fixture ~1.09e9 -> already above
    assert "Oke" in out
    assert "#1" in bot.reply(5, "/alerts")
    fired = bot.check_alerts()
    assert len(fired) == 1 and fired[0][0] == 5 and "BTC" in fired[0][1] and DISCLAIMER in fired[0][1]
    assert bot.check_alerts() == []  # one-shot
    assert "Belum ada alert" in bot.reply(5, "/alerts")


def test_alert_not_hit_and_removal(bot):
    bot.reply(5, "/alert BTC > 9999999999999")
    bot.reply(5, "/alert eth < 1 usd")
    assert bot.check_alerts() == []
    assert "dihapus" in bot.reply(5, "/hapusalert 1")
    assert "nggak ketemu" in bot.reply(5, "/hapusalert 99")
    assert "nggak ketemu" in bot.reply(6, "/hapusalert 2")  # other chat can't delete


def test_llm_fallback_used_only_for_unknown(market):
    class L:
        name = "l"
        n = 0

        def complete(self, system, user, *, json_mode=False, max_tokens=400):
            L.n += 1
            return '{"intent": "sentiment"}'

    b = Bot(market, Store(":memory:"), Config(), llm=L())
    assert "Sentimen" in b.reply(1, "bro kondisi dompet crypto gimana nih rasanya")
    assert L.n == 1
    b.reply(1, "harga btc")
    assert L.n == 1  # rules handled it, no LLM call


def test_llm_rewrite_rejected_falls_back_to_deterministic(market):
    class L:
        name = "l"

        def complete(self, system, user, *, json_mode=False, max_tokens=400):
            return "BTC bakal 999.999.999 besok!\n⚠️ NFA/DYOR"

    b = Bot(market, Store(":memory:"), Config(llm_rewrite=True), llm=L())
    out = b.reply(1, "harga btc")
    assert "999.999.999" not in out and "Rp1.093.496.837" in out
