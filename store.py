"""Counters (and logos saved by an earlier version, kept untouched). The free server has no permanent disk, so the data is kept
as a pinned file in the owner's own chat with the bot. People are stored only as keyed hashes."""
import asyncio,hmac,json,logging,os,time
from io import BytesIO

NAME='yukla-hisob.json'
owner=int(os.getenv('OWNER_ID') or 0)
def empty():return {'users':{},'done':{},'sites':{},'failed':{},'days':{},'logos':{},'from':{},'groups':{},'active':{},'reported':''}
data=empty()
ready=False      # nothing is written before the saved file has been read, or it would be lost
dirty=False
message_id=None

def today():return time.strftime('%Y-%m-%d',time.gmtime(time.time()+5*3600))   # Tashkent
def key(uid):return hmac.new(os.getenv('BOT_TOKEN','test').encode(),str(uid).encode(),'sha256').hexdigest()[:16]
def add(group,name,n=1):
    global dirty
    data[group][name]=data[group].get(name,0)+n;dirty=True
def seen(uid,source=''):
    """Count a new person once, together with the link that brought them."""
    global dirty
    if key(uid) in data['users']:return
    data['users'][key(uid)]=today();dirty=True
    if source and source not in data['from'] and len(data['from'])>=40:source='boshqa'    # anybody can invent names
    add('from',source or 'havolasiz')
def group(chat):
    global dirty
    if key(chat) not in data['groups']:data['groups'][key(chat)]=today();dirty=True
def done(action,site=''):
    add('done',action);add('days',today())
    if site:add('sites',site)

def used(uid):
    """Somebody got a video in a private chat today; only a week is kept."""
    global dirty
    people=data['active'].setdefault(today(),[])
    if key(uid) not in people:people.append(key(uid));dirty=True

def merge(saved):
    for group in ('done','sites','failed','days','from'):
        for name,n in saved.get(group,{}).items():data[group][name]=data[group].get(name,0)+n
    data['users']={**data['users'],**saved.get('users',{})}
    data['groups']={**data['groups'],**saved.get('groups',{})}
    data['logos']={**saved.get('logos',{}),**data['logos']}
    for day,people in saved.get('active',{}).items():data['active'][day]=sorted({*people,*data['active'].get(day,[])})
    data['reported']=max(data['reported'],saved.get('reported',''))
    for day in sorted(data['days'])[:-60]:data['days'].pop(day)
    for day in sorted(data['active'])[:-7]:data['active'].pop(day)

async def load(bot):
    global ready,message_id
    pinned=(await bot.get_chat(owner)).pinned_message
    if pinned and pinned.document and pinned.document.file_name==NAME and pinned.from_user and pinned.from_user.id==bot.id:
        raw=await (await bot.get_file(pinned.document.file_id)).download_as_bytearray()
        merge(json.loads(bytes(raw)));message_id=pinned.message_id
    ready=True
    print('Statistics loaded',len(data['users']),'users',flush=True)

async def save(bot):
    global dirty,message_id
    if not owner or not ready or not dirty:return
    from telegram import InputMediaDocument,InputFile
    from telegram.error import BadRequest
    dirty=False
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
    try:
        if message_id:
            try:
                await bot.edit_message_media(InputMediaDocument(InputFile(BytesIO(raw),NAME),caption=CAPTION),chat_id=owner,message_id=message_id)
                return
            except BadRequest:message_id=None      # the owner deleted the file: start a new one
        sent=await bot.send_document(owner,InputFile(BytesIO(raw),NAME),caption=CAPTION,disable_notification=True)
        await bot.pin_chat_message(owner,sent.message_id,disable_notification=True)
        message_id=sent.message_id
    except Exception:
        dirty=True
        raise
CAPTION='📊 Botning hisob fayli. O‘chirmang: statistika shu yerda saqlanadi.'

REPORT_HOUR=21   # Tashkent
async def daily(bot):
    """One report every evening. The date is saved, so a restart does not send it again."""
    global dirty
    if not ready or data['reported']==today() or time.gmtime(time.time()+5*3600).tm_hour<REPORT_HOUR:return
    await bot.send_message(owner,report(),parse_mode='HTML')
    data['reported']=today();dirty=True

async def keep(bot):
    while owner:
        try:
            if not ready:await load(bot)
            await daily(bot)
            await save(bot)
        except Exception as e:logging.warning('Statistics: %s %s',type(e).__name__,str(e)[:100])
        await asyncio.sleep(120)

def report():
    day=today();yesterday=time.strftime('%Y-%m-%d',time.gmtime(time.time()-19*3600))
    videos=sum(data['done'].get(k,0) for k in ('720','360','photos'))     # the removed editing functions are left out
    fails={('Boshqa havola' if k=='url' else k):n for k,n in data['failed'].items()}
    good=dict(data['sites'])
    if videos>sum(good.values()):good['Boshqa havola']=videos-sum(good.values())
    lines=[f'📊 <b>Yukla statistikasi</b>, {day[8:]}.{day[5:7]}','',
        f"👥 Odamlar: <b>{len(data['users'])}</b>",
        f"• Bugun yangi: {sum(d==day for d in data['users'].values())}",
        f"• Bugun video olgan: {len(data['active'].get(day,[]))}",
        f"💬 Guruhlar: <b>{len(data['groups'])}</b>",'',
        f"📥 Yuklangan: <b>{sum(good.values())}</b>",
        *(f'• {k}: {good.get(k,0)} ✅ / {fails.get(k,0)} ❌' for k in sorted({*good,*fails},key=lambda k:(-good.get(k,0),k))),'',
        '📅 <b>Kunlar bo‘yicha</b>',f"• Bugun: {data['days'].get(day,0)}",f"• Kecha: {data['days'].get(yesterday,0)}",
        f"• Oxirgi 7 kun: {sum(n for d,n in data['days'].items() if d>time.strftime('%Y-%m-%d',time.gmtime(time.time()+5*3600-7*86400)))}"]
    sources=sorted(data['from'].items(),key=lambda x:-x[1])[:8]
    if sources:lines.extend(['','🔗 <b>Qayerdan kelgan</b>',*(f'• {k}: {n}' for k,n in sources)])
    return '\n'.join(lines)
