"""Offline stand-in for CMCClient, used by unit tests and ``CTM_FIXTURES=1`` demo mode.

Everything here is a **fixture**, not live data:
* ``fixtures/real_keyless_2026-12-02/`` - real responses recorded from CMC's keyless public API
  on 2026-12-02 (trimmed). Used for BTC/ETH/top-30/global metrics/Fear&Greed/altseason/conversion.
* ``fixtures/synthetic/`` - hand-written to match the documented v1 schema (trending, gainers).
  Numbers are made up.
* IDR quotes for coins other than BTC/ETH are USD fixture price x the recorded USD->IDR rate.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .cmc import CMCBadRequest, CMCPlanError

_DIR = Path(__file__).parent / "fixtures"
_REAL = _DIR / "real_keyless_2026-12-02"
_SYN = _DIR / "synthetic"
_PRO = _DIR / "real_pro_2026-12-02"


def _load(p: Path) -> dict[str, Any]:
    return json.loads(p.read_text())


class FixtureCMC:
    mode = "fixtures"

    def __init__(self, trending_available: bool = True):
        self.trending_available = trending_available
        self.call_log: list[dict[str, Any]] = []
        self.credits_used = 0
        self._top = _load(_REAL / "listings_top30_USD.json")["data"]
        self._idr_real: dict[str, dict] = {}
        for x in _load(_REAL / "quotes_BTC_ETH_IDR.json")["data"]:
            if x.get("cmc_rank"):
                self._idr_real.setdefault(x["symbol"], x)
        real_q = _load(_REAL / "quotes_BTC_ETH_USD.json")["data"]
        top_ids = {x["id"] for x in self._top}
        self._decoys = [{"id": x["id"], "rank": x["cmc_rank"], "name": x["name"], "symbol": x["symbol"]}
                        for x in real_q if x["id"] not in top_ids]
        self._rate = _load(_REAL / "price_conversion_USD_to_IDR.json")["data"][0]["quote"]["IDR"]["price"]
        self._syn = {
            "gainers": _load(_SYN / "gainers_losers.json")["data"],
            "trending": _load(_SYN / "trending.json")["data"],
        }

    # -- helpers ---------------------------------------------------------------
    def _ok(self, data: Any) -> dict[str, Any]:
        return {"data": data, "status": {"timestamp": "2026-12-02T17:50:00.000Z", "error_code": 0,
                                         "error_message": None, "elapsed": 1, "credit_count": 1}}

    def _quote_item(self, src: dict[str, Any], cur: str) -> dict[str, Any]:
        item = copy.deepcopy(src)
        if "quote" in item and isinstance(item["quote"], list):
            q = item["quote"][0]
        else:
            q = dict(item["quote"]["USD"])
        if cur == "IDR":
            real = self._idr_real.get(item["symbol"])
            if real:
                q = copy.deepcopy(real["quote"][0])
            else:
                q = dict(q)
                for k in ("price", "market_cap", "volume_24h"):
                    if q.get(k) is not None:
                        q[k] = q[k] * self._rate
        q["symbol"] = cur
        item["quote"] = [q]
        return item

    # -- routing ---------------------------------------------------------------
    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = dict(params or {})
        self.call_log.append({"path": path, "params": params, "mode": "fixtures"})
        cur = (params.get("convert") or "USD").upper()
        if path == "/v3/cryptocurrency/quotes/latest":
            syms = [s.strip().upper() for s in str(params.get("symbol", "")).split(",") if s.strip()]
            ids = [i.strip() for i in str(params.get("id", "")).split(",") if i.strip()]
            pool = self._top + [x for x in self._syn["gainers"] + self._syn["trending"]]
            out = []
            for x in pool:
                if (syms and x["symbol"] in syms) or (ids and str(x["id"]) in ids):
                    if x["id"] not in [o["id"] for o in out]:
                        out.append(self._quote_item(x, cur))
            if not out:
                raise CMCBadRequest('Invalid value for "symbol"', 400, 400)
            return self._ok(out)
        if path == "/v1/cryptocurrency/map":
            syms = {x.strip().upper() for x in str(params.get("symbol", "")).split(",") if x.strip()}
            rows = [{"id": x["id"], "rank": x["cmc_rank"], "name": x["name"], "symbol": x["symbol"]} for x in self._top]
            rows += [{"id": x["id"], "rank": x["cmc_rank"], "name": x["name"], "symbol": x["symbol"]}
                     for x in self._syn["gainers"] + self._syn["trending"]]
            rows += self._decoys  # real lookalike tokens recorded from the API: same symbol, other coin
            return self._ok([r for r in rows if not syms or r["symbol"] in syms])
        if path == "/v3/cryptocurrency/listings/latest":
            data = list(self._top)
            if params.get("sort") == "percent_change_24h":
                rev = params.get("sort_dir", "desc") == "desc"
                data.sort(key=lambda x: x["quote"][0]["percent_change_24h"] or 0, reverse=rev)
            n = int(params.get("limit", 100))
            return self._ok([self._quote_item(x, cur) for x in data[:n]])
        if path == "/v1/cryptocurrency/trending/gainers-losers":
            if not self.trending_available:
                raise CMCPlanError("Your API Key subscription plan doesn't support this endpoint.", 403, 1006)
            data = sorted(self._syn["gainers"], key=lambda x: x["quote"]["USD"]["percent_change_24h"],
                          reverse=params.get("sort_dir", "desc") == "desc")
            return self._ok(copy.deepcopy(data[: int(params.get("limit", 100))]))
        if path == "/v1/cryptocurrency/trending/latest":
            if not self.trending_available:
                raise CMCPlanError("Your API Key subscription plan doesn't support this endpoint.", 403, 1006)
            return self._ok(copy.deepcopy(self._syn["trending"][: int(params.get("limit", 100))]))
        if path.startswith("/v1/dex/"):
            return self._dex(path, params)
        if path == "/v3/cryptocurrency/quotes/historical":
            ids = {x.strip() for x in str(params.get("id", "")).split(",")}
            body = _load(_PRO / "quotes_historical_BTC_SOL_1h.json")
            data = {k: v for k, v in body["data"].items() if k in ids}
            if not data:
                raise CMCBadRequest("fixture only has BTC (1) and SOL (5426) history", 400, 400)
            return self._ok(data)
        if path == "/v3/fear-and-greed/latest":
            return _load(_REAL / "fear_greed_latest.json")
        if path == "/v1/global-metrics/quotes/latest":
            return _load(_REAL / "global_metrics_USD.json")
        if path == "/v1/altcoin-season-index/latest":
            return _load(_REAL / "altcoin_season_latest.json")
        if path == "/v2/tools/price-conversion":
            return self._convert(params)
        raise CMCBadRequest(f"fixture has no route for {path}", 400, 400)

    def _convert(self, params: dict[str, Any]) -> dict[str, Any]:
        amount = float(params.get("amount", 1))
        src = str(params.get("symbol", "")).upper()
        dst = str(params.get("convert", "")).upper()
        usd = {x["symbol"]: x["quote"][0]["price"] for x in self._top}
        usd["USD"] = 1.0
        usd["IDR"] = 1.0 / self._rate
        if src not in usd or dst not in usd:
            raise CMCBadRequest("Invalid value for \"symbol\"", 400, 400)
        value = amount * usd[src] / usd[dst]
        return self._ok([{"id": 0, "symbol": src, "name": src, "amount": amount,
                          "quote": {dst: {"price": value, "last_updated": "2026-12-02T17:49:37.041Z"}},
                          "last_updated": "2026-12-02T17:49:02.000Z"}])

    def _dex(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        """DEX fixtures: real Pro-API recordings for PEPE (Ethereum) and PEPE (Solana security)."""
        if path == "/v1/dex/platform/list":
            return _load(_PRO / "dex_platform_list.json")
        q = str(params.get("q", params.get("address", ""))).lower()
        eth = "0x6982508145454ce325ddbe47a25d4ec3d2311933"
        sol = "PEPEqnuuCDbBC89p1u9vpnP1KQ2oj1xTcQBsjt9X55m".lower()
        if path == "/v1/dex/search":
            if q == eth:
                return _load(_PRO / "dex_search_pepe_address.json")
            if q in ("pepe", "$pepe"):
                body = _load(_PRO / "dex_search_pepe.json")
                plat = str(params.get("platform") or "").lower()
                if plat:  # the live endpoint filters server-side on its `platform` param
                    body["data"]["tks"] = [t for t in body["data"]["tks"] if plat in str(t.get("plt", "")).lower()]
                return body
            return {"data": {"total": 0, "tks": []}, "status": {"error_code": "0", "credit_count": 1}}
        addr = str(params.get("address", "")).lower()
        if path == "/v1/dex/security/detail":
            if addr == eth:
                return _load(_PRO / "dex_security_pepe_eth.json")
            if addr == sol:
                return _load(_PRO / "dex_security_pepe_sol.json")
            return {"data": [], "status": {"error_code": "0", "credit_count": 1}}
        if path == "/v1/dex/token":
            if addr == eth:
                return _load(_PRO / "dex_token_pepe_eth.json")
            raise CMCBadRequest("token not found", 400, 400)
        raise CMCBadRequest(f"fixture has no route for {path}", 400, 400)
