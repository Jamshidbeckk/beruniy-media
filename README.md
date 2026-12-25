# Yukla • [@YuklaKliplarBot](https://t.me/YuklaKliplarBot)

Ochiq havola yoki Telegram faylini yuboring. Tugmalar orqali video sifati, MP3, GIF, kesish, siqish va kadr olishni tanlang. QR uchun rasm, tarjima uchun UTF-8 kodlangan SRT faylini yuboring. Natijani Telegram pleyerida ko‘ring.

## Studiya tugmalari

9:16 format, Beruniy FC logosi (`assets/logo.png`), muqova, videolarni ulash, musiqa, ovozsiz, tezlik, dumaloq video, stiker va `/qr`. Bepul server sekin bo‘lgani uchun yangi videolar 720p da tayyorlanadi. Chegaralar `studio.py` boshida.

Videoga matn, SRT yozuvlari, rang filtrlari, burish, teskari o‘ynatish va ovoz effektlari ham `studio.py` da. Rasm amallari (matn, logo, o‘lcham, kollaj, slayd-shou) va `/hisob` posteri `photo.py` da. Instagram’ning rasmli postlari `fetch.py` dagi `get_photos` orqali olinadi; Instagram cheklasa, bot buni aytadi.

Render’da bot har 10 daqiqada o‘z manziliga so‘rov yuborib, uyquga ketmaydi. Zaxira sifatida `main` tarmog‘idagi `keepalive.yml` ham uni uyg‘otadi.

## Statistika va logolar

`OWNER_ID` ga bot egasining Telegram raqamini (`/id`) yozing: unga `/stat` ochiladi. Hisob va foydalanuvchi logolari egasining bot bilan suhbatida qadab qo‘yilgan `yukla-hisob.json` faylida saqlanadi, odamlar faqat xesh ko‘rinishida yoziladi. `OWNER_ID` bo‘lmasa, bular qayta ishga tushganda o‘chadi.

## Render orqali ishga tushirish

1. [@BotFather](https://t.me/BotFather) → /mybots → @YuklaKliplarBot → API Token. Kalitni faqat server sozlamasiga kiriting. Bot faqat nomi «Yukla» bilan boshlanadigan bot kaliti bilan ishga tushadi.
2. ZIP ichidagi loyiha fayllarini yangi yopiq GitHub repozitoriysining ildiziga yuklang. `render.yaml` va `Dockerfile` ichki papkada qolmasin. Token yoki .env faylini yuklamang.
3. [Render](https://dashboard.render.com/) ichida New → Blueprint ni tanlang va repozitoriyni ulang. `BOT_TOKEN` uchun BotFather bergan tokenni maxfiy maydonga kiriting. `WEBHOOK_SECRET` avtomatik yaratiladi. Narxni tekshiring. Loyiha free rejaga moslangan.
4. Holat Live bo‘lgach, botga `/start` va kichik video yuboring. `/id` orqali o‘z Telegram ID raqamingizni oling. Kirishni cheklamoqchi bo‘lsangiz, Environment ichida `ALLOWED_USERS` ga raqamlarni vergul bilan ajratib yozing. Bu o‘zgaruvchi bo‘lmasa, bot barcha shaxsiy chatlar uchun ochiq. Guruhlarda ishlamaydi.
5. Bepul xizmat uyquga ketganda birinchi javob kechikishi mumkin. Bir token bilan faqat bir nusxa ishlating. Webhook manzili Render manziliga /telegram qo‘shish orqali avtomatik sozlanadi. Unga oddiy brauzer bilan kirish test hisoblanmaydi.

## Kompyuterda ishga tushirish

Linux yoki Docker tavsiya qilinadi. Bash terminalida loyiha papkasida quyidagilarni bajaring.

```bash
docker build -t yukla-bot .
read -rs -p 'BotFather tokeni ' BOT_TOKEN
export BOT_TOKEN
docker run --rm -e BOT_TOKEN yukla-bot
unset BOT_TOKEN
```

Docker ishlatmasangiz Linux, Python 3.12, ffmpeg hamda ffprobe kerak. Virtual muhitda `pip install -r requirements.txt` buyrug‘ini bajaring. BOT_TOKEN muhit o‘zgaruvchisini yuqoridagidek kiriting va `python bot.py` buyrug‘ini ishga tushiring. Render manzili berilmasa bot polling rejimida ishlaydi. Mahalliy sinov uchun `python -m unittest -v test_bot` yetarli. Sinov token talab qilmaydi.

## Ixtiyoriy AI

`GEMINI_API_KEY` va `AI_USERS` ga ruxsat berilgan Telegram ID raqamlarini sozlang. AI_USERS bo‘lmasa ALLOWED_USERS ro‘yxati ishlatiladi. Ikkalasi ham bo‘sh bo‘lsa AI yopiq. Har so‘rovda foydalanuvchi tasdig‘i so‘raladi. Google’ga audio yoki SRT matni yuboriladi. Xizmat pullik bo‘lishi mumkin. Modelni `GEMINI_MODEL` va `GEMINI_TTS_MODEL` orqali almashtirish mumkin. Ovozlashtirish ovoz yo‘lini almashtiradi. Lab harakati bilan sinxronlashtirish yo‘q. Xulosa nutqdan olinadi.

## Chegaralar

- Telegram’dan olinadigan fayl 20 MB gacha, havoladagi manba 95 MB gacha, yuboriladigan natija 49 MB gacha. Video 30 daqiqagacha, AI 3 daqiqagacha, kesma 5 daqiqagacha, GIF 15 soniyagacha.
- Faqat ochiq va foydalanishga ruxsat berilgan manbalar uchun. Login, DRM, alohida audio va video oqimlari yoki JavaScript talab qilinadigan video ishlamasligi mumkin. Sayt o‘zgarsa yt-dlp versiyasini yangilang va tekshiring.
- Har foydalanuvchining eng oxirgi tanlovi xotirada 20 daqiqa amal qiladi. Qayta ishga tushirilsa navbat va tanlovlar yo‘qoladi. Vaqtinchalik fayllar ish tugashi bilan o‘chiriladi. Telegram chatidagi xabarlar qoladi.
- APK’dagi telefon brauzeri, ekran qulfini boshqarish, TV, vidjet, yopiq papka va telefon tarmog‘idagi uzatish funksiyalari bu botga kiritilmagan.

## YouTube va Telegram

Shaxsiy xabarda YouTube havolasi kelsa, bot videoni avtomatik tayyorlashga urinadi. Telegram xabardagi havolaga video faylini biriktirgan bo‘lsa, uni olish uchun Render Environment’da TG_API_ID va TG_API_HASH ni sozlang. Ularni https://my.telegram.org/apps orqali oling. GitHub’ga yozmang. Bot BOT_TOKEN bilan o‘z nomidan ulanadi. Shaxsiy akkaunt seansi kerak emas. Seans faqat tezkor xotirada turadi. Video topilmasa bot ochiq manbadan olishga urinadi. Telegram har bir havolaga fayl biriktirmaydi.
