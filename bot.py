import asyncio,logging,os,re,secrets,tempfile,time,subprocess
from pathlib import Path
from hashlib import sha256
from telegram import InlineKeyboardButton as Button, InlineKeyboardMarkup as Keys, Update
from telegram.ext import Application,MessageHandler,CallbackQueryHandler,filters
from telegram.error import TelegramError
from fetch import valid,social
import media,ai,preview

WELCOME="""⬇️ Yukla • Video yordamchi

YouTube havolasini yuboring. Bot videoni avtomatik olishga urinadi. Instagram, TikTok yoki boshqa ochiq havolalar va fayllar uchun menyudan amalni tanlang.

✂️ Video kesish, GIF, MP3, rasm va siqish
🔎 QR-kodni o‘qish uchun rasm yuboring
💬 SRT tarjimasi va ovoz uchun AI tugmasini tanlang

Fayl 20 MB gacha, natija 49 MB gacha. Faqat foydalanishga ruxsatingiz bor materiallarni yuboring.
/help — qo‘llanma   /cancel — tanlovni bekor qilish"""
HELP="""1. Havolani yoki videoni yuboring.
2. Masalan, «Kesish»ni bosing. 12 8 deb yozsangiz, 12-soniyadan boshlab 8 soniya olinadi.
3. Natijani Telegram’da ko‘ring yoki qurilmaga saqlang.

Sifat tugmalari maksimal o‘lchamni bildiradi. GIF 15 soniya, kesma 5 daqiqa, AI 3 daqiqagacha. Ayrim saytlar videoni olishga ruxsat bermaydi.

Tanlov 20 daqiqada eskiradi. Vaqtinchalik fayllar ishlovdan so‘ng o‘chiriladi. Telegram chatidagi xabarlar saqlanadi. /cancel faol ishlovni to‘xtatmaydi."""
AI={'subs','translate','dub','summary'}
LABELS={'360':'360p','720':'📥 720p','1080':'1080p','mp3':'🎧 MP3','cut':'✂️ Kesish','gif':'GIF','frame':'📷 Kadr','small':'📦 Siqish','qr':'QR o‘qish','subs':'💬 SRT','translate':'SRT → O‘zbekcha','dub':'🎙 Ovoz UZ','summary':'📝 Mazmun'}
ROWS={'video':[['mp3','small'],['cut','gif','frame'],['subs','dub','summary']],'audio':[['mp3','subs','summary']],'photo':[['qr']],'srt':[['translate']]}
ROWS['url']=[['360','720','1080']]+ROWS['video']
items={}
recent={}
def cache_key(uid,item,action):
    if item[2]=='url' and action in ('360','720','1080') and social(item[3])[0]:
        return uid,action,sha256(item[3].encode()).digest()

pending={}
active=set()
slots=asyncio.Semaphore(2)
allowed={int(i) for i in os.getenv('ALLOWED_USERS','').split(',') if i.strip()}
ai_users={int(i) for i in os.getenv('AI_USERS','').split(',') if i.strip()} or allowed
def cleanup():
    now=time.monotonic()
    for key,(expires,_) in list(recent.items()):
        if now>=expires:recent.pop(key,None)
    for uid in list(items):
        if now-items[uid][0]>1200:
            items.pop(uid,None);pending.pop(uid,None)
def keyboard(kind,ident):
    return Keys([[Button(LABELS[k],callback_data=ident+':'+k) for k in row] for row in ROWS[kind]])
def parse_time(action,text):
    fields=text.split()
    if len(fields)!=(1 if action=='frame' else 2) or not all(re.fullmatch(r'\d{1,5}',v) for v in fields):
        raise media.Notice("Kadr uchun 12, parcha uchun 12 8 kabi soniya yozing.")
    start=int(fields[0]);length=0 if len(fields)==1 else int(fields[1])
    if action!='frame' and not 1<=length<=(15 if action=='gif' else 300):
        raise media.Notice('GIF 1–15 soniya, kesish 1–300 soniya.')
    return start,length

async def deliver(msg,path,action):
    kw=dict(write_timeout=150,read_timeout=150)
    caption="Yukla • "+LABELS[action]+(" • AI ovozi" if action=='dub' else "")
    if path.suffix=='.mp4' and action.isdigit():
        caption="Yukla • Video"
    if path.suffix=='.mp4':return await msg.reply_video(path,supports_streaming=True,caption=caption,**kw)
    if path.suffix=='.mp3':return await msg.reply_audio(path,caption=caption,**kw)
    if path.suffix=='.jpg':return await msg.reply_photo(path,caption=caption,**kw)
    return await msg.reply_document(path,caption=caption,**kw)
