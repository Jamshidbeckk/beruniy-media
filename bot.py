import asyncio,logging,os,re,secrets,tempfile,time,subprocess
from pathlib import Path
from hashlib import sha256
from telegram import InlineKeyboardButton as Button, InlineKeyboardMarkup as Keys, InputMediaPhoto, Update
from telegram.ext import Application,MessageHandler,CallbackQueryHandler,filters
from telegram.error import TelegramError
from fetch import valid,social
from urllib.parse import quote
import media,ai,preview,studio,photo,profile,store

WELCOME="""🎬 <b>Yukla — video studiya</b>

📥 <b>Instagram’dan yuklash</b>
Reels havolasini tashlang, videosi darrov keladi.

✂️ <b>Video va rasm tayyorlash</b>
Video, rasm yoki audio yuboring (20 MB gacha) va kerakli tugmani bosing.

⚽️ <b>O‘yin hisobi posteri</b>
/hisob buyrug‘ini bosing."""
HELP="""📖 <b>Tugmalar haqida</b>

<b>Instagram’dan yuklash</b>
📥 Reels yoki post havolasini yuboring. Akkaunt ochiq bo‘lishi kerak. Rasmli postlarni Instagram ba’zan bermaydi.

<b>Video ko‘rinishi</b>
📱 <b>9:16</b> — vertikal format
🏷 <b>Logo</b> — o‘z logongiz
🔤 <b>Matn</b> — tepa, o‘rta yoki pastga yozuv
💬 <b>Subtitr</b> — SRT fayldagi yozuvlarni videoga tushiradi
🎨 <b>Filtr</b> — kino, oq-qora, yorqin va boshqalar
🔄 <b>Burish</b> — burish, ko‘zgu, teskari o‘ynatish
🖼 <b>Muqova</b> — kadrga sarlavha

<b>Montaj</b>
✂️ <b>Kesish</b> — kerakli parcha
🔗 <b>Ulash</b> — 2–5 ta video
⏩ <b>Tezlik</b> — 0.5x, 1.5x yoki 2x

<b>Ovoz</b>
🎵 <b>Musiqa</b> — asl ovozga musiqa qo‘shadi
🎶 <b>Faqat musiqa</b> — asl ovozni almashtiradi
🎚 <b>Effekt</b> — balandlatish, shovqinni kamaytirish, yo‘g‘on, ingichka, aks-sado
🔇 <b>Ovozsiz</b>, 🎧 <b>MP3</b>

<b>Rasm</b>
🏷 Logo, 🔤 Matn, 📐 Instagram o‘lchamlari
🧩 <b>Kollaj</b> — 2–4 rasm bitta rasmda
🎞 <b>Slayd-shou</b> — 2–10 rasmdan video, xohlasangiz musiqa bilan
⚽️ <b>Hisob</b> — shu rasm fonida o‘yin posteri
Bir nechta rasmni birdan yuborsangiz ham bo‘ladi.

<b>Telegram uchun</b>
⭕️ Dumaloq video, 😀 Stiker, 📦 Siqish

<b>Buyruqlar</b>
/hisob — o‘yin hisobi posteri
/logo — logongizni saqlash yoki almashtirish
/qr — havoladan QR-kod yasash
/cancel — tanlovni bekor qilish

<blockquote>Video ko‘rinishini o‘zgartirish va ulash 90 soniyagacha, teskari o‘ynatish 30 soniyagacha videoga ishlaydi. 1–2 daqiqa kutish mumkin.
YouTube havolasi ko‘pincha ochilmaydi, faylning o‘zini yuboring.
Faqat foydalanishga ruxsatingiz bor fayllarni yuboring.</blockquote>"""
AI={'subs','translate','dub','summary'}
LABELS={'360':'360p','720':'📥 720p','1080':'1080p','mp3':'🎧 MP3','cut':'✂️ Kesish','gif':'GIF','frame':'📷 Kadr','small':'📦 Siqish','qr':'QR o‘qish','subs':'💬 SRT','translate':'SRT → O‘zbekcha','dub':'🎙 Ovoz UZ','summary':'📝 Mazmun',
 'reels':'📱 9:16','logo':'🏷 Logo','join':'🔗 Ulash','music':'🎵 Musiqa','musiconly':'🎶 Faqat musiqa','mute':'🔇 Ovozsiz','cover':'🖼 Muqova','round':'⭕️ Dumaloq',
 'sticker':'😀 Stiker','speed':'⏩ Tezlik','s05':'0.5x','s15':'1.5x','s20':'2x','qrmake':'🔳 QR yasash','joindone':'✅ Ulash','more':'✂️ Boshqa amallar',
 'text':'🔤 Matn','ttop':'⬆️ Tepada','tmid':'⏺ O‘rtada','tbot':'⬇️ Pastda','burn':'💬 Subtitr',
 'look':'🎨 Filtr','cine':'🎬 Kino','bw':'⚫️ Oq-qora','vivid':'🌈 Yorqin','warm':'🌅 Iliq','cool':'❄️ Sovuq','retro':'📼 Retro',
 'turn':'🔄 Burish','right':'↪️ O‘ngga','left':'↩️ Chapga','over':'🙃 180°','mirror':'🪞 Ko‘zgu','back':'⏪ Teskari',
 'voice':'🎚 Effekt','loud':'🔊 Balandroq','clean':'🧹 Shovqinsiz','deep':'🐻 Yo‘g‘on','high':'🐿 Ingichka','echo':'🏔 Aks-sado',
 'size':'📐 O‘lcham','p11':'1:1','p45':'4:5','p916':'9:16','collage':'🧩 Kollaj','collagedone':'✅ Kollaj','slides':'🎞 Slayd-shou','slidesdone':'✅ Musiqasiz tayyorlash',
 'poster':'⚽️ Hisob','photos':'🖼 Rasmlar'}
