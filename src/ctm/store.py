"""SQLite store for per-chat watchlists, alerts, brief subscriptions and language prefs."""
from __future__ import annotations

import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path

MAX_WATCH = 20
MAX_ALERTS = 10


@dataclass
class Alert:
    id: int
    chat_id: int
    symbol: str
    direction: str  # 'above' | 'below'
    price: float
    currency: str  # 'IDR' | 'USD'


class Store:
    def __init__(self, path: str = ":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._db.executescript(
                """
                CREATE TABLE IF NOT EXISTS watch (chat_id INTEGER, symbol TEXT, PRIMARY KEY (chat_id, symbol));
                CREATE TABLE IF NOT EXISTS subs (chat_id INTEGER PRIMARY KEY, last_sent TEXT);
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, symbol TEXT, direction TEXT,
                    price REAL, currency TEXT, created REAL, fired INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS prefs (
                    chat_id INTEGER PRIMARY KEY, lang TEXT, last_lang TEXT, updated REAL);
                """
            )

    # watchlist -----------------------------------------------------------------
    def watch_add(self, chat_id: int, symbols: list[str]) -> list[str]:
        added = []
        with self._lock:
            n = self._db.execute("SELECT COUNT(*) FROM watch WHERE chat_id=?", (chat_id,)).fetchone()[0]
            for s in symbols:
                if n >= MAX_WATCH:
                    break
                cur = self._db.execute("INSERT OR IGNORE INTO watch VALUES (?,?)", (chat_id, s))
                if cur.rowcount:
                    added.append(s)
                    n += 1
            self._db.commit()
        return added

    def watch_remove(self, chat_id: int, symbols: list[str]) -> int:
        with self._lock:
            n = 0
            for s in symbols:
                n += self._db.execute("DELETE FROM watch WHERE chat_id=? AND symbol=?", (chat_id, s)).rowcount
            self._db.commit()
        return n

    def watch_list(self, chat_id: int) -> list[str]:
        with self._lock:
            return [r[0] for r in self._db.execute("SELECT symbol FROM watch WHERE chat_id=? ORDER BY rowid", (chat_id,))]

    # alerts --------------------------------------------------------------------
    def alert_add(self, chat_id: int, symbol: str, direction: str, price: float, currency: str) -> Alert | None:
        with self._lock:
            n = self._db.execute("SELECT COUNT(*) FROM alerts WHERE chat_id=? AND fired=0", (chat_id,)).fetchone()[0]
            if n >= MAX_ALERTS:
                return None
            cur = self._db.execute(
                "INSERT INTO alerts (chat_id,symbol,direction,price,currency,created) VALUES (?,?,?,?,?,?)",
                (chat_id, symbol, direction, price, currency, time.time()),
            )
            self._db.commit()
            return Alert(cur.lastrowid, chat_id, symbol, direction, price, currency)

    def alert_list(self, chat_id: int | None = None) -> list[Alert]:
        q, args = "SELECT id,chat_id,symbol,direction,price,currency FROM alerts WHERE fired=0", ()
        if chat_id is not None:
            q, args = q + " AND chat_id=?", (chat_id,)
        with self._lock:
            return [Alert(*r) for r in self._db.execute(q + " ORDER BY id", args)]

    def alert_remove(self, chat_id: int, alert_id: int) -> bool:
        with self._lock:
            n = self._db.execute("DELETE FROM alerts WHERE id=? AND chat_id=?", (alert_id, chat_id)).rowcount
            self._db.commit()
        return bool(n)

    def alert_mark_fired(self, alert_id: int) -> None:
        with self._lock:
            self._db.execute("UPDATE alerts SET fired=1 WHERE id=?", (alert_id,))
            self._db.commit()

    # daily brief subscriptions ---------------------------------------------------
    def sub_add(self, chat_id: int) -> bool:
        with self._lock:
            n = self._db.execute("INSERT OR IGNORE INTO subs (chat_id) VALUES (?)", (chat_id,)).rowcount
            self._db.commit()
        return bool(n)

    def sub_remove(self, chat_id: int) -> bool:
        with self._lock:
            n = self._db.execute("DELETE FROM subs WHERE chat_id=?", (chat_id,)).rowcount
            self._db.commit()
        return bool(n)

    def subs_due(self, today: str) -> list[int]:
        with self._lock:
            return [r[0] for r in self._db.execute("SELECT chat_id FROM subs WHERE last_sent IS NULL OR last_sent<>?", (today,))]

    def sub_mark_sent(self, chat_id: int, today: str) -> None:
        with self._lock:
            self._db.execute("UPDATE subs SET last_sent=? WHERE chat_id=?", (today, chat_id))
            self._db.commit()


    # language preference ---------------------------------------------------------
    def lang_get(self, chat_id: int) -> str | None:
        """Pinned language ('id'/'en'), or None when the user has not set one (auto)."""
        with self._lock:
            row = self._db.execute("SELECT lang FROM prefs WHERE chat_id=?", (chat_id,)).fetchone()
        return row[0] if row and row[0] in ("id", "en") else None

    def lang_last(self, chat_id: int) -> str | None:
        with self._lock:
            row = self._db.execute("SELECT last_lang FROM prefs WHERE chat_id=?", (chat_id,)).fetchone()
        return row[0] if row and row[0] in ("id", "en") else None

    def lang_for(self, chat_id: int) -> str:
        """Language to use when there is no new message (daily brief, fired alerts)."""
        return self.lang_get(chat_id) or self.lang_last(chat_id) or "id"

    def lang_set(self, chat_id: int, lang: str | None) -> None:
        """Pin 'id'/'en', or pass None to return to auto-detect."""
        now = time.time()
        last = lang if lang in ("id", "en") else None
        with self._lock:
            self._db.execute(
                "INSERT INTO prefs (chat_id, lang, last_lang, updated) VALUES (?,?,?,?) "
                "ON CONFLICT(chat_id) DO UPDATE SET lang=excluded.lang, "
                "last_lang=COALESCE(excluded.last_lang, prefs.last_lang), updated=excluded.updated",
                (chat_id, lang, last, now),
            )
            self._db.commit()

    def lang_touch(self, chat_id: int, last: str) -> None:
        """Remember the language used for this chat, without changing a pinned setting."""
        if last not in ("id", "en"):
            return
        with self._lock:
            self._db.execute(
                "INSERT INTO prefs (chat_id, last_lang, updated) VALUES (?,?,?) "
                "ON CONFLICT(chat_id) DO UPDATE SET last_lang=excluded.last_lang, updated=excluded.updated",
                (chat_id, last, time.time()),
            )
            self._db.commit()
