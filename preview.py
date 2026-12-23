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

def matching(message,uid,mid,url,outgoing=False):
    if not message or message.id!=mid or bool(getattr(message,'out',False))!=outgoing or getattr(message,'noforwards',False):
        return
    if not isinstance(message.peer_id,types.PeerUser) or message.peer_id.user_id!=uid:
        return
    page=getattr(message.media,'webpage',None)
    if not isinstance(page,types.WebPage) or social(page.url)[1]!=url:
        return
    docs=[page.document]
    cached=page.cached_page
    if cached and social(cached.url)[1]==url:
        videos=[d for d in cached.documents if getattr(d,'mime_type','').startswith('video/')]
        if len(videos)==1:
            docs.extend(videos)
    for doc in docs:
        if isinstance(doc,types.Document) and 0<doc.size<=LIMIT and (
                doc.mime_type in ('video/mp4','video/webm','video/x-matroska')
                or any(isinstance(a,types.DocumentAttributeVideo) for a in doc.attributes)):
            return doc

async def read(client,uid,mid,url,folder,status=None):
    ids=[mid]
    for attempt in range(4):
        result=await client(functions.messages.GetMessagesRequest([types.InputMessageID(i) for i in ids]))
        for message in result.messages:
            if message.id not in ids:
                continue
            doc=matching(message,uid,message.id,url,message.id!=mid)
            if doc:
                dst=folder/'preview.media'
                await client.download_file(doc,file=str(dst),file_size=doc.size)
                if dst.is_file() and dst.stat().st_size==doc.size:
                    print('Telegram preview received',flush=True)
                    return dst
                return
            if attempt in (0,3):
                page=getattr(getattr(message,'media',None),'webpage',None)
                print('Preview check',attempt,type(message).__name__,type(page).__name__,
                      type(getattr(page,'document',None)).__name__,
                      'link_match',bool(page and social(getattr(page,'url','') or '')[1]==url),
                      'peer_match',getattr(getattr(message,'peer_id',None),'user_id',None)==uid,
                      'embedded',bool(getattr(page,'embed_url',None)),flush=True)
        # An empty incoming preview does not describe the bot's own reply.
        if attempt and all(any(m.id==i and isinstance(
                getattr(getattr(m,'media',None),'webpage',None),types.WebPageEmpty)
                for m in result.messages) for i in ids):
            print('Preview empty after retry',flush=True)
            return
        if attempt==0 and status is not None:
            from telegram import LinkPreviewOptions
            from telegram.error import TelegramError
            try:
                short_url='https://youtu.be/'+url.rsplit('=',1)[1]
                await status.edit_text("⏳ Video tekshirilmoqda…\n"+short_url,
                    link_preview_options=LinkPreviewOptions(url=short_url,prefer_large_media=True))
                ids.append(status.message_id)
                print("Requested Telegram video preview",flush=True)
            except TelegramError:
                pass
        if attempt<3:
            await asyncio.sleep(1+attempt)
    print('Preview unavailable',flush=True)

async def fetch(uid,mid,url,folder,status=None):
    if not configured() or not mid or not re.fullmatch(r'https://www\.youtube\.com/watch\?v=[\w-]{11}',url):
        return
    try:
        client=await asyncio.wait_for(connect(),20)
        return await asyncio.wait_for(read(client,uid,mid,url,folder,status),100)
    except Exception as exc:
        print('Telegram preview failed',type(exc).__name__,flush=True)
