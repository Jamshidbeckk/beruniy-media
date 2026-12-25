import unittest,asyncio,subprocess,shutil,tempfile
from unittest.mock import AsyncMock,patch
from types import SimpleNamespace as NS
from pathlib import Path
import bot,media,fetch
class Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        bot.allowed.clear();bot.pending.clear();bot.items.clear()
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
    def test_actions(self):
        for a in ['mp3','cut','gif','frame','small','360','speech']:
            file=media.convert(self.src,a,0,1)
            self.assertGreater(file.stat().st_size,100)
        with self.assertRaises(media.Notice):media.convert(self.src,'gif',1,15)
    def test_safety(self):
        self.assertTrue(fetch.valid('https://example.org/film.mp4'))
        for u in ['file:///x','http://user:pass@example.com','https://foo:9000/']:
            self.assertFalse(fetch.valid(u))
        for ip in ['127.0.0.1','::1','169.254.169.254','10.0.0.1','::ffff:192.168.1.1']:
            self.assertFalse(fetch.public(ip))
        self.assertEqual(bot.parse_time('cut','1 2'),(1,2))
        with self.assertRaises(media.Notice):bot.parse_time('gif','0 16')
    def test_qr(self):
        import zxingcpp
        from PIL import Image
        file=self.p/'x.png'
        img=zxingcpp.write_barcode_to_image(zxingcpp.create_barcode('Yukla',zxingcpp.BarcodeFormat.QRCode),scale=5)
        Image.frombytes('L',(img.shape[1],img.shape[0]),bytes(img)).save(file)
        self.assertEqual(media.readqr(file),'Yukla')
    async def test_chat(self):
        async def download(custom_path,**kw):shutil.copyfile(self.src,custom_path)
        ctx=NS(bot=NS(get_file=AsyncMock(return_value=NS(file_size=1000,download_to_drive=download))))
        m=NS(text='/start',video=None,animation=None,document=None,photo=None,audio=None,voice=None,reply_text=AsyncMock(),reply_video=AsyncMock())
        up=NS(effective_chat=NS(type='private'),effective_message=m,effective_user=NS(id=34),callback_query=None)
        await bot.handle(up,ctx)
        m.text=None;m.video=NS(file_size=1000,file_id='fake')
        await bot.handle(up,ctx)
        ident=bot.items[34][1]
        up.callback_query=NS(answer=AsyncMock(),data=ident+':cut')
        await bot.handle(up,ctx)
        m.video=None;m.text='1 1';up.callback_query=None
        await bot.handle(up,ctx)
        m.reply_video.assert_awaited_once()
        self.assertFalse(m.reply_video.call_args.args[0].exists())
        self.assertFalse(bot.active)
        m.text='https://example.com/video.mp4'
        await bot.handle(up,ctx)
        self.assertEqual(bot.items[34][2],'url')
        up.callback_query=NS(answer=AsyncMock(),data=ident+':mp3')
        await bot.handle(up,ctx)
        self.assertIn("eskirdi",m.reply_text.call_args.args[0])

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
        item=(0,'abc','url','https://www.instagram.com/reel/Example/')
        msg=NS(reply_text=AsyncMock(),reply_video=AsyncMock(return_value=NS(video=NS(file_id="saved"))))
        with patch.object(media,'retrieve',return_value=Path('test.mp4')) as get, patch.object(media,'convert',return_value=Path('test.mp4')):
            await bot.process(None,msg,10,item,'720')
            await bot.process(None,msg,10,item,'720')
            get.assert_called_once()
            self.assertEqual(msg.reply_video.call_args.args[0],"saved")
            self.assertNotIn(bot.cache_key(11,item,'720'),bot.recent)
            self.assertNotIn(bot.cache_key(10,item,'360'),bot.recent)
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
        bot.items.clear()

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

