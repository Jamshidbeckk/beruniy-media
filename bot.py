import asyncio,logging,os,re,secrets,tempfile,time,subprocess
from pathlib import Path
from hashlib import sha256
from telegram import BotCommandScopeChat, InlineKeyboardButton as Button, InlineKeyboardMarkup as Keys, InputMediaPhoto, Update
from telegram.ext import Application,MessageHandler,CallbackQueryHandler,filters
from telegram.error import TelegramError
from fetch import valid,social
from urllib.parse import quote
import media,preview,profile,saver,store

WELCOME="""📥 <b>Yukla — video yuklovchi</b>

Instagram yoki TikTok havolasini yuboring, videosi darrov keladi.

<blockquote>Akkaunt ochiq bo‘lishi kerak. Video 30 daqiqagacha.
YouTube havolasi ko‘pincha ochilmaydi.
Faqat foydalanishga ruxsatingiz bor videolarni yuklang.</blockquote>"""
GROUP_HELLO="""👋 Salom! Guruhga Instagram yoki TikTok havolasi tashlansa, videosini shu yerga yuboraman.

Boshqa xabarlarga javob bermayman va ularni saqlamayman."""
NEED_ADMIN="\n\n⚠️ Havolalarni ko‘rishim uchun meni guruhda admin qiling. Hech qanday qo‘shimcha huquq shart emas."
ASK_LINK="📥 Bu bot faqat havoladan yuklaydi. Instagram yoki TikTok havolasini yuboring."
recent={}
active=set()
group_calls={}   # group -> times of its latest downloads
GROUP_LIMIT=10   # downloads in a group per 10 minutes; the free server is small
slots=asyncio.Semaphore(1)  # the free server has too little memory for two encodes
allowed={int(i) for i in os.getenv('ALLOWED_USERS','').split(',') if i.strip()}
username='YuklaKliplarBot'
def cache_key(uid,url):
    if social(url)[0]:return uid,sha256(url.encode()).digest()
def cleanup():
    now=time.monotonic()
    for key,value in list(recent.items()):
        if now>=value[0]:recent.pop(key,None)
    for chat,times in list(group_calls.items()):
        if now-times[-1]>600:group_calls.pop(chat,None)
def link_to(source,kind='start'):return f'https://t.me/{username}?{kind}={source}'
def share(group=False):
    if group:return Keys([[Button('📥 Menga ham kerak',url=link_to('guruh'))]])
    text='Instagram’dan video yuklaydi. Bepul!'
    return Keys([[Button('📤 Do‘stga ulashish',url='https://t.me/share/url?url='+quote(link_to('dost'),safe='')+'&text='+quote(text))]])
async def send_video(msg,video,group=False):
    return await msg.reply_video(video,supports_streaming=True,caption='📥 @'+username,reply_markup=share(group),write_timeout=150,read_timeout=150)
async def send_photos(msg,files,group=False):
    note='📥 @'+username
    kw=dict(write_timeout=150,read_timeout=150)
    if len(files)==1:return await msg.reply_photo(files[0],caption=note,reply_markup=share(group),**kw)
    await msg.reply_media_group([InputMediaPhoto(f.read_bytes(),caption=None if n else note) for n,f in enumerate(files)],**kw)

async def obtain(uid,mid,url,folder,status):
    """The source file of a link and the quality it is sent in."""
    if social(url)[0]=='YouTube':
        src=await preview.fetch(uid,mid,url,folder,status)
        if src:
            try:
                _,tracks=await asyncio.to_thread(media.probe,src)
                if any(t['codec_type']=='video' for t in tracks):return src,'720'
            except media.Notice:pass
    try:return await asyncio.to_thread(media.retrieve,folder,url,'720'),'720'
    except media.Notice as err:
        if not media.trial_enabled(uid,store.owner,url) or 'tasdiq' not in str(err):raise
    await status.edit_text("⏳ VideoScale orqali ovozli 360p MP4 tekshirilmoqda…")
    try:return await asyncio.wait_for(media.scale_video(folder,url),190),'360'
    except media.Notice:raise
    except Exception as exc:
        print('VideoScale error',type(exc).__name__,flush=True)
        raise media.Notice('VideoScale video ololmadi. API sozlamalari va trafikni tekshiring.') from None

