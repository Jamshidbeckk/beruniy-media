"""Beruniy FC player card generator."""
import hashlib
import io
import os
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

A = os.path.join(os.path.dirname(__file__), 'assets')
W, H = 1080, 1350
GOLD = (246, 196, 67)
GOLD_D = (179, 122, 18)
NAVY = (8, 12, 30)

POS = {
    'GK': ['gk', 'darvozabon', 'vratar', 'вратарь', 'goalkeeper'],
    'CB': ['cb', 'himoyachi', 'markaziy himoyachi', 'защитник', 'defender'],
    'LB': ['lb', 'chap himoyachi'],
    'RB': ['rb', "o'ng himoyachi", 'o‘ng himoyachi'],
    'CDM': ['cdm', 'tayanch'],
    'CM': ['cm', 'yarim himoyachi', 'полузащитник', 'midfielder'],
    'CAM': ['cam', 'amf', 'pleymeyker'],
    'LW': ['lw', 'chap qanot', 'lm'],
    'RW': ['rw', "o'ng qanot", 'o‘ng qanot', 'rm'],
    'ST': ['st', 'hujumchi', 'нападающий', 'forward', 'striker'],
    'CF': ['cf', 'markaziy hujumchi'],
}
STATS = {
    'GK': ['DIV', 'HAN', 'KIC', 'REF', 'SPD', 'POS'],
}
DEFAULT_STATS = ['TEZ', 'ZARBA', 'PAS', 'DRIBL', 'HIMOYA', 'KUCH']


def font(size, weight=800, anton=False):
    if anton:
        return ImageFont.truetype(os.path.join(A, 'Anton.ttf'), size)
    f = ImageFont.truetype(os.path.join(A, 'Montserrat.ttf'), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def parse(text):
    """'Asror, LW' / 'Asror chap qanot 7' -> (name, pos, number|None)."""
    t = text.strip()
    num = None
    m = re.search(r'\b(\d{1,2})\b', t)
    if m:
        num = int(m.group(1))
        t = (t[:m.start()] + t[m.end():]).strip()
    low = t.lower()
    pos = None
    best = 0
    for code, keys in POS.items():
        for k in keys:
            if re.search(r'(^|[\s,.;:-])' + re.escape(k) + r'($|[\s,.;:-])', low) and len(k) > best:
                pos, best = code, len(k)
                cut = re.compile(re.escape(k), re.I)
    name = t
    if pos:
        name = cut.sub('', t, count=1)
    name = re.sub(r'(raqam|pozitsiya|pozitsiyam|ismim|men)\b', '', name, flags=re.I)
    name = re.sub(r'[,.;:\-–—]+', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    if not name:
        return None
    return name[:16], pos or 'ST', num


def seeded(name, pos):
    h = hashlib.sha256(f'{name.lower()}|{pos}'.encode()).digest()
    ovr = 76 + h[0] % 13  # 76..88
    stats = [max(55, min(95, ovr - 12 + h[i] % 22)) for i in range(1, 7)]
    return ovr, stats


def grad(w, h, top, bot):
    g = Image.new('RGB', (1, h))
    for y in range(h):
        k = y / (h - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)))
    return g.resize((w, h))


def labels_for(pos):
    return STATS.get(pos, DEFAULT_STATS)


def parse_stats(text):
    nums = [int(x) for x in re.findall(r'\d{1,3}', text)]
    if len(nums) != 6 or any(n < 1 or n > 99 for n in nums):
        return None
    return nums