class Studio(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        bot.allowed.clear();bot.pending.clear();bot.items.clear();bot.active.clear()
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.p=Path(temp.name)
        self.src=self.p/'v.mp4';self.song=self.p/'m.mp3'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=480x320:duration=2:rate=25','-f','lavfi','-i','sine=duration=2','-vcodec','libx264','-pix_fmt','yuv420p','-acodec','aac',str(self.src)],check=True)
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','sine=440:duration=1',str(self.song)],check=True)
        async def get(file_id):
            async def save(custom_path,**kw):shutil.copyfile(self.song if file_id=='song' else self.src,custom_path)
            return NS(file_size=1000,download_to_drive=save)
        self.ctx=NS(bot=NS(get_file=get))
        self.sent=[]
        async def take(path,**kw):
            self.sent.append((path.suffix,None if path.suffix in ('.jpg','.png','.webp') else media.probe(path)))
            return NS(video=None)
        self.m=NS(text=None,video=None,animation=None,document=None,photo=None,audio=None,voice=None,reply_text=AsyncMock(),
            **{k:AsyncMock(side_effect=take) for k in ('reply_video','reply_document','reply_photo','reply_sticker','reply_video_note','reply_audio')})
        self.up=NS(effective_chat=NS(type='private'),effective_message=self.m,effective_user=NS(id=7),callback_query=None)
    async def send(self,**kw):
        self.up.callback_query=None
        for k in ('text','video','audio'):setattr(self.m,k,kw.get(k))
        await bot.handle(self.up,self.ctx)
    async def press(self,action):
        self.up.callback_query=NS(answer=AsyncMock(),data=bot.items[7][1]+':'+action)
        await bot.handle(self.up,self.ctx)
    async def test_buttons(self):
        await self.send(video=NS(file_size=1000,file_id='clip'))
        for action in ('reels','mute','round','sticker','s05','s15','s20'):
            before=len(self.sent);await self.press(action)
            self.assertEqual(len(self.sent),before+1,(action,self.m.reply_text.call_args))
        self.m.reply_video_note.assert_awaited_once();self.m.reply_sticker.assert_awaited_once()
        await self.press('speed');self.assertIn('reply_markup',self.m.reply_text.call_args.kwargs)
        self.assertFalse(bot.active)
    async def test_music(self):
        await self.send(video=NS(file_size=1000,file_id='clip'));await self.press('music')
        await self.send(text='salom');self.assertIn('MP3',self.m.reply_text.call_args.args[0])
        await self.send(audio=NS(file_size=1000,file_id='song'))
        self.assertEqual([s['codec_type'] for s in self.sent[-1][1][1]],['video','audio'])
        self.assertAlmostEqual(self.sent[-1][1][0],2,delta=.2)
    async def test_join(self):
        await self.send(video=NS(file_size=1000,file_id='clip'));await self.press('join')
        await self.press('joindone');self.assertFalse(self.sent)
        for _ in range(2):await self.send(video=NS(file_size=1000,file_id='clip'))
        await self.press('joindone')
        self.assertAlmostEqual(self.sent[-1][1][0],6,delta=.3)
        self.assertNotIn(7,bot.pending)
    async def test_cover(self):
        await self.send(video=NS(file_size=1000,file_id='clip'));await self.press('cover')
        await self.send(text='sarlavha');self.assertFalse(self.sent)
        await self.send(text='1 Chiroq o‘chdi!');self.assertEqual(self.sent[-1][0],'.jpg')
    async def test_qr(self):
        import studio
        out=studio.make_qr(self.p,'https://instagram.com/beruniyfcc')
        self.assertEqual(media.readqr(out),'https://instagram.com/beruniyfcc')
        await self.send(text='/qr salom');self.assertEqual(self.sent[-1][0],'.png')
    async def test_texts(self):
        from html.parser import HTMLParser
        await self.send(text='/start')
        self.assertEqual(self.m.reply_text.call_args.kwargs['parse_mode'],'HTML')
        self.up.callback_query=NS(answer=AsyncMock(),data='help')
        await bot.handle(self.up,self.ctx)
        self.assertEqual(self.m.reply_text.call_args.args[0],bot.HELP)
        for text in (bot.WELCOME,bot.HELP):
            stack=[]
            class Check(HTMLParser):
                def handle_starttag(self,tag,attrs):stack.append(tag)
                def handle_endtag(self,tag):assert stack.pop()==tag
            Check().feed(text);self.assertFalse(stack);self.assertLess(len(text),4096)
    async def test_instagram_is_sent_at_once(self):
        bot.recent.clear()
        async def video(path,**kw):
            self.sent.append((getattr(path,'suffix',path),kw));return NS(video=NS(file_id='tg',file_size=1000))
        self.m.reply_video=AsyncMock(side_effect=video);self.m.message_id=5;self.m.edit_reply_markup=AsyncMock()
        def fetch_it(folder,url,quality):
            return Path(shutil.copyfile(self.src,folder/'source.media'))
        with patch.object(media,'retrieve',side_effect=fetch_it) as get:
            await self.send(text='https://www.instagram.com/reel/Abc123/?igsh=1')
            self.assertEqual(len(self.sent),1);self.assertIn('@',self.sent[0][1]['caption'])
            self.assertIsNotNone(self.sent[0][1]['reply_markup'])
            await self.press('more');self.m.edit_reply_markup.assert_awaited_once()
            self.sent.clear();await self.press('mute')
            self.assertEqual(len(self.sent),1);get.assert_called_once()     # the saved copy was used
        bot.recent.clear()
    async def test_own_logo(self):
        import store
        from PIL import Image
        png=self.p/'l.png';im=Image.new('RGBA',(300,100),(0,0,0,0));im.paste((255,0,0,255),(50,20,250,80));im.save(png)
        old=self.ctx.bot.get_file
        async def get(file_id):
            if file_id!='mark':return await old(file_id)
            async def save(custom_path,**kw):shutil.copyfile(png,custom_path)
            return NS(file_size=1000,download_to_drive=save)
        self.ctx.bot.get_file=get
        with patch.object(store,'data',store.empty()):
            await self.send(video=NS(file_size=1000,file_id='clip'));await self.press('logo')
            self.assertFalse(self.sent)
            self.m.document=NS(file_size=1000,file_id='mark',mime_type='image/png',file_name='l.png')
            await self.send();self.assertEqual(len(self.sent),1);self.assertEqual(store.logo(7),'mark')
            self.m.document=None
            await self.press('logo');self.assertEqual(len(self.sent),2)
            self.assertNotIn(7,bot.logo_wait)
    async def test_statistics(self):
        import store,json
        with patch.object(store,'data',store.empty()),patch.object(store,'owner',7),patch.object(store,'ready',False),patch.object(store,'message_id',None):
            await self.send(video=NS(file_size=1000,file_id='clip'));await self.press('mute')
            await self.send(text='/stat');text=self.m.reply_text.call_args.args[0]
            self.assertIn('Odamlar: <b>1</b>',text);self.assertNotIn('"7"',json.dumps(store.data))
            saved=json.dumps({**store.empty(),'users':{'a':'2026-01-01'},'done':{'mute':4}}).encode()
            tg=NS(id=1,get_chat=AsyncMock(return_value=NS(pinned_message=NS(message_id=9,from_user=NS(id=1),document=NS(file_name=store.NAME,file_id='f')))),
                get_file=AsyncMock(return_value=NS(download_as_bytearray=AsyncMock(return_value=bytearray(saved)))))
            await store.load(tg)
            self.assertEqual(store.data['done']['mute'],5);self.assertEqual(len(store.data['users']),2);self.assertEqual(store.message_id,9)
        await self.send(text='/stat');self.assertIn('Yukla',self.m.reply_text.call_args.args[0])
    def test_labels(self):
        for rows in bot.ROWS.values():
            for row in rows:
                for key in row:self.assertIn(key,bot.LABELS)


class More(Studio):
    """Text, filters, turning, voice, subtitles, pictures and the match poster."""
    def setUp(self):
        super().setUp();bot.albums.clear()
        from PIL import Image
        self.pic=self.p/'p.jpg';Image.new('RGB',(640,480),(40,120,200)).save(self.pic)
        self.srt=self.p/'s.srt';self.srt.write_text('1\n00:00:00,200 --> 00:00:01,000\n<i>Gʻalaba</i> 🎉\n\n2\n00:00:01,200 --> 00:00:09,000\nIkkinchi',encoding='utf-8')
        old=self.ctx.bot.get_file
        async def get(file_id):
            path={'pic':self.pic,'srt':self.srt}.get(file_id)
            if not path:return await old(file_id)
            async def save(custom_path,**kw):shutil.copyfile(path,custom_path)
            return NS(file_size=1000,download_to_drive=save)
        self.ctx.bot.get_file=get
        async def take(path,**kw):
            size=None
            if path.suffix=='.jpg':
                with Image.open(path) as im:size=im.size
            self.sent.append((path.suffix,size or media.probe(path)));return NS(video=None)
        for k in ('reply_video','reply_document','reply_audio'):setattr(self.m,k,AsyncMock(side_effect=take))
        self.m.edit_reply_markup=AsyncMock()
    async def picture(self,group=None):
        self.m.photo=[NS(file_size=1000,file_id='pic')];self.m.media_group_id=group
        await self.send();self.m.photo=None;self.m.media_group_id=None
    async def test_video_effects(self):
        import studio
        await self.send(video=NS(file_size=1000,file_id='clip'))
        for action in ('cine','retro','right','mirror','back','clean','deep','high','echo'):
            before=len(self.sent);await self.press(action)
            self.assertEqual(len(self.sent),before+1,(action,self.m.reply_text.call_args))
            dur,tracks=self.sent[-1][1]
            self.assertAlmostEqual(dur,2,delta=.25,msg=action)
            self.assertEqual({t['codec_type'] for t in tracks},{'video','audio'})
            if action=='right':self.assertGreater(tracks[0]['height'],tracks[0]['width'])
        for action in ('look','turn','voice','text'):
            await self.press(action);self.assertIn('reply_markup',self.m.reply_text.call_args.kwargs)
    async def test_text_and_subtitles(self):
        import photo
        await self.send(video=NS(file_size=1000,file_id='clip'));await self.press('tbot')
        await self.send(text='🎉');self.assertFalse(self.sent)
        await self.send(text='Oʻyin boshlandi! 🎉');self.assertEqual(self.sent[-1][0],'.mp4')
        await self.press('burn')
        self.m.document=NS(file_size=100,file_id='srt',mime_type='application/x-subrip',file_name='A.SRT')
        await self.send();self.m.document=None
        self.assertEqual(len(self.sent),2);self.assertAlmostEqual(self.sent[-1][1][0],2,delta=.25)
        self.assertEqual([c[2] for c in photo.read_srt(self.srt,2)],['G‘alaba','Ikkinchi'])
    async def test_audio_effect(self):
        await self.send(audio=NS(file_size=1000,file_id='song'));await self.press('loud')
        self.assertEqual(self.sent[-1][0],'.mp3')
    async def test_photo_actions(self):
        await self.picture()
        for action,size in (('p11',(1080,1080)),('p45',(1080,1350)),('p916',(1080,1920))):
            await self.press(action);self.assertEqual(self.sent[-1],('.jpg',size))
        await self.press('ttop');await self.send(text='Salom');self.assertEqual(len(self.sent),4)
        await self.press('collage');await self.press('collagedone');self.assertEqual(len(self.sent),4)
        await self.picture();await self.press('collagedone');self.assertEqual(self.sent[-1],('.jpg',(1080,1350)))
    async def test_album(self):
        for _ in range(3):await self.picture('g1')
        self.assertEqual(self.m.reply_text.await_count,1)
        await self.press('collage');self.assertEqual(len(self.sent),1)
        await self.press('slides');await self.send(audio=NS(file_size=1000,file_id='song'))
        self.assertEqual(self.sent[-1][0],'.mp4');self.assertAlmostEqual(self.sent[-1][1][0],9,delta=.2)
        self.assertEqual({t['codec_type'] for t in self.sent[-1][1][1]},{'video','audio'})
        await self.press('slides');await self.press('slidesdone');self.assertEqual(len(self.sent),3)
    async def test_poster(self):
        await self.send(text='/hisob');await self.send(text='3:1');self.assertFalse(self.sent)
        await self.send(text='Beruniy FC 3:1 Paxtakor\nKarimov 12, Aliyev 45\n-\nSuperliga')
        self.assertEqual(self.sent[-1],('.jpg',(1080,1350)))
        await self.send(text='/hisob Beruniy 0-0 Nasaf');self.assertEqual(len(self.sent),2)
        await self.picture();await self.press('poster');await self.send(text='A 1:0 B');self.assertEqual(len(self.sent),3)
    async def test_instagram_photos(self):
        post={'carousel_media':[{'image_versions2':{'candidates':[{'url':'s','width':1,'height':1},{'url':'b','width':9,'height':9}]}},{'media_type':2,'image_versions2':{'candidates':[{'url':'v'}]}}]}
        self.assertEqual(fetch.pictures(post),['b'])
        self.assertEqual(fetch.embedded('<div data-media-type="GraphImage"><img class="EmbeddedMediaImage" src="https://a.fbcdn.net/x?a=1&amp;b=2">'),['https://a.fbcdn.net/x?a=1&b=2'])
        self.assertEqual(fetch.embedded('<div data-media-type="GraphVideo"><img class="EmbeddedMediaImage" src="x">'),[])
        self.assertTrue(fetch.picture_host('https://scontent.cdninstagram.com/a.jpg'))
        self.assertFalse(fetch.picture_host('https://cdninstagram.com.example.org/a.jpg'))
        self.m.reply_media_group=AsyncMock();self.m.message_id=5
        with patch.object(media,'photos',return_value=[self.pic,self.pic]),patch.object(media,'retrieve') as get:
            await self.send(text='https://www.instagram.com/p/Abc123/')
            get.assert_not_called();self.assertEqual(len(self.m.reply_media_group.call_args.args[0]),2)
for name in [n for n in dir(Studio) if n.startswith('test_')]:setattr(More,name,None)     # run the inherited tests once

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
