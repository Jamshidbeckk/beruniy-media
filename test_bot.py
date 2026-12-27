import unittest,asyncio,subprocess,shutil,tempfile
from unittest.mock import AsyncMock,patch
from types import SimpleNamespace as NS
from pathlib import Path
import bot,media,fetch
class Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        bot.allowed.clear();bot.recent.clear();bot.active.clear()
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)
        self.src=self.p/'test.mp4'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=480x320:duration=3:rate=25','-f','lavfi','-i','sine=duration=3','-vcodec','libx264','-acodec','aac',str(self.src)],check=True)
    def test_fast_copy(self):
        with patch.object(media,'ff',wraps=media.ff) as ff:
            out=media.convert(self.src,'720')
            self.assertIn('copy',ff.call_args.args[0])
            self.assertEqual([t['codec_name'] for t in media.probe(out)[1]],['h264','aac'])
    def test_smaller(self):
        big=self.p/'big.mp4'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=1080x1920:duration=1:rate=10','-pix_fmt','yuv420p',str(big)],check=True)
        self.assertEqual([(t['width'],t['height']) for t in media.probe(media.convert(big))[1]],[(720,1280)])
        sound=self.p/'a.mp3';subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','sine=duration=1',str(sound)],check=True)
        with self.assertRaises(media.Notice):media.convert(sound)
    def test_safety(self):
        self.assertTrue(fetch.valid('https://example.org/film.mp4'))
        for u in ['file:///x','http://user:pass@example.com','https://foo:9000/']:
            self.assertFalse(fetch.valid(u))
        for ip in ['127.0.0.1','::1','169.254.169.254','10.0.0.1','::ffff:192.168.1.1']:
            self.assertFalse(fetch.public(ip))
    def message(self,**kw):
        m=NS(**{**dict(text=None,caption=None,message_id=5,media_group_id=None),**kw},reply_text=AsyncMock(),reply_photo=AsyncMock(),reply_media_group=AsyncMock(),
            reply_video=AsyncMock(return_value=NS(video=NS(file_id='tg'))))
        return m,NS(effective_chat=NS(type='private'),effective_message=m,effective_user=NS(id=34),callback_query=None)
    async def test_only_links(self):
        for text in ('/start','/help'):
            m,up=self.message(text=text);await bot.handle(up,None)
            self.assertEqual(m.reply_text.call_args.args[0],bot.WELCOME)
        for text in ('/hisob','/logo','/qr salom','salom',None):
            m,up=self.message(text=text);await bot.handle(up,None)
            m.reply_text.assert_awaited_once_with(bot.ASK_LINK)
        m,up=self.message();up.callback_query=NS(answer=AsyncMock(),data='abc:reels')
        await bot.handle(up,None);m.reply_text.assert_awaited_once_with(bot.ASK_LINK)
        m,up=self.message(media_group_id='g')
        for _ in range(3):await bot.handle(up,None)
        m.reply_text.assert_awaited_once()
    async def test_links(self):
        def get(folder,url,quality):return Path(shutil.copyfile(self.src,folder/'source.media'))
        for url in ('https://www.instagram.com/reel/Abc123/?igsh=1','https://vt.tiktok.com/abc/','https://example.com/video.mp4'):
            m,up=self.message(text='Mana: '+url)
            with patch.object(media,'retrieve',side_effect=get):await bot.handle(up,None)
            m.reply_video.assert_awaited_once();self.assertFalse(m.reply_video.call_args.args[0].exists())
            self.assertFalse(bot.active)
    async def test_instagram_photos(self):
        from PIL import Image
        pic=self.p/'p.jpg';Image.new('RGB',(64,48)).save(pic)
        post={'carousel_media':[{'image_versions2':{'candidates':[{'url':'s','width':1,'height':1},{'url':'b','width':9,'height':9}]}},{'media_type':2,'image_versions2':{'candidates':[{'url':'v'}]}}]}
        self.assertEqual(fetch.pictures(post),['b'])
        self.assertEqual(fetch.embedded('<div data-media-type="GraphImage"><img class="EmbeddedMediaImage" src="https://a.fbcdn.net/x?a=1&amp;b=2">'),['https://a.fbcdn.net/x?a=1&b=2'])
        self.assertEqual(fetch.embedded('<div data-media-type="GraphVideo"><img class="EmbeddedMediaImage" src="x">'),[])
        self.assertTrue(fetch.picture_host('https://scontent.cdninstagram.com/a.jpg'))
        self.assertFalse(fetch.picture_host('https://cdninstagram.com.example.org/a.jpg'))
        def saved(*a,**kw):
            shutil.copyfile(pic,self.p/'photo0.media');(self.p/'photo1.media').write_bytes(b'bad');return NS(returncode=0)
        with patch.object(subprocess,'run',side_effect=saved):self.assertEqual([f.name for f in media.photos(self.p,'x')],['photo0.jpg'])
        m,up=self.message(text='https://www.instagram.com/p/Abc123/')
        with patch.object(media,'photos',return_value=[pic,pic]),patch.object(media,'retrieve') as get:
            await bot.handle(up,None)
            get.assert_not_called();self.assertEqual(len(m.reply_media_group.call_args.args[0]),2)
    async def test_groups(self):
        import store
        bot.group_calls.clear()
        def get(folder,url,quality):return Path(shutil.copyfile(self.src,folder/'source.media'))
        async def say(text,patcher):
            m,up=self.message(text=text,chat_id=-5);up.effective_chat.type='supergroup'
            with patcher:await bot.handle(up,None)
            return m
        with patch.object(store,'data',store.empty()):
            for text in ('salom','/start','https://example.com/a.mp4','https://youtu.be/1234567890a'):
                m=await say(text,patch.object(media,'retrieve'))
                m.reply_text.assert_not_awaited();m.reply_video.assert_not_awaited()
            self.assertFalse(store.data['users']);self.assertFalse(store.data['groups'])
            m=await say('https://www.instagram.com/reel/Abc/',patch.object(media,'retrieve',side_effect=media.Notice('yopiq')))
            self.assertNotIn('yopiq',str(m.reply_text.call_args_list))
            m=await say('qarang https://www.instagram.com/reel/Abc/',patch.object(media,'retrieve',side_effect=get))
            m.reply_video.assert_awaited_once();self.assertEqual(len(store.data['groups']),1)
            bot.group_calls[-5]=[bot.time.monotonic()]*bot.GROUP_LIMIT
            m=await say('https://www.instagram.com/reel/New/',patch.object(media,'retrieve',side_effect=get));m.reply_video.assert_not_awaited()
            m=await say('/help@'+bot.username,patch.object(media,'retrieve'));self.assertIn('admin',m.reply_text.call_args.args[0])
            m,up=self.message(chat_id=-6,new_chat_members=[NS(id=1)]);await bot.joined(up,NS(bot=NS(id=1)));m.reply_text.assert_awaited_once()
            m,up=self.message(chat_id=-6,new_chat_members=[NS(id=2)]);await bot.joined(up,NS(bot=NS(id=1)));m.reply_text.assert_not_awaited()
        bot.group_calls.clear();bot.recent.clear()
    async def test_sources(self):
        import store
        with patch.object(store,'data',store.empty()):
            for text in ('/start Insta','/start kanal'):
                m,up=self.message(text=text);await bot.handle(up,None);self.assertEqual(m.reply_text.call_args.args[0],bot.WELCOME)
            self.assertEqual(store.data['from'],{'insta':1})     # the first link counts
            up.effective_user.id=35;m.text='salom';await bot.handle(up,None)
            self.assertEqual(store.data['from'],{'insta':1,'havolasiz':1});self.assertIn('insta: 1',store.report())
    async def test_statistics(self):
        import store,json
        with patch.object(store,'data',store.empty()),patch.object(store,'owner',34),patch.object(store,'ready',False),patch.object(store,'message_id',None):
            m,up=self.message(text='/stat');await bot.handle(up,None);self.assertIn('Odamlar: <b>1</b>',m.reply_text.call_args.args[0])
            saved=json.dumps({**store.empty(),'users':{'a':'2026-01-01'},'done':{'mute':4},'logos':{'a':'f'}}).encode()
            tg=NS(id=1,get_chat=AsyncMock(return_value=NS(pinned_message=NS(message_id=9,from_user=NS(id=1),document=NS(file_name=store.NAME,file_id='f')))),
                get_file=AsyncMock(return_value=NS(download_as_bytearray=AsyncMock(return_value=bytearray(saved)))))
            await store.load(tg)
            self.assertEqual(store.data['done']['mute'],4);self.assertEqual(len(store.data['users']),2);self.assertEqual(store.data['logos'],{'a':'f'})

    async def test_daily_report(self):
        import store,time
        old={'users':{'a':'2026-12-23'},'done':{'720':14,'mp3':1},'sites':{'Instagram':14},'failed':{'YouTube':5,'Instagram':2,'url':1},'days':{'2026-12-26':10},'from':{'havolasiz':3}}
        tg=NS(send_message=AsyncMock())
        evening=1798329600+16*3600+1800     # 2026-12-27 21:30 in Tashkent
        with patch.object(store,'data',store.empty()),patch.object(store,'owner',34),patch.object(store,'ready',True),patch.object(store,'dirty',False):
            store.merge(old)
            with patch.object(store.time,'time',return_value=evening-3600):await store.daily(tg)
            tg.send_message.assert_not_awaited()
            with patch.object(store.time,'time',return_value=evening):
                store.used(5);store.used(5)
                await store.daily(tg);await store.daily(tg)
                store.merge({'active':{store.today():[store.key(5),'b']},'reported':'2026-12-26'})
                text=store.report()
            tg.send_message.assert_awaited_once()
            for line in ('Yuklangan: <b>14</b>','Instagram: 14 ✅ / 2 ❌','YouTube: 0 ✅ / 5 ❌','Kecha: 10','Bugun video olgan: 2'):self.assertIn(line,text)
            self.assertEqual(store.data['reported'],'2026-12-27')

