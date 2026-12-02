"""Beruniy FC Telegram bot: player cards, votes, series episodes, admin video upload.

Env:
  BOT_TOKEN        token from @BotFather (required, set it in the host's dashboard, never in git)
  ADMIN_IDS        comma-separated Telegram user ids allowed to use admin commands
  DATABASE_URL     optional Postgres URL (otherwise SQLite file)
  GITHUB_TOKEN     optional, fine-grained token with Contents read/write on GITHUB_REPO (for video upload)
  GITHUB_REPO      default Jamshidbeckk/beruniy-media
  RENDER_EXTERNAL_URL / PUBLIC_URL  public base URL -> webhook mode; absent -> long polling
"""
import base64
import hmac
import io
import urllib.parse
import datetime as dt
import hashlib
import json
import os
import re
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

import card
import store

TOKEN = os.environ.get('BOT_TOKEN', '')
API = f'https://api.telegram.org/bot{TOKEN}'
FILE_API = f'https://api.telegram.org/file/bot{TOKEN}'
ADMINS = {int(x) for x in re.findall(r'\d+', os.environ.get('ADMIN_IDS', ''))}
GH_TOKEN = os.environ.get('GITHUB_TOKEN', '')
GH_REPO = os.environ.get('GITHUB_REPO', 'Jamshidbeckk/beruniy-media')
BASE = os.environ.get('PUBLIC_URL') or os.environ.get('RENDER_EXTERNAL_URL') or ''
SECRET = hashlib.sha256(('wh' + TOKEN).encode()).hexdigest()[:32]
IG = 'https://www.instagram.com/beruniy.fcc/'
EPS = os.path.join(os.path.dirname(__file__), 'episodes.json')

B_CARD, B_VOTE, B_EPS, B_IG = '🃏 Kartam', '🗳 Ovoz berish', '🎬 Serial qismlari', '📲 Instagram'
WEBAPP_URL = BASE.rstrip('/') + '/app' if BASE else ''
_card_btn = {'text': B_CARD, 'web_app': {'url': WEBAPP_URL}} if WEBAPP_URL else {'text': B_CARD}
KB = {'keyboard': [[_card_btn, {'text': B_VOTE}], [{'text': B_EPS}, {'text': B_IG}]], 'resize_keyboard': True}
WEB = os.path.join(os.path.dirname(__file__), 'web')
ASSETS = os.path.join(os.path.dirname(__file__), 'assets')
STATE = {}


def tg(method, files=None, **data):
    for k, v in list(data.items()):
        if isinstance(v, (dict, list)):
            data[k] = json.dumps(v, ensure_ascii=False)
    r = requests.post(f'{API}/{method}', data=data, files=files, timeout=120)
    j = r.json()
    if not j.get('ok'):
        print('TG ERR', method, j)
    return j.get('result')


def send(chat, text, **kw):
    return tg('sendMessage', chat_id=chat, text=text, parse_mode='HTML', disable_web_page_preview=True, **kw)


def episodes():
    try:
        eps = json.load(open(EPS, encoding='utf-8'))
    except Exception:
        return []
    now = dt.datetime.utcnow().isoformat()
    return [e for e in eps if e.get('release', '') <= now]


def is_admin(uid):
    return uid in ADMINS


# ---------- features
def start(msg):
    u = msg['from']
    store.upsert('users', ['id'], {'id': u['id'], 'name': u.get('first_name', ''), 'username': u.get('username', ''),
                                   'joined': dt.datetime.utcnow().isoformat()})
    send(msg['chat']['id'],
         f"Assalomu alaykum, <b>{u.get('first_name', '')}</b>! ⚽\n\n"
         "Bu — <b>BERUNIY FC</b> rasmiy boti.\n\n"
         f"{B_CARD} — ismingiz bilan futbolchi kartasi\n"
         f"{B_VOTE} — serial qahramoni haqida ovoz bering\n"
         f"{B_EPS} — «Noldan yulduzgacha» qismlari\n"
         f"{B_IG} — Instagram sahifamiz", reply_markup=KB)


