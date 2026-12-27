# Yukla • [@YuklaKliplarBot](https://t.me/YuklaKliplarBot)

Ochiq Instagram yoki TikTok havolasini yuboring, bot videosini (rasmli postda rasmlarini) qaytaradi. Alohida bo‘lim: o‘chirilgan xabarlar (pastda). Oldingi montaj tugmalari `b1d5589` commitida saqlangan.

Render’da bot har 10 daqiqada o‘z manziliga so‘rov yuborib, uyquga ketmaydi. Zaxira sifatida `main` tarmog‘idagi `keepalive.yml` ham uni uyg‘otadi.

## Statistika

`OWNER_ID` ga bot egasining Telegram raqamini (`/id`) yozing: unga `/stat` ochiladi. Hisob egasining bot bilan suhbatida qadab qo‘yilgan `yukla-hisob.json` faylida saqlanadi, odamlar faqat xesh ko‘rinishida yoziladi. `OWNER_ID` bo‘lmasa, bular qayta ishga tushganda o‘chadi.

Manbani bilish uchun havolani `https://t.me/YuklaKliplarBot?start=insta` ko‘rinishida ulashing (`insta` o‘rniga istalgan lotincha nom). Har kuni soat 21:00 da (Toshkent) hisobot egasiga o‘zi keladi. `/stat` har bir manbadan kelgan yangi odamlarni ko‘rsatadi.

## Guruhlar

Bot guruhdagi Instagram va TikTok havolalariga videosini yuboradi, boshqa xabarlarga tegmaydi. Havolalarni ko‘rishi uchun u admin bo‘lishi yoki @BotFather → /setprivacy → Disable qilinishi kerak. Har guruhda 10 daqiqada 10 ta yuklash.

## O‘chirilgan xabarlar

`saver.py` yuklashdan mustaqil ishlaydi. Botni profilidagi Chat Automation orqali ulagan odamga suhbatdoshi o‘chirgan yoki tahrirlagan xabarning asl nusxasi keladi. Avval @BotFather’da Business Mode’ni yoqing. Xabarlar faqat xotirada, 7 kungacha turadi va qayta ishga tushganda o‘chadi. Bir martalik media ataylab saqlanmaydi. Buyruqlar: `/ochirilgan`, `/tozala`.

## Render orqali ishga tushirish

1. [@BotFather](https://t.me/BotFather) → /mybots → @YuklaKliplarBot → API Token. Kalitni faqat server sozlamasiga kiriting. Bot faqat nomi «Yukla» bilan boshlanadigan bot kaliti bilan ishga tushadi.
2. ZIP ichidagi loyiha fayllarini yangi yopiq GitHub repozitoriysining ildiziga yuklang. `render.yaml` va `Dockerfile` ichki papkada qolmasin. Token yoki .env faylini yuklamang.
3. [Render](https://dashboard.render.com/) ichida New → Blueprint ni tanlang va repozitoriyni ulang. `BOT_TOKEN` uchun BotFather bergan tokenni maxfiy maydonga kiriting. `WEBHOOK_SECRET` avtomatik yaratiladi. Narxni tekshiring. Loyiha free rejaga moslangan.
4. Holat Live bo‘lgach, botga `/start` va Instagram havolasini yuboring. `/id` orqali o‘z Telegram ID raqamingizni oling. Kirishni cheklamoqchi bo‘lsangiz, Environment ichida `ALLOWED_USERS` ga raqamlarni vergul bilan ajratib yozing. Bu o‘zgaruvchi bo‘lmasa, bot barcha shaxsiy chatlar uchun ochiq.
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

## Chegaralar

- Havoladagi manba 95 MB gacha, yuboriladigan natija 49 MB gacha, video 30 daqiqagacha.
- Faqat ochiq va foydalanishga ruxsat berilgan manbalar uchun. Login, DRM, alohida audio va video oqimlari yoki JavaScript talab qilinadigan video ishlamasligi mumkin. Sayt o‘zgarsa yt-dlp versiyasini yangilang va tekshiring.
- Qayta ishga tushirilsa navbat yo‘qoladi. Vaqtinchalik fayllar ish tugashi bilan o‘chiriladi.

## YouTube va Telegram

Shaxsiy xabarda YouTube havolasi kelsa, bot videoni avtomatik tayyorlashga urinadi. Telegram xabardagi havolaga video faylini biriktirgan bo‘lsa, uni olish uchun Render Environment’da TG_API_ID va TG_API_HASH ni sozlang. Ularni https://my.telegram.org/apps orqali oling. GitHub’ga yozmang. Bot BOT_TOKEN bilan o‘z nomidan ulanadi. Shaxsiy akkaunt seansi kerak emas. Seans faqat tezkor xotirada turadi. Video topilmasa bot ochiq manbadan olishga urinadi. Telegram har bir havolaga fayl biriktirmaydi.