class Saver(unittest.IsolatedAsyncioTestCase):
    """Real Telegram updates go through the real handlers; only sending is replaced."""
    async def asyncSetUp(self):
        import saver
        from telegram import User
        from telegram.ext import Application
        self.saver=saver;saver.owners.clear();saver.messages.clear();bot.allowed.clear()
        self.sent=[]
        async def send(chat,what,**kw):self.sent.append((chat,what))
        self.tg=NS(send_message=send,send_photo=send,get_me=AsyncMock(return_value=User(9,'Y',True,username='YuklaBot',can_connect_to_business=False)),
            get_business_connection=AsyncMock(return_value=NS(id='c',user=NS(id=1),user_chat_id=1,is_enabled=True)))
        self.app=Application.builder().token('1:x').build()
        bot.add_handlers(self.app)
    async def feed(self,**kw):
        from telegram import Update
        self.sent.clear()
        up=Update.de_json({'update_id':1,**kw},self.app.bot)
        for handler in self.app.handlers[0]:
            check=handler.check_update(up)
            if check is not None and check is not False:
                await handler.callback(up,NS(bot=self.tg));return handler.callback
    def msg(self,number,person=5,**kw):
        who={'id':person,'is_bot':False,'first_name':'Ali<b>'}
        return {'message_id':number,'date':1,'chat':{'id':5,'type':'private'},'from':who,'business_connection_id':'c',**kw}
    async def delete(self,*ids):
        await self.feed(deleted_business_messages={'business_connection_id':'c','chat':{'id':5,'type':'private'},'message_ids':list(ids)})
        return list(self.sent)
    async def test_flow(self):
        # a link in somebody's chat must reach only the saver, never the downloader
        self.assertIs(await self.feed(business_message=self.msg(1,text='https://www.instagram.com/reel/Abc123/')),self.saver.received)
        self.assertEqual(self.sent,[])
        self.assertIs(await self.feed(edited_business_message=self.msg(1,text='<x>',edit_date=2)),self.saver.received)
        self.assertEqual([c for c,_ in self.sent],[1,1]);self.assertIn('instagram',self.sent[0][1]);self.assertIn('&lt;x&gt;',self.sent[1][1])
        sent=await self.delete(1);self.assertEqual(len(sent),1);self.assertIn('Ali&lt;b&gt;',sent[0][1])
        self.assertEqual(await self.delete(1),[])
        size={'width':1,'height':1}
        photo=[{'file_id':'s','file_unique_id':'s',**size},{'file_id':'L','file_unique_id':'L',**size}]
        await self.feed(business_message=self.msg(2,photo=photo));self.assertEqual((await self.delete(2))[1],(1,'L'))
        await self.feed(business_message=self.msg(3,person=1,text='meniki'));self.assertEqual(await self.delete(3),[])
        await self.feed(business_message=self.msg(4,text='r',reply_to_message=self.msg(8,photo=photo)));self.assertEqual(await self.delete(8),[])
        await self.feed(business_message=self.msg(5,text='a'*4096));self.assertEqual(len(await self.delete(5)),2)
    async def test_connection(self):
        def link(on):return {'id':'c','user':{'id':1,'is_bot':False,'first_name':'E'},'user_chat_id':1,'date':1,'is_enabled':on}
        self.assertIs(await self.feed(business_connection=link(True)),self.saver.connected);self.assertEqual(len(self.sent),1)
        await self.feed(business_message=self.msg(1,text='a'));self.assertTrue(self.saver.messages)
        await self.feed(business_connection=link(False));self.assertFalse(self.saver.messages);self.assertFalse(self.saver.owners)
    async def test_limit(self):
        with patch.object(self.saver,'LIMIT',2):
            for n in range(5):await self.feed(business_message=self.msg(n+1,text='a'))
            self.assertEqual([k[2] for k in self.saver.messages],[4,5])
        with patch.object(self.saver,'KEEP',-1):self.saver.cleanup()
        self.assertFalse(self.saver.messages)
    async def test_commands(self):
        def say(text):
            m=self.msg(1,person=1,text=text,entities=[{'type':'bot_command','offset':0,'length':len(text)}]);del m['business_connection_id'];return m
        from telegram import User
        self.app.bot._bot_user=User(9,'Y',True,username='YuklaBot')
        self.assertIs(await self.feed(message=say('/ochirilgan')),self.saver.guide)
        self.assertIn('BotFather',self.sent[0][1]);self.assertIn('@YuklaBot',self.sent[0][1])
        self.saver.owners['c']=(1,1);self.saver.messages['c',5,1]=(9e9,'a','b',None,None)
        self.assertIs(await self.feed(message=say('/tozala')),self.saver.clear);self.assertFalse(self.saver.messages)

