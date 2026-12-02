"""Bilingual support: detection, pinned /lang, English replies and English intent parsing."""
from datetime import datetime
from html import unescape

from ctm.fmt import WIB, compact_usd, wib
from ctm.i18n import detect_text_lang, from_telegram_code, resolve_lang, t
from ctm.intents import parse
from ctm.config import Config
from ctm.handlers import Bot
from ctm.market import MarketService
from ctm.store import Store
from ctm.telegram_bot import TelegramRunner

from test_brief_receipt import mk, ProLike
from test_store_cache_telegram import FakeHTTP


def test_detect_and_resolve():
    assert detect_text_lang("harga BTC berapa?") == "id"
    assert detect_text_lang("what is moving today?") == "en"
    assert detect_text_lang("how much is 2 BTC in IDR?") == "en"
    assert detect_text_lang("/harga BTC") == "id"
    assert detect_text_lang("/price BTC") == "en"
    assert detect_text_lang("/brief") is None  # shared command, no implication
    assert from_telegram_code("en-US") == "en" and from_telegram_code("in") == "id"
    assert from_telegram_code("fr") is None
    assert resolve_lang("en", "id", "harga BTC") == "en"  # pinned wins
    assert resolve_lang(None, "en", "/brief") == "en"  # telegram fallback
    assert resolve_lang(None, None, "/brief") == "id"  # default Indonesian
    assert resolve_lang(None, "id", "what is moving today?") == "en"  # message beats telegram


def test_english_intents():
    assert parse("what is moving today?").name == "movers_up"
    assert parse("how much is 2 BTC in IDR?").name == "convert"
    assert parse("how much is 2 BTC in IDR?").params == {"amount": 2.0, "src": "BTC", "dst": "IDR"}
    assert parse("why did SOL drop?").name == "explain" and parse("why did SOL drop?").symbols == ["SOL"]
    assert parse("is PEPE safe?").name == "token_check" and parse("is PEPE safe?").params["query"] == "PEPE"
    assert parse("what's the price of bitcoin?").name == "price"
    assert parse("how is market sentiment?").name == "sentiment"
    assert parse("compare ETH and SOL").name == "compare"
    assert parse("/source").name == "receipt"
    assert parse("/why btc").name == "explain"
    assert parse("/check pepe").name == "token_check"
    assert parse("/subscribe").name == "subscribe"
    assert parse("/lang en").params == {"lang": "en"}
    assert parse("/bahasa id").params == {"lang": "id"}
    assert parse("/language auto").params == {"lang": "auto"}
    assert parse("/lang").name == "set_lang" and parse("/lang").params == {}


def test_english_price_and_disclaimer_keep_idr(bot):
    out = bot.reply(1, "how much is BTC?")
    assert "Bitcoin" in out and "Rp1.093.496.837" in out and "$59.461,46" in out
    assert "Not financial advice" in out and "NFA/DYOR" in out
    assert "1h" in out and "24h" in out
    assert "other tokens with the symbol BTC" in out
    assert "recorded fixture data" in out  # English DEMO banner


def test_pin_lang_overrides_message_language(bot):
    assert "Language set to <b>English</b>" in bot.reply(2, "/lang en")
    out = bot.reply(2, "harga BTC berapa?")  # Indonesian question, pinned English
    assert "Not financial advice" in out and "Bukan saran investasi" not in out
    assert "Current language: <b>English</b> (pinned)" in bot.reply(2, "/lang")
    assert "follow your messages" in bot.reply(2, "/lang auto")
    out = bot.reply(2, "harga BTC berapa?")
    assert "Bukan saran investasi" in out  # back to auto, Indonesian question


def test_english_explain_brief_receipt_and_not_found():
    b = mk()
    out = b.reply(1, "why did SOL drop?")
    assert "Why did SOL go down?" in out and "Versus BTC" in out
    assert "not in the CMC data" in out and "won't guess" in out
    assert "Source: CMC" in out and "API credits" in out
    rec = unescape(b.reply(1, "/source"))
    assert "Receipt: CoinMarketCap" in rec and "credits 1" in rec and "$CMC_API_KEY" in rec
    assert "Morning Brief" in b.reply(1, "morning brief")
    miss = b.reply(1, "how much is ZZZZ?")
    assert "isn't listed yet" in miss and "/check ZZZZ" in miss


def test_english_token_check_never_says_safe_to_buy(bot):
    out = bot.reply(1, "is PEPE safe?")
    assert "Token check:" in out and "not a guarantee of safety" in out
    assert "safe to buy" not in out.lower()
    assert "Buy/sell tax" in out and "Findings" in out


def test_subscribers_get_the_brief_in_their_language():
    b = mk()
    b.reply(10, "/langganan")  # Indonesian pin via command detection + last_lang
    b.reply(20, "/lang en")
    b.reply(20, "/subscribe")
    morning = datetime(2026, 12, 3, 7, 0, tzinfo=WIB)
    sent = {chat: text for chat, text in b.due_briefs(morning)}
    assert "Pasar Pagi" in sent[10] and "Morning Brief" in sent[20]
    assert "Bukan saran investasi" in sent[10] and "Not financial advice" in sent[20]


def test_telegram_language_code_and_english_rate_limit_copy(bot):
    http = FakeHTTP()
    cfg = Config(allowed_user_ids={42}, user_rate_per_min=5)
    r = TelegramRunner("TOKEN", bot, cfg, session=http)
    r.handle_update({"update_id": 1, "message": {
        "text": "/brief", "chat": {"id": 9}, "from": {"id": 42, "language_code": "en"},
    }})
    assert "Morning Brief" in http.sent[-1][1]["text"]
    r.handle_update({"update_id": 2, "message": {
        "text": "how much is BTC?", "chat": {"id": 9}, "from": {"id": 7, "language_code": "en"},
    }})
    assert http.sent[-1][1]["text"] == "This bot is private 🔒"


def test_fmt_english_units_and_months():
    assert compact_usd(2.05e12, "en") == "$2,05 trillion"
    assert compact_usd(4.12e10, "en") == "$41,20 billion"
    assert compact_usd(2.05e12, "id") == "$2,05 triliun"
    assert wib("2026-12-02T17:47:02.000Z", "en") == "3 Dec 2026 00:47 WIB"
    assert wib("2026-12-02T17:47:02.000Z", "id") == "3 Des 2026 00:47 WIB"


def test_error_and_unavailable_in_english():
    from ctm.cmc import CMCRateLimitError
    from conftest import StrictFixture

    class Boom:
        mode = "pro"

        def get(self, *a, **k):
            raise CMCRateLimitError("x", 429, 1008)

    out = Bot(MarketService(Boom(), Config()), Store(":memory:")).reply(1, "how much is BTC?")
    assert "rate limit" in out and "1 menit" not in out
    b = Bot(MarketService(StrictFixture(trending_available=False), Config()), Store(":memory:"))
    assert "/gainers" in b.reply(1, "what's trending") and "Startup" in b.reply(1, "what's trending")
