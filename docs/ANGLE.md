# The angle: why this is not “yet another price bot”

A scan of the round's public entries (see the competitor notes) showed the generic niches are full: MCP servers, “berapa harga X”
Q&A, RWA spread radars, SinyalKoin-style slash-command bots. One Indonesian agent (MemeRadar, a CLI) and a local web chat (Samudra) exist.

**Check The Market (CTM) is a public Telegram bot for Indonesian retail users (also fully usable in English), built around trust:**

1. **Bilingual, IDR first.** Indonesian and English (`/lang` or `/bahasa`; auto-detect from the message and Telegram language, default Indonesian). Every number is Rupiah plus USD (percent changes always from USD, because CMC's non-USD percent fields were wrong on global metrics).
2. **A receipt per answer.** One line under each reply names the CMC endpoints and credits; `/sumber` prints the exact re-runnable `curl`, the CMC server timestamp and a hash.
3. **“Kenapa SOL turun?” with data only.** From one hourly `quotes/historical` call it shows the coin's own path, its move versus BTC and versus the total market, the biggest hourly move in WIB and the volume change. It says plainly that news and whale activity are not in CMC data and does not guess.
4. **Cek Token: an anti-scam shield.** For a ticker or a contract address it uses CMC's DEX security scan and DEX data (scanner level, taxes, honeypot/rug/blacklist findings translated to Indonesian, liquidity, age), and warns about lookalike symbols. It never says “safe to buy”.
5. **Honest about the unlisted.** If CMC's coin list does not know a symbol, the bot says so and points to `/cek`.
6. **Pasar Pagi.** `/brief` or a 07:00 WIB subscription: sentiment, dominance, BTC/ETH in IDR, a lookalike-safe top of the market.
7. **Plain commands as a fallback** and an optional, swappable LLM that may only parse an unknown question or rephrase an answer, with a number guard that rejects any rewrite containing a number not present in the data.