class Identity(unittest.IsolatedAsyncioTestCase):
    async def test_match(self):
        app=NS(bot=NS(username="yuklaaaaaa_bot",set_my_commands=AsyncMock()))
        await bot.init(app)
        app.bot.set_my_commands.assert_awaited_once()
    async def test_mismatch(self):
        app=NS(bot=NS(username="other_bot",set_my_commands=AsyncMock()))
        with self.assertRaises(SystemExit):
            await bot.init(app)
        app.bot.set_my_commands.assert_not_awaited()

class Social(unittest.TestCase):
    def test_share_links(self):
        for link,service,clean in [
            ('https://instagram.com/reel/Example1/?igsh=123','Instagram','https://www.instagram.com/reel/Example1/'),
            ('https://youtu.be/1234567890a?si=1','YouTube','https://www.youtube.com/watch?v=1234567890a'),
            ('https://youtube.com/shorts/1234567890a','YouTube','https://www.youtube.com/watch?v=1234567890a'),
            ('https://www.tiktok.com/@name/video/1234?lang=en','TikTok','https://www.tiktok.com/@name/video/1234'),
            ('https://vt.tiktok.com/abc/','TikTok','https://vt.tiktok.com/abc/'),
            ('https://youtube.com.example.org/', '', 'https://youtube.com.example.org/')]:
            self.assertEqual(fetch.social(link),(service,clean))

    def test_split_tracks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            v,a=p/'v.mp4',p/'a.m4a'
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=size=160x90:duration=1','-f','lavfi','-i','sine=duration=1','-map','0:v',str(v),'-map','1:a',str(a)],check=True)
            result=media.convert(media.join(v,a),'720')
            self.assertEqual([s['codec_type'] for s in media.probe(result)[1]],['video','audio'])

