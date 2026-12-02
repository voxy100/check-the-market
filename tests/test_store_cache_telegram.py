import logging

from ctm.cache import TTLCache
from ctm.config import Config
from ctm.store import MAX_ALERTS, Store
from ctm.telegram_bot import RateLimiter, TelegramRunner


def test_cache_ttl():
    t = [0.0]
    c = TTLCache(clock=lambda: t[0])
    c.set("k", 1, ttl=10)
    assert c.get("k") == 1
    t[0] = 11
    assert c.get("k") is None


def test_cache_get_or_set_calls_once():
    c, n = TTLCache(), [0]

    def f():
        n[0] += 1
        return "v"

    c.get_or_set("a", 60, f)
    c.get_or_set("a", 60, f)
    assert n[0] == 1


def test_store_limits_and_isolation():
    s = Store(":memory:")
    assert s.watch_add(1, ["BTC", "BTC", "ETH"]) == ["BTC", "ETH"]
    assert s.watch_list(2) == []
    for i in range(MAX_ALERTS):
        assert s.alert_add(1, "BTC", "above", 1 + i, "USD")
    assert s.alert_add(1, "BTC", "above", 99, "USD") is None


def test_ratelimiter():
    r = RateLimiter(2)
    assert r.allow(1, 0) and r.allow(1, 1) and not r.allow(1, 2)
    assert r.allow(2, 2) and r.allow(1, 61)


class FakeHTTP:
    def __init__(self):
        self.sent = []

    def post(self, url, json=None, timeout=None):
        self.sent.append((url, json))

        class R:
            def raise_for_status(self): pass
            def json(self): return {"result": []}

        return R()


def test_telegram_handles_message_and_respects_allowlist(bot):
    http = FakeHTTP()
    cfg = Config(allowed_user_ids={42}, user_rate_per_min=5)
    r = TelegramRunner("TOKEN", bot, cfg, session=http)
    r.handle_update({"update_id": 1, "message": {"text": "harga btc", "chat": {"id": 9}, "from": {"id": 42}}})
    assert "Bitcoin" in http.sent[-1][1]["text"] and http.sent[-1][1]["parse_mode"] == "HTML"
    r.handle_update({"update_id": 2, "message": {"text": "harga btc", "chat": {"id": 9}, "from": {"id": 7}}})
    assert "privat" in http.sent[-1][1]["text"]
    r.handle_update({"update_id": 3, "message": {"chat": {"id": 9}}})  # no text: ignored
    assert len(http.sent) == 2


def test_long_messages_are_split(bot):
    http = FakeHTTP()
    r = TelegramRunner("T", bot, Config(), session=http)
    r.send(1, "x" * 9000)
    assert [len(p[1]["text"]) for p in http.sent] == [4000, 4000, 1000]


def test_config_reads_both_key_names(monkeypatch):
    monkeypatch.delenv("CMC_API_KEY", raising=False)
    monkeypatch.setenv("CMC_PRO_API_KEY", "abc")
    assert Config.from_env(load_dotenv_file=False).cmc_api_key == "abc"
    monkeypatch.setenv("CMC_API_KEY", "xyz")
    assert Config.from_env(load_dotenv_file=False).cmc_api_key == "xyz"
    assert Config.from_env(load_dotenv_file=False).cmc_mode == "pro"


def test_cmc_mode_none_without_key(monkeypatch):
    for k in ("CMC_API_KEY", "CMC_PRO_API_KEY", "CMC_ALLOW_KEYLESS", "CTM_FIXTURES", "ASKMARKET_FIXTURES"):
        monkeypatch.delenv(k, raising=False)
    assert Config.from_env(load_dotenv_file=False).cmc_mode == "none"


def test_evidence_capture_redacts_key_and_records_failures(tmp_path):
    from ctm.evidence import capture, summary_markdown
    from ctm.fixtures import FixtureCMC

    secret = "SUPER-SECRET-KEY-123"

    class Leaky(FixtureCMC):
        def get(self, path, params=None):
            if "key/info" in path:
                from ctm.cmc import CMCError

                raise CMCError(f"oops key={secret}")
            return super().get(path, params)

    rows = capture(Leaky(), tmp_path, [secret], "pro")
    text = "".join(p.read_text() for p in tmp_path.glob("*.json"))
    assert secret not in text and "REDACTED" in text
    assert any(r["name"] == "key_info" and r["result"] == "CMCError" for r in rows)
    assert (tmp_path / "fear_and_greed_latest.json").exists()
    assert "| `fear_and_greed_latest.json`" in summary_markdown(rows, "pro")


def test_fixture_flag_accepts_ctm_and_legacy_env_names(monkeypatch):
    for k in ("CMC_API_KEY", "CMC_PRO_API_KEY", "CMC_ALLOW_KEYLESS", "CTM_FIXTURES", "ASKMARKET_FIXTURES"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("CTM_FIXTURES", "1")
    assert Config.from_env(load_dotenv_file=False).cmc_mode == "fixtures"
    monkeypatch.delenv("CTM_FIXTURES")
    monkeypatch.setenv("ASKMARKET_FIXTURES", "1")
    assert Config.from_env(load_dotenv_file=False).cmc_mode == "fixtures"