def ask_card(chat, uid):
    if WEBAPP_URL:
        send(chat, '🃏 Kartangni yasash uchun tugmani bosing:',
             reply_markup={'inline_keyboard': [[{'text': '🃏 Kartani yasash', 'web_app': {'url': WEBAPP_URL}}]]})
        return
    STATE[uid] = {'step': 'card'}
    send(chat, "Ismingiz, pozitsiyangiz va raqamingizni yozing (keyin ko‘rsatkichlaringiz va rasmingizni so‘rayman).\n\nMasalan: <code>Jamshid, ST, 10</code>\n"
               "Pozitsiyalar: GK, CB, LB, RB, CM, CAM, LW, RW, ST yoki o‘zbekcha (darvozabon, himoyachi, hujumchi, qanot…)")


B_NOPHOTO = '⏭ Rasmsiz davom etish'


def card_text(chat, uid, text):
    p = card.parse(text)
    if not p:
        return send(chat, 'Ismingizni yozing, masalan: <code>Jamshid, ST, 10</code>')
    STATE[uid] = {'step': 'stats', 'p': p}
    labs = card.labels_for(p[1])
    send(chat, '📊 Endi 6 ta ko‘rsatkichingizni yozing (har biri 1–99):\n'
               + '\n'.join(f'{i + 1}. {l}' for i, l in enumerate(labs))
               + '\n\nTartib bilan, bo‘sh joy bilan. Masalan: <code>88 85 76 82 45 79</code>\n'
               'Umumiy reyting shulardan o‘rtacha hisoblanadi.')


def stats_text(chat, uid, text):
    st = STATE[uid]
    nums = card.parse_stats(text)
    if not nums:
        return send(chat, '6 ta son yozing, har biri 1 dan 99 gacha. Masalan: <code>88 85 76 82 45 79</code>')
    STATE[uid] = {'step': 'photo', 'p': st['p'], 'stats': nums}
    send(chat, '📸 Endi o‘z rasmingizni yuboring — kartaga qo‘yaman.\n'
               'Yuzingiz aniq ko‘rinadigan, tik (vertikal) rasm eng chiroyli chiqadi.',
         reply_markup={'keyboard': [[{'text': B_NOPHOTO}]], 'resize_keyboard': True, 'one_time_keyboard': True})


def download_photo(m):
    ph = (m.get('photo') or [None])[-1]
    doc = m.get('document') or {}
    fid = ph['file_id'] if ph else (doc.get('file_id') if str(doc.get('mime_type', '')).startswith('image/') else None)
    if not fid:
        return None
    fp = tg('getFile', file_id=fid)
    if not fp:
        return None
    return requests.get(f'{FILE_API}/{fp["file_path"]}', timeout=60).content


def make_card(chat, uid, p, photo=None, stats=None):
    name, pos, num = p
    tg('sendChatAction', chat_id=chat, action='upload_photo')
    img = card.render(name, pos, num, photo=photo, stats=stats)
    store.upsert('cards', ['id'], {'id': uid, 'name': name, 'pos': pos, 'num': num,
                                   'made': dt.datetime.utcnow().isoformat()})
    tg('sendPhoto', files={'photo': ('karta.jpg', img, 'image/jpeg')}, chat_id=chat,
       caption=f'🃏 <b>{name.upper()}</b> — {pos}{f" · #{num}" if num is not None else ""}\n'
                              'Kartangni do‘stlaringga ulash, bizni Instagram’da kuzat: @beruniy.fcc',
       parse_mode='HTML', reply_markup=KB)
    STATE.pop(uid, None)


def poll_markup(p, counts):
    return {'inline_keyboard': [[{'text': f'{o}  ·  {counts.get(i, 0)}', 'callback_data': f'v:{p["id"]}:{i}'}]
                                for i, o in enumerate(p['opts'])]}


