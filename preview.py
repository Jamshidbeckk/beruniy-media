"""Read a matching video preview on the bot's own incoming private message."""
import asyncio
import os
import re
from telethon import TelegramClient, functions, types
from telethon.sessions import MemorySession
from fetch import social, LIMIT

_client=None
_lock=asyncio.Lock()

def configured():
    return bool(os.getenv('TG_API_ID') and os.getenv('TG_API_HASH'))

async def connect():
    global _client
    async with _lock:
        if _client and _client.is_connected():
            return _client
        client=TelegramClient(MemorySession(),int(os.environ['TG_API_ID']),
                              os.environ['TG_API_HASH'],receive_updates=False,
                              connection_retries=1,request_retries=1,flood_sleep_threshold=0)
        try:
            await client.connect()
            me=await client.sign_in(bot_token=os.environ['BOT_TOKEN'])
            if not me.bot or str(me.id)!=os.environ['BOT_TOKEN'].split(':')[0]:
                raise RuntimeError("Wrong bot")
        except BaseException:
            await client.disconnect()
            raise
        _client=client
        print('Telegram preview connected',flush=True)
        return client

async def close(app):
    global _client
    if _client:
        await _client.disconnect()
        _client=None

def matching(message,uid,mid,url):
    if not message or message.id!=mid or getattr(message,'out',True) or getattr(message,'noforwards',False):
        return
    if not isinstance(message.peer_id,types.PeerUser) or message.peer_id.user_id!=uid:
        return
    page=getattr(message.media,'webpage',None)
    if not isinstance(page,types.WebPage) or social(page.url)[1]!=url:
        return
    doc=page.document
    if isinstance(doc,types.Document) and doc.mime_type in ('video/mp4','video/webm') and 0<doc.size<=LIMIT:
        return doc

async def read(client,uid,mid,url,folder):
    for attempt in range(3):
        result=await client(functions.messages.GetMessagesRequest([types.InputMessageID(mid)]))
        message=next((m for m in result.messages if m.id==mid),None)
        doc=matching(message,uid,mid,url)
        if doc:
            dst=folder/'preview.media'
            await client.download_file(doc,file=str(dst),file_size=doc.size)
            if dst.is_file() and dst.stat().st_size==doc.size:
                print('Telegram preview received',flush=True)
                return dst
            return
        if not isinstance(getattr(getattr(message,'media',None),'webpage',None),types.WebPagePending):
            return
        if attempt<2:
            await asyncio.sleep(1)

async def fetch(uid,mid,url,folder):
    if not configured() or not mid or not re.fullmatch(r'https://www\.youtube\.com/watch\?v=[\w-]{11}',url):
        return
    try:
        client=await asyncio.wait_for(connect(),20)
        return await asyncio.wait_for(read(client,uid,mid,url,folder),100)
    except Exception as exc:
        print('Telegram preview failed',type(exc).__name__,flush=True)