ROWS={'video':[['reels','logo','text'],['look','turn','burn'],['cover','cut','join'],['speed','voice','mute'],['music','musiconly'],['round','gif','frame'],['mp3','small','sticker'],['subs','dub','summary']],'audio':[['voice','mp3'],['subs','summary']],'photo':[['logo','text','size'],['collage','slides'],['poster','sticker','qr']],'srt':[['translate']],'poster':[]}
ROWS['url']=[['360','720','1080']]+ROWS['video']+[['qrmake']]
SUB={'speed':['s05','s15','s20'],'join':['joindone'],'collage':['collagedone'],'slides':['slidesdone'],
 'text':['ttop','tmid','tbot'],'look':['cine','bw','vivid','warm','cool','retro'],'turn':['right','left','over','mirror','back'],
 'voice':['loud','clean','deep','high','echo'],'size':['p11','p45','p916']}
CHOOSE={'speed':'⏩ Tezlikni tanlang','text':'🔤 Yozuv qayerda tursin?','look':'🎨 Filtrni tanlang','turn':'🔄 Qanday buramiz?','voice':'🎚 Ovoz effektini tanlang','size':'📐 O‘lchamni tanlang. Rasm kesilmaydi, bo‘sh joy xira fon bilan to‘ladi.'}
POSTER_ASK='⚽️ Hisobni shunday yozing (3 va 4-qatorlar ixtiyoriy, bo‘sh qatorga - qo‘ying):\n\nBeruniy FC 3:1 Paxtakor\nKarimov 12, Aliyev 45, Karimov 80\nSodiqov 60\nSuperliga, 5-tur'
TEXT_ASK='🔤 Yozuv matnini yuboring (120 belgigacha). Yangi qator ham mumkin.'
ASK={'cover':'Soniya va sarlavhani yozing. Masalan:\n5 Chiroq o‘chdi!','music':'🎵 Endi MP3 yoki audio fayl yuboring (20 MB gacha). Asl ovoz ham qoladi.','musiconly':'🎶 Endi MP3 yoki audio fayl yuboring (20 MB gacha). Asl ovoz o‘rniga shu musiqa qo‘yiladi.','join':'🔗 Endi qolgan videolarni ketma-ket yuboring (jami 5 tagacha). Tugagach, «✅ Ulash»ni bosing.',
 'burn':'💬 Endi .srt fayl yuboring.','ttop':TEXT_ASK,'tmid':TEXT_ASK,'tbot':TEXT_ASK,'poster':POSTER_ASK,
 'collage':'🧩 Endi qolgan rasmlarni yuboring (jami 4 tagacha).','slides':'🎞 Endi qolgan rasmlarni yuboring (jami 10 tagacha).'}
MANY={'join':studio.JOIN_MAX,'collage':photo.COLLAGE_MAX,'slides':photo.SLIDES_MAX}   # actions that collect several files
LARGE=10**12
items={}
albums={}   # user -> (media group, item, further photos of the same album)
recent={}
logo_wait={}   # user -> the item that waits for a logo, or None after /logo
def cache_key(uid,item,action):
    if item[2]=='url' and action in ('360','720','1080') and social(item[3])[0]:
        return uid,action,sha256(item[3].encode()).digest()

pending={}
active=set()
slots=asyncio.Semaphore(1)  # the free server has too little memory for two encodes
allowed={int(i) for i in os.getenv('ALLOWED_USERS','').split(',') if i.strip()}
ai_users={int(i) for i in os.getenv('AI_USERS','').split(',') if i.strip()} or allowed
def cleanup():
    now=time.monotonic()
    for key,value in list(recent.items()):
        if now>=value[0]:recent.pop(key,None)
    for uid in list(items):
        if now-items[uid][0]>1200:
            items.pop(uid,None);pending.pop(uid,None);albums.pop(uid,None)
