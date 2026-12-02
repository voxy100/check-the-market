"""Telegram front-end: plain long polling over the Bot API (no framework, easy to read and test)."""
from __future__ import annotations

import collections
import logging
import threading
import time

import requests

from .app import ConfigError, build_bot
from .config import Config
from .handlers import Bot
from .i18n import resolve_lang, t

log = logging.getLogger("ctm.telegram")

COMMANDS_ID = [
    ("harga", "Harga koin, mis. /harga BTC ETH"), ("top", "Top market cap, mis. /top 10"),
    ("naik", "Koin yang lagi naik"), ("turun", "Koin yang lagi turun"), ("trending", "Koin trending"),
    ("sentimen", "Fear & Greed + kondisi pasar"), ("bandingkan", "Bandingkan 2 koin, mis. /bandingkan ETH SOL"),
    ("konversi", "Konversi, mis. /konversi 0.5 BTC IDR"), ("watch", "Tambah ke watchlist"),
    ("watchlist", "Lihat watchlist"), ("alert", "Alert harga, mis. /alert BTC > 1200000000"),
    ("alerts", "Lihat alert aktif"),
    ("kenapa", "Kenapa koin naik/turun (data CMC saja)"), ("cek", "Cek keamanan token (nama atau kontrak)"),
    ("brief", "Ringkasan Pasar Pagi"), ("langganan", "Kirim Pasar Pagi tiap 07.00 WIB"), ("berhenti", "Berhenti langganan"),
    ("sumber", "Struk request ke CMC"), ("bantuan", "Cara pakai"),
    ("bahasa", "Bahasa: /bahasa id, /bahasa en, atau /bahasa auto"),
]
COMMANDS_EN = [
    ("price", "Coin price, e.g. /price BTC ETH"), ("top", "Top market cap, e.g. /top 10"),
    ("gainers", "Biggest gainers"), ("losers", "Biggest losers"), ("trending", "Trending coins"),
    ("sentiment", "Fear & Greed + market snapshot"), ("compare", "Compare 2 coins, e.g. /compare ETH SOL"),
    ("convert", "Convert, e.g. /convert 0.5 BTC IDR"), ("watch", "Add to watchlist"),
    ("watchlist", "Show watchlist"), ("alert", "Price alert, e.g. /alert BTC > 1200000000"),
    ("alerts", "Show active alerts"),
    ("why", "Why a coin moved (CMC data only)"), ("check", "Token safety check (name or contract)"),
    ("brief", "Morning market brief"), ("subscribe", "Daily Morning Brief at 07:00 WIB"), ("unsubscribe", "Stop the Morning Brief"),
    ("source", "Receipt of the CMC requests"), ("help", "How to use the bot"),
    ("lang", "Language: /lang en, /lang id, or /lang auto"),
]
# Default menu (users whose Telegram language is neither id nor en): Indonesian, plus /lang.
COMMANDS = COMMANDS_ID + [("lang", "Language: /lang en, /lang id, or /lang auto")]


class RateLimiter:
    def __init__(self, per_minute: int):
        self.per_minute = per_minute
        self._hits: dict[int, collections.deque] = collections.defaultdict(collections.deque)

    def allow(self, user_id: int, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        q = self._hits[user_id]
        while q and q[0] <= now - 60:
            q.popleft()
        if len(q) >= self.per_minute:
            return False
        q.append(now)
        return True


class TelegramRunner:
    def __init__(self, token: str, bot: Bot, cfg: Config, session: requests.Session | None = None):
        self.api = f"https://api.telegram.org/bot{token}"
        self.bot, self.cfg = bot, cfg
        self.http = session or requests.Session()
        self.limiter = RateLimiter(cfg.user_rate_per_min)
        self._stop = threading.Event()

    def call(self, method: str, **payload):
        r = self.http.post(f"{self.api}/{method}", json=payload, timeout=70)
        r.raise_for_status()
        return r.json().get("result")

    def send(self, chat_id: int, text: str) -> None:
        for i in range(0, len(text), 4000):
            try:
                self.call("sendMessage", chat_id=chat_id, text=text[i : i + 4000], parse_mode="HTML",
                          disable_web_page_preview=True)
            except requests.RequestException as e:  # never log the URL: it contains the token
                log.error("sendMessage failed: %s", e.__class__.__name__)

    def handle_update(self, upd: dict) -> None:
        msg = upd.get("message") or {}
        frm = msg.get("from") or {}
        text, chat, user = msg.get("text"), (msg.get("chat") or {}).get("id"), frm.get("id")
        language_code = frm.get("language_code")
        if not text or chat is None:
            return
        lang = resolve_lang(self.bot.store.lang_get(chat), language_code, text)
        if self.cfg.allowed_user_ids and user not in self.cfg.allowed_user_ids:
            self.send(chat, t(lang, "err_private"))
            return
        if not self.limiter.allow(user or chat):
            self.send(chat, t(lang, "err_slow"))
            return
        self.send(chat, self.bot.reply(chat, text, language_code=language_code))

    def _alert_loop(self) -> None:
        while not self._stop.wait(self.cfg.alert_poll_seconds):
            try:
                for chat_id, text in self.bot.check_alerts() + self.bot.due_briefs():
                    self.send(chat_id, text)
            except Exception:
                log.exception("alert check failed")

    def run(self) -> None:
        try:
            def _cmds(rows):
                return [{"command": c, "description": d} for c, d in rows]
            self.call("setMyCommands", commands=_cmds(COMMANDS))
            self.call("setMyCommands", commands=_cmds(COMMANDS_ID), language_code="id")
            self.call("setMyCommands", commands=_cmds(COMMANDS_EN), language_code="en")
        except requests.RequestException as e:
            log.warning("setMyCommands failed: %s", e.__class__.__name__)
        threading.Thread(target=self._alert_loop, daemon=True).start()
        offset = None
        log.info("Bot started (data source: %s)", self.cfg.cmc_mode)
        while not self._stop.is_set():
            try:
                for upd in self.call("getUpdates", offset=offset, timeout=50, allowed_updates=["message"]) or []:
                    offset = upd["update_id"] + 1
                    self.handle_update(upd)
            except requests.RequestException as e:
                log.warning("getUpdates failed (%s); retrying", e.__class__.__name__)
                time.sleep(3)

    def stop(self) -> None:
        self._stop.set()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("urllib3").setLevel(logging.WARNING)  # urllib3 debug lines would print the token URL
    cfg = Config.from_env()
    if not cfg.telegram_token:
        print("error: TELEGRAM_BOT_TOKEN is not set (see docs/BOTFATHER_SETUP.md)")
        return 2
    try:
        bot = build_bot(cfg)
    except ConfigError as e:
        print(f"error: {e}")
        return 2
    TelegramRunner(cfg.telegram_token, bot, cfg).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
