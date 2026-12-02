"""'Cek Token': DEX token safety check from CMC's DEX endpoints (the angle that makes this bot different).

Pipeline (all CMC, all Basic-plan endpoints):
  /v1/dex/search            find candidates by name/symbol/address (many tokens share a ticker!)
  /v1/dex/platform/list     chain id -> the platform name the other DEX endpoints expect
  /v1/dex/security/detail   scanner verdict + per-rule findings
  /v1/dex/token             liquidity, market cap, age, owner, CEX listings

We never say "safe to buy". We relay CMC's scanner output (with its own risk levels) and add the facts
that matter to retail: which chain/contract exactly, how many lookalikes exist, how deep the liquidity is.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .cache import TTLCache
from .cmc import CMCBadRequest, CMCError
from .market import CMCLike

EVM_ADDR = re.compile(r"^0x[0-9a-fA-F]{40}$")
SOL_ADDR = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")

# user-typed chain -> value of the `platform` filter that /v1/dex/search accepts (verified live: "bsc", "ethereum")
CHAIN_ALIASES = {
    "eth": "ethereum", "ethereum": "ethereum", "bsc": "bsc", "bnb": "bsc", "bep20": "bsc",
    "sol": "solana", "solana": "solana", "base": "base", "arb": "arbitrum", "arbitrum": "arbitrum",
    "polygon": "polygon", "matic": "polygon", "tron": "tron", "trx": "tron", "avax": "avalanche", "op": "optimism",
}

ZERO_ADDR = re.compile(r"^0x0{40}$")


def is_address(q: str) -> bool:
    return bool(EVM_ADDR.match(q) or SOL_ADDR.match(q))


@dataclass
class Candidate:
    chain: str
    chain_id: int | None
    name: str
    symbol: str
    address: str
    liquidity_usd: float | None
    market_cap_usd: float | None
    volume_24h_usd: float | None


@dataclass
class Finding:
    level: str  # 'g' | 'y' | 'r' (as returned by CMC `riskyLevel`)
    code: str  # CMC rule text, e.g. "Mintable Detected"
    risk_code: str | None
    group: str | None


@dataclass
class TokenReport:
    query: str
    chosen: Candidate | None = None
    others: list[Candidate] = field(default_factory=list)
    same_addr_chains: list[str] = field(default_factory=list)  # same contract string on other chains = different token
    same_symbol_total: int = 0  # candidates in the search page sharing the chosen symbol (incl. chosen)
    security_level: str | None = None
    category_level: str | None = None
    scanner_source: str | None = None
    buy_tax: str | None = None
    sell_tax: str | None = None
    flagged_by_vendor: bool | None = None
    reported: bool | None = None
    findings: list[Finding] = field(default_factory=list)
    checks_total: int = 0
    display: dict[str, str] = field(default_factory=dict)  # honeypotStatus, rugPullStatus, ...
    token_risk_level: str | None = None  # /v1/dex/token `rl`
    published_ms: int | None = None
    owner: str | None = None
    renounced: bool | None = None
    holders: int | None = None
    cex_listings: list[str] = field(default_factory=list)
    explorer_url: str | None = None
    unavailable: list[str] = field(default_factory=list)  # which sub-calls failed


def _f(v: Any) -> float | None:
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _i(v: Any) -> int | None:
    try:
        return int(float(v)) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


class TokenChecker:
    def __init__(self, client: CMCLike, cache: TTLCache | None = None, ttl: int = 300):
        self.client, self.cache, self.ttl = client, cache or TTLCache(), ttl

    def _get(self, key: tuple, path: str, params: dict[str, Any], ttl: int | None = None) -> dict[str, Any]:
        return self.cache.get_or_set(key, ttl or self.ttl, lambda: self.client.get(path, params))

    def platform_info(self) -> dict[int, tuple[str, str]]:
        """platform id -> (short name accepted by `platform`/`platformName`, explorer token URL template).

        Uses /v1/dex/platform/list fields `dn` (display/short name, e.g. "BSC") and `uf` (explorer URL, `%s` = address).
        """
        body = self._get(("plat",), "/v1/dex/platform/list", {}, 24 * 3600)
        return {int(p["id"]): (str(p.get("dn") or p.get("n")), str(p.get("uf") or ""))
                for p in body.get("data", []) if p.get("id") is not None}

    # -- step 1: candidates ------------------------------------------------------
    def search(self, query: str, chain: str | None = None) -> list[Candidate]:
        platform = CHAIN_ALIASES.get(chain.lower(), chain.lower()) if chain else None
        body = self._get(("dex-search", query.lower(), platform), "/v1/dex/search",
                         {"q": query, "limit": 10, "platform": platform})
        out: list[Candidate] = []
        for t in (body.get("data") or {}).get("tks", []) or []:
            out.append(Candidate(
                chain=str(t.get("plt", "")), chain_id=_i(t.get("pltId")), name=str(t.get("n", "")),
                symbol=str(t.get("s", "")), address=str(t.get("addr", "")), liquidity_usd=_f(t.get("liq")),
                market_cap_usd=_f(t.get("mc")), volume_24h_usd=_f(t.get("v24h"))))
        return out

    @staticmethod
    def _choose(query: str, cands: list[Candidate]) -> Candidate | None:
        if not cands:
            return None
        if is_address(query):
            for c in cands:
                if c.address.lower() == query.lower():
                    return c
            return None  # never guess when the user gave an exact contract
        q = query.lower()
        exact = [c for c in cands if c.symbol.lower() == q or c.name.lower() == q] or cands
        return max(exact, key=lambda c: c.liquidity_usd or 0)  # deepest liquidity = most likely the real one

    # -- step 2+3: details ----------------------------------------------------------
    def check(self, query: str, chain: str | None = None) -> TokenReport:
        query = query.strip().lstrip("$")
        rep = TokenReport(query=query)
        cands = self.search(query, chain)
        chosen = self._choose(query, cands)
        if not chosen:
            return rep
        rep.chosen = chosen
        rep.others = [c for c in cands if c is not chosen][:3]
        rep.same_symbol_total = sum(1 for c in cands if c.symbol.lower() == chosen.symbol.lower())
        if is_address(query):
            rep.same_addr_chains = [c.chain for c in cands if c is not chosen and c.address.lower() == chosen.address.lower()]
            rep.others = [c for c in rep.others if c.address.lower() != chosen.address.lower()]
        try:
            plat, uf = self.platform_info().get(chosen.chain_id or -1, (chosen.chain, ""))
        except CMCError:
            plat, uf = chosen.chain, ""
        if uf and "%s" in uf and (EVM_ADDR.match(chosen.address) or SOL_ADDR.match(chosen.address)):
            rep.explorer_url = uf % chosen.address
        try:
            sec = self._get(("sec", plat, chosen.address.lower()), "/v1/dex/security/detail",
                            {"platformName": plat, "address": chosen.address})
            self._fill_security(rep, sec)
        except CMCError:
            rep.unavailable.append("security")
        try:
            tok = self._get(("tok", plat, chosen.address.lower()), "/v1/dex/token", {"platform": plat, "address": chosen.address})
            self._fill_token(rep, tok)
        except CMCError:
            rep.unavailable.append("token")
        return rep

    @staticmethod
    def _fill_security(rep: TokenReport, body: dict[str, Any]) -> None:
        rows = body.get("data") or []
        if not rows:
            rep.unavailable.append("security")
            return
        d = rows[0]
        rep.security_level, rep.category_level = d.get("securityLevel"), d.get("categoryLevel")
        extra = d.get("extra") or {}
        rep.scanner_source, rep.buy_tax, rep.sell_tax = extra.get("source"), extra.get("buyTax"), extra.get("sellTax")
        rep.flagged_by_vendor, rep.reported = extra.get("isFlaggedByVendor"), extra.get("isReported")
        items = d.get("securityItems") or []
        rep.checks_total = len(items)
        rep.findings = [Finding(str(i.get("riskyLevel", "")), str(i.get("code", "")), i.get("riskCode"), i.get("groupId"))
                        for i in items if i.get("isHit")]
        rep.display = {k: v for k, v in {**(d.get("evmDisplay") or {}), **(d.get("solanaDisplay") or {})}.items() if v}

    @staticmethod
    def _fill_token(rep: TokenReport, body: dict[str, Any]) -> None:
        d = body.get("data") or {}
        if not d:
            rep.unavailable.append("token")
            return
        rep.token_risk_level = d.get("rl") or None
        rep.published_ms = _i(d.get("pubAt"))
        own = (d.get("own") or "").strip()
        if own:
            rep.owner = own
            rep.renounced = bool(ZERO_ADDR.match(own))
        elif d.get("rnc"):
            rep.renounced = True
        h = _i(d.get("hld"))
        rep.holders = h if h else None  # '0' is returned for big tokens too -> treat as unknown
        rep.cex_listings = [str(c.get("n") or c.get("slug")) for c in (d.get("cexs") or []) if c.get("n") or c.get("slug")]
        if rep.chosen:  # prefer the detail endpoint's (string) numbers, same meaning as search's
            rep.chosen.liquidity_usd = _f(d.get("liqUsd")) or rep.chosen.liquidity_usd
            rep.chosen.market_cap_usd = _f(d.get("mcap")) or rep.chosen.market_cap_usd