class Speed(unittest.IsolatedAsyncioTestCase):
    async def test_repeat(self):
        bot.recent.clear()
        url='https://www.instagram.com/reel/Example/'
        msg=NS(message_id=1,reply_text=AsyncMock(),reply_video=AsyncMock(return_value=NS(video=NS(file_id="saved"))))
        with patch.object(media,'retrieve',return_value=Path('test.mp4')) as get, patch.object(media,'convert',return_value=Path('test.mp4')):
            await bot.process(msg,10,url)
            await bot.process(msg,10,url)
            get.assert_called_once()
            self.assertEqual(msg.reply_video.call_args.args[0],"saved")
            self.assertNotIn(bot.cache_key(11,url),bot.recent)
        bot.recent.clear()

class Youtube(unittest.TestCase):
    def test_runtime_restrictions(self):
        exe=fetch.DENO
        self.assertTrue(fetch.permitted_runtime(exe,[exe,'--version']))
        self.assertTrue(fetch.permitted_runtime(exe,[exe,*fetch.DENO_RUN]))
        self.assertFalse(fetch.permitted_runtime(exe,[exe,'run','--allow-net','-']))
        self.assertFalse(fetch.permitted_runtime('/bin/sh',['/bin/sh','--version']))

    def test_failure_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            for code,word in [(3,'chekladi'),(4,'format'),(5,'tasdiq')]:
                with patch.object(subprocess,'run',return_value=NS(returncode=code)):
                    with self.assertRaisesRegex(media.Notice,'YouTube.*'+word):
                        media.retrieve(Path(tmp),'https://youtu.be/1234567890a','720')

