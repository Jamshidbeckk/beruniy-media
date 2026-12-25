"""Pictures: text, logo, Instagram sizes, collage, slideshow, match poster, and the text layers used on videos."""
import re,unicodedata
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import media,studio
from media import Notice,ff

SIZES={'p11':(1080,1080),'p45':(1080,1350),'p916':(1080,1920)}
PLACES={'ttop':.16,'tmid':.5,'tbot':.80}     # centre of the text; stays clear of the Instagram buttons
ACTIONS={'logo','slides','collage','poster',*SIZES,*PLACES}
SLIDES_MAX=10
COLLAGE_MAX=4
TEXT_MAX=120
GOLD=(242,200,80);NIGHT=(6,10,22)

def load(path):
    try:
        with Image.open(path) as im:
            if im.width*im.height>30_000_000:raise Notice("Rasm juda katta. Kichikroq rasm yuboring.")
            im.draft('RGB',(2160,2160))      # big JPEGs are decoded smaller to save memory
            im=ImageOps.exif_transpose(im).convert('RGBA')
    except (OSError,ValueError,Image.DecompressionBombError):raise Notice("Bu rasm ochilmadi. PNG yoki JPG yuboring.") from None
    im.thumbnail((2160,2160),Image.LANCZOS)
    flat=Image.new('RGB',im.size,'white');flat.paste(im,mask=im.getchannel('A'))
    return flat
def save(im,folder,name='Yukla.jpg'):
    out=folder/name;im.save(out,quality=93);return out

def clean(text):
    """The font has no emoji: drop them instead of drawing empty boxes."""
    text=text.replace('ʻ','‘').replace('ʼ','’')
    text=''.join(c for c in text if c in '\n' or unicodedata.category(c) not in ('So','Sk','Cs','Co','Cn','Cf','Cc','Me','Mn'))
    text='\n'.join(' '.join(line.split()) for line in text.splitlines()).strip()
    if not text:raise Notice("Matnni harflar bilan yozing. Emoji yozuvga tushmaydi.")
    return text
