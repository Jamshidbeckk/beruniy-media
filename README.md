# Beruniy FC — media va Telegram bot

- `yulduz/` — «Noldan yulduzgacha» serial videolari va muqovalari (Instagram uchun to‘liq sifat).
- `bot/` — Telegram bot: futbolchi kartasi, ovoz berish, serial qismlari, admin uchun video yuklash.

## Bot sozlamalari (Render → Environment)
| O‘zgaruvchi | Nima |
|---|---|
| `BOT_TOKEN` | @BotFather bergan token (gitga hech qachon yozilmaydi) |
| `ADMIN_IDS` | admin Telegram ID lari, vergul bilan (botga `/id` yozib bilib olinadi) |
| `GITHUB_TOKEN` | ixtiyoriy: shu repoga Contents read/write ruxsatli token — botga yuborilgan video shu yerga yuklanadi |
| `DATABASE_URL` | ixtiyoriy: Postgres; bo‘lmasa SQLite |

Qo‘shimcha: `CHANNEL` — kartadan oldin obuna talab qilinadigan kanal (masalan `@beruniyfc`, bot kanalda admin bo‘lishi kerak).

Funksiyalar: Web App karta, 💎 brilliant karta (3 do‘st), jamoa rasmi, kunlik viktorina, hisob taxmini, reyting, serial kastingi, yangi qism xabari, haftaning kartasi, admin paneli (`/panel`).

Admin buyruqlari: `/admin`, `/ovoz_yangi Savol | A | B`, `/natija`, `/ovoz_yop`, `/stat`, `/xabar matn`.

