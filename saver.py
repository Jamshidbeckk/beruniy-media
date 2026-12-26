"""Returns messages that a chat partner deleted or edited to the person who connected the bot (Telegram Business /
Chat Automation). Separate from downloading. Messages are kept only in memory: a restart forgets them."""
import time
from collections import OrderedDict
from html import escape
from telegram import InlineKeyboardButton as Button, InlineKeyboardMarkup as Keys
from telegram.ext import (BusinessConnectionHandler,BusinessMessagesDeletedHandler,CallbackQueryHandler,CommandHandler,
    MessageHandler,filters)

UPDATES=['business_connection','business_message','edited_business_message','deleted_business_messages']
KEEP=7*86400     # seconds
LIMIT=20000      # messages of all people together; the free server has little memory
KINDS=('animation','photo','video','voice','video_note','audio','document','sticker')   # a GIF is also a document
BUTTON=Button('🗑 O‘chirilgan xabarlar',callback_data='saver')
GUIDE="""🗑 <b>O‘chirilgan xabarlar</b>

Suhbatdoshingiz xabarni o‘chirsa yoki tahrirlasa, asl nusxasini sizga yuboraman.

<b>Ulash:</b>
1. Telegramni yangilang va profil sozlamalarida <b>Chat Automation</b> bo‘limini oching
2. <code>@{name}</code> ni qo‘shing
3. Qaysi chatlarda ishlashini tanlang

<blockquote>Bot faqat ulangandan keyin kelgan xabarlarni ko‘radi. Ular 7 kungacha xotirada turadi, bot qayta ishga tushsa o‘chadi. Bir martalik foto va videolar saqlanmaydi.</blockquote>
/tozala — saqlanganlarni hozir o‘chirish"""
NOT_READY="\n\n⚠️ Bu bo‘lim hali yoqilmagan: bot egasi @BotFather’da Business Mode’ni yoqishi kerak."
owners={}                # connection -> (person, their chat with the bot)
messages=OrderedDict()   # (connection, chat, message) -> (time, sender, text, kind, file_id)
allowed=set()

def forget(connection):
    for key in [k for k in messages if k[0]==connection]:del messages[key]
def cleanup():
    old=time.time()-KEEP
    while messages and (len(messages)>LIMIT or next(iter(messages.values()))[0]<old):messages.popitem(last=False)

def remember(connection):
    if not connection.is_enabled or (allowed and connection.user.id not in allowed):return
    owners[connection.id]=(connection.user.id,connection.user_chat_id)
    return owners[connection.id]
async def owner_of(bot,connection):
    # After a restart the connection is unknown, so Telegram is asked.
    return owners.get(connection) or remember(await bot.get_business_connection(connection))

async def tell(bot,chat,title,body):
    for start in range(0,max(len(body),1),3000):
        await bot.send_message(chat,(title+'\n\n' if not start else '')+escape(body[start:start+3000]),parse_mode='HTML')

async def connected(update,ctx):
    connection=update.business_connection
    known=owners.pop(connection.id,None)
    if remember(connection):
        if not known:await ctx.bot.send_message(connection.user_chat_id,'✅ Ulandi! O‘chirilgan yoki tahrirlangan xabarlar shu yerga keladi.')
    else:forget(connection.id)

async def received(update,ctx):
    """Never replies in the person's chat. reply_to_message is not read on purpose: view-once media is not saved."""
    msg=update.business_message or update.edited_business_message
    owner=await owner_of(ctx.bot,msg.business_connection_id)
    if not owner or not msg.from_user or msg.from_user.id==owner[0] or msg.has_protected_content:return
    key=(msg.business_connection_id,msg.chat.id,msg.message_id)
    name=msg.from_user.full_name+(f' (@{msg.from_user.username})' if msg.from_user.username else '')
    text=msg.text or msg.caption or ''
    kind=next((k for k in KINDS if getattr(msg,k,None)),None)
    media=getattr(msg,kind) if kind else None
    if kind=='photo':media=media[-1]
    old=messages.get(key)
    if text or media:
        messages[key]=(old[0] if old else time.time(),name,text,kind,media.file_id if media else None)
    cleanup()
    if update.edited_business_message and old and old[2]!=text:
        await tell(ctx.bot,owner[1],f'✏️ <b>{escape(name)}</b> xabarni tahrirladi. Avvalgisi:',old[2] or '(matnsiz)')
        await tell(ctx.bot,owner[1],'Yangisi:',text or '(matnsiz)')

async def deleted(update,ctx):
    event=update.deleted_business_messages
    cleanup()
    owner=await owner_of(ctx.bot,event.business_connection_id)
    if not owner:return
    for number in event.message_ids:
        saved=messages.pop((event.business_connection_id,event.chat.id,number),None)
        if not saved:continue
        _,name,text,kind,file_id=saved
        await tell(ctx.bot,owner[1],f'🗑 <b>{escape(name)}</b> xabarni o‘chirdi:',text)
        if file_id:await getattr(ctx.bot,'send_'+kind)(owner[1],file_id)

async def guide(update,ctx):
    if update.callback_query:await update.callback_query.answer()
    me=await ctx.bot.get_me()     # asked again: the owner may have just switched the mode on
    await ctx.bot.send_message(update.effective_user.id,GUIDE.format(name=me.username)+('' if me.can_connect_to_business else NOT_READY),parse_mode='HTML')
async def clear(update,ctx):
    for connection,(person,_) in list(owners.items()):
        if person==update.effective_user.id:forget(connection)
    await ctx.bot.send_message(update.effective_user.id,'🧹 Saqlangan xabarlaringiz o‘chirildi.')

def install(app,people=()):
    """Must be called before the download handlers are added."""
    global allowed
    allowed=people
    private=filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE
    app.add_handler(BusinessConnectionHandler(connected))
    app.add_handler(BusinessMessagesDeletedHandler(deleted))
    app.add_handler(MessageHandler(filters.UpdateType.BUSINESS_MESSAGE | filters.UpdateType.EDITED_BUSINESS_MESSAGE,received))
    app.add_handler(CallbackQueryHandler(guide,pattern='^saver$'))
    app.add_handler(CommandHandler('ochirilgan',guide,filters=private))
    app.add_handler(CommandHandler('tozala',clear,filters=private))
