import pytest

from ctm.intents import find_amount, parse, parse_number


@pytest.mark.parametrize("text,name", [
    ("apa yang lagi naik hari ini?", "movers_up"),
    ("yang lagi pump apa", "movers_up"),
    ("apa yang turun hari ini", "movers_down"),
    ("gimana sentimen pasar?", "sentiment"),
    ("fear and greed hari ini", "sentiment"),
    ("coin apa yang baru trending?", "trending"),
    ("top 10 market cap", "top"),
    ("top 5", "top"),
    ("hai", "help"),
    ("ngopi dulu", "unknown"),
])
def test_keyword_intents(text, name):
    assert parse(text).name == name


@pytest.mark.parametrize("text,syms", [
    ("harga BTC berapa?", ["BTC"]),
    ("berapa harga solana sekarang", ["SOL"]),
    ("btc", ["BTC"]),
    ("$pengu", ["PENGU"]),
    ("harga pengu", ["PENGU"]),
    ("harga BTC dan ETH", ["BTC", "ETH"]),
])
def test_price_intents(text, syms):
    it = parse(text)
    assert it.name == "price" and it.symbols == syms


@pytest.mark.parametrize("text", ["bandingkan ETH dan SOL", "eth vs sol", "bagusan ETH atau SOL?"])
def test_compare(text):
    it = parse(text)
    assert it.name == "compare" and it.symbols == ["ETH", "SOL"]


def test_price_when_symbol_present_beats_movers_words():
    assert parse("btc naik atau turun?").name == "price"


@pytest.mark.parametrize("text,params", [
    ("0,5 BTC berapa rupiah?", {"amount": 0.5, "src": "BTC", "dst": "IDR"}),
    ("10 SOL berapa usd", {"amount": 10.0, "src": "SOL", "dst": "USD"}),
    ("500rb dapat berapa SOL?", {"amount": 500000.0, "src": "IDR", "dst": "SOL"}),
    ("Rp1.000.000 jadi berapa btc", {"amount": 1000000.0, "src": "IDR", "dst": "BTC"}),
    ("1 juta rupiah berapa BTC", {"amount": 1000000.0, "src": "IDR", "dst": "BTC"}),
    ("100 usd berapa rupiah", {"amount": 100.0, "src": "USD", "dst": "IDR"}),
])
def test_convert(text, params):
    it = parse(text)
    assert it.name == "convert" and it.params == params


@pytest.mark.parametrize("tok,val", [("1.000.000", 1e6), ("0,5", 0.5), ("0.5", 0.5), ("1,250.75", 1250.75),
                                     ("1.250,75", 1250.75), ("1.000", 1000.0), ("2,5", 2.5), ("12", 12.0)])
def test_parse_number(tok, val):
    assert parse_number(tok) == val


def test_find_amount_units():
    assert find_amount("kabari 1,2 miliar")[0] == 1.2e9
    assert find_amount("500rb")[0] == 500000


def test_commands():
    assert parse("/harga btc eth").symbols == ["BTC", "ETH"]
    assert parse("/harga@CheckTheMarketBot btc").symbols == ["BTC"]
    assert parse("/top 20").params["limit"] == 20
    assert parse("/naik").name == "movers_up"
    assert parse("/sentimen").name == "sentiment"
    assert parse("/bandingkan eth sol").symbols == ["ETH", "SOL"]
    assert parse("/harga").name == "unknown"
    assert parse("/watch btc eth").name == "watch_add"
    assert parse("/konversi 100 usd idr").params == {"amount": 100.0, "src": "USD", "dst": "IDR"}


def test_alerts():
    it = parse("/alert BTC > 1.200.000.000")
    assert (it.name, it.symbols, it.params) == ("alert_add", ["BTC"], {"direction": "above", "price": 1.2e9, "currency": "IDR"})
    it = parse("/alert btc < 60000 usd")
    assert it.params == {"direction": "below", "price": 60000.0, "currency": "USD"}
    it = parse("kabari kalau bitcoin di atas 1,2 miliar")
    assert it.name == "alert_add" and it.params["price"] == 1.2e9
    assert parse("/hapusalert 3").params == {"id": 3}


@pytest.mark.parametrize("text,name", [
    ("what is moving today?", "movers_up"),
    ("why did SOL drop?", "explain"),
    ("is PEPE safe?", "token_check"),
    ("how is market sentiment?", "sentiment"),
])
def test_english_keyword_intents(text, name):
    assert parse(text).name == name
