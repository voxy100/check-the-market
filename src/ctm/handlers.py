"""Transport-independent bot brain: text in -> Telegram-HTML answer out."""
from __future__ import annotations

import logging
from html import escape

from . import render
from .cmc import CMCAuthError, CMCBadRequest, CMCError, CMCPlanError, CMCRateLimitError
from .config import Config
from .fmt import money
from .i18n import HINT_KEYS, help_text, resolve_lang, t
from .intents import Intent, parse
from .llm import LLMProvider, NullProvider, parse_intent_llm, rewrite_answer
from .market import FeatureUnavailable, MarketService
from .store import Alert, Store
from .tokens import TokenChecker

log = logging.getLogger("ctm.handlers")


class Bot:
    def __init__(self, market: MarketService, store: Store, cfg: Config | None = None, llm: LLMProvider | None = None):
        self.market = market
        self.store = store
        self.cfg = cfg or Config()
        self.llm = llm or NullProvider()
        self.cur = [self.cfg.fiat_primary, self.cfg.fiat_secondary]
        self.tokens = TokenChecker(market.client, market.cache)
        self._receipts: dict[int, list[dict]] = {}

    def _lang(self, chat_id: int, text: str, language_code: str | None = None) -> str:
        return resolve_lang(self.store.lang_get(chat_id), language_code, text)

    # -- entry point ---------------------------------------------------------------
    def reply(self, chat_id: int, text: str, language_code: str | None = None) -> str:
        lang = self._lang(chat_id, text, language_code)
        intent = parse(text)
        if intent.name == "unknown" and not isinstance(self.llm, NullProvider) and not text.startswith("/"):
            intent = parse_intent_llm(self.llm, text) or intent
        log_ref = getattr(self.market.client, "call_log", None)
        n0 = len(log_ref) if log_ref is not None else 0
        try:
            out = self._dispatch(chat_id, intent, lang)
        except FeatureUnavailable as e:
            return render.render_unavailable(e.feature, lang)
        except CMCRateLimitError:
            return t(lang, "err_rate")
        except CMCPlanError:
            log.error("CMC plan/credit problem")
            return t(lang, "err_plan")
        except CMCAuthError:
            log.error("CMC API key rejected")
            return t(lang, "err_auth")
        except CMCBadRequest:
            return t(lang, "err_bad")
        except CMCError as e:
            log.error("CMC error: %s", e)
            return t(lang, "err_cmc")
        except Exception:
            log.exception("unhandled error")
            return t(lang, "err_boom")
        # language may have been pinned/unpinned inside set_lang
        lang = self._lang(chat_id, text, language_code) if intent.name == "set_lang" else lang
        if intent.name == "set_lang":
            # confirmation is already in the (new) language; don't append a receipt
            self.store.lang_touch(chat_id, lang)
            return out
        self.store.lang_touch(chat_id, lang)
        if self.cfg.llm_rewrite and intent.name in {"price", "top", "movers_up", "movers_down", "trending", "sentiment", "compare"}:
            better = rewrite_answer(self.llm, text, out)
            if better:
                out = better
        data_intents = {"price", "top", "movers_up", "movers_down", "trending", "sentiment", "compare", "convert", "token_check", "brief",
                        "watch_list", "explain"}
        if intent.name in data_intents:
            calls = list(log_ref[n0:]) if log_ref is not None else []
            self._receipts[chat_id] = calls
            if self.market.client.mode != "fixtures":
                out += render.receipt_line(calls, lang)
        banner = {"fixtures": t(lang, "demo_banner")}.get(self.market.client.mode, "")
        return banner + out

    # -- intents -------------------------------------------------------------------
    def _dispatch(self, chat_id: int, it: Intent, lang: str) -> str:
        m, cur = self.market, self.cur
        n = it.name
        if n == "help":
            return help_text(lang)
        if n == "set_lang":
            return self._set_lang(chat_id, it, lang)
        if n == "price":
            coins, missing = m.quotes(it.symbols)
            return render.render_price(coins, missing, cur, lang) if coins else self._not_found(missing, lang)
        if n == "top":
            return render.render_top(m.top(it.params.get("limit", 10)), cur, lang)
        if n in ("movers_up", "movers_down"):
            d = "up" if n == "movers_up" else "down"
            coins, source = m.movers(d, it.params.get("limit", 5))
            return render.render_movers(coins, d, source, cur, lang)
        if n == "trending":
            return render.render_trending(m.trending(it.params.get("limit", 5)), cur, lang)
        if n == "sentiment":
            return render.render_sentiment(m.sentiment(), lang)
        if n == "compare":
            coins, missing = m.quotes(it.symbols[:2])
            if len(coins) < 2:
                return self._not_found(missing or it.symbols, lang)
            by = {c.symbol: c for c in coins}
            return render.render_compare(by[it.symbols[0].upper()], by[it.symbols[1].upper()], cur, lang)
        if n == "convert":
            p = it.params
            return render.render_conversion(m.convert(p["amount"], p["src"], p["dst"]), lang)
        if n == "watch_add":
            coins, missing = m.quotes(it.symbols)
            added = self.store.watch_add(chat_id, [c.symbol for c in coins])
            msg = t(lang, "watch_added", syms=", ".join(added)) if added else t(lang, "watch_already")
            return msg + (t(lang, "watch_missing", syms=", ".join(escape(x) for x in missing)) if missing else "")
        if n == "watch_remove":
            k = self.store.watch_remove(chat_id, [s.upper() for s in it.symbols])
            return t(lang, "watch_removed", n=k) if k else t(lang, "watch_not_there")
        if n == "watch_list":
            syms = self.store.watch_list(chat_id)
            if not syms:
                return t(lang, "watch_empty")
            coins, missing = m.quotes(syms)
            return render.render_top_like(t(lang, "watch_title"), coins, cur, lang)
        if n == "alert_add":
            return self._alert_add(chat_id, it, lang)
        if n == "alert_list":
            al = self.store.alert_list(chat_id)
            if not al:
                return t(lang, "alert_empty")
            return f"<b>{t(lang, 'alert_title')}</b>\n" + "\n".join(self._alert_line(a) for a in al)
        if n == "alert_remove":
            ok = self.store.alert_remove(chat_id, int(it.params["id"]))
            return t(lang, "alert_removed") if ok else t(lang, "alert_missing")
        if n == "explain":
            return render.render_explain(m.explain(it.symbols[0]), lang)
        if n == "receipt":
            return render.receipt_detail(self._receipts.get(chat_id, []), lang)
        if n == "brief":
            return self.brief(lang)
        if n == "subscribe":
            new = self.store.sub_add(chat_id)
            return t(lang, "sub_new") if new else t(lang, "sub_already")
        if n == "unsubscribe":
            return t(lang, "sub_stopped") if self.store.sub_remove(chat_id) else t(lang, "sub_none")
        if n == "token_check":
            return render.render_token(self.tokens.check(it.params["query"], it.params.get("chain")), lang=lang)
        if n == "unknown":
            hint = it.params.get("hint")
            key = HINT_KEYS.get(hint)
            return t(lang, key) if key else t(lang, "unknown")
        return t(lang, "unknown")

    def _set_lang(self, chat_id: int, it: Intent, current: str) -> str:
        want = it.params.get("lang")
        if want in ("id", "en"):
            self.store.lang_set(chat_id, want)
            return t(want, f"lang_set_{want}")
        if want == "auto":
            self.store.lang_set(chat_id, None)
            return t(current, "lang_auto")
        pinned = self.store.lang_get(chat_id)
        label = t(current, "lang_label_en" if (pinned or current) == "en" else "lang_label_id")
        src = t(current, "lang_src_pinned" if pinned else "lang_src_auto")
        return t(current, "lang_status", label=label, src=src)

    def _not_found(self, missing: list[str], lang: str = "id") -> str:
        """Honest about unlisted tokens: CMC's coin list does not know them; they may be brand-new DEX tokens or fakes."""
        first = escape(missing[0]) if missing else ""
        return t(lang, "not_found", syms=", ".join(escape(x) for x in missing), first=first)

    def _alert_line(self, a: Alert) -> str:
        sign = "&gt;" if a.direction == "above" else "&lt;"
        return f"#{a.id} {escape(a.symbol)} {sign} {money(a.price, a.currency)}"

    def _alert_add(self, chat_id: int, it: Intent, lang: str) -> str:
        p = it.params
        coins, missing = self.market.quotes(it.symbols[:1])
        if not coins:
            return self._not_found(missing, lang)
        c = coins[0]
        if p["currency"] not in c.price:
            return t(lang, "alert_cur")
        a = self.store.alert_add(chat_id, c.symbol, p["direction"], p["price"], p["currency"])
        if not a:
            return t(lang, "alert_full")
        now = money(c.price.get(p["currency"]), p["currency"])
        word = t(lang, "alert_above" if a.direction == "above" else "alert_below")
        return t(lang, "alert_ok", sym=escape(c.symbol), word=word, price=money(a.price, a.currency), now=now) + "\n" + render.disclaimer(lang)

    def brief(self, lang: str = "id") -> str:
        coins, _ = self.market.quotes(["BTC", "ETH"])
        try:
            movers, source = self.market.movers("up", 3)
        except CMCError:
            movers, source = [], ""
        return render.render_brief(self.market.sentiment(), coins, movers, self.cur, source, lang)

    def due_briefs(self, now=None) -> list[tuple[int, str]]:
        """(chat_id, text) for subscribers who have not yet received today's 07:00 WIB brief, in each user's language."""
        from datetime import datetime

        from .fmt import WIB

        now = now or datetime.now(WIB)
        if now.hour < 7:
            return []
        today = now.strftime("%Y-%m-%d")
        chats = self.store.subs_due(today)
        if not chats:
            return []
        # Fetch market data once, then render per language.
        coins, _ = self.market.quotes(["BTC", "ETH"])
        try:
            movers, source = self.market.movers("up", 3)
        except CMCError:
            movers, source = [], ""
        sent = self.market.sentiment()
        out: list[tuple[int, str]] = []
        cache: dict[str, str] = {}
        for c in chats:
            lang = self.store.lang_for(c)
            if lang not in cache:
                cache[lang] = render.render_brief(sent, coins, movers, self.cur, source, lang)
            self.store.sub_mark_sent(c, today)
            out.append((c, cache[lang]))
        return out

    # -- alerts polling (called by the Telegram runner) -----------------------------
    def check_alerts(self) -> list[tuple[int, str]]:
        alerts = self.store.alert_list()
        if not alerts:
            return []
        coins, _ = self.market.quotes(sorted({a.symbol for a in alerts}))
        by = {c.symbol: c for c in coins}
        fired: list[tuple[int, str]] = []
        for a in alerts:
            c = by.get(a.symbol)
            price = c.price.get(a.currency) if c else None
            if price is None:
                continue
            hit = price >= a.price if a.direction == "above" else price <= a.price
            if hit:
                self.store.alert_mark_fired(a.id)
                lang = self.store.lang_for(a.chat_id)
                word = t(lang, "alert_above" if a.direction == "above" else "alert_below")
                fired.append((a.chat_id, t(lang, "alert_fired", sym=escape(a.symbol), word=word,
                                           price=money(a.price, a.currency), now=money(price, a.currency),
                                           disc=render.disclaimer(lang))))
        return fired