def counts_of(pid):
    rows = store.q('SELECT opt, COUNT(*) FROM votes WHERE poll=? GROUP BY opt', (pid,), True)
    return {int(o): int(n) for o, n in rows}


def show_vote(chat):
    p = store.kv_get('poll')
    if not p:
        return send(chat, 'Hozir ochiq ovoz berish yo‘q. Yangi qism chiqishi bilan e’lon qilamiz! ⚽')
    send(chat, f'🗳 <b>{p["q"]}</b>\n\nVariantni tanlang (ovozni o‘zgartirsa bo‘ladi):',
         reply_markup=poll_markup(p, counts_of(p['id'])))


def on_vote(cq, pid, opt):
    p = store.kv_get('poll')
    if not p or p['id'] != pid:
        return tg('answerCallbackQuery', callback_query_id=cq['id'], text='Bu ovoz berish yopilgan.')
    store.upsert('votes', ['poll', 'uid'], {'poll': pid, 'uid': cq['from']['id'], 'opt': opt})
    tg('answerCallbackQuery', callback_query_id=cq['id'], text=f'✅ Ovozingiz: {p["opts"][opt]}')
    m = cq.get('message')
    if m:
        tg('editMessageReplyMarkup', chat_id=m['chat']['id'], message_id=m['message_id'],
           reply_markup=poll_markup(p, counts_of(pid)))


def show_eps(chat):
    eps = episodes()
    if not eps:
        return send(chat, 'Qismlar tez orada qo‘shiladi.')
    kb = {'inline_keyboard': [[{'text': f'▶ {e["n"]}-qism · {e["title"]}', 'callback_data': f'e:{e["n"]}'}] for e in eps]}
    send(chat, '🎬 <b>«Noldan yulduzgacha»</b> — qismni tanlang:', reply_markup=kb)


def send_ep(chat, n):
    e = next((e for e in episodes() if str(e['n']) == str(n)), None)
    if not e:
        return send(chat, 'Qism topilmadi.')
    cap = f'🎬 <b>{e["n"]}-qism · {e["title"]}</b>\n{e.get("text", "")}\n\nInstagram: {e.get("instagram") or IG}'
    cache = store.kv_get(f'fid:{e["video"]}')
    if cache:
        return tg('sendVideo', chat_id=chat, video=cache, caption=cap, parse_mode='HTML', supports_streaming=True)
    tg('sendChatAction', chat_id=chat, action='upload_video')
    data = requests.get(e['video'], timeout=120).content
    r = tg('sendVideo', files={'video': (f'qism{e["n"]}.mp4', data, 'video/mp4')}, chat_id=chat, caption=cap,
           parse_mode='HTML', supports_streaming=True, width=1080, height=1920)
    if r and r.get('video'):
        store.kv_set(f'fid:{e["video"]}', r['video']['file_id'])


# ---------- admin
def gh_put(path, data, message):
    url = f'https://api.github.com/repos/{GH_REPO}/contents/{path}'
    h = {'Authorization': f'Bearer {GH_TOKEN}', 'Accept': 'application/vnd.github+json'}
    ex = requests.get(url, headers=h, timeout=30)
    body = {'message': message, 'content': base64.b64encode(data).decode()}
    if ex.status_code == 200:
        body['sha'] = ex.json()['sha']
    r = requests.put(url, headers=h, json=body, timeout=300)
    r.raise_for_status()
    return f'https://raw.githubusercontent.com/{GH_REPO}/main/{path}'