def render(name, pos, num=None, photo=None, stats=None):
    if stats:
        ovr = round(sum(stats) / len(stats))
    else:
        ovr, stats = seeded(name, pos)
    im = grad(W, H, (16, 32, 78), (4, 6, 18)).convert('RGBA')
    d = ImageDraw.Draw(im)
    # light rays
    rays = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for i in range(14):
        a = i * 26
        rd.polygon([(W // 2, 420), (a * 4 - 300, -50), (a * 4 - 220, -50)], fill=(255, 210, 120, 26))
    im.alpha_composite(rays.filter(ImageFilter.GaussianBlur(6)))
    # card shape
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    box = (110, 70, 970, 1280)
    cd.rounded_rectangle(box, 60, fill=(231, 185, 70, 255))
    cd.rounded_rectangle((126, 86, 954, 1264), 50, fill=(22, 30, 62, 255))
    inner = grad(812, 1162, (40, 52, 104), (12, 16, 38)).convert('RGBA')
    mask = Image.new('L', inner.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 811, 1161), 44, fill=255)
    card.paste(inner, (134, 94), mask)
    glow = card.filter(ImageFilter.GaussianBlur(30))
    im.alpha_composite(glow)
    im.alpha_composite(card)
    d = ImageDraw.Draw(im)
    # rating + position
    d.text((200, 140), str(ovr), font=font(200, anton=True), fill=GOLD)
    d.text((208, 380), pos, font=font(78, 900), fill=(255, 255, 255))
    pimg = None
    if photo:
        try:
            from PIL import ImageOps
            pimg = ImageOps.exif_transpose(Image.open(io.BytesIO(photo))).convert('RGB')
        except Exception:
            pimg = None
    if pimg is not None:
        # player photo: portrait box top-right, fades into the card at the bottom
        bw, bh = 400, 540
        x0, y0 = 530, 120
        sw, sh = pimg.size
        sc = max(bw / sw, bh / sh)
        pimg = pimg.resize((int(sw * sc) + 1, int(sh * sc) + 1), Image.LANCZOS)
        cx = (pimg.width - bw) // 2
        cy = int((pimg.height - bh) * 0.25)  # keep faces (upper part) in frame
        pimg = pimg.crop((cx, cy, cx + bw, cy + bh)).convert('RGBA')
        m = Image.new('L', (bw, bh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), 36, fill=255)
        fade = Image.new('L', (bw, bh), 255)
        fd = ImageDraw.Draw(fade)
        for y in range(bh - 140, bh):
            fd.line((0, y, bw, y), fill=int(255 * (bh - y) / 140))
        pimg.putalpha(ImageChops.multiply(m, fade))
        ring = Image.new('RGBA', (bw + 16, bh + 16), (0, 0, 0, 0))
        ImageDraw.Draw(ring).rounded_rectangle((0, 0, bw + 15, bh + 15), 42, outline=GOLD, width=7)
        rf = Image.new('L', ring.size, 255)
        rfd = ImageDraw.Draw(rf)
        for y in range(bh - 220, bh + 16):
            rfd.line((0, y, bw + 16, y), fill=max(0, int(255 * (bh - 60 - y) / 160)))
        ring.putalpha(ImageChops.multiply(ring.getchannel('A'), rf))
        im.alpha_composite(ring, (x0 - 8, y0 - 8))
        im.alpha_composite(pimg, (x0, y0))
        logo_box, logo_at = (96, 96), (x0 + bw - 112, y0 + 16)
    else:
        logo_box, logo_at = (250, 250), None
    # logo
    try:
        lg = Image.open(os.path.join(A, 'logo.png')).convert('RGBA')
        lg.thumbnail(logo_box)
        im.alpha_composite(lg, logo_at or (W - 200 - lg.width + 40, 150))
    except Exception:
        pass
    # jersey number disc
    if num is not None:
        d.ellipse((350, 370, 510, 530), fill=(14, 20, 50), outline=GOLD, width=7)
        f = font(96, anton=True)
        tw = d.textlength(str(num), font=f)
        d.text((430 - tw / 2, 382), str(num), font=f, fill=GOLD)
    # name
    nm = name.upper()
    size = 120
    while size > 50 and d.textlength(nm, font=font(size, anton=True)) > 700:
        size -= 4
    f = font(size, anton=True)
    tw = d.textlength(nm, font=f)
    d.text((W / 2 - tw / 2 + 4, 640 + 4), nm, font=f, fill=(0, 0, 0))
    d.text((W / 2 - tw / 2, 640), nm, font=f, fill=(255, 255, 255))
    d.line((250, 800, 830, 800), fill=GOLD, width=5)
    # stats grid
    labels = STATS.get(pos, DEFAULT_STATS)
    fv, fl = font(80, anton=True), font(36, 800)
    for i, (lab, v) in enumerate(zip(labels, stats)):
        cx = 300 + (i % 2) * 340
        cy = 840 + (i // 2) * 120
        d.text((cx - 90, cy), str(v), font=fv, fill=GOLD)
        d.text((cx + 20, cy + 30), lab, font=fl, fill=(230, 236, 250))
    foot = font(40, 900)
    s = 'BERUNIY.FCC'
    d.text((W / 2 - d.textlength(s, font=foot) / 2, 1195), s, font=foot, fill=GOLD)
    out = io.BytesIO()
    im.convert('RGB').save(out, 'JPEG', quality=92)
    return out.getvalue()


if __name__ == '__main__':
    import sys
    p = parse(' '.join(sys.argv[1:]) or 'Jamshid, ST, 10')
    print(p)
    ph = open(os.environ['PHOTO'], 'rb').read() if os.environ.get('PHOTO') else None
    open('/tmp/card.jpg', 'wb').write(render(*p, photo=ph))
