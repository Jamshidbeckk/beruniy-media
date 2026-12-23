"""Free editing actions: vertical format, logo, joining, music, cover, round video, speed, stickers, QR."""
from pathlib import Path
import media
from media import Notice,ff,probe

ASSETS=Path(__file__).with_name('assets')
SAFE=['-protocol_whitelist','file,pipe','-format_whitelist','mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,ogg,mp3,wav,aac,flac,mpegts']
# The free server has little CPU, so new videos are encoded at 720p with a light preset.
X264=['-c:v','libx264','-preset','ultrafast','-crf',25,'-pix_fmt','yuv420p','-c:a','aac','-ar',44100,'-ac',2,'-b:a','128k','-movflags','+faststart']
def settings(src):
    """Encode settings; AAC sound is copied instead of being encoded again."""
    if any(t.get('codec_name')=='aac' for t in probe(src)[1] if t['codec_type']=='audio'):
        return X264[:X264.index('-c:a')]+['-c:a','copy','-movflags','+faststart']
    return X264
LIMITS={'reels':90,'logo':90,'music':180,'musiconly':180,'s05':45,'s15':90,'s20':90}
SPEED={'s05':0.5,'s15':1.5,'s20':2}
ACTIONS={'reels','logo','mute','music','musiconly','join','cover','round','sticker','qrmake',*SPEED}
JOIN_MAX=5
JOIN_TIME=90

def video_info(src,limit=None):
    dur,streams=probe(src)
    if not any(s['codec_type']=='video' for s in streams):raise Notice("Video topilmadi. Video fayl yuboring.")
    if limit and dur>limit:raise Notice(f"Bu amal {limit} soniyagacha videoga ishlaydi. Avval ✂️ Kesish tugmasidan foydalaning.")
    return dur,any(s['codec_type']=='audio' for s in streams)

def shape(src):
    """Picture size as people see it: a decoded frame already has the phone's rotation applied."""
    from PIL import Image
    with Image.open(ff(['-i',src,'-frames:v',1],src.parent/'shape.jpg')) as im:return im.size

def fit(side=720):
    return f"scale='if(gt(iw,ih),-2,trunc(min(iw,{side})/2)*2)':'if(gt(iw,ih),trunc(min(ih,{side})/2)*2,-2)',setsar=1"

def frame_blur(w,h):
    """Fit any picture into w x h on top of its own blurred copy."""
    sw,sh=w//10//2*2,h//10//2*2
    return (f"split[a][b];[a]scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh},boxblur=4:2,"
            f"scale={w}:{h}:flags=bilinear,setsar=1[bg];[b]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=fast_bilinear,setsar=1[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2")