class Automatic(unittest.IsolatedAsyncioTestCase):
    async def test_youtube_preview(self):
        import preview
        from telethon import types
        import os
        bot.allowed.clear()
        bot.recent.clear()
        url='https://www.youtube.com/watch?v=1234567890a'
        payload=subprocess.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=size=160x90:duration=1','-f','lavfi','-i','sine=duration=1','-c:v','libx264','-c:a','aac','-movflags','frag_keyframe+empty_moov','-f','mp4','pipe:1'])
        doc=types.Document(1,2,b'',None,'video/mp4',len(payload),1,[])
        page=types.WebPage(1,url,url,1,document=doc)
        message=types.Message(61,types.PeerUser(54),media=types.MessageMediaWebPage(page))
        self.assertIsNone(preview.matching(message,55,61,url))
        self.assertIsNone(preview.matching(message,54,62,url))
        self.assertIsNone(preview.matching(message,54,61,url+'b'))
        message.noforwards=True
        self.assertIsNone(preview.matching(message,54,61,url))
        message.noforwards=False
        client=AsyncMock(return_value=NS(messages=[message]))
        async def save(document,file,file_size):
            self.assertEqual(document,doc)
            Path(file).write_bytes(payload)
        client.download_file=save
        async def send(path,**kw):
            self.assertEqual([s['codec_type'] for s in media.probe(path)[1]],['video','audio'])
            return NS(video=NS(file_id='telegram-copy'))
        msg=NS(text='https://youtu.be/1234567890a?si=1',message_id=61,video=None,animation=None,
               audio=None,photo=None,voice=None,document=None,reply_text=AsyncMock(),reply_video=AsyncMock(side_effect=send))
        update=NS(effective_chat=NS(type='private'),effective_message=msg,effective_user=NS(id=54),callback_query=None)
        with patch.dict(os.environ,TG_API_ID='1',TG_API_HASH='test'),patch.object(preview,'connect',AsyncMock(return_value=client)),patch.object(media,'retrieve') as direct:
            await bot.handle(update,None)
            msg.reply_video.assert_awaited_once()
            direct.assert_not_called()
            client.assert_awaited_once()
        bot.recent.clear()

    async def test_generated_preview(self):
        import preview
        from telethon import types
        url='https://www.youtube.com/watch?v=1234567890a'
        doc=types.Document(1,2,b'',None,'video/mp4',4,1,[])
        page=types.WebPage(1,url,url,1,document=doc)
        msg=types.Message(62,types.PeerUser(54),out=True,media=types.MessageMediaWebPage(page))
        self.assertIsNone(preview.matching(msg,54,62,url))
        empty=types.Message(61,types.PeerUser(54),media=types.MessageMediaWebPage(types.WebPageEmpty(1,url=url)))
        page.url='https://youtu.be/1234567890a'
        client=AsyncMock(side_effect=[NS(messages=[empty]),NS(messages=[empty,msg])])
        async def save(document,file,file_size):
            Path(file).write_bytes(b'file')
        client.download_file=save
        status=NS(message_id=62,edit_text=AsyncMock())
        with tempfile.TemporaryDirectory() as tmp, patch.object(asyncio,'sleep',AsyncMock()):
            result=await preview.read(client,54,61,url,Path(tmp),status)
            self.assertEqual(result.read_bytes(),b'file')
            status.edit_text.assert_awaited_once()

    async def test_empty_no_menu(self):
        import preview
        from telethon import types
        url='https://www.youtube.com/watch?v=1234567890a'
        page=types.WebPageEmpty(1,url=url)
        m=types.Message(61,types.PeerUser(54),media=types.MessageMediaWebPage(page))
        client=AsyncMock(return_value=NS(messages=[m]))
        status=NS(message_id=62,edit_text=AsyncMock())
        with patch.object(asyncio,'sleep',AsyncMock()) as delay:
            self.assertIsNone(await preview.read(client,54,61,url,None,status))
            self.assertEqual(delay.await_count,3)
            status.edit_text.assert_awaited_once()
            self.assertEqual(status.edit_text.call_args.kwargs['link_preview_options'].url,'https://youtu.be/1234567890a')
        msg=NS(text=url,message_id=61,video=None,animation=None,audio=None,photo=None,voice=None,
               document=None,reply_text=AsyncMock(),reply_video=AsyncMock())
        up=NS(effective_chat=NS(type='private'),effective_message=msg,effective_user=NS(id=54),callback_query=None)
        bot.recent.clear()
        with patch.object(preview,'fetch',AsyncMock(return_value=None)),patch.object(media,'retrieve',side_effect=media.Notice('unavailable')):
            await bot.handle(up,None)
        self.assertEqual(msg.reply_text.call_args.args[0],'unavailable')
        self.assertFalse(any('reply_markup' in c.kwargs for c in msg.reply_text.call_args_list))

