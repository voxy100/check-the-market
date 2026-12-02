from datetime import datetime

from ctm.config import Config
from ctm.fixtures import FixtureCMC
from ctm.fmt import WIB
from ctm.handlers import Bot
from ctm.market import MarketService
from ctm.store import Store


class ProLike(FixtureCMC):
    """Fixture that pretends to be a Pro client and logs credits like CMCClient does."""

    mode = "pro"

    def get(self, path, params=None):
        out = super().get(path, params)
        self.call_log[-1].update(credit_count=1, http_status=200)
        return out


def mk():
    return Bot(MarketService(ProLike(), Config()), Store(":memory:"), Config())


def test_answers_carry_a_receipt_line_with_endpoints_and_credits():
    out = mk().reply(1, "harga btc")
    assert "🧾 Sumber: CMC" in out and "quotes/latest" in out and "kredit API" in out


def test_cached_answer_says_cache_not_new_credits():
    b = mk()
    b.reply(1, "harga btc")
    assert "cache bot" in b.reply(1, "harga btc")


def test_sumber_command_lists_exact_requests():
    b = mk()
    b.reply(3, "/cek pepe")
    from html import unescape

    out = unescape(b.reply(3, "/sumber"))
    assert "curl -s 'https://pro-api.coinmarketcap.com/v1/dex/search?q=pepe" in out and "/v1/dex/security/detail?" in out
    assert "$CMC_API_KEY" in out and "X-CMC_PRO_API_KEY: $CMC_API_KEY" in out
    assert "kredit 1" in out


def test_no_receipt_on_non_data_answers():
    assert "🧾" not in mk().reply(1, "/start")


def test_brief_content_and_intents():
    b = mk()
    out = b.reply(1, "/brief")
    assert "Pasar Pagi" in out and "Fear &amp; Greed" in out and "BTC" in out and "NFA/DYOR" in out
    assert "Pasar Pagi" in b.reply(1, "kasih ringkasan pasar pagi dong")


def test_subscription_and_daily_delivery_once_after_7_wib():
    b = mk()
    assert "07.00 WIB" in b.reply(10, "/langganan")
    assert "sudah berlangganan" in b.reply(10, "/langganan")
    early = datetime(2026, 12, 3, 6, 59, tzinfo=WIB)
    assert b.due_briefs(early) == []
    morning = datetime(2026, 12, 3, 7, 0, tzinfo=WIB)
    sent = b.due_briefs(morning)
    assert len(sent) == 1 and sent[0][0] == 10 and "Pasar Pagi" in sent[0][1]
    assert b.due_briefs(morning) == []  # once per day
    assert len(b.due_briefs(datetime(2026, 12, 4, 8, 0, tzinfo=WIB))) == 1  # next day again
    assert "dihentikan" in b.reply(10, "/berhenti")
    assert b.due_briefs(datetime(2026, 12, 5, 8, 0, tzinfo=WIB)) == []


def test_explain_is_data_only_and_never_guesses_news():
    out = mk().reply(1, "kenapa SOL turun?")
    assert "Kenapa SOL" in out and "Dibanding BTC" in out and "nggak ada di data CMC" in out
    assert "quotes/historical" in out  # receipt names the endpoint used
    assert "berita" in out and "nggak aku tebak" in out
    assert "Kenapa BTC" in mk().reply(1, "/kenapa btc") and "penggerak utama" in mk().reply(1, "/kenapa btc")


def test_explain_unknown_coin_and_no_history():
    assert "Nggak ketemu" in mk().reply(1, "kenapa zzzz naik")
    assert "Nggak ketemu" in mk().reply(1, "kenapa doge naik")  # fixture has no DOGE history -> honest failure


def test_unknown_symbol_points_to_cek_for_dex_tokens():
    out = mk().reply(1, "harga zzzz")
    assert "belum terdaftar" in out and "/cek ZZZZ" in out