def run(src,action,extra=None):
    out=src.parent/'Yukla.mp4'
    if action=='sticker':return sticker(src)
    if action=='cover':return cover(src,*extra)
    dur,sound=video_info(src,LIMITS.get(action))
    if action=='reels':
        return ff(['-i',src,'-filter_complex','[0:v:0]fps=25,'+frame_blur(720,1280)+'[v]','-map','[v]','-map','0:a:0?',*settings(src)],out)
    if action=='logo':
        w,h=shape(src)
        k=min(1,720/min(w,h));w,h=(int(v*k)//2*2 for v in (w,h))
        gap=int(min(w,h)*.045)
        mark=open_logo(extra or ASSETS/'logo.png')
        # wide logos may be longer, tall and square ones stay small
        z=min(min(w,h)*.32/mark.width,min(w,h)*.17/mark.height)
        lw,lh=max(2,round(mark.width*z)),max(2,round(mark.height*z))
        mark.resize((lw,lh)).save(src.parent/'mark.png')
        return ff(['-i',src,'-i',src.parent/'mark.png','-filter_complex',
                   f"[0:v:0]fps=25,scale={w}:{h}:flags=fast_bilinear,setsar=1[m];[m][1:v]overlay=W-w-{gap}:{gap}[v]",
                   '-map','[v]','-map','0:a:0?',*settings(src)],out)
    if action=='mute':
        if not sound:raise Notice("Bu videoda ovoz yo‘q.")
        try:return ff(['-i',src,'-map','0:v:0','-an','-c:v','copy','-movflags','+faststart'],out)
        except Notice:return ff(['-i',src,'-map','0:v:0','-an','-vf',fit(),*X264],out)
    if action in ('music','musiconly'):
        if not any(s['codec_type']=='audio' for s in probe(extra)[1]):raise Notice("Yuborilgan faylda ovoz topilmadi.")
        fade=f"afade=t=out:st={max(0,dur-1.5):.2f}:d=1.5"
        if action=='music' and sound:
            graph=f"[1:a:0]volume=0.35,{fade}[m];[0:a:0]apad[o];[o][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=disabled[a]"
        else:graph=f"[1:a:0]{fade},apad[a]"
        base=['-i',src,'-stream_loop','-1',*SAFE,'-i',extra,'-filter_complex',graph,'-map','0:v:0','-map','[a]','-t',f'{dur:.3f}']
        audio=['-c:a','aac','-ar',44100,'-ac',2,'-b:a','160k','-movflags','+faststart']
        codec=next(s for s in probe(src)[1] if s['codec_type']=='video')
        if codec.get('codec_name')=='h264' and codec.get('pix_fmt')=='yuv420p':
            return ff(base+['-c:v','copy',*audio],out)
        return ff(base+['-vf',fit(),*X264],out)
    if action in SPEED:
        k=SPEED[action]
        args=['-i',src,'-filter_complex',f"[0:v:0]setpts=PTS/{k},fps=30,{fit()}[v]"+(f";[0:a:0]atempo={k}[a]" if sound else ''),'-map','[v]']
        return ff(args+(['-map','[a]'] if sound else [])+X264,out)
    if action=='round':
        return ff(['-i',src,'-t',59,'-map','0:v:0','-map','0:a:0?','-vf',"crop='min(iw,ih)':'min(iw,ih)',scale=480:480:flags=fast_bilinear,setsar=1,fps=25",*settings(src)],out,12_000_000)
    raise Notice("Bu amal topilmadi.")

def open_logo(path):
    from PIL import Image,ImageOps
    try:
        with Image.open(path) as im:
            if im.width*im.height>25_000_000:raise Notice("Logo juda katta. Kichikroq rasm yuboring.")
            im=ImageOps.exif_transpose(im).convert('RGBA')
    except (OSError,ValueError,Image.DecompressionBombError):raise Notice("Bu rasm ochilmadi. PNG yoki JPG yuboring.")
    box=im.getchannel('A').getbbox()      # drop empty transparent edges
    if not box:raise Notice("Bu rasm butunlay shaffof. Boshqa logo yuboring.")
    im=im.crop(box);im.thumbnail((800,800))
    return im

def join(sources):
    if len(sources)<2:raise Notice("Kamida 2 ta video kerak.")
    info=[video_info(s) for s in sources]
    if sum(i[0] for i in info)>JOIN_TIME:raise Notice(f"Videolar jami {JOIN_TIME} soniyadan oshmasin.")
    folder=sources[0].parent
    w,h=shape(sources[0])   # the first clip decides the format of the result
    size=(720,1280) if h>w*1.15 else (1280,720) if w>h*1.15 else (720,720)
    parts=[]
    for n,(src,(dur,sound)) in enumerate(zip(sources,info)):
        silent=[] if sound else ['-f','lavfi','-i','anullsrc=r=44100:cl=stereo']
        parts.append(ff(['-i',src,*silent,'-filter_complex','[0:v:0]fps=30,'+frame_blur(*size)+'[v]','-map','[v]',
            '-map','0:a:0' if sound else '1:a:0','-af','aresample=async=1:first_pts=0,apad','-t',f'{dur:.3f}',
            *X264[:-2],'-video_track_timescale',30000],folder/f'part{n}.mp4'))
    listing=folder/'parts.txt'
    listing.write_text(''.join(f"file '{p.name}'\n" for p in parts))
    return ff(['-f','concat','-i',listing,'-map','0:v:0','-map','0:a:0','-c','copy','-movflags','+faststart'],folder/'Yukla.mp4',concat=True)

def sticker(src):
    from PIL import Image,ImageOps,UnidentifiedImageError
    try:
        with Image.open(src) as im:
            if im.width*im.height>16000000:raise Notice('Rasm juda katta.')
            if im.format=='GIF':raise UnidentifiedImageError()
            im=ImageOps.exif_transpose(im).convert('RGBA')
            k=512/max(im.size)
            im=im.resize((max(1,round(im.width*k)),max(1,round(im.height*k))),Image.LANCZOS)
            out=src.parent/'Yukla.webp'
            for quality in (90,70,50):
                im.save(out,'WEBP',quality=quality)
                if out.stat().st_size<=510_000:return out
            raise Notice("Bu rasmdan stiker chiqmadi. Soddaroq rasm yuboring.")
    except UnidentifiedImageError:pass
    video_info(src)
    out=src.parent/'Yukla.webm'
    scale="fps=24,scale='if(gte(iw,ih),512,-2)':'if(gte(iw,ih),-2,512)',setsar=1"
    for rate in (480,300,180):
        ff(['-i',src,'-t',2.9,'-map','0:v:0','-an','-vf',scale,'-c:v','libvpx-vp9','-pix_fmt','yuv420p','-deadline','realtime','-cpu-used',8,
            '-b:v',f'{rate}k','-maxrate',f'{rate}k','-bufsize',f'{rate}k'],out)
        if out.stat().st_size<=256_000:return out
    raise Notice("Bu videodan stiker chiqmadi. Qisqaroq va soddaroq parcha yuboring.")

def font(size):
    from PIL import ImageFont
    f=ImageFont.truetype(str(ASSETS/'Montserrat.ttf'),size)
    f.set_variation_by_axes([900])
    return f

def cover(src,start,title):
    from PIL import Image,ImageDraw,ImageFilter,ImageOps
    dur,_=video_info(src)
    if start>=dur:raise Notice("Bu soniya videodan tashqarida.")
    shot=ff(['-ss',start,'-i',src,'-frames:v',1,'-q:v',2],src.parent/'shot.jpg')
    W,H=1080,1920
    with Image.open(shot) as im:
        im=im.convert('RGB')
        if im.height>im.width*1.5:canvas=ImageOps.fit(im,(W,H))
        else:
            canvas=ImageOps.fit(im,(W//8,H//8)).filter(ImageFilter.GaussianBlur(5)).resize((W,H),Image.BICUBIC)
            front=ImageOps.contain(im,(W,H));canvas.paste(front,((W-front.width)//2,max(200,1030-front.height)))
    shade=Image.new('L',(1,H),0)
    for y in range(H):shade.putpixel((0,y),int(215*max(0,min(1,(y-H*.5)/(H*.28)))))
    canvas.paste((6,10,22),(0,0,W,H),shade.resize((W,H)))
    draw=ImageDraw.Draw(canvas)
    words=title.upper().split()
    for size in range(132,43,-8):
        f=font(size);lines=[]
        for word in words:
            if lines and draw.textlength(lines[-1]+' '+word,font=f)<=W-140:lines[-1]+=' '+word
            else:lines.append(word)
        if len(lines)<=4 and all(draw.textlength(l,font=f)<=W-140 for l in lines):break
    else:raise Notice("Sarlavha juda uzun. Qisqaroq yozing.")
    # Keep the title above the strip that Instagram covers with its own caption.
    step=int(size*1.12);y=1560-step*len(lines)
    draw.rectangle((70,y-46,250,y-32),fill=(242,200,80))
    for line in lines:
        draw.text((70,y),line,font=f,fill='white',stroke_width=max(2,size//24),stroke_fill=(6,10,22));y+=step
    out=src.parent/'Yukla-muqova.jpg'
    canvas.save(out,quality=92)
    return out

def make_qr(folder,text):
    import zxingcpp
    from PIL import Image,ImageOps
    if len(text.encode())>900:raise Notice("Matn juda uzun. 900 belgigacha yozing.")
    raw=zxingcpp.write_barcode_to_image(zxingcpp.create_barcode(text,zxingcpp.BarcodeFormat.QRCode),scale=4)
    im=Image.frombytes('L',(raw.shape[1],raw.shape[0]),bytes(raw))
    k=max(1,900//im.width)
    im=ImageOps.expand(im.resize((im.width*k,im.height*k),Image.NEAREST),60,255)
    out=folder/'Yukla-QR.png'
    im.save(out)
    return out