def keyboard(kind,ident,skip=()):
    ready=kind=='srt' or os.getenv('GEMINI_API_KEY')
    rows=[[k for k in row if k not in skip and (ready or k not in AI)] for row in ROWS[kind]]
    return Keys([[Button(LABELS[k],callback_data=ident+':'+k) for k in row] for row in rows if row])
def choices(ident,action):
    keys=SUB[action]
    return Keys([[Button(LABELS[k],callback_data=ident+':'+k) for k in keys[n:n+3]] for n in range(0,len(keys),3)])
def collected(ident,action,count):
    """What to say while several files are being collected, and the button that finishes."""
    if count<2:return ASK[action],None
    text=f"{count} ta {'video' if action=='join' else 'rasm'} tayyor. "
    text+='Musiqa qo‘shish uchun audio fayl yuboring yoki tugmani bosing.' if action=='slides' else 'Yana yuboring yoki tugating.' if count<MANY[action] else 'Tugmani bosing.'
    return text,choices(ident,action)
def share():
    text='Instagram’dan video yuklaydi, Reels, MP3 va stiker qiladi. Bepul!'
    return [Button('📤 Do‘stga ulashish',url='https://t.me/share/url?url='+quote(f'https://t.me/{username}',safe='')+'&text='+quote(text))]
def under_video(ident):
    """Short set of buttons for a video downloaded from a link; the rest opens with 'more'."""
    return Keys([[Button(LABELS[k],callback_data=ident+':'+k) for k in ('mp3','round','sticker')],[Button(LABELS['more'],callback_data=ident+':more')],share()])
username='YuklaKliplarBot'
def parse_time(action,text):
    fields=text.split()
    if len(fields)!=(1 if action=='frame' else 2) or not all(re.fullmatch(r'\d{1,5}',v) for v in fields):
        raise media.Notice("Kadr uchun 12, parcha uchun 12 8 kabi soniya yozing.")
    start=int(fields[0]);length=0 if len(fields)==1 else int(fields[1])
    if action!='frame' and not 1<=length<=(15 if action=='gif' else 300):
        raise media.Notice('GIF 1–15 soniya, kesish 1–300 soniya.')
    return start,length

async def deliver(msg,path,action,markup=None):
    kw=dict(write_timeout=150,read_timeout=150)
    if action=='round':return await msg.reply_video_note(path,length=480,**kw)
    if action=='sticker':return await msg.reply_sticker(path,**kw)
    kw.update(reply_markup=markup or Keys([share()]),
        caption='📥 @'+username if action.isdigit() else LABELS[action]+(' • AI ovozi' if action=='dub' else '')+' • @'+username)
    if action=='cover' or path.suffix=='.jpg' and action in photo.ACTIONS:return await msg.reply_document(path,**kw)  # a photo message would lose quality
    if path.suffix=='.mp4':return await msg.reply_video(path,supports_streaming=True,**kw)
    if path.suffix=='.mp3':return await msg.reply_audio(path,**kw)
    if path.suffix in ('.jpg','.png'):return await msg.reply_photo(path,**kw)
    return await msg.reply_document(path,**kw)
async def send_photos(msg,files):
    note='🖼 @'+username
    kw=dict(write_timeout=150,read_timeout=150)
    if len(files)==1:return await msg.reply_photo(files[0],caption=note,reply_markup=Keys([share()]),**kw)
    await msg.reply_media_group([InputMediaPhoto(f.read_bytes(),caption=None if n else note) for n,f in enumerate(files)],**kw)
async def download(ctx,file_id,path):
    data=await ctx.bot.get_file(file_id)
    if (data.file_size or 0)>20_000_000:raise media.Notice("Fayl 20 MB dan katta.")
    await data.download_to_drive(custom_path=path,read_timeout=90)
    return path