def wrap(text,width,big,small,most=4):
    """Largest font size at which the text fits into the width and the number of lines."""
    probe=ImageDraw.Draw(Image.new('L',(1,1)))
    step=max(1,(big-small)//12)
    for size in range(big,small-1,-step):
        f=studio.font(size);lines=[]
        for part in text.split('\n'):
            line=''
            for word in part.split():
                test=(line+' '+word).strip()
                if line and probe.textlength(test,font=f)>width:lines.append(line);line=word
                else:line=test
            lines.append(line)
        if len(lines)<=most and all(probe.textlength(l,font=f)<=width for l in lines):return f,size,lines
    raise Notice("Matn juda uzun. Qisqaroq yozing.")
def layer(w,h,text,place=.8,scale=1.0,most=4):
    """Transparent picture with outlined text, as large as the frame."""
    side=min(w,h)
    f,size,lines=wrap(clean(text),w*.86,max(14,int(side*.085*scale)),max(10,int(side*.035)),most)
    im=Image.new('RGBA',(w,h),(0,0,0,0));draw=ImageDraw.Draw(im)
    step=int(size*1.22);y=int(h*place-step*len(lines)/2)
    y=max(int(h*.03),min(y,int(h*.97)-step*len(lines)))
    for line in lines:
        draw.text((w/2,y+step/2),line,font=f,fill='white',anchor='mm',stroke_width=max(2,size//11),stroke_fill=(6,10,22,235));y+=step
    return im

def fill(im,w,h):
    """The whole picture in the middle, its own blurred copy behind it."""
    if abs(im.width/im.height-w/h)<.02:return ImageOps.fit(im,(w,h),Image.LANCZOS)
    back=ImageOps.fit(im,(w//8,h//8)).filter(ImageFilter.GaussianBlur(5)).resize((w,h),Image.BICUBIC)
    back=Image.blend(back,Image.new('RGB',(w,h),NIGHT),.22)
    front=ImageOps.contain(im,(w,h),Image.LANCZOS)
    back.paste(front,((w-front.width)//2,(h-front.height)//2))
    return back
def stamp_logo(im,logo):
    w,h=im.size;mark=studio.open_logo(logo);side=min(w,h);gap=int(side*.045)
    z=min(side*.32/mark.width,side*.17/mark.height)
    mark=mark.resize((max(2,round(mark.width*z)),max(2,round(mark.height*z))),Image.LANCZOS)
    im.paste(mark,(w-mark.width-gap,gap),mark)
    return im
def collage(paths):
    if len(paths)<2:raise Notice("Kamida 2 ta rasm kerak.")
    W,H,g=1080,1350,14
    half,mid=(W-3*g)//2,(H-3*g)//2
    boxes={2:[(g,g,W-2*g,mid),(g,mid+2*g,W-2*g,mid)],
           3:[(g,g,W-2*g,mid),(g,mid+2*g,half,mid),(half+2*g,mid+2*g,half,mid)],
           4:[(g,g,half,mid),(half+2*g,g,half,mid),(g,mid+2*g,half,mid),(half+2*g,mid+2*g,half,mid)]}[min(len(paths),COLLAGE_MAX)]
    out=Image.new('RGB',(W,H),'white')
    for path,(x,y,w,h) in zip(paths,boxes):out.paste(ImageOps.fit(load(path),(w,h),Image.LANCZOS,centering=(.5,.4)),(x,y))
    return out

def slides(paths,music=None):
    """Each picture stays 2.5 s and melts into the next one in 0.5 s. Made in parts to need little memory."""
    if len(paths)<2:raise Notice("Kamida 2 ta rasm kerak.")
    folder=paths[0].parent
    first=load(paths[0]);w,h=first.size
    size=(720,1280) if h>=w*.95 else (1280,720)
    cards=[]
    for n,path in enumerate(paths):cards.append(save(fill(load(path),*size),folder,f'card{n}.jpg'))
    code=['-c:v','libx264','-preset','ultrafast','-crf',23,'-pix_fmt','yuv420p','-video_track_timescale',30000]
    parts=[]
    for n,card in enumerate(cards):
        args=['-loop',1,'-framerate',25,'-t',3,'-i',card]
        if n+1<len(cards):
            args+=['-loop',1,'-framerate',25,'-t',1,'-i',cards[n+1],'-filter_complex',
                   '[0:v]format=yuv420p,setsar=1[a];[1:v]format=yuv420p,setsar=1[b];[a][b]xfade=transition=fade:duration=0.48:offset=2.52[v]','-map','[v]']
        else:args+=['-vf','format=yuv420p,setsar=1']
        # the next part starts where this one has fully changed
        parts.append(ff(args+['-frames:v',75,*code],folder/f'slide{n}.mp4',pictures=True))
    silent=studio.concat(parts,folder/'silent.mp4')
    dur=media.probe(silent)[0]
    if music:
        if not any(s['codec_type']=='audio' for s in media.probe(music)[1]):raise Notice("Yuborilgan faylda ovoz topilmadi.")
        sound=['-stream_loop','-1',*studio.SAFE,'-i',music,'-af',f'afade=t=out:st={max(0,dur-1.5):.2f}:d=1.5,apad']
    else:sound=['-f','lavfi','-i','anullsrc=r=44100:cl=stereo']      # without sound Telegram would show a GIF
    return ff(['-i',silent,*sound,'-map','0:v:0','-map','1:a:0','-t',f'{dur:.3f}','-c:v','copy','-c:a','aac','-ar',44100,'-ac',2,'-b:a','160k','-movflags','+faststart'],folder/'Yukla.mp4')

SCORE=re.compile(r'(\S.{0,28}?)\s+(\d{1,2})\s*[:\-–—]\s*(\d{1,2})\s+(\S.{0,28})')
def parse_match(text):
    lines=[l.strip() for l in text.strip().splitlines()]
    match=SCORE.fullmatch(lines[0]) if lines else None
    if not match or len(lines)>4:raise Notice("Birinchi qatorga jamoalar va hisobni yozing. Masalan:\nBeruniy FC 3:1 Paxtakor")
    home,a,b,away=match.groups()
    rest=['' if l in ('-','–','—') else l for l in lines[1:]]+['']*3
    goals=[[g.strip() for g in l.split(',') if g.strip()][:7] for l in rest[:2]]
    if any(len(g)>32 for side in goals for g in side) or len(rest[2])>50:raise Notice("Qatorlar juda uzun. Gol mualliflarini vergul bilan ajrating.")
    return clean(home),clean(away),int(a),int(b),goals,rest[2]
def poster(text,back=None,logo=None):
    home,away,a,b,goals,event=parse_match(text)
    W,H=1080,1350
    if back:im=ImageOps.fit(load(back),(W,H),Image.LANCZOS,centering=(.5,.3))
    else:
        im=Image.new('RGB',(W,H),(13,58,44));d=ImageDraw.Draw(im)
        for n in range(0,H,150):
            if n//150%2:d.rectangle((0,n,W,n+150),fill=(16,68,51))
        line=(74,122,104)
        d.line((0,430,W,430),fill=line,width=5);d.ellipse((W/2-210,220,W/2+210,640),outline=line,width=5);d.ellipse((W/2-9,421,W/2+9,439),fill=line)
        d.rectangle((W/2-290,-10,W/2+290,130),outline=line,width=5)
    rows=max(len(goals[0]),len(goals[1]))
    top=1350-(560+rows*50)       # everything is anchored to the bottom edge
    shade=Image.new('L',(1,H));begin=top-260
    for y in range(H):shade.putpixel((0,y),int(238*max(0,min(1,(y-begin)/300))))
    im.paste(NIGHT,(0,0),shade.resize((W,H)))
    if logo:
        mark=studio.open_logo(logo);mark=ImageOps.contain(mark,(190,190),Image.LANCZOS);im.paste(mark,(W-mark.width-60,60),mark)
    d=ImageDraw.Draw(im)
    if event:
        f,size,lines=wrap(clean(event).upper(),W-160,40,24,1)
        d.text((W/2,top+20),lines[0],font=f,fill=GOLD,anchor='mm')
    f=studio.font(250);y=top+180
    d.text((W/2,y),':',font=f,fill=GOLD,anchor='mm')
    d.text((W/2-75,y),str(a),font=f,fill='white',anchor='rm');d.text((W/2+75,y),str(b),font=f,fill='white',anchor='lm')
    base=y+165
    for x,name in ((285,home),(W-285,away)):
        f,size,lines=wrap(name.upper(),430,56,26,2)
        for n,l in enumerate(lines):d.text((x,base+30+n*size*1.15-(len(lines)-1)*size*.575+20),l,font=f,fill='white',anchor='mm')
    d.rectangle((W/2-60,base+118,W/2+60,base+124),fill=GOLD)
    for x,names in ((285,goals[0]),(W-285,goals[1])):
        for n,who in enumerate(names):
            f,size,lines=wrap(clean(who),430,34,20,1)
            d.text((x,base+165+n*50),lines[0],font=f,fill=(214,222,235),anchor='mm')
    return im

def run(folder,action,paths,text=None,logo=None,music=None):
    if action=='poster':return save(poster(text,paths[0] if paths else None,logo),folder,'Yukla-hisob.jpg')
    if action=='slides':return slides(paths,music)
    if action=='collage':return save(collage(paths),folder,'Yukla-kollaj.jpg')
    im=load(paths[0])
    if action in SIZES:im=fill(im,*SIZES[action])
    elif action=='logo':im=stamp_logo(im,logo or studio.ASSETS/'logo.png')
    elif action in PLACES:
        if min(im.size)<720:
            k=720/min(im.size)
            if max(im.size)*k<=2160:im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS)
        over=layer(*im.size,text,PLACES[action]);im.paste(over,(0,0),over)
    else:raise Notice("Bu amal topilmadi.")
    return save(im,folder)

STAMP=re.compile(r'(\d{1,2}):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d{1,2}):(\d\d):(\d\d)[,.](\d{1,3})')
def read_srt(path,dur):
    raw=path.read_bytes()
    if len(raw)>300_000:raise Notice("SRT 300 KB dan oshmasin.")
    for code in ('utf-16',) if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else ('utf-8-sig','cp1251'):
        try:text=raw.decode(code);break
        except UnicodeError:continue
    else:raise Notice("SRT matnini o‘qib bo‘lmadi. UTF-8 qilib saqlang.")
    cues=[]
    for block in re.split(r'\n\s*\n',text.replace('\r\n','\n').replace('\r','\n')):
        m=STAMP.search(block)
        if not m:continue
        v=[int(x) for x in m.groups()]
        start,end=(v[i]*3600+v[i+1]*60+v[i+2]+int(m[i+4].ljust(3,'0'))/1000 for i in (0,4))
        words=re.sub(r'<[^>]*>|\{\\[^}]*\}','',block[m.end():]).strip()
        try:words=clean(words)
        except Notice:continue
        if start<dur and end>start:cues.append([start,min(end,dur),words])
    cues.sort(key=lambda c:c[0])
    for one,two in zip(cues,cues[1:]):one[1]=min(one[1],two[0])
    cues=[c for c in cues if c[1]-c[0]>=.04]
    if not cues:raise Notice("Bu SRT’da videoga mos yozuv topilmadi. Vaqtlarini tekshiring.")
    if len(cues)>150:raise Notice("Yozuvlar juda ko‘p. Qisqaroq video yuboring.")
    return cues