def admin_upload(chat, m):
    f = m.get('video') or m.get('document') or (m.get('photo') or [None])[-1]
    if not GH_TOKEN:
        return send(chat, 'GITHUB_TOKEN sozlanmagan — yuklash o‘chiq.')
    if f.get('file_size', 0) > 20 * 1024 * 1024:
        return send(chat, '⚠️ Telegram botlarga 20 MB dan katta faylni yuklab olishga ruxsat bermaydi.\n'
                          'Kattaroq videoni Claude orqali yuklang yoki 20 MB gacha siqing.')
    send(chat, '⏳ Yuklanmoqda…')
    fp = tg('getFile', file_id=f['file_id'])['file_path']
    data = requests.get(f'{FILE_API}/{fp}', timeout=300).content
    ext = os.path.splitext(fp)[1] or ('.mp4' if m.get('video') else '.bin')
    name = (m.get('document') or {}).get('file_name') or f'video{ext}'
    name = re.sub(r'[^A-Za-z0-9._-]+', '_', name)
    path = f'media/{dt.datetime.utcnow():%Y%m%d_%H%M%S}_{name}'
    url = gh_put(path, data, f'bot upload {name}')
    send(chat, f'✅ Yuklandi ({len(data) / 1e6:.1f} MB):\n<code>{url}</code>\n\nShu havolani Metricool/Buffer’ga bering.')


def admin_cmd(chat, uid, text):
    if text.startswith('/ovoz_yangi'):
        parts = [x.strip() for x in text[len('/ovoz_yangi'):].split('|') if x.strip()]
        if len(parts) < 3:
            return send(chat, 'Format: <code>/ovoz_yangi Savol | Variant 1 | Variant 2 | …</code>')
        p = {'id': hashlib.md5(text.encode()).hexdigest()[:8], 'q': parts[0], 'opts': parts[1:10]}
        store.kv_set('poll', p)
        send(chat, '✅ Yangi ovoz berish ochildi.')
        return show_vote(chat)
    if text.startswith('/ovoz_yop'):
        store.kv_set('poll', None)
        return send(chat, 'Ovoz berish yopildi.')
    if text.startswith('/natija'):
        p = store.kv_get('poll')
        if not p:
            return send(chat, 'Ochiq ovoz berish yo‘q.')
        c = counts_of(p['id'])
        lines = sorted(((c.get(i, 0), o) for i, o in enumerate(p['opts'])), reverse=True)
        return send(chat, f'📊 <b>{p["q"]}</b>\n\n' + '\n'.join(f'{n} — {o}' for n, o in lines))
    if text.startswith('/stat'):
        u = store.q('SELECT COUNT(*) FROM users', (), True)[0][0]
        k = store.q('SELECT COUNT(*) FROM cards', (), True)[0][0]
        return send(chat, f'👥 Foydalanuvchilar: {u}\n🃏 Kartalar: {k}')
    if text.startswith('/xabar'):
        body = text[len('/xabar'):].strip()
        if not body:
            return send(chat, 'Format: <code>/xabar matn</code> — hamma obunachilarga yuboriladi.')
        ids = [r[0] for r in store.q('SELECT id FROM users', (), True)]
        ok = 0
        for i in ids:
            if send(i, body):
                ok += 1
            time.sleep(0.05)
        return send(chat, f'Yuborildi: {ok}/{len(ids)}')
    return False


ADMIN_HELP = ('Admin buyruqlari:\n/ovoz_yangi Savol | A | B — ovoz berish ochish\n/natija — natijalar\n'
              '/ovoz_yop — yopish\n/stat — statistika\n/xabar matn — hammaga xabar\n'
              'Video yoki fayl yuborsangiz — GitHub’ga yuklab, havola beraman (20 MB gacha).')