async def process(ctx,msg,uid,item,action,start=0,length=0,extra=None,markup=None):
    if uid in active: return await msg.reply_text("Oldingi fayl tayyorlanmoqda.")
    if len(active)>=6:return await msg.reply_text("Navbat band. Birozdan keyin urining.")
    active.add(uid)
    status=None
    try:
        key=cache_key(uid,item,action)
        if key in recent:
            try:
                await msg.reply_video(recent[key][1],supports_streaming=True,caption='📥 @'+username,reply_markup=markup or Keys([share()]))
                store.done(action,social(item[3])[0])
                return True
            except TelegramError:
                recent.pop(key,None)
        status=await msg.reply_text("⏳ Navbatga qo‘shildi" if slots.locked() else "⏳ "+LABELS[action]+" • Tayyorlanmoqda…")
        async with slots:
            began=time.monotonic()
            _,ident,kind,value,*origin=item

            with tempfile.TemporaryDirectory(prefix='yukla-') as tmp:
                folder=Path(tmp)
                if kind=='url' and action=='720' and markup and '/p/' in value and social(value)[0]=='Instagram':
                    files=await asyncio.to_thread(media.photos,folder,value)
                    if files:
                        await send_photos(msg,files)
                        if not (folder/'has-video').exists():
                            store.done('photos','Instagram')
                            return True
                if kind=='url':
                    quality=action if action.isdigit() else 'audio' if action in ('mp3','summary','subs') else '720'
                    src=None
                    # Reuse the copy that Telegram already has instead of asking the site again.
                    have=None if action.isdigit() else recent.get(cache_key(uid,item,'720'))
                    if have and have[2]<=20_000_000:
                        try:src=await download(ctx,have[1],folder/'source.media')
                        except TelegramError:src=None
                    if not src and origin and social(value)[0]=='YouTube' and action!='1080':
                        src=await preview.fetch(uid,origin[0],value,folder,status)
                        if src:
                            try:
                                _,tracks=await asyncio.to_thread(media.probe,src)
                                if not any(t['codec_type']=='video' for t in tracks):
                                    src=None
                            except media.Notice:
                                src=None
                    if not src:
                        try:
                            src=await asyncio.to_thread(media.retrieve,folder,value,quality)
                        except media.Notice as err:
                            if (not media.trial_enabled(uid,store.owner,value) or action not in ('720','360')
                                    or 'tasdiq' not in str(err)):raise
                            await status.edit_text("⏳ VideoScale orqali ovozli 360p MP4 tekshirilmoqda…")
                            try:
                                src=await asyncio.wait_for(media.scale_video(folder,value),190)
                            except media.Notice:raise
                            except Exception as exc:
                                print('VideoScale error',type(exc).__name__,flush=True)
                                raise media.Notice('VideoScale video ololmadi. API sozlamalari va trafikni tekshiring.') from None
                            action='360'
                else:
                    src=await download(ctx,value,folder/'source.media') if value else None
                if kind in ('photo','poster') and action in photo.ACTIONS:
                    paths=[src] if src else [];music=logo=None;more,song=extra if action in MANY else ([],None)
                    for n,file_id in enumerate(more):paths.append(await download(ctx,file_id,folder/f'more{n}.media'))
                    if song:music=await download(ctx,song,folder/'music.media')
                    mark=extra if action=='logo' else store.logo(uid) if action=='poster' else None
                    if mark:logo=await download(ctx,mark,folder/'logo.media')
                    elif action=='poster' and uid==store.owner:logo=studio.ASSETS/'logo.png'
                    out=await asyncio.to_thread(photo.run,folder,action,paths,extra if isinstance(extra,str) else None,logo,music)
                elif action=='burn':
                    out=await asyncio.to_thread(studio.run,src,action,await download(ctx,extra,folder/'subs.srt'))
                elif action=='qr':
                    out=await asyncio.to_thread(media.readqr,src)
                elif action=='join':
                    clips=[src]
                    for n,file_id in enumerate(extra or []):clips.append(await download(ctx,file_id,folder/f'clip{n}.media'))
                    out=await asyncio.to_thread(studio.join,clips)
                elif action in ('music','musiconly'):
                    out=await asyncio.to_thread(studio.run,src,action,await download(ctx,extra,folder/'music.media'))
                elif action=='logo':
                    out=await asyncio.to_thread(studio.run,src,action,await download(ctx,extra,folder/'logo.media') if extra else None)
                elif action in studio.ACTIONS:
                    out=await asyncio.to_thread(studio.run,src,action,extra)
                elif action in AI:
                    out=await asyncio.to_thread(ai.run,src,action)
                else:
                    out=await asyncio.to_thread(media.convert,src,action,start,length)
                print('Prepared',action,round(time.monotonic()-began),'s',flush=True)
                if isinstance(out,str):await msg.reply_text(out,disable_web_page_preview=True)
                else:
                    sent=await deliver(msg,out,action,markup)
                    if key and sent.video:
                        print('Video delivered',social(value)[0],flush=True)
                        if len(recent)>=512:recent.pop(next(iter(recent)))
                        recent[key]=(time.monotonic()+1200,sent.video.file_id,getattr(sent.video,'file_size',None) or LARGE)
        store.done(action,social(value)[0] if kind=='url' and action.isdigit() else '')
        return True
    except media.Notice as e:
        store.add('failed',social(item[3])[0] or action if item[2]=='url' else action)
        await msg.reply_text(str(e))
    except subprocess.TimeoutExpired:await msg.reply_text("Vaqt tugadi. Qisqaroq video yuboring.")
    except Exception as e:
        logging.warning("Job failed: %s",type(e).__name__)
        await msg.reply_text("Ishlov tugamadi. Fayl, havola yoki xizmat limitini tekshiring.")
    finally:
        active.discard(uid)
        if status:
            try:await status.delete()
            except TelegramError:pass

