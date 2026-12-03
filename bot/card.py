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


TIERS = {
    'neon': dict(acc=(255, 45, 70), frame=(255, 45, 70), ray=(255, 45, 70), inner=((24, 28, 36), (8, 9, 12)), bg=((14, 16, 20), (2, 2, 4)), label=None, logo='logo_red.png'),
    'silver': dict(acc=(225, 230, 240), frame=(170, 178, 192), ray=(200, 210, 225), inner=((48, 54, 66), (16, 18, 24)), bg=((26, 30, 38), (6, 7, 10)), label='ODDIY', logo='logo_red.png'),
    'gold': dict(acc=(246, 196, 67), frame=(231, 185, 70), ray=(255, 210, 120), inner=((40, 52, 104), (12, 16, 38)), bg=((16, 32, 78), (4, 6, 18)), label='OLTIN', logo='logo_red.png'),
    'champion': dict(acc=(255, 214, 70), frame=(255, 90, 60), ray=(255, 140, 60), inner=((70, 20, 20), (20, 6, 6)), bg=((60, 10, 10), (8, 2, 2)), label='CHEMPION', logo='logo_red.png'),
    'diamond': dict(acc=(140, 236, 255), frame=(196, 244, 255), ray=(150, 230, 255), inner=((30, 62, 110), (8, 18, 40)), bg=((10, 40, 80), (2, 6, 18)), label='BRILLIANT', logo='logo_red.png'),
    'legend': dict(acc=(214, 150, 255), frame=(170, 90, 255), ray=(200, 140, 255), inner=((60, 20, 96), (16, 4, 30)), bg=((44, 8, 80), (6, 0, 14)), label='AFSONAVIY', logo='logo_red.png'),
    'snow': dict(acc=(255, 255, 255), frame=(214, 40, 56), ray=(200, 235, 255), inner=((22, 70, 64), (6, 24, 26)), bg=((120, 14, 28), (18, 2, 6)), label='YANGI YIL', logo='logo_red.png', snow=True),
}


def snowflakes(im, seed, n=46):
    """White six-armed flakes scattered over the image (New Year cards)."""
    import math
    import random as _r
    rnd = _r.Random(seed)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rnd.randint(0, im.width), rnd.randint(0, im.height)
        r = rnd.choice([6, 8, 10, 14, 18])
        a = rnd.randint(110, 230)
        for k in range(3):
            t = math.pi / 3 * k + rnd.random() * 0.3
            dx, dy = math.cos(t) * r, math.sin(t) * r
            ld.line((x - dx, y - dy, x + dx, y + dy), fill=(255, 255, 255, a), width=max(2, r // 5))
        ld.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 255, a))
    im.alpha_composite(lay)


SKINS = {'fire': 'Olov', 'bolt': 'Chaqmoq', 'frost': 'Qor', 'gold': 'Oltin ramka'}


def apply_skin(im, skin, seed='x'):
    """Cosmetic overlays for a player's own card."""
    import math
    import random as _r
    if not skin:
        return
    rnd = _r.Random(f'{skin}|{seed}')
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    w, h = im.size
    if skin == 'fire':
        for i in range(70):
            x = rnd.randint(0, w)
            hh = rnd.randint(120, 420)
            ww = rnd.randint(40, 110)
            col = rnd.choice([(255, 90, 20), (255, 140, 30), (255, 200, 60), (255, 60, 30)])
            ld.ellipse((x - ww / 2, h - hh, x + ww / 2, h + 40), fill=col + (rnd.randint(70, 140),))
        for i in range(60):
            x, y = rnd.randint(0, w), rnd.randint(int(h * .35), h)
            r = rnd.randint(2, 6)
            ld.ellipse((x - r, y - r, x + r, y + r), fill=(255, rnd.randint(150, 230), 80, 220))
        lay = lay.filter(ImageFilter.GaussianBlur(3))
    elif skin == 'bolt':
        for k in range(4):
            x, y = rnd.randint(60, w - 60), 0
            pts = [(x, y)]
            while y < h:
                x += rnd.randint(-70, 70)
                y += rnd.randint(50, 120)
                pts.append((x, y))
            for wd, a in ((22, 50), (10, 120), (4, 255)):
                ld.line(pts, fill=(140, 220, 255, a), width=wd, joint='curve')
    elif skin == 'frost':
        ld.rectangle((0, 0, w, h), fill=(180, 230, 255, 26))
        for _ in range(60):
            x, y = rnd.randint(0, w), rnd.randint(0, h)
            r = rnd.choice([8, 12, 16, 22])
            for k in range(3):
                t = math.pi / 3 * k
                dx, dy = math.cos(t) * r, math.sin(t) * r
                ld.line((x - dx, y - dy, x + dx, y + dy), fill=(230, 248, 255, 200), width=3)
    elif skin == 'gold':
        for i, a in enumerate((60, 110, 255)):
            m = 6 + i * 6
            ld.rounded_rectangle((m, m, w - m, h - m), 44, outline=(255, 205, 80, a), width=10 - i * 3)
        for _ in range(40):
            x, y = rnd.choice([rnd.randint(0, 60), rnd.randint(w - 60, w)]), rnd.randint(0, h)
            r = rnd.randint(2, 5)
            ld.ellipse((x - r, y - r, x + r, y + r), fill=(255, 230, 140, 230))
    im.alpha_composite(lay)


