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
            raise Notice(platform+' tasdiq so‘radi. Bot bu videoni havola orqali ololmadi. Boshqa ochiq havolani yuboring.')
        if result.returncode==6:
            raise Notice(platform+' so‘rovlar sonini vaqtincha chekladi. Keyinroq urinib ko‘ring.')
        if result.returncode==7:
            raise Notice(platform+' bu videoga kirishni cheklagan. Ochiq video havolasini yuboring.')
        if platform=='YouTube' and result.returncode==3:
            raise Notice('YouTube serverdan kirishni chekladi. Telegram orqali ham video olinmadi.')
        if result.returncode==4:
            raise Notice(platform+' yuklab olish uchun mos format bermadi. Boshqa ochiq video havolasini yuboring.')
    if result.returncode==2:
        raise Notice("Video 95 MB yoki 30 daqiqadan katta. Qisqaroq video havolasini yuboring.")
    if result.returncode==3:
        from fetch import social
        raise Notice((social(url)[0] or 'Sayt')+" kirishni chekladi. Boshqa ochiq havolani yuboring.")
    if result.returncode:
        raise Notice("Havoladan video olinmadi. Ochiq video havolasini yuboring. Ayrim saytlar kirishni cheklaydi.")
    src=folder/'source.media'
    audio=folder/'audio.media'
    if audio.exists():
        return join(src,audio)
    return src

def photos(folder,url):
    """Pictures of a public Instagram post; an empty list when there are none or the site refuses."""
    env={'PATH':os.defpath,'PYTHONIOENCODING':'utf-8','HOME':str(folder)}
    if os.environ.get("PYTHONPATH"):
        env['PYTHONPATH']=os.pathsep.join(str(Path(p).absolute()) for p in os.environ["PYTHONPATH"].split(os.pathsep))
    try:
        result=subprocess.run([sys.executable,str(Path(__file__).with_name('fetch.py').absolute())],
            cwd=folder,env=env,input=json.dumps([url,'photos']).encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=70)
    except subprocess.TimeoutExpired:return []
    from PIL import Image
    out=[]
    for n in range(10):
        src=folder/f'photo{n}.media'
        if not src.is_file():continue
        try:
            with Image.open(src) as im:
                if im.width*im.height>30_000_000:continue
                im.convert('RGB').save(folder/f'photo{n}.jpg',quality=95)
            out.append(folder/f'photo{n}.jpg')
        except (OSError,ValueError,Image.DecompressionBombError):pass
    print('Instagram photos',len(out),'status',result.returncode,flush=True)
    return out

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
def ff(args,out,cap=CAP):
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-filter_threads','1','-threads','2','-protocol_whitelist','file,pipe','-format_whitelist',FORMATS]
    r=subprocess.run(cmd+list(map(str,args))+['-threads','2','-fs',str(cap+500000),str(out)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=900)
    if r.returncode or not out.exists() or not out.stat().st_size:raise Notice("Videoni tayyorlab bo‘lmadi. Boshqa havolani yuboring.")
    if out.stat().st_size>cap:raise Notice("Video juda katta. Qisqaroq video havolasini yuboring.")
    return out

def convert(src,quality='720'):
    """An MP4 that Telegram can play, without a new encode when the source already fits."""
    _,streams=probe(src)
    video=next((s for s in streams if s['codec_type']=='video'),None)
    if not video:raise Notice("Bu havolada video topilmadi.")
    out=src.parent/'Yukla.mp4';side=int(quality)
    if src.stat().st_size<=CAP:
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
    return ff(['-i',src,'-map','0:v:0','-map','0:a:0?','-vf',vf,'-c:v','libx264','-crf',24,'-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart'],out)

def trial_enabled(uid,owner,url):
    import re
    return bool(owner and uid==owner and os.getenv('VIDEOSCALE_USER') and
                os.getenv('VIDEOSCALE_PASSWORD') and
                re.fullmatch(r'https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}',url))

async def scale_video(folder,url,transport=None):
    """Free trial: only the combined YouTube MP4 stream, never a paid upgrade."""
    import httpx,asyncio,re
    from fetch import LIMIT
    from urllib.parse import urlsplit
    if not re.fullmatch(r'https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}',url):
        raise ValueError()
    auth=(os.environ['VIDEOSCALE_USER'],os.environ['VIDEOSCALE_PASSWORD'])
    base='https://gate.apiscrape.net:16262/api/'
    def field(data,*names):
        if not isinstance(data,dict):return None
        fields={str(k).lower():v for k,v in data.items()}
        for name in names:
            if fields.get(name)!=None:return fields[name]
        for key in ('data','result','task'):
            if isinstance(fields.get(key),dict):
                v=field(fields[key],*names)
                if v is not None:return v
    async with httpx.AsyncClient(timeout=40,trust_env=False,transport=transport) as client:
        async def api(method,path,**kw):
            resp=await client.request(method,base+path,auth=auth,**kw)
            print('VideoScale',path.split('/')[0],resp.status_code,flush=True)
            resp.raise_for_status()
            return resp.json()
        formats=await api('GET','formats',params={'video_url':url})
        rows=formats if isinstance(formats,list) else field(formats,'formats','video_formats','data')
        if isinstance(rows,dict):rows=rows.get('formats',list(rows.values()))
        if not any(str(field(row,'format_id','id'))=='18' for row in rows or []):
            raise Notice('VideoScale bu video uchun ovozli 360p MP4 topmadi.')
        task=await api('POST','download',json={'url':url,'format_id':'18'})
        tid=str(field(task,'task_id','id','taskid') or '')
        if not re.fullmatch('[a-zA-Z0-9_-]{1,128}',tid):raise ValueError()
        for _ in range(40):
            state=await api('GET','status/'+tid)
            s=str(field(state,'status','state','task_status')).lower()
            if s in ('completed','complete','success','finished','done','ready'):break
            if s in ('failed','failure','error','cancelled','none'):raise ValueError()
            await asyncio.sleep(3)
        else:raise TimeoutError()
        data=await api('GET','download/'+tid)
        link=data if isinstance(data,str) else field(data,'download_url','url','download_link','link','file_url')
        u=urlsplit(link or '')
        if u.scheme!='https' or u.netloc!='s3.fr-par.scw.cloud' or not u.path.startswith('/youtube-download/downloads/'):
            raise ValueError()
        dst=folder/'videoscale.mp4'
        async with client.stream('GET',link) as response:
            response.raise_for_status()
            size=int(response.headers.get('content-length','0'))
            with dst.open('wb') as f:
                async for chunk in response.aiter_bytes(65536):
                    if max(size,f.tell()+len(chunk))>LIMIT:
                        raise Notice('Video 95 MB dan katta.')
                    f.write(chunk)
            if size and dst.stat().st_size!=size:raise ValueError()
    _,streams=await asyncio.to_thread(probe,dst)
    if not {'audio','video'}.issubset({s['codec_type'] for s in streams}):raise ValueError()
    print('VideoScale MP4 verified',flush=True)
    return dst