async def welcome(msg):
    return await msg.reply_text(WELCOME,parse_mode='HTML',reply_markup=Keys([[Button('📖 Tugmalar haqida',callback_data='help')]]))
async def guide(msg):
    return await msg.reply_text(HELP,parse_mode='HTML')
LOGO_ASK="🏷 Logongizni yuboring, uni eslab qolaman. Foni shaffof PNG bo‘lsa, rasm emas, 📎 fayl qilib yuboring."
async def got_logo(ctx,msg,uid,file):
    ident=logo_wait.pop(uid)
    if (file.file_size or 0)>5_000_000:
        logo_wait[uid]=ident
        return await msg.reply_text("Logo 5 MB dan oshmasin.")
    try:
        with tempfile.TemporaryDirectory(prefix='yukla-') as tmp:
            await asyncio.to_thread(studio.open_logo,await download(ctx,file.file_id,Path(tmp)/'logo.media'))
    except media.Notice as e:
        logo_wait[uid]=ident
        return await msg.reply_text(str(e))
    store.set_logo(uid,file.file_id)
    item=items.get(uid)
    if ident and item and item[1]==ident:
        await msg.reply_text("✅ Logo saqlandi. Keyingi safar so‘ramayman, almashtirish: /logo")
        return await process(ctx,msg,uid,item,'logo',extra=file.file_id)
    await msg.reply_text("✅ Logo saqlandi. Endi video yoki rasm yuborib, 🏷 Logo tugmasini bosing.")
async def send_qr(msg,text):
    if not text:return await msg.reply_text("QR uchun matn yoki havola yozing. Masalan:\n/qr https://instagram.com/beruniyfcc")
    try:
        with tempfile.TemporaryDirectory(prefix='yukla-') as tmp:
            out=await asyncio.to_thread(studio.make_qr,Path(tmp),text)
            return await msg.reply_photo(out,caption="Yukla • 🔳 QR")
    except media.Notice as e:await msg.reply_text(str(e))

async def start_poster(ctx,msg,uid,text):
    items[uid]=item=(time.monotonic(),secrets.token_hex(5),'poster',None)
    pending.pop(uid,None);logo_wait.pop(uid,None);albums.pop(uid,None)
    if text:
        try:photo.parse_match(text)
        except media.Notice as e:await msg.reply_text(str(e))
        else:return await process(ctx,msg,uid,item,'poster',extra=text)
    pending[uid]=(item[1],'poster',[])
    await msg.reply_text(POSTER_ASK+('' if text else '\n\nO‘yin rasmi fonida chiqsin desangiz, avval rasmni yuborib, ⚽️ Hisob tugmasini bosing.'))

