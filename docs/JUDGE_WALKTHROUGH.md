# Judge walkthrough (no login, no API key, no Telegram needed)

1. `git clone <repo-url> && cd check-the-market && pip install -e ".[dev]"`
2. `python scripts/judge_walkthrough.py` — asks the bot Indonesian and English questions on **recorded real CMC responses** (every answer carries a DEMO banner). Language is auto-detected; `/lang en` at the end shows a pinned setting.
   The output we committed is [judge-walkthrough-fixtures.txt](judge-walkthrough-fixtures.txt).
3. `ctm --fixtures "kenapa SOL turun?"` or `ctm --fixtures --lang en "why did SOL drop?"` — try your own question (Indonesian or English).
4. `pytest -q` — 153 offline tests (parser, bilingual replies, number formats, CMC client retries/errors, token checker, guard, receipts, alerts).
5. Proof of live use of the CMC API: [docs/evidence/SUMMARY.md](evidence/SUMMARY.md) lists one real request/response per endpoint (key redacted, timestamps in UTC and WIB),
   [evidence/bot_answers_live.md](evidence/bot_answers_live.md) shows the bot's answers on live data, and
   [FEEDBACK.md](FEEDBACK.md) is the dated API note.
6. With your own CMC key: `CMC_API_KEY=… python scripts/judge_walkthrough.py --live`; each answer's `/sumber` receipt gives a `curl` you can re-run.

Telegram demo: the bot's `@username` is in the DoraHacks submission (if hosted for judging).
