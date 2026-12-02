# Creating the Telegram bot (exact @BotFather steps)

Do this once, from your own Telegram account. The token is a password: never commit it, never paste it in chat or screenshots.

1. Open Telegram, search **@BotFather** (blue check), press **Start**.
2. Send `/newbot`.
3. **Name** (display, can contain spaces): e.g. `Check The Market`.
4. **Username** (must end in `bot`, unique). Suggestions: `CheckTheMarketBot`, `CTMmarketbot`. Availability is only known when you create the bot in BotFather; if both are taken, try a close variant such as `CheckTheMarketIDBot`.
5. BotFather replies with a token like `123456789:AA…`. Copy it.
6. On the machine that runs the bot:
   ```bash
   cp .env.example .env     # .env is git-ignored
   # edit .env: CMC_API_KEY=…  TELEGRAM_BOT_TOKEN=…
   pip install -e .
   ctm-bot
   ```
   On start the bot registers its command menus (`setMyCommands`) itself — a default list, an Indonesian list
   (`language_code=id`: `/harga`, `/kenapa`, `/cek`, `/langganan`, `/sumber`, `/bahasa`, …) and an English list
   (`language_code=en`: `/price`, `/why`, `/check`, `/subscribe`, `/source`, `/lang`, …). `/setcommands` in BotFather is optional
   and would overwrite only the default list, not the language-specific ones the bot sets.
7. Optional polish in BotFather: `/setdescription` (“Check The Market in Indonesian or English, prices in rupiah. Token safety check.”), `/setabouttext`, `/setuserpic`.
8. Groups: `/setprivacy` → **Disable** only if you want the bot to read plain messages in a group; otherwise it answers `/commands` and replies.
9. If the token leaks: BotFather → `/revoke` → pick the bot → update `.env`.
10. Keep it running (the bot is long-polling, no webhook or public URL needed): `tmux`, `systemd`, or a small VPS/Fly/Railway worker. Set `ALLOWED_USER_IDS`
    (comma-separated Telegram ids) to restrict who can spend your CMC credits; default is public with a per-user rate limit (`USER_RATE_PER_MIN=12`).

Language: `/lang en`, `/lang id` or `/lang auto` (also `/bahasa`). If the user has not pinned a language, the bot
auto-detects from the message and from Telegram's `language_code`, and otherwise replies in Indonesian. Prices stay in IDR + USD in both languages.

Credit budget (Basic: 15,000/month): a price question costs ~2 credits, `/cek` ~4, `/kenapa` ~4 (history + sentiment context), all cached 30 s–24 h.
