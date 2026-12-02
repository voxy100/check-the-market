#!/usr/bin/env python3
"""No-login, no-key walkthrough: asks the bot the demo questions on recorded fixtures and prints the answers.

    python scripts/judge_walkthrough.py            # offline, fixtures (labelled DEMO)
    CMC_API_KEY=... python scripts/judge_walkthrough.py --live   # same questions on live CMC data

Exit code is non-zero if any answer is empty or lacks the NFA/DYOR footer (where required).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ctm.app import build_bot  # noqa: E402
from ctm.cli import strip_tags  # noqa: E402
from ctm.config import Config  # noqa: E402

QUESTIONS = [
    "apa yang lagi naik hari ini?", "harga BTC berapa?", "kenapa SOL turun?", "gimana sentimen pasar?",
    "coin apa yang baru trending?", "bandingkan ETH dan SOL", "top 10 market cap", "500rb dapat berapa SOL?",
    "aman nggak token PEPE?", "/cek 0x6982508145454ce325ddbe47a25d4ec3d2311933", "/brief", "/sumber",
    # English (auto-detected from the question; IDR still shown)
    "what is moving today?", "how much is 2 BTC in IDR?", "why did SOL drop?", "is PEPE safe?",
    "/source",
    # pinned language: English answers even for an Indonesian question
    "/lang en", "harga BTC berapa?",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    cfg = Config.from_env(load_dotenv_file=args.live)
    cfg.use_fixtures = not args.live
    bot = build_bot(cfg, ":memory:")
    bad = 0
    for q in QUESTIONS:
        out = bot.reply(1, q)
        print(f"\n>>> {q}\n{strip_tags(out)}")
        meta = q.startswith("/lang") or q.startswith("/bahasa") or q in ("/sumber", "/source", "/help", "/start")
        if not out.strip() or (not meta and "NFA/DYOR" not in out and "Struk" not in out and "Receipt" not in out):
            bad += 1
            print("!!! missing footer/empty", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