def handle(u):
    try:
        if 'callback_query' in u:
            cq = u['callback_query']
            d = cq.get('data', '')
            if d.startswith('v:'):
                _, pid, opt = d.split(':')
                return on_vote(cq, pid, int(opt))
            if d.startswith('e:'):
                tg('answerCallbackQuery', callback_query_id=cq['id'])
                return send_ep(cq['message']['chat']['id'], d[2:])
            return
        m = u.get('message')
        if not m:
            return
        chat, uid = m['chat']['id'], m['from']['id']
        text = (m.get('text') or '').strip()
        if text.startswith('/start'):
            return start(m)
        if text.startswith('/id'):
            return send(chat, f'Sizning ID: <code>{uid}</code>')
        st = STATE.get(uid) or {}
        if st.get('step') == 'photo':
            if text == B_NOPHOTO:
                return make_card(chat, uid, st['p'], stats=st.get('stats'))
            if m.get('photo') or str((m.get('document') or {}).get('mime_type', '')).startswith('image/'):
                return make_card(chat, uid, st['p'], download_photo(m), st.get('stats'))
        if is_admin(uid):
            if text.startswith('/admin'):
                return send(chat, ADMIN_HELP)
            if m.get('video') or m.get('document'):
                return admin_upload(chat, m)
            if text.startswith('/') and admin_cmd(chat, uid, text) is not False:
                return
        if text == B_CARD or text.startswith('/karta'):
            return ask_card(chat, uid)
        if text == B_VOTE or text.startswith('/ovoz'):
            return show_vote(chat)
        if text == B_EPS or text.startswith('/qismlar'):
            return show_eps(chat)
        if text == B_IG:
            return send(chat, f'📲 Instagram: {IG}')
        if st.get('step') == 'card' and text:
            return card_text(chat, uid, text)
        if st.get('step') == 'stats' and text:
            return stats_text(chat, uid, text)
        if st.get('step') == 'photo':
            return send(chat, '📸 Rasm yuboring yoki «Rasmsiz davom etish» ni bosing.')
        if text:
            send(chat, 'Pastdagi tugmalardan birini tanlang 👇', reply_markup=KB)
    except Exception:
        traceback.print_exc()



# ---------- Web App (Mini App)
def check_init_data(init_data):
    """Validate Telegram WebApp initData; return user dict or None."""
    try:
        pairs = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
        h = pairs.pop('hash', '')
        dcs = '\n'.join(f'{k}={v}' for k, v in sorted(pairs.items()))
        secret = hmac.new(b'WebAppData', TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, h):
            return None
        if time.time() - int(pairs.get('auth_date', '0')) > 86400:
            return None
        return json.loads(pairs.get('user', '{}'))
    except Exception:
        return None


def web_card(body):
    name = re.sub(r'\s+', ' ', str(body.get('name') or '')).strip()[:16] or 'Ism'
    pos = str(body.get('pos') or 'ST').upper()
    if pos not in card.POS:
        pos = 'ST'
    num = body.get('num')
    num = int(num) if isinstance(num, (int, float)) and 0 < int(num) < 100 else None
    st = body.get('stats') or []
    st = [max(1, min(99, int(x))) for x in st][:6] if len(st) == 6 else None
    photo = None
    ph = body.get('photo')
    if isinstance(ph, str) and ph.startswith('data:image'):
        photo = base64.b64decode(ph.split(',', 1)[1])
    return name, pos, num, st, photo


