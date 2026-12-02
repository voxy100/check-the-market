# X post draft (for Voxy to publish himself — not posted)

**Main post**

Check The Market (CTM) — bot Telegram pakai data @CoinMarketCap 🇮🇩

Tanya pakai bahasa biasa (Indonesia atau English), harga dalam Rupiah. Tiap jawaban ada STRUK-nya: endpoint CMC + waktu, bisa dicek ulang.

• "kenapa SOL turun?" → dijawab dari data CMC aja, nggak ngarang berita
• /cek token → scan keamanan DEX
• Pasar Pagi jam 07.00

#BuildwithCMC

[attach: demo video] [add repo link + @BotUsername]

**Reply thread (optional)**

1/ Yang bikin beda: bot bilang "ini nggak ada di data CMC" daripada menebak. BTC aja punya 13 token tiruan di CMC, jadi simbol selalu di-resolve ke yang peringkat tertinggi dan diberi peringatan.
2/ Catatan jujur soal API ada di FEEDBACK.md di repo: apa yang bagus, apa yang bikin bingung (plan gating, convert 1 mata uang, dll).
3/ Open source, 153 tes, bilingual, bisa dicoba tanpa key: `ctm --fixtures "kenapa SOL turun?"`

_Check before posting: bot username, repo URL, that the bot is actually running, no token/key in the video._