async def handle(update:Update,ctx):
    cleanup()
    msg=update.effective_message;uid=update.effective_user.id;q=update.callback_query
    if q:await q.answer()
    if update.effective_chat.type!='private':return
    if allowed and uid not in allowed:return await msg.reply_text("Bu bot yopiq. Telegram ID "+str(uid))
    store.seen(uid)
    if q and q.data=='help':return await guide(msg)
    text=(msg.text or getattr(msg,'caption',None) or '').strip()
    if text in ('/start','/help','/cancel','/id'):
        if text=='/id':return await msg.reply_text(str(uid))
        if text!='/help':items.pop(uid,None);albums.pop(uid,None);pending.pop(uid,None);logo_wait.pop(uid,None)
        if text=='/cancel':return await msg.reply_text("Bekor qilindi. Yangi video yuborishingiz mumkin.")
        return await (guide(msg) if text=='/help' else welcome(msg))
    if text=='/stat' and store.owner and uid==store.owner:
        return await msg.reply_text(store.report(LABELS),parse_mode='HTML')
    if text=='/hisob' or re.match(r'/hisob\s',text) and not msg.photo:
        return await start_poster(ctx,msg,uid,text[6:].strip())
    if text=='/logo':
        logo_wait[uid]=None;pending.pop(uid,None)
        return await msg.reply_text(LOGO_ASK)
    if text=='/qr' or text.startswith('/qr '):
        return await send_qr(msg,text[3:].strip())
    if q:
        ident,_,action=q.data.partition(':')
        item=items.get(uid)
        if not item or item[1]!=ident:return await msg.reply_text("Tanlov eskirdi. Fayl yoki havolani qayta yuboring.")
        logo_wait.pop(uid,None)
        if action=='more':return await msg.edit_reply_markup(keyboard(item[2],ident,('360','720')))
        if action=='cancel':pending.pop(uid,None);return await msg.reply_text("Bekor qilindi.")
        confirmed=action.startswith('yes-')
        action=action.removeprefix('yes-')
        base=next((k for k,v in SUB.items() if action in v),action)
        if not any(base in row for row in ROWS[item[2]]):return
        if action.endswith('done'):
            wait=pending.get(uid)
            if not wait or wait[:2]!=(ident,base) or not wait[2]:return await msg.reply_text(f"Avval yana kamida 1 ta {'video' if base=='join' else 'rasm'} yuboring.")
            pending.pop(uid,None)
            return await process(ctx,msg,uid,item,base,extra=wait[2] if base=='join' else (wait[2],None))
        pending.pop(uid,None)
        if action=='logo':
            mine=store.logo(uid)
            if mine or uid==store.owner:return await process(ctx,msg,uid,item,'logo',extra=mine)
            logo_wait[uid]=ident
            return await msg.reply_text(LOGO_ASK)
        if action=='qrmake':return await send_qr(msg,item[3])
        if action in CHOOSE:return await msg.reply_text(CHOOSE[action],reply_markup=choices(ident,action))
        if action in MANY:
            album=albums.get(uid)
            more=album[2][:MANY[action]-1] if album and album[1]==ident else []
            if action=='collage' and more:return await process(ctx,msg,uid,item,action,extra=(more,None))
            pending[uid]=(ident,action,list(more))
            words,keys=collected(ident,action,len(more)+1)
            return await msg.reply_text(words,reply_markup=keys)
        if action in ASK:
            pending[uid]=(ident,action,[])
            return await msg.reply_text(ASK[action])
        if action in AI:
            if not os.getenv("GEMINI_API_KEY") or uid not in ai_users:return await msg.reply_text("AI bot egasi tomonidan yoqilmagan. Boshqa amallar ishlaydi.")
            if not confirmed:
                return await msg.reply_text("Ovoz yoki SRT matni Google Gemini’ga yuboriladi. AI xatosi bo‘lishi mumkin. Davom etasizmi?",reply_markup=Keys([[Button("Ha",callback_data=ident+':yes-'+action),Button("Bekor qilish",callback_data=ident+':cancel')]]))
        if action in ('cut','frame','gif'):
            pending[uid]=(ident,action,[])
            return await msg.reply_text("Kadr soniyasini yozing. Masalan, 12" if action=='frame' else "Boshlanish va davomiylikni soniyada yozing. Masalan, 12 8")
        return await process(ctx,msg,uid,item,action)
    file=msg.video or msg.animation or msg.audio or msg.voice or msg.document or (msg.photo[-1] if msg.photo else None)
    if file and uid in logo_wait:
        if msg.photo or (getattr(file,'mime_type','') or '').startswith('image/') and not msg.animation:return await got_logo(ctx,msg,uid,file)
        logo_wait.pop(uid)   # something else was sent: go on with that
    wait=pending.get(uid) if uid in items else None
    group=getattr(msg,'media_group_id',None)
    if file and wait and wait[1] in ('music','musiconly','burn',*MANY):
        if (file.file_size or 0)>20_000_000:return await msg.reply_text("Fayl 20 MB dan oshmasin.")
        ident,act,got=wait
        mime=getattr(file,'mime_type','') or ''
        sound=bool(msg.audio or msg.voice or mime.startswith('audio/'))
        if act=='burn':
            if not (getattr(file,'file_name','') or '').lower().endswith('.srt'):return await msg.reply_text("Subtitr uchun .srt fayl yuboring. Bekor qilish: /cancel")
            pending.pop(uid,None)
            return await process(ctx,msg,uid,items[uid],act,extra=file.file_id)
        if act in ('music','musiconly'):
            if not sound:return await msg.reply_text("Musiqa uchun MP3 yoki audio fayl yuboring. Bekor qilish: /cancel")
            pending.pop(uid,None)
            return await process(ctx,msg,uid,items[uid],act,extra=file.file_id)
        if act=='slides' and sound:
            if not got:return await msg.reply_text("Avval yana kamida 1 ta rasm yuboring.")
            pending.pop(uid,None)
            return await process(ctx,msg,uid,items[uid],act,extra=(got,file.file_id))
        if act=='join':
            if not (msg.video or msg.animation or mime.startswith('video/')):return await msg.reply_text("Ulash uchun video yuboring. Bekor qilish: /cancel")
        elif not msg.photo and (msg.animation or not mime.startswith('image/')):return await msg.reply_text("Rasm yuboring. Bekor qilish: /cancel")
        if len(got)>=MANY[act]-1:
            return None if group else await msg.reply_text(f"{MANY[act]} tagacha fayl olinadi. Pastdagi tugmani bosing.",reply_markup=choices(ident,act))
        got.append(file.file_id)
        items[uid]=(time.monotonic(),)+items[uid][1:]
        if group:     # one answer for a whole album, after its last file
            count=len(got)
            await asyncio.sleep(1.2)
            if len(got)!=count or pending.get(uid) is not wait:return
        words,keys=collected(ident,act,len(got)+1)
        return await msg.reply_text(words,reply_markup=keys)
    link=re.search(r'https?://[^\s<>"]+',text)
    if file:
        if (file.file_size or 0)>20_000_000:return await msg.reply_text("20 MB gacha fayl yoki ochiq havola yuboring.")
        mime=getattr(file,'mime_type','') or ''
        name=(getattr(file,'file_name','') or '').lower()
        kind='srt' if name.endswith('.srt') else 'photo' if msg.photo or mime.startswith("image/") and not msg.animation else 'audio' if msg.audio or msg.voice or mime.startswith('audio/') else 'video'
        value=file.file_id
        album=albums.get(uid)
        if group and kind=='photo' and album and album[0]==group and uid in items and items[uid][1]==album[1]:
            if len(album[2])<photo.SLIDES_MAX-1:album[2].append(value)
            return     # the first photo of the album already has the buttons
    elif link and valid(link.group()):
        kind='url'
        platform,value=social(link.group().rstrip(".,!)]»"))
    elif uid in pending and uid in items:
        ident,act=pending[uid][:2]
        if act in ('music','musiconly','burn',*MANY):return await msg.reply_text(ASK[act])
        if act in photo.PLACES or act=='poster':
            try:
                if act=='poster':photo.parse_match(text)
                elif len(text)>photo.TEXT_MAX:raise media.Notice("Matn 120 belgidan oshmasin.")
                else:photo.clean(text)
            except media.Notice as e:return await msg.reply_text(str(e))
            pending.pop(uid,None)
            return await process(ctx,msg,uid,items[uid],act,extra=text)
        if act=='cover':
            match=re.fullmatch(r'(\d{1,4})\s+(\S.{0,79})',text,re.S)
            if not match:return await msg.reply_text("Avval soniya, keyin sarlavha (80 belgigacha). Masalan:\n5 Chiroq o‘chdi!")
            pending.pop(uid,None)
            return await process(ctx,msg,uid,items[uid],'cover',extra=(int(match[1]),match[2]))
        try:start,length=parse_time(act,text)
        except media.Notice as e:return await msg.reply_text(str(e))
        pending.pop(uid,None)
        return await process(ctx,msg,uid,items[uid],act,start,length)
    else:return await welcome(msg)
    ident=secrets.token_hex(5)
    pending.pop(uid,None);items[uid]=(time.monotonic(),ident,kind,value)
    logo_wait.pop(uid,None);albums.pop(uid,None)
    if group and kind=='photo':albums[uid]=(group,ident,[])
    if kind=='url' and (platform in ('Instagram','TikTok') or platform=='YouTube' and 'youtube.com/watch?v=' in value):
        item=items[uid]+(msg.message_id,)
        items[uid]=item
        return await process(ctx,msg,uid,item,'720',markup=under_video(ident))
    await msg.reply_text("👇 Nima qilamiz?" if kind!='url' else (platform or "Video")+" havolasi qabul qilindi.\n\nVideoning o‘zini olish uchun 📥 720p ni bosing yoki boshqa amalni tanlang.",reply_markup=keyboard(kind,ident))

