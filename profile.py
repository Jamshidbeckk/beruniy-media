"""The bot's public profile in Telegram. Applied at start, and only where something differs."""
import logging
from pathlib import Path

ABOUT="Instagram’dan video yuklash, Reels 9:16, matn, logo, filtr, kollaj, slayd-shou, MP3 va stiker. Bepul."   # up to 120 characters
# Telegram shows this as one paragraph (line breaks are lost), so keep it to a sentence or two.
DESCRIPTION="Instagram’dan video yuklab beraman va videongizni Reels, MP3, GIF yoki stikerga aylantiraman. Rasmdan kollaj, slayd-shou va o‘yin hisobi posterini ham yasayman."
COMMANDS=[('start','Boshlash'),('help','Qo‘llanma'),('hisob','O‘yin hisobi posteri'),('logo','Logongizni saqlash'),('qr','QR-kod yaratish'),('cancel','Tanlovni bekor qilish'),('id','Mening Telegram ID raqamim')]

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
