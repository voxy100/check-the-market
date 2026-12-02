import json

import pytest

from ctm.guard import numbers, numbers_supported, sanitize_html
from ctm.llm import (LLMUnavailable, NullProvider, OpenAICompatProvider, build_llm, parse_intent_llm,
                           rewrite_answer, validate_intent)
from ctm.config import Config

SRC = "Bitcoin (BTC) #1\n💰 Rp1.093.496.837 • $59.461,46\n1j -0,36% | 24j -1,91%\n⚠️ NFA/DYOR. Bukan saran investasi.\nData: CoinMarketCap • 3 Des 2026 00:48 WIB"


class Fake:
    name = "fake"

    def __init__(self, out):
        self.out = out
        self.prompts = []

    def complete(self, system, user, *, json_mode=False, max_tokens=400):
        self.prompts.append((system, user))
        if isinstance(self.out, Exception):
            raise self.out
        return self.out


def test_numbers_normalised():
    assert numbers("Rp1.093.496.837 dan $59.461,46 dan 0,05") == {"1093496837", "5946146", "5"}


def test_numbers_supported_subset():
    assert numbers_supported("BTC Rp1.093.496.837 turun 1,91%", SRC)
    assert not numbers_supported("BTC Rp1.200.000.000", SRC)


def test_sanitize_html_allows_only_b_i():
    out = sanitize_html("<b>ok</b> <script>x</script> 1 < 2 <i>hi</i>")
    assert "<b>ok</b>" in out and "<i>hi</i>" in out and "<script>" not in out and "< 2" not in out


def test_validate_intent_whitelist_and_clamps():
    assert validate_intent({"intent": "price", "symbols": ["btc", "$eth", "bad sym!"]}).symbols == ["BTC", "ETH"]
    assert validate_intent({"intent": "top", "limit": 9999}).params["limit"] == 50
    assert validate_intent({"intent": "drop_database"}) is None
    assert validate_intent({"intent": "price", "symbols": []}) is None
    assert validate_intent({"intent": "compare", "symbols": ["BTC"]}) is None
    c = validate_intent({"intent": "convert", "amount": "2", "src": "btc", "dst": "idr"})
    assert c.params == {"amount": 2.0, "src": "BTC", "dst": "IDR"} and c.symbols == ["BTC"]


def test_state_changing_intents_never_from_llm():
    assert validate_intent({"intent": "alert_add", "symbols": ["BTC"]}) is None
    assert validate_intent({"intent": "watch_add", "symbols": ["BTC"]}) is None


def test_parse_intent_llm_json_and_failure():
    it = parse_intent_llm(Fake('noise {"intent": "sentiment"} noise'), "gimana mood pasar nih bro")
    assert it.name == "sentiment" and it.source == "llm"
    assert parse_intent_llm(Fake("not json"), "x") is None
    assert parse_intent_llm(Fake(LLMUnavailable("down")), "x") is None


def test_rewrite_accepts_when_numbers_match():
    good = "<b>Bitcoin</b> lagi Rp1.093.496.837 / $59.461,46, 24j -1,91%.\n⚠️ NFA/DYOR. Bukan saran investasi."
    assert rewrite_answer(Fake(good), "harga btc", SRC) == good


def test_rewrite_rejects_invented_number():
    bad = "Bitcoin Rp1.093.496.837, target Rp2.000.000.000 minggu depan!\n⚠️ NFA/DYOR."
    assert rewrite_answer(Fake(bad), "harga btc", SRC) is None


def test_rewrite_rejects_missing_disclaimer_and_llm_down():
    assert rewrite_answer(Fake("Bitcoin Rp1.093.496.837"), "q", SRC) is None
    assert rewrite_answer(Fake(LLMUnavailable("x")), "q", SRC) is None


def test_build_llm_selection():
    assert isinstance(build_llm(Config()), NullProvider)
    assert isinstance(build_llm(Config(llm_provider="openai_compat", llm_model="m")), OpenAICompatProvider)
    with pytest.raises(ValueError):
        build_llm(Config(llm_provider="nope"))
    with pytest.raises(LLMUnavailable):
        NullProvider().complete("s", "u")


def test_openai_compat_request_shape():
    class R:
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "hi"}}]}

    class S:
        def post(self, url, json=None, headers=None, timeout=None):
            self.url, self.body, self.headers = url, json, headers
            return R()

    s = S()
    p = OpenAICompatProvider("https://x/v1/", "KEY", "mdl", session=s)
    assert p.complete("sys", "usr", json_mode=True) == "hi"
    assert s.url == "https://x/v1/chat/completions" and s.body["model"] == "mdl" and s.headers["Authorization"] == "Bearer KEY"
    assert s.body["response_format"] == {"type": "json_object"} and s.body["temperature"] == 0