async def process(ctx,msg,uid,item,action,start=0,length=0):
    if uid in active: return await msg.reply_text("Oldingi fayl tayyorlanmoqda.")
    if len(active)>=6:return await msg.reply_text("Navbat band. Birozdan keyin urining.")
    active.add(uid)
    status=None
    try:
        key=cache_key(uid,item,action)
        if key in recent:
            try:
                await msg.reply_video(recent[key][1],supports_streaming=True,caption="Yukla • "+LABELS[action])
                return True
            except TelegramError:
                recent.pop(key,None)
        status=await msg.reply_text("⏳ Navbatga qo‘shildi" if slots.locked() else "⏳ "+LABELS[action]+" • Tayyorlanmoqda…")
        async with slots:
            _,ident,kind,value,*origin=item

            with tempfile.TemporaryDirectory(prefix='yukla-') as tmp:
                folder=Path(tmp)
                if kind=='url':
                    quality=action if action.isdigit() else 'audio' if action in ('mp3','summary','subs') else '720'
                    src=None
                    if origin and social(value)[0]=='YouTube' and action!='1080':
                        src=await preview.fetch(uid,origin[0],value,folder,status)
                        if src:
                            try:
                                _,tracks=await asyncio.to_thread(media.probe,src)
                                if not any(t['codec_type']=='video' for t in tracks):
                                    src=None
                            except media.Notice:
                                src=None
                    if not src:
                        src=await asyncio.to_thread(media.retrieve,folder,value,quality)
                else:
                    data=await ctx.bot.get_file(value)
                    if (data.file_size or 0)>20_000_000:raise media.Notice("Fayl 20 MB dan katta.")
                    src=folder/'source.media'
                    await data.download_to_drive(custom_path=src,read_timeout=90)
                if action=='qr':
                    out=await asyncio.to_thread(media.readqr,src)
                elif action in AI:
                    out=await asyncio.to_thread(ai.run,src,action)
                else:
                    out=await asyncio.to_thread(media.convert,src,action,start,length)
                if isinstance(out,str):await msg.reply_text(out,disable_web_page_preview=True)
                else:
                    sent=await deliver(msg,out,action)
                    if key and sent.video:
                        print('Video delivered',social(value)[0],flush=True)
                        if len(recent)>=512:recent.pop(next(iter(recent)))
                        recent[key]=(time.monotonic()+1200,sent.video.file_id)
        return True
    except media.Notice as e:await msg.reply_text(str(e))
    except subprocess.TimeoutExpired:await msg.reply_text("Vaqt tugadi. Qisqaroq video yuboring.")
    except Exception as e:
        logging.warning("Job failed: %s",type(e).__name__)
        await msg.reply_text("Ishlov tugamadi. Fayl, havola yoki xizmat limitini tekshiring.")
    finally:
        active.discard(uid)
        if status:
            try:await status.delete()
            except TelegramError:pass

