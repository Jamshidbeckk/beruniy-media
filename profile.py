"""The bot's public profile in Telegram. Applied at start, and only where something differs."""
import logging
from pathlib import Path

ABOUT="Video studiya: Reels 9:16, logo, muqova, MP3, GIF, kesish va stiker. Bepul, to‘g‘ridan-to‘g‘ri Telegram’da."   # up to 120 characters
DESCRIPTION="""🎬 Videoni telefonda, Telegram’ning o‘zida tayyorlang.

📱 Reels uchun 9:16 format
🏷 Logo va 🖼 sarlavhali muqova
🔗 Videolarni ulash, 🎵 musiqa qo‘shish
⏩ Tezlik, ✂️ kesish, 📦 siqish
🎧 MP3, GIF, 😀 stiker, ⭕️ dumaloq video
🔳 QR-kod yaratish va o‘qish

Boshlash uchun START ni bosing va video yuboring. Fayl 20 MB gacha."""   # up to 512 characters
COMMANDS=[('start','Boshlash'),('help','Qo‘llanma'),('qr','QR-kod yaratish'),('cancel','Tanlovni bekor qilish'),('id','Mening Telegram ID raqamim')]

async def about(bot):
    if (await bot.get_my_short_description()).short_description!=ABOUT:
        await bot.set_my_short_description(ABOUT)
        return 'updated'
async def description(bot):
    if (await bot.get_my_description()).description!=DESCRIPTION:
        await bot.set_my_description(DESCRIPTION)
        return 'updated'
async def photo(bot):
    # A photo chosen by the owner is never replaced.
    if (await bot.get_user_profile_photos(bot.id,limit=1)).total_count:return
    from telegram import InputProfilePhotoStatic
    image=InputProfilePhotoStatic(Path(__file__).with_name('assets').joinpath('avatar.jpg').read_bytes())
    if hasattr(bot,'set_my_profile_photo'):await bot.set_my_profile_photo(image)
    else:await bot.do_api_request('setMyProfilePhoto',api_kwargs={'photo':image})
    return 'updated'

async def apply(bot):
    for step in (about,description,photo):
        try:print('Profile',step.__name__,await step(bot) or 'unchanged',flush=True)
        except Exception as e:logging.warning("Profile %s failed: %s %s",step.__name__,type(e).__name__,str(e)[:120])   # never stops the bot