async def process(msg,uid,url,group=False):
    """In a group the bot only sends the video: problems are not announced to everybody."""
    async def say(text):
        if not group:await msg.reply_text(text)
    if uid in active:return await say("Oldingi video tayyorlanmoqda.")
    if len(active)>=6:return await say("Navbat band. Birozdan keyin urining.")
    active.add(uid)
    status=None;site=social(url)[0]
    def count(what):
        store.done(what,site)
        if not group:store.used(uid)     # people in groups are not recorded
    try:
        key=cache_key(uid,url)
        if key in recent:
            try:
                await send_video(msg,recent[key][1],group)
                count('720')
                return
            except TelegramError:recent.pop(key,None)
        status=await msg.reply_text("⏳ Navbatga qo‘shildi" if slots.locked() else "⏳ Yuklanmoqda…")
        async with slots:
            began=time.monotonic()
            with tempfile.TemporaryDirectory(prefix='yukla-') as tmp:
                folder=Path(tmp)
                if site=='Instagram' and '/p/' in url:
                    files=await asyncio.to_thread(media.photos,folder,url)
                    if files:
                        await send_photos(msg,files,group)
                        count('photos')
                        if not (folder/'has-video').exists():return
                src,quality=await obtain(uid,msg.message_id,url,folder,status)
                out=await asyncio.to_thread(media.convert,src,quality)
                print('Prepared',quality,round(time.monotonic()-began),'s',flush=True)
                sent=await send_video(msg,out,group)
                print('Video delivered',site,flush=True)
                if key and sent.video:
                    if len(recent)>=512:recent.pop(next(iter(recent)))
                    recent[key]=(time.monotonic()+1200,sent.video.file_id)
        count(quality)
    except media.Notice as e:
        store.add('failed',site or 'url')
        await say(str(e))
    except subprocess.TimeoutExpired:await say("Vaqt tugadi. Qisqaroq video havolasini yuboring.")
    except Exception as e:
        logging.warning("Job failed: %s",type(e).__name__)
        await say("Video yuklanmadi. Havolani tekshirib, qayta yuboring.")
    finally:
        active.discard(uid)
        if status:
            try:await status.delete()
            except TelegramError:pass

async def handle_group(msg,uid,text):
    """Only Instagram and TikTok links are looked at; every other message is ignored and not counted."""
    command=text.casefold().removesuffix('@'+username.casefold())
    if command in ('/start','/help') and command!=text.casefold():return await greet(msg)
    link=re.search(r'https?://[^\s<>"]+',text)
    if not link or not valid(link.group()):return
    site,url=social(link.group().rstrip(".,!)]»"))
    if site not in ('Instagram','TikTok'):return
    now=time.monotonic();chat=msg.chat_id
    times=[t for t in group_calls.get(chat,[]) if now-t<600]
    if len(times)>=GROUP_LIMIT:return
    group_calls[chat]=times+[now]
    store.group(chat)
    await process(msg,uid,url,True)
async def greet(msg):
    await msg.reply_text(GROUP_HELLO+('' if reads_groups else NEED_ADMIN))
reads_groups=False
async def joined(update:Update,ctx):
    msg=update.effective_message
    if not any(u.id==ctx.bot.id for u in msg.new_chat_members or ()):return
    store.group(msg.chat_id)
    await greet(msg)

