"""Terminal front-end: ``ctm "harga BTC berapa?"`` (same brain as the Telegram bot)."""
from __future__ import annotations

import argparse
import re
import sys

from .app import ConfigError, build_bot
from .config import Config


def strip_tags(html: str) -> str:
    from html import unescape

    return unescape(re.sub(r"</?(b|i)>|<a [^>]*>|</a>", "", html))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check The Market CLI")
    ap.add_argument("question", nargs="*", help="question or /command; omit for interactive mode")
    ap.add_argument("--fixtures", action="store_true", help="use recorded fixtures (offline demo)")
    ap.add_argument("--lang", choices=["id", "en"], help="pin reply language (default: auto-detect from the question)")
    ap.add_argument("--db", default=":memory:", help="sqlite path for watchlist/alerts (default: in-memory)")
    args = ap.parse_args(argv)
    cfg = Config.from_env()
    if args.fixtures:
        cfg.use_fixtures = True
    try:
        bot = build_bot(cfg, args.db)
    except ConfigError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"[data source: {cfg.cmc_mode}]", file=sys.stderr)
    if args.lang:
        bot.store.lang_set(1, args.lang)
    if args.question:
        print(strip_tags(bot.reply(1, " ".join(args.question))))
        return 0
    print("Check The Market (Ctrl-D to quit)")
    try:
        while True:
            q = input("> ").strip()
            if q:
                print(strip_tags(bot.reply(1, q)), "\n")
    except (EOFError, KeyboardInterrupt):
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
