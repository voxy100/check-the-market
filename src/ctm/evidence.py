"""Capture redacted, real request/response samples as hackathon evidence of live CMC API calls."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# (file label, endpoint path, params) - every endpoint the bot uses, with the exact params it sends.
EVIDENCE_CALLS: list[tuple[str, str, dict[str, Any]]] = [
    ("key_info", "/v1/key/info", {}),
    ("cryptocurrency_map_btc", "/v1/cryptocurrency/map", {"symbol": "BTC,ETH,SOL", "sort": "cmc_rank"}),
    ("quotes_latest_usd", "/v3/cryptocurrency/quotes/latest", {"id": "1,1027,5426", "convert": "USD", "skip_invalid": "true"}),
    ("quotes_latest_idr", "/v3/cryptocurrency/quotes/latest", {"id": "1,1027,5426", "convert": "IDR", "skip_invalid": "true"}),
    ("listings_latest_top10_usd", "/v3/cryptocurrency/listings/latest", {"start": 1, "limit": 10, "convert": "USD"}),
    ("gainers_losers_24h", "/v1/cryptocurrency/trending/gainers-losers", {"start": 1, "limit": 5, "time_period": "24h", "convert": "USD", "sort": "percent_change_24h", "sort_dir": "desc"}),
    ("trending_latest_24h", "/v1/cryptocurrency/trending/latest", {"start": 1, "limit": 5, "time_period": "24h", "convert": "USD"}),
    ("fear_and_greed_latest", "/v3/fear-and-greed/latest", {}),
    ("global_metrics_latest_usd", "/v1/global-metrics/quotes/latest", {"convert": "USD"}),
    ("altcoin_season_latest", "/v1/altcoin-season-index/latest", {}),
    ("dex_search_pepe", "/v1/dex/search", {"q": "pepe", "limit": 10}),
    ("dex_platform_list", "/v1/dex/platform/list", {}),
    ("dex_token_pepe_eth", "/v1/dex/token", {"platform": "ethereum", "address": "0x6982508145454ce325ddbe47a25d4ec3d2311933"}),
    ("dex_security_detail_pepe_eth", "/v1/dex/security/detail", {"platformName": "ethereum", "address": "0x6982508145454ce325ddbe47a25d4ec3d2311933"}),
    ("quotes_historical_1h_btc_sol", "/v3/cryptocurrency/quotes/historical", {"id": "1,5426", "interval": "1h", "count": 25, "convert": "USD", "time_end": "__NOW__"}),
    # plan probes: what this key can NOT do (expected 403/400 on Basic); recorded so the friction note is checkable
    ("probe_content_latest", "/v1/content/latest", {"limit": 3}),
    ("probe_community_trending_token", "/v1/community/trending/token", {"limit": 3}),
    ("probe_ohlcv_v2_latest", "/v2/cryptocurrency/ohlcv/latest", {"id": "1"}),
    ("probe_ohlcv_v5_historical", "/v5/cryptocurrency/ohlcv/historical", {"id": "1", "count": 3}),
    ("probe_listings_new", "/v1/cryptocurrency/listings/new", {"limit": 3}),
    ("price_conversion_idr_to_btc", "/v2/tools/price-conversion", {"amount": 1000000, "symbol": "IDR", "convert": "BTC"}),
]

WIB = timezone(timedelta(hours=7))


def _trim(obj: Any, max_items: int = 4) -> Any:
    """Shorten long lists and drop the bulky 'tags' arrays so samples stay readable."""
    if isinstance(obj, dict):
        return {k: _trim(v, max_items) for k, v in obj.items() if k != "tags"}
    if isinstance(obj, list):
        out = [_trim(x, max_items) for x in obj[:max_items]]
        if len(obj) > max_items:
            out.append(f"... {len(obj) - max_items} more items omitted")
        return out
    return obj


def redact(text: str, secrets: list[str]) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "REDACTED")
    return text


def capture(client: Any, outdir: Path, secrets: list[str], label: str, calls=EVIDENCE_CALLS) -> list[dict[str, Any]]:
    """Run every call once, write ``<outdir>/<name>.json`` and return a summary row per call."""
    outdir.mkdir(parents=True, exist_ok=True)
    summary: list[dict[str, Any]] = []
    for name, path, params in calls:
        now = datetime.now(timezone.utc)
        row: dict[str, Any] = {"name": name, "path": path}
        params = {k: (now.strftime("%Y-%m-%dT%H:%M:00Z") if v == "__NOW__" else v) for k, v in params.items()}
        try:
            body = client.get(path, params)
            last = client.call_log[-1] if getattr(client, "call_log", None) else {}
            row.update(result="ok", http_status=last.get("http_status", 200), credits=(body.get("status") or {}).get("credit_count"))
            payload: Any = _trim(body)
        except Exception as e:  # record failures too: plan-gated endpoints are part of the honest friction note
            code = getattr(e, "error_code", None)
            row.update(result=f"{e.__class__.__name__}", http_status=getattr(e, "http_status", None), error_code=code, message=str(e))
            payload = {"error": str(e), "error_code": code}
        header = {"Accept": "application/json"}
        if label == "pro":
            header["X-CMC_PRO_API_KEY"] = "REDACTED"
        doc = {
            "label": label,
            "captured_at_utc": now.isoformat(timespec="seconds"),
            "captured_at_wib": now.astimezone(WIB).isoformat(timespec="seconds"),
            "request": {"method": "GET", "path": path, "params": params, "headers": header,
                        "base_url": "https://pro-api.coinmarketcap.com" + ("/public-api" if label == "keyless" else "")},
            "result": row["result"],
            "http_status": row.get("http_status"),
            "response": payload,
        }
        (outdir / f"{name}.json").write_text(redact(json.dumps(doc, indent=2, ensure_ascii=False), secrets) + "\n")
        summary.append(row)
    return summary


def summary_markdown(summary: list[dict[str, Any]], label: str, plan: str = "") -> str:
    lines = [f"# Real API call evidence ({label})", "",
             f"Plan reported by `/v1/key/info`: {plan or 'n/a'}", "",
             "| Sample file | Endpoint | Result | HTTP | Credits |", "|---|---|---|---|---|"]
    for r in summary:
        lines.append(f"| `{r['name']}.json` | `{r['path']}` | {r['result']} | {r.get('http_status') or '-'} | {r.get('credits', '-')} |")
    return "\n".join(lines) + "\n"
