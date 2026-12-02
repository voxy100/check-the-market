# Demo script (screen recording, ~2:50, Telegram on a phone or desktop)

Record in Telegram, dark mode, bot already running on a live key. Start in Indonesian, then show English. Keep text big.

| t | Say / type | Show |
|---|---|---|
| 0:00 | “Halo, ini Check The Market (CTM): bot Telegram pakai data CoinMarketCap, harganya dalam Rupiah.” | Bot profile, `/start` |
| 0:12 | `harga BTC berapa?` | IDR + USD, the lookalike note; point at the **🧾 Sumber** line |
| 0:30 | `/sumber` | The exact `curl`, server timestamp, hash. “Setiap angka bisa dicek ulang.” |
| 0:48 | `kenapa SOL turun?` | Path, vs BTC, vs market, volume, the line “penyebab pasti nggak ada di data CMC, nggak aku tebak” |
| 1:15 | `aman nggak token PEPE?` | Scanner level, findings in Bahasa, liquidity |
| 1:40 | `/cek` on a new, fake-looking token or a lookalike ticker (e.g. `/cek cake bsc`) | Honest warnings; “bukan jaminan aman” |
| 2:00 | `apa yang lagi naik hari ini?` then `500rb dapat berapa SOL?` | Movers + the market-cap filter note; rupiah conversion |
| 2:10 | `/brief` and `/langganan` | “Tiap pagi 07.00 WIB.” |
| 2:20 | `/lang en` then `what is moving today?` / `why did SOL drop?` / `how much is 2 BTC in IDR?` | English replies, still in Rupiah + USD, NFA/DYOR footer in English. |
| 2:40 | Terminal: `pytest -q` (153 passed), `docs/evidence/` folder | “Semua endpoint punya sampel asli.” Close with #BuildwithCMC |

Before recording: run `/brief` once to warm caches, check the Fear & Greed value reads sensibly, and never show `.env` or the token.