def render(name, pos, num=None, photo=None, stats=None, tier='neon', skin=None):
    P = TIERS.get(tier, TIERS['neon'])
    GOLD = P['acc']
    if stats:
        ovr = round(sum(stats) / len(stats))
    else:
        ovr, stats = seeded(name, pos)
    im = grad(W, H, *P['bg']).convert('RGBA')
    d = ImageDraw.Draw(im)
    # light rays
    rays = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for i in range(14):
        a = i * 26
        rd.polygon([(W // 2, 420), (a * 4 - 300, -50), (a * 4 - 220, -50)], fill=P['ray'] + (26,))
    im.alpha_composite(rays.filter(ImageFilter.GaussianBlur(6)))
    # card shape
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    box = (110, 70, 970, 1280)
    cd.rounded_rectangle(box, 60, fill=P['frame'] + (255,))
    cd.rounded_rectangle((126, 86, 954, 1264), 50, fill=(22, 30, 62, 255))
    inner = grad(812, 1162, *P['inner']).convert('RGBA')
    mask = Image.new('L', inner.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 811, 1161), 44, fill=255)
    card.paste(inner, (134, 94), mask)
    glow = card.filter(ImageFilter.GaussianBlur(30))
    im.alpha_composite(glow)
    if P.get('snow'):
        snowflakes(im, name + pos)
    im.alpha_composite(card)
    if P.get('snow'):
        snowflakes(im, pos + name, 18)
        d = ImageDraw.Draw(im)
        # snow cap along the top edge of the frame
        for i in range(0, 860, 34):
            d.ellipse((110 + i - 6, 52, 110 + i + 46, 98), fill=(250, 252, 255))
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
        lg = Image.open(os.path.join(A, P.get('logo', 'logo.png'))).convert('RGBA')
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
    s = '@BERUNIYFCC'
    d.text((W / 2 - d.textlength(s, font=foot) / 2, 1195), s, font=foot, fill=GOLD)
    if P['label']:
        fl = font(30, 900)
        tw = d.textlength(P['label'], font=fl)
        d.rounded_rectangle((W / 2 - tw / 2 - 26, 92, W / 2 + tw / 2 + 26, 140), 24, fill=GOLD)
        d.text((W / 2 - tw / 2, 98), P['label'], font=fl, fill=(10, 12, 16))
    apply_skin(im, skin, name)
    out = io.BytesIO()
    im.convert('RGB').save(out, 'JPEG', quality=92)
    return out.getvalue()


if __name__ == '__main__':
    import sys
    p = parse(' '.join(sys.argv[1:]) or 'Jamshid, ST, 10')
    print(p)
    ph = open(os.environ['PHOTO'], 'rb').read() if os.environ.get('PHOTO') else None
    open('/tmp/card.jpg', 'wb').write(render(*p, photo=ph, tier=os.environ.get('TIER', 'neon')))


def team_image(cards):
    """cards: list of dicts {name,pos,num,stats,tier} (1..5). Returns JPEG bytes 1080x1350."""
    im = grad(W, H, (16, 20, 26), (4, 5, 8)).convert('RGBA')
    d = ImageDraw.Draw(im)
    stripes = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripes)
    for i in range(0, H, 120):
        if (i // 120) % 2:
            sd.rectangle((0, i, W, i + 120), fill=(255, 45, 70, 8))
    im.alpha_composite(stripes)
    d = ImageDraw.Draw(im)
    lw = (255, 45, 70, 140)
    lines = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lines)
    d.rectangle((40, 40, W - 40, H - 40), outline=lw, width=6)
    d.line((40, H // 2, W - 40, H // 2), fill=lw, width=6)
    d.ellipse((W / 2 - 150, H / 2 - 150, W / 2 + 150, H / 2 + 150), outline=lw, width=6)
    d.rectangle((W / 2 - 260, H - 40 - 200, W / 2 + 260, H - 40), outline=lw, width=6)
    im.alpha_composite(lines)
    slots = [(540, 1075), (290, 715), (790, 715), (290, 355), (790, 355)]
    cards = sorted(cards, key=lambda c: 0 if c.get('pos') == 'GK' else 1)
    for c, (x, y) in zip(cards, slots):
        cimg = Image.open(io.BytesIO(render(c['name'], c['pos'], c.get('num'), stats=c.get('stats'), tier=c.get('tier', 'neon')))).convert('RGBA')
        cimg = cimg.crop((110, 70, 970, 1280))
        cimg.thumbnail((240, 338))
        m = Image.new('L', cimg.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, cimg.width - 1, cimg.height - 1), 22, fill=255)
        cimg.putalpha(m)
        sh = Image.new('RGBA', (cimg.width + 60, cimg.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((30, 40, cimg.width + 30, cimg.height + 40), 26, fill=(0, 0, 0, 140))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        im.alpha_composite(sh, (int(x - cimg.width / 2 - 30), int(y - cimg.height / 2 - 30)))
        im.alpha_composite(cimg, (int(x - cimg.width / 2), int(y - cimg.height / 2)))
    avg = round(sum(round(sum(c['stats']) / 6) if c.get('stats') else 75 for c in cards) / max(1, len(cards)))
    d = ImageDraw.Draw(im)
    f = font(64, anton=True)
    s = f'JAMOA REYTINGI: {avg}'
    tw = d.textlength(s, font=f)
    d.rounded_rectangle((W / 2 - tw / 2 - 30, 60, W / 2 + tw / 2 + 30, 160), 50, fill=(8, 12, 30, 230))
    d.text((W / 2 - tw / 2, 68), s, font=f, fill=(255, 45, 70))
    foot = font(36, 900)
    s = '@BERUNIYFCC'
    d.text((W / 2 - d.textlength(s, font=foot) / 2, H - 100), s, font=foot, fill=(255, 45, 70))
    out = io.BytesIO()
    im.convert('RGB').save(out, 'JPEG', quality=90)
    return out.getvalue()


def story_image(card_jpeg):
    """9:16 Instagram Stories image with the user's card."""
    im = Image.new('RGB', (1080, 1920), (7, 8, 11))
    d = ImageDraw.Draw(im)
    glow = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((90, 420, 990, 1500), fill=(255, 45, 70, 60))
    im.paste(glow.filter(ImageFilter.GaussianBlur(120)), (0, 0), glow.filter(ImageFilter.GaussianBlur(120)))
    for y in range(0, 1920, 90):
        d.line((0, y, 1080, y), fill=(22, 28, 14), width=2)
    for x in range(0, 1080, 90):
        d.line((x, 0, x, 1920), fill=(22, 28, 14), width=2)
    c = Image.open(io.BytesIO(card_jpeg)).convert('RGB').crop((110, 70, 970, 1280))
    c = c.resize((760, int(760 * c.height / c.width)), Image.LANCZOS)
    m = Image.new('L', c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, c.width - 1, c.height - 1), 50, fill=255)
    im.paste(c, ((1080 - c.width) // 2, 360), m)
    fA = font(110, anton=True)
    t = 'MENING KARTAM'
    d.text((540 - d.textlength(t, font=fA) / 2, 150), t, font=fA, fill=(255, 45, 70))
    fM = font(46, 900)
    for i, t in enumerate(['O‘zingnikini yasa: @BeruniyFc_bot', '@BERUNIYFCC']):
        d.text((540 - d.textlength(t, font=fM) / 2, 1480 + i * 90), t, font=fM, fill=(255, 255, 255) if i == 0 else (255, 45, 70))
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=90)
    return out.getvalue()
