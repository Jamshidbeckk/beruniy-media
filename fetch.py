"""Fetch public HTTP(S) media in a short-lived subprocess without bot secrets."""
import ipaddress
import socket
import sys
from pathlib import Path
from urllib.parse import urlsplit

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

def guard():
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
        if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn'):
            raise OSError('External downloader disabled')
    sys.addaudithook(audit)

def get(url,quality):
    if not valid(url):
        raise ValueError()
    import yt_dlp
    guard()
    def progress(data):
        if data.get('downloaded_bytes',0)>LIMIT:
            raise ValueError('Too large')
    # Use yt-dlp's native HTTP client. All transcoding is done locally afterwards.
    spec=f'best[height<={quality}][ext=mp4][protocol^=http]/best[height<={quality}]/best[height<=?{quality}]/bestaudio' if quality!='audio' else 'bestaudio/best'
    opt={'outtmpl':'source.media','noplaylist':True,'playlistend':1,'quiet':True,'no_warnings':True,
         'max_filesize':LIMIT,'retries':1,'socket_timeout':12,'fragment_retries':1,
         'format':spec,'proxy':'','cachedir':False,'overwrites':True,'fixup':'never',
         'hls_prefer_native':True,'progress_hooks':[progress],'enable_file_urls':False,
         'js_runtimes':{},'postprocessors':[],'ffmpeg_location':'/nonexistent'}
    with yt_dlp.YoutubeDL(opt) as dl:
        dl.extract_info(url,download=True)
    if not Path('source.media').is_file():
        raise ValueError('No media')

if __name__=='__main__':
    import resource,json
    resource.setrlimit(resource.RLIMIT_FSIZE,(LIMIT,LIMIT))
    resource.setrlimit(resource.RLIMIT_CPU,(80,85))
    try:
        get(*json.load(sys.stdin))
    except Exception:
        sys.exit(1)