EXPECTED="yukla"   # guards against pasting the token of a different bot
async def stay_awake(url):
    """A free Render service sleeps after 15 minutes without requests, so ask our own public address."""
    import httpx
    async with httpx.AsyncClient(timeout=60) as client:
        while True:
            await asyncio.sleep(600)
            try:await client.get(url)
            except httpx.HTTPError as e:logging.warning("Keep-awake: %s",type(e).__name__)
tasks=set()
async def close(app):
    for task in tasks:task.cancel()
    try:await store.save(app.bot)
    except Exception as e:logging.warning('Statistics: %s',type(e).__name__)
    await preview.close(app)
async def init(app):
    global username
    username=app.bot.username or username
    if not (app.bot.username or "").casefold().startswith(EXPECTED):
        raise SystemExit("BOT_TOKEN Yukla boti uchun emas. Telegram sozlamalari o‘zgartirilmadi.")
    print("Verified Telegram account @"+app.bot.username)
    print('Telegram preview configured' if preview.configured() else 'Telegram preview not configured',flush=True)
    await app.bot.set_my_commands(profile.COMMANDS)
    await profile.apply(app.bot)
    if store.owner:tasks.add(asyncio.create_task(store.keep(app.bot)))
    if os.getenv('RENDER_EXTERNAL_URL'):
        tasks.add(asyncio.create_task(stay_awake(os.environ['RENDER_EXTERNAL_URL'])))
        print('Keep-awake on',flush=True)
