#!/usr/bin/env python3
"""Make REAL CoinMarketCap API calls and save redacted request/response samples to docs/evidence/.

    export CMC_API_KEY=...            # your Pro API key
    python scripts/capture_evidence.py

* With a key  -> docs/evidence/            (this is the hackathon evidence)
* --keyless   -> docs/samples/keyless-dev/ (dev only, labelled as such, NOT hackathon evidence)

The key is sent in the X-CMC_PRO_API_KEY header and replaced by REDACTED in every file written.
It also records the bot's answers to the demo questions using live data (docs/evidence/bot_answers_live.md).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ctm.app import build_bot  # noqa: E402
from ctm.cli import strip_tags  # noqa: E402
from ctm.cmc import CMCClient  # noqa: E402
from ctm.config import Config  # noqa: E402
from ctm.evidence import capture, summary_markdown  # noqa: E402

DEMO_QUESTIONS = [
    "apa yang lagi naik hari ini?", "harga BTC berapa?", "gimana sentimen pasar?", "coin apa yang baru trending?",
    "bandingkan ETH dan SOL", "top 10 market cap", "500rb dapat berapa SOL?",
    "kenapa SOL turun?", "aman nggak token PEPE?", "/cek cake bsc", "/brief", "/sumber",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keyless", action="store_true", help="dev only: use keyless public API (not hackathon evidence)")
    args = ap.parse_args()
    cfg = Config.from_env()
    if args.keyless:
        client, label, out = CMCClient(keyless=True), "keyless", ROOT / "docs" / "samples" / "keyless-dev"
        cfg.allow_keyless, cfg.cmc_api_key = True, ""
    else:
        if not cfg.cmc_api_key:
            print("CMC_API_KEY is not set. Evidence must come from a real Pro API key (use --keyless only for dev samples).")
            return 2
        client, label, out = CMCClient(api_key=cfg.cmc_api_key), "pro", ROOT / "docs" / "evidence"
    summary = capture(client, out, [cfg.cmc_api_key], label)
    plan = ""
    try:
        import json

        pl = json.loads((out / "key_info.json").read_text())["response"]["data"]["plan"]
        plan = f"{pl['credit_limit_monthly']} credits/month, {pl['rate_limit_minute']} requests/minute (no plan name field in the response)"
    except Exception:
        pass
    (out / "SUMMARY.md").write_text(summary_markdown(summary, label, plan))
    bot = build_bot(cfg, ":memory:")
    lines = [f"# Bot answers on live data ({label})", ""]
    for q in DEMO_QUESTIONS:
        lines += [f"### {q}", "```", strip_tags(bot.reply(1, q)), "```", ""]
    (out / "bot_answers_live.md").write_text("\n".join(lines))
    for r in summary:
        print(f"{r['result']:>22}  {r['path']}")
    print(f"\nSaved to {out}  (credits used this run: {client.credits_used})")
    return 0 if any(r["result"] == "ok" for r in summary) else 1


if __name__ == "__main__":
    raise SystemExit(main())