async def handle(update:Update,ctx):
    cleanup()
    msg=update.effective_message;q=update.callback_query
    if q:await q.answer()
    if not msg or not update.effective_user:return
    uid=update.effective_user.id
    if update.effective_chat.type!='private':
        if update.effective_chat.type in ('group','supergroup') and not q and (not allowed or uid in allowed):
            await handle_group(msg,uid,(msg.text or getattr(msg,'caption',None) or '').strip())
        return
    if allowed and uid not in allowed:return await msg.reply_text("Bu bot yopiq. Telegram ID "+str(uid))
    text=(msg.text or getattr(msg,'caption',None) or '').strip()
    source=re.fullmatch(r'/start ([A-Za-z0-9_-]{1,32})',text)     # t.me/<bot>?start=<source>
    store.seen(uid,source[1].lower() if source else '')
    if q:return await msg.reply_text(ASK_LINK)     # a button under an old message
    if text=='/id':return await msg.reply_text(str(uid))
    if text=='/stat' and store.owner and uid==store.owner:
        return await msg.reply_text(store.report(),parse_mode='HTML')
    link=re.search(r'https?://[^\s<>"]+',text)
    if link and valid(link.group()):
        return await process(msg,uid,social(link.group().rstrip(".,!)]»"))[1])
    if source or text in ('/start','/help'):
        return await msg.reply_text(WELCOME,parse_mode='HTML',reply_markup=Keys([[Button('➕ Guruhga qo‘shish',url=link_to('guruh','startgroup'))],[saver.BUTTON]]))
    group=getattr(msg,'media_group_id',None)
    if group and recent.get(('album',uid),(0,None))[1]==group:return     # answer an album once
    if group:recent['album',uid]=(time.monotonic()+60,group)
    await msg.reply_text(ASK_LINK)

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
    global username,reads_groups
    reads_groups=bool(getattr(app.bot,'can_read_all_group_messages',False))
    username=app.bot.username or username
    if not (app.bot.username or "").casefold().startswith(EXPECTED):
        raise SystemExit("BOT_TOKEN Yukla boti uchun emas. Telegram sozlamalari o‘zgartirilmadi.")
    print("Verified Telegram account @"+app.bot.username)
    print('Telegram preview configured' if preview.configured() else 'Telegram preview not configured',flush=True)
    print('Group messages',('all' if reads_groups else 'only as admin'),'| can join',getattr(app.bot,'can_join_groups',None),flush=True)
    print('Business mode',getattr(app.bot.bot,'can_connect_to_business',None) if hasattr(app.bot,'bot') else None,flush=True)
    await app.bot.set_my_commands(profile.COMMANDS)
    if store.owner:
        try:await app.bot.set_my_commands([('stat','Statistika'),*profile.COMMANDS],scope=BotCommandScopeChat(store.owner))
        except TelegramError as e:logging.warning('Owner commands: %s',type(e).__name__)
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

def add_handlers(app):
    saver.install(app,allowed)
    # UpdateType.MESSAGE: people's own chats (business messages) must never get an answer from the downloader.
    app.add_handler(CallbackQueryHandler(handle))
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & filters.StatusUpdate.NEW_CHAT_MEMBERS,joined))
    app.add_handler(MessageHandler((filters.ChatType.PRIVATE | filters.ChatType.GROUPS) & filters.UpdateType.MESSAGE & ~filters.StatusUpdate.ALL,handle))

UPDATES=['message','callback_query',*saver.UPDATES]
def main():
    token=os.environ.get('BOT_TOKEN')
    if not token and os.getenv("RENDER_EXTERNAL_URL"):
        from setup import wait_for_config
        return wait_for_config()
    if not token:raise SystemExit("BOT_TOKEN muhit o‘zgaruvchisi kerak.")
    app=Application.builder().token(token).concurrent_updates(8).post_init(init).post_stop(close).build()
    add_handlers(app)
    app.add_error_handler(error)
    url=os.getenv('RENDER_EXTERNAL_URL') or os.getenv('WEBHOOK_URL')
    if url:
        secret=os.getenv('WEBHOOK_SECRET') or secrets.token_urlsafe(36)
        if not re.fullmatch('[A-Za-z0-9_-]{32,128}',secret) or not url.startswith('https://'):raise SystemExit('Webhook sozlamasini tekshiring.')
        install_klip_api()
        app.run_webhook(listen='0.0.0.0',port=int(os.getenv('PORT','10000')),url_path='telegram',webhook_url=url.rstrip('/')+'/telegram',secret_token=secret,allowed_updates=UPDATES)
    else:app.run_polling(allowed_updates=UPDATES)
if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit('Start failed: '+type(exc).__name__) from None

