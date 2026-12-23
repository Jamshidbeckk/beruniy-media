import os,sys,subprocess,json,math
from pathlib import Path

CAP=49_000_000
class Notice(Exception): pass

def retrieve(folder,url,quality):
    env={'PATH':os.defpath,'PYTHONIOENCODING':'utf-8','HOME':str(folder)}
    if os.environ.get("PYTHONPATH"):
        env['PYTHONPATH']=os.pathsep.join(str(Path(p).absolute()) for p in os.environ["PYTHONPATH"].split(os.pathsep))
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('fetch.py').absolute())],
        cwd=folder,env=env,input=json.dumps([url,quality]).encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=140)
    if result.returncode:
        from fetch import social
        platform=social(url)[0] or 'Sayt'
        print('Download failed',platform,'status',result.returncode,flush=True)
        if result.returncode==5:
            raise Notice(platform+' tasdiq so‘radi. Bot bu videoni havola orqali ololmadi. Boshqa ochiq havolani yoki videofaylni yuboring.')
        if result.returncode==6:
            raise Notice(platform+' so‘rovlar sonini vaqtincha chekladi. Keyinroq urinib ko‘ring.')
        if result.returncode==7:
            raise Notice(platform+' bu videoga kirishni cheklagan. Ochiq video havolasini yuboring.')
        if platform=='YouTube' and result.returncode==3:
            raise Notice('YouTube serverdan kirishni chekladi. Telegram orqali ham video olinmadi.')
        if result.returncode==4:
            raise Notice(platform+' yuklab olish uchun mos format bermadi. Boshqa ochiq video havolasini yuboring.')
    if result.returncode==2:
        raise Notice("Video 95 MB yoki 30 daqiqadan katta. Qisqaroq video yoki pastroq sifatni tanlang.")
    if result.returncode==3:
        from fetch import social
        raise Notice((social(url)[0] or 'Sayt')+" kirishni chekladi. Ochiq havola yoki 20 MB gacha fayl yuboring.")
    if result.returncode:
        raise Notice("Havoladan video olinmadi. Ochiq video havolasini yoki videoning o‘zini yuboring. Ayrim saytlar kirishni cheklaydi.")
    src=folder/'source.media'
    audio=folder/'audio.media'
    if audio.exists():
        return join(src,audio)
    return src

def join(src,audio):
    probe(src)
    probe(audio)
    return ff(['-i',src,'-protocol_whitelist','file,pipe','-format_whitelist',
               'mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,ogg,aac,mp3,mpegts',
               '-i',audio,'-map','0:v:0','-map','1:a:0','-c','copy'],src.parent/'joined.mkv',96000000)

def probe(src):
    p=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-format_whitelist','mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpegts,flv,ogg,mp3,wav,aac,mpeg,asf,flac,gif','-show_entries','stream=codec_type,codec_name,width,height,pix_fmt:format=duration','-of','json',str(src)],capture_output=True,timeout=18)
    if p.returncode: raise Notice("Bu media formatini o‘qib bo‘lmadi.")
    info=json.loads(p.stdout)
    dur=float(info.get('format',{}).get('duration',0))
    if not math.isfinite(dur) or not 0<dur<=1800:raise Notice("Davomiylik 30 daqiqadan oshmasin.")
    streams=info.get('streams',[])
    if any(s.get('width',0)*s.get('height',0)>9000000 for s in streams):raise Notice("Video o‘lchami juda katta.")
    return dur,streams

FORMATS='mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpegts,flv,ogg,mp3,wav,aac,mpeg,asf,flac,gif'
def ff(args,out,cap=CAP,concat=False):
    # concat is only used with a list of parts that the bot itself made.
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-filter_threads','1','-threads','2','-protocol_whitelist','file,pipe','-format_whitelist',FORMATS+(',concat' if concat else '')]
    r=subprocess.run(cmd+list(map(str,args))+['-threads','2','-fs',str(cap+500000),str(out)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=900)
    if r.returncode or not out.exists() or not out.stat().st_size:raise Notice("Faylni tayyorlab bo‘lmadi. Vaqt va formatni tekshiring.")
    if out.stat().st_size>cap:raise Notice("Natija katta. Qisqaroq parcha yoki pastroq sifatni tanlang.")
    return out

def convert(src,action,start=0,length=0):
    dur,streams=probe(src)
    if start<0 or start>=dur: raise Notice("Boshlanish vaqti videodan tashqarida.")
    if action in ('cut','gif') and (length<1 or length>(15 if action=='gif' else 300) or start+length>dur+.15):
        raise Notice("Parcha videodan oshmasin. GIF 1–15, kesish 1–300 soniya.")
    if action in ('mp3','speech'):
        if not any(s['codec_type']=='audio' for s in streams): raise Notice("Ovoz yo‘li topilmadi.")
        if action=='speech' and dur>180:raise Notice("AI uchun maksimal vaqt 3 daqiqa.")
        return ff(['-i',src,'-vn','-ac',1 if action=='speech' else 2,'-c:a','libmp3lame','-b:a','64k' if action=='speech' else '160k'],src.parent/'Yukla.mp3')
    if not any(s['codec_type']=='video' for s in streams):raise Notice("Video topilmadi. MP3 ni tanlang.")
    args=['-ss',start,'-i',src]
    if action=='frame':return ff(args+['-frames:v',1,'-q:v',2],src.parent/'Yukla.jpg')
    if action=='gif':return ff(args+['-t',length,'-vf','fps=10,scale=420:-2','-loop','0'],src.parent/'Yukla.gif')
    if action=='cut':args+=['-t',length]
    out=src.parent/'Yukla.mp4'
    side={'360':360,'720':720,'1080':1080,'small':480}.get(action,1080)
    if action in ('360','720','1080') and src.stat().st_size<=CAP:
        video=next(s for s in streams if s['codec_type']=='video')
        audio=next((s for s in streams if s['codec_type']=='audio'),None)
        if (video.get('codec_name')=='h264' and video.get('pix_fmt')=='yuv420p'
                and 0<min(video.get('width',0),video.get('height',0))<=side):
            # Preserve compatible video packets, rebuild only the MP4 container.
            codec=['-c:a','copy'] if not audio or audio.get('codec_name')=='aac' else ['-c:a','aac','-b:a','128k']
            try:
                return ff(['-i',src,'-map','0:v:0','-map','0:a:0?','-map_metadata','-1',
                           '-c:v','copy',*codec,'-movflags','+faststart'],out)
            except Notice:
                pass
    vf=f"scale='if(gt(iw,ih),-2,trunc(min(iw,{side})/2)*2)':'if(gt(iw,ih),trunc(min(ih,{side})/2)*2,-2)',setsar=1"
    if action=='small':vf+=',fps=24'
    for crf in ([30,36] if action=='small' else [24]):
        ff(args+['-map','0:v:0','-map','0:a:0?','-vf',vf,'-c:v','libx264','-crf',crf,'-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','80k' if action=='small' else '128k','-movflags','+faststart'],out)
        if action!='small' or out.stat().st_size<src.stat().st_size:return out
    raise Notice("Asl fayl allaqachon ixcham. Kattaroq nusxa yuborilmadi.")

def readqr(src):
    import zxingcpp
    from PIL import Image
    with Image.open(src) as im:
        if im.width*im.height>16000000:raise Notice('Rasm juda katta.')
        value=zxingcpp.read_barcode(im.convert('RGB'),formats=zxingcpp.BarcodeFormat.QRCode)
        if not value:raise Notice("QR-kod topilmadi. Tiniqroq surat yuboring.")
        return value.text[:3500]