async def error(update,ctx):
    logging.error("Telegram: %s",type(ctx.error).__name__)
def install_klip_api():
    """Extend the pinned PTB 22.8 Tornado application on its existing port."""
    from telegram.ext import _updater
    from tornado.web import RequestHandler
    from tornado.iostream import StreamClosedError
    from collections import deque
    if getattr(_updater.WebhookAppClass, 'klip_api', False):
        return
    calls = deque()
    active = asyncio.Semaphore(1)

    class Klip(RequestHandler):
        def set_default_headers(self):
            self.set_header("Cache-Control", "private, no-store")
            self.set_header("X-Content-Type-Options","nosniff")

        async def post(self):
            key = self.request.headers.get('X-Klip-Client','')
            if not secrets.compare_digest(sha256(key.encode()).hexdigest(),
                    'ac8a86ab2fc3e931a34d052349835e12eb5ed7ff3d801fdc42f9ea2609e730a6'):
                self.send_error(403)
                return
            if not re.fullmatch(rb'[a-zA-Z0-9_-]{5,30}', self.request.body):
                self.send_error(400)
                return
            now=time.monotonic()
            while calls and calls[0]<now-60:
                calls.popleft()
            if len(calls)>=8 or active.locked() or slots.locked():
                self.set_header('Retry-After','8')
                self.set_status(429)
                self.finish('busy')
                return
            calls.append(now)
            url='https://www.instagram.com/reel/'+self.request.body.decode('ascii')+'/'
            async with active:
                try:
                    with tempfile.TemporaryDirectory(prefix='klip-') as tmp:
                        async with slots:
                            src=await asyncio.to_thread(media.retrieve,Path(tmp),url,'720')
                            out=await asyncio.to_thread(media.convert,src,'720')
                        size=out.stat().st_size
                        if size<=0 or size>media.CAP:
                            self.send_error(413)
                            return
                        self.set_header('Content-Type','video/mp4')
                        self.set_header('Content-Disposition','attachment; filename="Klip.mp4"')
                        self.set_header('Content-Length',str(size))
                        with out.open('rb') as stream:
                            while chunk:=stream.read(131072):
                                self.write(chunk)
                                await asyncio.wait_for(self.flush(),30)
                        self.finish()
                        print('Klip MP4 delivered',flush=True)
                except StreamClosedError:
                    return
                except media.Notice as exc:
                    self.set_status(422)
                    self.set_header('Content-Type','text/plain; charset=utf-8')
                    self.finish(str(exc).split('. ')[0][:155])
                except Exception as exc:
                    print('Klip error',type(exc).__name__,flush=True)
                    if not self._headers_written:
                        self.send_error(502)
                    else:
                        self.request.connection.close()

    class KlipApp(_updater.WebhookAppClass):
        klip_api=True
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.add_handlers(r'.*',[(r'/klip/v1/reel',Klip)])
            print('Klip API ready',flush=True)
    _updater.WebhookAppClass=KlipApp

def main():
    token=os.environ.get('BOT_TOKEN')
    if not token and os.getenv("RENDER_EXTERNAL_URL"):
        from setup import wait_for_config
        return wait_for_config()
    if not token:raise SystemExit("BOT_TOKEN muhit o‘zgaruvchisi kerak.")
    app=Application.builder().token(token).concurrent_updates(8).post_init(init).post_stop(close).build()
    app.add_handler(CallbackQueryHandler(handle))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.UpdateType.EDITED_MESSAGE & ~filters.StatusUpdate.ALL,handle))
    app.add_error_handler(error)
    url=os.getenv('RENDER_EXTERNAL_URL') or os.getenv('WEBHOOK_URL')
    if url:
        secret=os.getenv('WEBHOOK_SECRET') or secrets.token_urlsafe(36)
        if not re.fullmatch('[A-Za-z0-9_-]{32,128}',secret) or not url.startswith('https://'):raise SystemExit('Webhook sozlamasini tekshiring.')
        install_klip_api()
        app.run_webhook(listen='0.0.0.0',port=int(os.getenv('PORT','10000')),url_path='telegram',webhook_url=url.rstrip('/')+'/telegram',secret_token=secret,allowed_updates=['message','callback_query'])
    else:app.run_polling(allowed_updates=['message','callback_query'])
if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit('Start failed: '+type(exc).__name__) from None