class Profile(unittest.IsolatedAsyncioTestCase):
    async def test_profile(self):
        import profile
        from telegram import InputProfilePhotoStatic
        self.assertLessEqual(len(profile.ABOUT),120);self.assertLessEqual(len(profile.DESCRIPTION),512)
        same=NS(id=1,get_my_short_description=AsyncMock(return_value=NS(short_description=profile.ABOUT)),
            get_my_description=AsyncMock(return_value=NS(description='old')),set_my_description=AsyncMock(),set_my_short_description=AsyncMock(),
            get_user_profile_photos=AsyncMock(return_value=NS(total_count=0)),set_my_profile_photo=AsyncMock())
        await profile.apply(same)
        same.set_my_short_description.assert_not_awaited();same.set_my_description.assert_awaited_once()
        self.assertIsInstance(same.set_my_profile_photo.call_args.args[0],InputProfilePhotoStatic)

class ScaleTrial(unittest.IsolatedAsyncioTestCase):
    async def test_scale(self):
        import httpx,os
        url='https://www.youtube.com/watch?v=NvIrbtocIU8'
        calls=[]
        def handler(req):
            calls.append(req.url.path)
            if req.url.host=='s3.fr-par.scw.cloud':
                self.assertNotIn('authorization',req.headers)
                return httpx.Response(200,content=b'mp4')
            self.assertEqual(req.url.host,'gate.apiscrape.net')
            self.assertIn('authorization',req.headers)
            return httpx.Response(200,json=[{'formats':[{'format_id':'18'}]},
                 {'task_id':'test1'},{'status':'complete'},
                 {'download_url':'https://s3.fr-par.scw.cloud/youtube-download/downloads/test1.mp4'}][len(calls)-1])
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,VIDEOSCALE_USER='demo',VIDEOSCALE_PASSWORD='demo'),patch.object(media,'probe',return_value=(2,[{'codec_type':'audio'},{'codec_type':'video'}])):
            self.assertTrue(media.trial_enabled(1,1,url))
            self.assertFalse(media.trial_enabled(2,1,url))
            self.assertFalse(media.trial_enabled(1,1,url+'&list=a'))
            result=await media.scale_video(Path(tmp),url,httpx.MockTransport(handler))
            self.assertEqual(result.read_bytes(),b'mp4')
            self.assertEqual(calls[:4],['/api/formats','/api/download','/api/status/test1','/api/download/test1'])
            calls.clear()
            with self.assertRaises(media.Notice):
                await media.scale_video(Path(tmp),url,httpx.MockTransport(lambda r:httpx.Response(200,json=[])))

if __name__=='__main__':unittest.main()
