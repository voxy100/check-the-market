"""Thin, defensive client for the CoinMarketCap Pro API.

* Pro mode:     https://pro-api.coinmarketcap.com/<path>             + X-CMC_PRO_API_KEY header
* Keyless mode: https://pro-api.coinmarketcap.com/public-api/<path>  (dev only, see README)

Retries 429 (per-minute / IP limits) and 5xx with exponential backoff, and turns CMC's
error envelope into typed exceptions. Every call is recorded in ``call_log`` (path, params,
HTTP status, credit_count) which the evidence scripts use.
"""
from __future__ import annotations

import hashlib
import logging
import time
from typing import Any, Callable

import requests

log = logging.getLogger("ctm.cmc")

PRO_BASE = "https://pro-api.coinmarketcap.com"


class CMCError(Exception):
    def __init__(self, message: str, http_status: int = 0, error_code: int = 0):
        super().__init__(message)
        self.http_status = http_status
        self.error_code = error_code


class CMCAuthError(CMCError):
    """401 - key missing/invalid (1001, 1002)."""


class CMCPlanError(CMCError):
    """402/403 - plan does not include the endpoint (1005, 1006) or key disabled/unpaid."""


class CMCRateLimitError(CMCError):
    """429 - minute/daily/monthly/IP limit (1008-1011) or keyless anonymous limit (1022)."""


class CMCBadRequest(CMCError):
    """400 - invalid argument, e.g. unknown symbol."""


class CMCServerError(CMCError):
    """5xx or network failure."""


def _code(v: Any) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


class CMCClient:
    def __init__(
        self,
        api_key: str = "",
        keyless: bool = False,
        base_url: str = PRO_BASE,
        session: requests.Session | None = None,
        max_retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        timeout: float = 15.0,
    ):
        if not api_key and not keyless:
            raise ValueError("CMC_API_KEY is required (or set CMC_ALLOW_KEYLESS=1 for dev-only keyless mode)")
        self.api_key = api_key
        self.keyless = keyless and not api_key
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.max_retries = max_retries
        self._sleep = sleep
        self.timeout = timeout
        self.call_log: list[dict[str, Any]] = []
        self.credits_used = 0

    @property
    def mode(self) -> str:
        return "keyless" if self.keyless else "pro"

    def _url(self, path: str) -> str:
        prefix = "/public-api" if self.keyless else ""
        return f"{self.base_url}{prefix}{path}"

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """GET an endpoint and return the full JSON body (``data`` + ``status``)."""
        params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = {"Accept": "application/json", "Accept-Encoding": "deflate, gzip"}
        if not self.keyless:
            headers["X-CMC_PRO_API_KEY"] = self.api_key  # header, never the query string
        url = self._url(path)
        last_exc: CMCError | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = self.session.get(url, params=params, headers=headers, timeout=self.timeout)
                http = resp.status_code
                digest = hashlib.sha256(getattr(resp, "content", b"") or b"").hexdigest()
                try:
                    body = resp.json()
                except ValueError:
                    body = {}
            except requests.RequestException as e:
                last_exc = CMCServerError(f"network error: {e.__class__.__name__}")
                body, http, digest = None, 0, ""
            if body is not None:
                status = body.get("status") or {}
                code = _code(status.get("error_code"))
                msg = status.get("error_message") or ""
                self.call_log.append(
                    {"path": path, "params": params, "http_status": http, "error_code": code,
                     "credit_count": status.get("credit_count"), "mode": self.mode,
                     "server_time": status.get("timestamp"), "sha256": digest}
                )
                self.credits_used += int(status.get("credit_count") or 0)
                if http == 200 and code == 0:
                    return body
                err = self._classify(http, code, msg)
                last_exc = err
                if attempt >= self.max_retries or not self._retryable(err, attempt):
                    raise err
            elif attempt >= self.max_retries:
                raise last_exc  # type: ignore[misc]
            delay = min(2**attempt, 8)
            log.warning("CMC %s failed (%s); retry in %ss", path, last_exc, delay)
            self._sleep(delay)
        raise last_exc or CMCServerError("unknown error")

    @staticmethod
    def _classify(http: int, code: int, msg: str) -> CMCError:
        msg = msg or f"HTTP {http}"
        if http == 401 or code in (1001, 1002):
            return CMCAuthError(msg, http, code)
        if http in (402, 403) or code in (1003, 1004, 1005, 1006, 1007):
            return CMCPlanError(msg, http, code)
        if http == 429 or code in (1008, 1009, 1010, 1011, 1022):
            return CMCRateLimitError(msg, http, code)
        if http == 400 or (http == 200 and code):
            return CMCBadRequest(msg, http, code)
        return CMCServerError(msg, http, code)

    @staticmethod
    def _retryable(err: CMCError, attempt: int) -> bool:
        if isinstance(err, CMCRateLimitError):
            # daily/monthly caps (1009/1010) will not clear within seconds
            return err.error_code not in (1009, 1010)
        return isinstance(err, CMCServerError)