async def handle(update:Update,ctx):
    cleanup()
    msg=update.effective_message;uid=update.effective_user.id;q=update.callback_query
    if q:await q.answer()
    if update.effective_chat.type!='private':return
    if allowed and uid not in allowed:return await msg.reply_text("Bu bot yopiq. Telegram ID "+str(uid))
    text=(msg.text or getattr(msg,'caption',None) or '').strip()
    if text in ('/start','/help','/cancel','/id'):
        if text=='/id':return await msg.reply_text(str(uid))
        if text!='/help':items.pop(uid,None);pending.pop(uid,None)
        return await msg.reply_text({'/help':HELP,'/start':WELCOME,'/cancel':'Tanlov bekor qilindi.'}[text])
    if q:
        ident,_,action=q.data.partition(':')
        item=items.get(uid)
        if not item or item[1]!=ident:return await msg.reply_text("Tanlov eskirdi. Fayl yoki havolani qayta yuboring.")
        if action=='cancel':pending.pop(uid,None);return await msg.reply_text("Bekor qilindi.")
        confirmed=action.startswith('yes-')
        action=action.removeprefix('yes-')
        if not any(action in row for row in ROWS[item[2]]):return
        pending.pop(uid,None)
        if action in AI:
            if not os.getenv("GEMINI_API_KEY") or uid not in ai_users:return await msg.reply_text("AI bot egasi tomonidan yoqilmagan. Boshqa amallar ishlaydi.")
            if not confirmed:
                return await msg.reply_text("Ovoz yoki SRT matni Google Gemini’ga yuboriladi. AI xatosi bo‘lishi mumkin. Davom etasizmi?",reply_markup=Keys([[Button("Ha",callback_data=ident+':yes-'+action),Button("Bekor qilish",callback_data=ident+':cancel')]]))
        if action in ('cut','frame','gif'):
            pending[uid]=(ident,action)
            return await msg.reply_text("Kadr soniyasini yozing. Masalan, 12" if action=='frame' else "Boshlanish va davomiylikni soniyada yozing. Masalan, 12 8")
        return await process(ctx,msg,uid,item,action)
    file=msg.video or msg.animation or msg.audio or msg.voice or msg.document or (msg.photo[-1] if msg.photo else None)
    link=re.search(r'https?://[^\s<>"]+',text)
    if file:
        if (file.file_size or 0)>20_000_000:return await msg.reply_text("20 MB gacha fayl yoki ochiq havola yuboring.")
        mime=getattr(file,'mime_type','') or ''
        name=(getattr(file,'file_name','') or '').lower()
        kind='srt' if name.endswith('.srt') else 'photo' if msg.photo or mime.startswith("image/") and not msg.animation else 'audio' if msg.audio or msg.voice or mime.startswith('audio/') else 'video'
        value=file.file_id
    elif link and valid(link.group()):
        kind='url'
        platform,value=social(link.group().rstrip(".,!)]»"))
    elif uid in pending and uid in items:
        ident,act=pending[uid]
        try:start,length=parse_time(act,text)
        except media.Notice as e:return await msg.reply_text(str(e))
        pending.pop(uid,None)
        return await process(ctx,msg,uid,items[uid],act,start,length)
    else:return await msg.reply_text(WELCOME)
    ident=secrets.token_hex(5)
    pending.pop(uid,None);items[uid]=(time.monotonic(),ident,kind,value)
    if kind=='url' and platform=='YouTube' and 'youtube.com/watch?v=' in value:
        item=items[uid]+(msg.message_id,)
        items[uid]=item
        delivered=await process(ctx,msg,uid,item,'720')
        if delivered is True and items.get(uid)==item:
            await msg.reply_text("YouTube • Boshqa amal yoki sifatni tanlang",reply_markup=keyboard(kind,ident))
        return
    await msg.reply_text("Yukla • Amalni tanlang" if kind!='url' else (platform or "Video")+" • Videoni olish uchun 📥 720p tugmasini bosing yoki boshqa sifatni tanlang.",reply_markup=keyboard(kind,ident))

EXPECTED="Yuklaaaaaa_bot"
async def init(app):
    if (app.bot.username or "").casefold()!=EXPECTED.casefold():
        raise SystemExit("BOT_TOKEN @Yuklaaaaaa_bot uchun emas. Telegram sozlamalari o‘zgartirilmadi.")
    print("Verified Telegram account @"+app.bot.username)
    print('Telegram preview configured' if preview.configured() else 'Telegram preview not configured',flush=True)
    await app.bot.set_my_commands([('start','Yangi fayl'),('help','Qo‘llanma'),('cancel','Tanlovni bekor qilish'),('id','Mening Telegram ID raqamim')])
async def error(update,ctx):
    logging.error("Telegram: %s",type(ctx.error).__name__)
def main():
    token=os.environ.get('BOT_TOKEN')
    if not token and os.getenv("RENDER_EXTERNAL_URL"):
        from setup import wait_for_config
        return wait_for_config()
    if not token:raise SystemExit("BOT_TOKEN muhit o‘zgaruvchisi kerak.")
    app=Application.builder().token(token).concurrent_updates(8).post_init(init).post_shutdown(preview.close).build()
    app.add_handler(CallbackQueryHandler(handle))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.UpdateType.EDITED_MESSAGE,handle))
    app.add_error_handler(error)
    url=os.getenv('RENDER_EXTERNAL_URL') or os.getenv('WEBHOOK_URL')
    if url:
        secret=os.getenv('WEBHOOK_SECRET') or secrets.token_urlsafe(36)
        if not re.fullmatch('[A-Za-z0-9_-]{32,128}',secret) or not url.startswith('https://'):raise SystemExit('Webhook sozlamasini tekshiring.')
        app.run_webhook(listen='0.0.0.0',port=int(os.getenv('PORT','10000')),url_path='telegram',webhook_url=url.rstrip('/')+'/telegram',secret_token=secret,allowed_updates=['message','callback_query'])
    else:app.run_polling(allowed_updates=['message','callback_query'])
if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit('Start failed: '+type(exc).__name__) from None
