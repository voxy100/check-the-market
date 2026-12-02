import pytest

from ctm.cmc import (CMCAuthError, CMCBadRequest, CMCClient, CMCPlanError, CMCRateLimitError, CMCServerError)


class Resp:
    def __init__(self, status, body):
        self.status_code, self._b = status, body
        self.content = repr(body).encode()

    def json(self):
        if self._b is None:
            raise ValueError
        return self._b


class Sess:
    def __init__(self, *resps):
        self.resps, self.calls = list(resps), []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params, headers))
        r = self.resps.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def ok(data=None, credits=1):
    return Resp(200, {"data": data or [], "status": {"error_code": "0", "error_message": "", "credit_count": credits}})


def err(http, code, msg="x"):
    return Resp(http, {"status": {"error_code": code, "error_message": msg, "credit_count": 0}})


def mk(sess, **kw):
    return CMCClient(api_key="K", session=sess, sleep=lambda s: None, **kw)


def test_requires_key_or_keyless():
    with pytest.raises(ValueError):
        CMCClient()


def test_key_goes_in_header_not_query():
    s = Sess(ok())
    c = mk(s)
    c.get("/v3/cryptocurrency/listings/latest", {"limit": 5, "convert": "USD", "skip": None})
    url, params, headers = s.calls[0]
    assert url == "https://pro-api.coinmarketcap.com/v3/cryptocurrency/listings/latest"
    assert headers["X-CMC_PRO_API_KEY"] == "K" and "CMC_PRO_API_KEY" not in params and "skip" not in params
    assert headers["Accept"] == "application/json"


def test_keyless_uses_public_prefix_and_no_header():
    s = Sess(ok())
    CMCClient(keyless=True, session=s).get("/v3/fear-and-greed/latest")
    url, _, headers = s.calls[0]
    assert "/public-api/v3/fear-and-greed/latest" in url and "X-CMC_PRO_API_KEY" not in headers


def test_credit_accounting_and_call_log():
    c = mk(Sess(ok(credits=2), ok(credits=1)))
    c.get("/a")
    c.get("/b")
    assert c.credits_used == 3 and [x["path"] for x in c.call_log] == ["/a", "/b"]


def test_retries_429_then_succeeds():
    c = mk(Sess(err(429, 1008), err(429, 1011), ok()))
    assert c.get("/a")["status"]["error_code"] == "0"
    assert len(c.call_log) == 3


def test_daily_limit_not_retried():
    s = Sess(err(429, 1009))
    with pytest.raises(CMCRateLimitError):
        mk(s).get("/a")
    assert len(s.calls) == 1


def test_anonymous_limit_1022_is_rate_limit():
    with pytest.raises(CMCRateLimitError):
        mk(Sess(*[err(429, 1022)] * 4)).get("/a")


@pytest.mark.parametrize("http,code,exc", [(401, 1002, CMCAuthError), (403, 1006, CMCPlanError), (402, 1003, CMCPlanError),
                                           (400, 400, CMCBadRequest)])
def test_error_mapping_no_retry(http, code, exc):
    s = Sess(err(http, code))
    with pytest.raises(exc):
        mk(s).get("/a")
    assert len(s.calls) == 1


def test_500_retries_then_raises():
    s = Sess(*[err(500, 500)] * 4)
    with pytest.raises(CMCServerError):
        mk(s).get("/a")
    assert len(s.calls) == 4


def test_network_error_retries():
    import requests

    s = Sess(requests.ConnectionError("boom"), ok())
    assert mk(s).get("/a")
    assert len(s.calls) == 2


def test_http200_with_error_code_is_error():
    with pytest.raises(CMCBadRequest):
        mk(Sess(Resp(200, {"data": [], "status": {"error_code": "1102", "error_message": "bad"}}))).get("/a")


def test_call_log_has_server_time_and_response_hash_for_receipts():
    r = Resp(200, {"data": [], "status": {"error_code": "0", "timestamp": "2026-12-02T18:00:00Z", "credit_count": 1}})
    c = mk(Sess(r))
    c.get("/a", {"x": 1})
    e = c.call_log[0]
    assert e["server_time"] == "2026-12-02T18:00:00Z" and len(e["sha256"]) == 64
