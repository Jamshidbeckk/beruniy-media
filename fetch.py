"""Fetch public HTTP(S) media in a short-lived subprocess without bot secrets."""
import ipaddress
import socket
import sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import re

LIMIT = 95_000_000

def public(ip):
    addr=ipaddress.ip_address(ip.split('%')[0])
    if getattr(addr,'ipv4_mapped',None):
        addr=addr.ipv4_mapped
    return addr.is_global and not addr.is_multicast and not addr.is_loopback and not addr.is_reserved and not addr.is_link_local and not addr.is_unspecified

def valid(url):
    try:
        u=urlsplit(url)
        return bool(len(url)<=4096 and u.scheme in ('http','https') and u.hostname and not u.username and not u.password and u.port in (None,80,443) and not any(c.isspace() or c in '\\\x00' for c in url))
    except ValueError:
        return False

def social(url):
    if not valid(url):
        return '',url
    u=urlsplit(url)
    host=u.hostname.removeprefix('www.').removeprefix('m.')
    if host in ('instagram.com','instagr.am'):
        match=re.fullmatch(r'/(?:[\w.]+/)?(reels?|p|tv)/([\w-]+)/?',u.path)
        if match and not u.path.startswith('/share/'):
            kind,code=match.groups()
            return 'Instagram',f"https://www.instagram.com/{kind.removesuffix('s')}/{code}/"
        return 'Instagram',url
    if host in ('youtu.be','youtube.com','music.youtube.com'):
        code=parse_qs(u.query).get('v',[''])[0]
        if host=='youtu.be' or u.path.startswith(('/shorts/','/live/','/embed/')):
            code=u.path.strip('/').split('/')[-1]
        if re.fullmatch(r'[a-zA-Z0-9_-]{11}',code):
            return 'YouTube','https://www.youtube.com/watch?v='+code
        return 'YouTube',url
    if host in ('tiktok.com','vm.tiktok.com','vt.tiktok.com'):
        if re.fullmatch(r'/@[\w.]+/video/\d+/?',u.path):
            return 'TikTok','https://www.tiktok.com'+u.path.rstrip('/')
        return 'TikTok',url
    return '',url

DENO='/usr/local/bin/deno'
DENO_RUN=['run','--ext=js','--no-code-cache','--no-prompt','--no-remote',
          '--no-lock','--node-modules-dir=none','--no-config','--no-npm','--cached-only','-']

def permitted_runtime(exe,argv):
    return exe==DENO and list(argv) in ([DENO,'--version'],[DENO,*DENO_RUN])

def guard(youtube=False):
    original=socket.getaddrinfo
    def resolver(host,port,*args,**kw):
        ans=original(host,port,*args,**kw)
        if not ans or not all(public(r[4][0]) and r[4][1] in (80,443) for r in ans):
            raise OSError('Non-public destination')
        return ans
    socket.getaddrinfo=resolver
    def audit(event,args):
        if event=='socket.connect':
            endpoint=args[1]
            if not isinstance(endpoint,tuple) or endpoint[1] not in (80,443) or not public(endpoint[0]):
                raise OSError('Non-public destination')
        if event=='subprocess.Popen' and youtube and permitted_runtime(*args[:2]):
            return
        if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn'):
            raise OSError('External downloader disabled')
    sys.addaudithook(audit)

def get(url,quality):
    if not valid(url):
        raise ValueError()
    import yt_dlp
    youtube=social(url)[0]=='YouTube'
    guard(youtube)
    used=0
    def progress(data):
        if used+(data.get('downloaded_bytes') or 0)>LIMIT:
            raise OverflowError()
    spec='ba/b' if quality=='audio' else 'bv*+ba/b/bv'
    if social(url)[0]=='Instagram' and quality in ('360','720'):
        spec='b[ext=mp4]/'+spec
    opt={'outtmpl':'source.media','noplaylist':True,'playlistend':1,'quiet':True,'no_warnings':True,
         'max_filesize':LIMIT,'retries':1,'socket_timeout':12,'fragment_retries':1,
         'format':spec,'format_sort':['res:'+quality,'vcodec:h264','acodec:aac'] if quality!='audio' else [],
         'concurrent_fragment_downloads':3,'skip_unavailable_fragments':False,'proxy':'','cachedir':False,'overwrites':True,'fixup':'never',
         'hls_prefer_native':True,'progress_hooks':[progress],'enable_file_urls':False,
         'js_runtimes':{'deno':{'path':DENO}} if youtube else {},
         'remote_components':[],'extractor_retries':1,'postprocessors':[],'ffmpeg_location':'/nonexistent'}
    with yt_dlp.YoutubeDL(opt) as dl:
        info=dl.extract_info(url,download=False)
        if 'entries' in info:
            info=next(x for x in info['entries'] if x)
        if info.get('is_live') or (info.get('duration') or 0)>1800:
            raise OverflowError()
        tracks=info.get('requested_formats') or [info]
        if sum(t.get('filesize') or 0 for t in tracks)>LIMIT:
            raise OverflowError()
        for name,track in zip(('source.media','audio.media'),tracks):
            if not valid(track['url']):
                raise ValueError()
            ok,_=dl.dl(name,track)
            if not ok or not Path(name).is_file():
                raise ValueError()
            used+=Path(name).stat().st_size
            if used>LIMIT:
                raise OverflowError()

if __name__=='__main__':
    import resource,json
    resource.setrlimit(resource.RLIMIT_FSIZE,(LIMIT,LIMIT))
    resource.setrlimit(resource.RLIMIT_CPU,(80,85))
    try:
        get(*json.load(sys.stdin))
    except OverflowError:
        sys.exit(2)
    except Exception as exc:
        error=str(exc)
        if re.search('not a bot|confirm you|sign in to confirm',error,re.I):
            sys.exit(5)
        if re.search('HTTP Error 429|too many requests',error,re.I):
            sys.exit(6)
        if re.search('private video|members.only',error,re.I):
            sys.exit(7)
        if re.search('login|sign in|private|403|429|restricted',error,re.I):
            sys.exit(3)
        if re.search('format is not available|no video formats|only images',error,re.I):
            sys.exit(4)
        sys.exit(1)