class H(BaseHTTPRequestHandler):
    def _send(self, code, data, ctype='text/plain; charset=utf-8', cache=None):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        if cache:
            self.send_header('Cache-Control', cache)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def do_GET(self):
        p = self.path.split('?')[0]
        if p in ('/app', '/app/'):
            return self._send(200, open(os.path.join(WEB, 'index.html'), 'rb').read(), 'text/html; charset=utf-8', 'no-cache')
        if p.startswith('/assets/'):
            fn = os.path.basename(p)
            fp = os.path.join(ASSETS, fn)
            if os.path.isfile(fp):
                ct = {'.ttf': 'font/ttf', '.png': 'image/png'}.get(os.path.splitext(fn)[1], 'application/octet-stream')
                return self._send(200, open(fp, 'rb').read(), ct, 'public, max-age=86400')
            return self._send(404, b'not found')
        self._send(200, b'Beruniy FC bot: ok')

    do_HEAD = do_GET

    def do_POST(self):
        if self.path in ('/api/preview', '/api/card'):
            n = int(self.headers.get('Content-Length', 0))
            if n > 6_000_000:
                return self._send(413, b'too large')
            try:
                body = json.loads(self.rfile.read(n))
                name, pos, num, st, photo = web_card(body)
                if self.path == '/api/preview':
                    from PIL import Image
                    im = Image.open(io.BytesIO(card.render(name, pos, num, photo=photo, stats=st))).crop((110, 70, 970, 1280))
                    im.thumbnail((600, 900))
                    out = io.BytesIO()
                    im.save(out, 'JPEG', quality=85)
                    return self._send(200, out.getvalue(), 'image/jpeg')
                user = check_init_data(str(body.get('initData', '')))
                if not user:
                    return self._send(403, b'bad initData')
                img = card.render(name, pos, num, photo=photo, stats=st)
                uid = int(user['id'])
                store.upsert('users', ['id'], {'id': uid, 'name': user.get('first_name', ''), 'username': user.get('username', ''),
                                               'joined': dt.datetime.utcnow().isoformat()})
                store.upsert('cards', ['id'], {'id': uid, 'name': name, 'pos': pos, 'num': num,
                                               'made': dt.datetime.utcnow().isoformat()})
                r = tg('sendPhoto', files={'photo': ('karta.jpg', img, 'image/jpeg')}, chat_id=uid,
                       caption=f'🃏 <b>{name.upper()}</b> — {pos}{f" · #{num}" if num is not None else ""}\n'
                               'Kartangni do‘stlaringga ulash, bizni Instagram’da kuzat: @beruniy.fcc',
                       parse_mode='HTML', reply_markup=KB)
                return self._send(200 if r else 502, b'ok' if r else b'send failed')
            except Exception:
                traceback.print_exc()
                return self._send(400, b'bad request')
        if self.path != '/tg' or self.headers.get('X-Telegram-Bot-Api-Secret-Token') != SECRET:
            self.send_response(403)
            self.end_headers()
            return
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        self.send_response(200)
        self.end_headers()
        try:
            threading.Thread(target=handle, args=(json.loads(body),), daemon=True).start()
        except Exception:
            traceback.print_exc()

    def log_message(self, *a):
        pass


def main():
    store.init()
    if not TOKEN:
        print('BOT_TOKEN yo‘q — botni ishga tushirish uchun uni muhit o‘zgaruvchisiga qo‘shing.')
    tg_cmds = [{'command': 'start', 'description': 'Boshlash'}, {'command': 'karta', 'description': 'Futbolchi kartasi'},
               {'command': 'ovoz', 'description': 'Ovoz berish'}, {'command': 'qismlar', 'description': 'Serial qismlari'}]
    if BASE:
        if TOKEN:
            tg('setMyCommands', commands=tg_cmds)
            tg('setChatMenuButton', menu_button={'type': 'web_app', 'text': '🃏 Karta', 'web_app': {'url': WEBAPP_URL}})
            tg('setWebhook', url=BASE.rstrip('/') + '/tg', secret_token=SECRET,
               allowed_updates=['message', 'callback_query'], drop_pending_updates=False)
        port = int(os.environ.get('PORT', 10000))
        print('webhook mode on port', port)
        ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()
    else:
        tg('deleteWebhook')
        tg('setMyCommands', commands=tg_cmds)
        off = 0
        print('polling mode')
        while True:
            try:
                r = requests.get(f'{API}/getUpdates', params={'offset': off, 'timeout': 50}, timeout=60).json()
                for u in r.get('result', []):
                    off = u['update_id'] + 1
                    threading.Thread(target=handle, args=(u,), daemon=True).start()
            except Exception:
                traceback.print_exc()
                time.sleep(3)


if __name__ == '__main__':
    main()
