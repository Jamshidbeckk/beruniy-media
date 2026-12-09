"""Beruniy FC Telegram bot.

Features: player cards (Web App + chat), referral tiers (gold -> diamond), channel-subscription gate,
votes, daily quiz + leaderboard, match predictions, 5-a-side team image, series episodes + new-episode
broadcast, casting sign-up, weekly card pick, admin Web App panel.
Also: card prices, point shop with unlimited packs, card gifts, levels + achievements, New Year event
(1 Dec - 7 Jan: daily gift box, snow cards, event pack).

Env:
  BOT_TOKEN      token from @BotFather (set in host dashboard; never commit)
  ADMIN_IDS      comma-separated Telegram user ids
  CHANNEL        optional channel username (e.g. @beruniyfc) required before getting a card; bot must be admin there
  DATABASE_URL   optional Postgres URL (else SQLite)
  GITHUB_TOKEN / GITHUB_REPO  optional, admin video upload
  RENDER_EXTERNAL_URL / PUBLIC_URL  public base URL -> webhook + Web App
"""
import base64
import datetime as dt
import hashlib
import hmac
import io
import json
import os
import random
import re
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

import card
import store

TOKEN = os.environ.get('BOT_TOKEN', '')
API = f'https://api.telegram.org/bot{TOKEN}'
FILE_API = f'https://api.telegram.org/file/bot{TOKEN}'
ADMINS = {int(x) for x in re.findall(r'\d+', os.environ.get('ADMIN_IDS', ''))}
# BOT_MODE=full brings back every old feature; the default 'simple' mode only turns a code into a card
SIMPLE = os.environ.get('BOT_MODE', 'simple').strip().lower() != 'full'
PAY_TOKEN = os.environ.get('PAYMENT_TOKEN', '').strip()          # @BotFather -> Payments -> Click / Payme token
COURSE_PRICE = int(os.environ.get('COURSE_PRICE', '50000'))       # so'm
COURSE_CHAT = os.environ.get('COURSE_CHAT', '').strip()           # private channel/group of the course (bot is admin there)
CHANNEL = os.environ.get('CHANNEL', '').strip()
GH_TOKEN = os.environ.get('GITHUB_TOKEN', '')
GH_REPO = os.environ.get('GITHUB_REPO', 'Jamshidbeckk/beruniy-media')
BASE = (os.environ.get('PUBLIC_URL') or os.environ.get('RENDER_EXTERNAL_URL') or '').rstrip('/')
SECRET = hashlib.sha256(('wh' + TOKEN).encode()).hexdigest()[:32]
IG = 'https://www.instagram.com/beruniyfcc/'
HERE = os.path.dirname(__file__)
EPS = os.path.join(HERE, 'episodes.json')
WEB = os.path.join(HERE, 'web')
ASSETS = os.path.join(HERE, 'assets')
QUIZ = json.load(open(os.path.join(HERE, 'quiz.json'), encoding='utf-8'))
TZ = dt.timezone(dt.timedelta(hours=5))  # Tashkent
DIAMOND_AT = 3
BOT_USER = {'u': ''}
STATE = {}

WEBAPP_URL = BASE + '/app' if BASE else ''
ADMIN_URL = BASE + '/admin' if BASE else ''
B_CARD, B_VOTE, B_QUIZ, B_PRED = '🃏 Kartam', '🗳 Ovoz berish', '🧠 Viktorina', '🔮 Hisob taxmini'
B_TEAM, B_REF, B_EPS, B_TOP = '👥 Jamoam', '🎁 Do‘st taklif', '🎬 Serial', '🏆 Reyting'
B_PACK, B_DUEL = '📦 Kunlik paket', '⚔️ Duel'
B_APP = '🎮 BFC ilovasi'
B_NOPHOTO = '⏭ Rasmsiz davom etish'


def kb():
    # no reply keyboard: everything lives in the Mini App (menu button + inline button)
    return {'remove_keyboard': True}


def app_btn(text='🎮 BFC ilovasini ochish', tab=None):
    url = WEBAPP_URL + (f'?tab={tab}' if tab else '')
    return {'inline_keyboard': [[{'text': text, 'web_app': {'url': url}}]]} if WEBAPP_URL else None


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso():
    return now().isoformat(timespec='seconds')


# ---------------------------------------------------------------- telegram
def tg(method, files=None, **data):
    for k, v in list(data.items()):
        if isinstance(v, (dict, list)):
            data[k] = json.dumps(v, ensure_ascii=False)
    try:
        r = requests.post(f'{API}/{method}', data=data, files=files, timeout=120)
        j = r.json()
    except Exception as e:
        print('TG EXC', method, e)
        return None
    if not j.get('ok'):
        print('TG ERR', method, j.get('description'))
    return j.get('result')


def send(chat, text, **kw):
    return tg('sendMessage', chat_id=chat, text=text, parse_mode='HTML', disable_web_page_preview=True, **kw)


def is_admin(uid):
    return uid in ADMINS


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# ---------------------------------------------------------------- users / referrals / tiers
def register(u, ref=None):
    uid = u['id']
    new = not store.q('SELECT 1 FROM users WHERE id=?', (uid,), True)
    if new:
        store.upsert('users', ['id'], {'id': uid, 'name': u.get('first_name', ''), 'username': u.get('username', ''), 'joined': iso()})
    else:
        store.q('UPDATE users SET name=?, username=? WHERE id=?', (u.get('first_name', ''), u.get('username', ''), uid))
    try:
        touch_streak(uid)
    except Exception:
        traceback.print_exc()
    if new and ref and ref != uid and store.q('SELECT 1 FROM users WHERE id=?', (ref,), True):
        store.q('INSERT INTO refs (uid, ref_by, at) VALUES (?, ?, ?) ON CONFLICT (uid) DO NOTHING', (uid, ref, iso()))
        n = ref_count(ref)
        if n == DIAMOND_AT:
            send(ref, f'💎 Tabriklaymiz! {n} ta do‘stingiz qo‘shildi — kartangiz endi <b>BRILLIANT</b>!\n'
                      f'Yangi kartani olish uchun {B_CARD} ni bosing.')
        elif n < DIAMOND_AT:
            send(ref, f'🎁 Do‘stingiz <b>{esc(u.get("first_name", ""))}</b> botga qo‘shildi! '
                      f'Brilliant kartagacha yana {DIAMOND_AT - n} ta do‘st qoldi.')
        if len(team_members(ref)) < 4:
            store.q('INSERT INTO team (uid, member) VALUES (?, ?) ON CONFLICT DO NOTHING', (ref, uid))
    return new


def ref_count(uid):
    return int(store.q('SELECT COUNT(*) FROM refs WHERE ref_by=?', (uid,), True)[0][0])


def week_id(d=None):
    d = d or today()
    y, w, _ = d.isocalendar()
    return f'{y}-W{w:02d}'


def tier(uid):
    ch = store.kv_get('champion') or {}
    if ch.get('uid') == uid and ch.get('week') == week_id():
        return 'champion'
    return 'diamond' if ref_count(uid) >= DIAMOND_AT else 'neon'


# ---------------------------------------------------------------- streak (+1 to every stat per 7 straight days, max +5)
def touch_streak(uid):
    d = today()
    st = store.kv_get(f'streak:{uid}') or {}
    if st.get('last') == d.isoformat():
        return st
    n = st.get('n', 0) + 1 if st.get('last') == (d - dt.timedelta(days=1)).isoformat() else 1
    st = {'last': d.isoformat(), 'n': n}
    store.kv_set(f'streak:{uid}', st)
    if n % 7 == 0 and card_info(uid) and n // 7 <= 5:
        send(uid, f'🔥 {n} kun ketma-ket! Kartangizning har bir ko‘rsatkichi <b>+1</b> oshdi. Davom eting!')
    return st


EVO_STEP = 15  # duel wins per card evolution level


def evo(uid):
    w = store.q('SELECT COUNT(*) FROM duels WHERE winner=?', (uid,), True)[0][0] or 0
    lv = min(5, w // EVO_STEP)
    return {'lvl': lv, 'wins': w, 'next': None if lv >= 5 else (lv + 1) * EVO_STEP, 'max': 5}


def bonus(uid):
    return min(5, (store.kv_get(f'streak:{uid}') or {}).get('n', 0) // 7) + evo(uid)['lvl']


def eff_stats(uid, base):
    b = bonus(uid)
    return [min(99, x + b) for x in base] if base else base


def my_card(uid):
    c = card_info(uid)
    if not c:
        return None
    return dict(c, stats=eff_stats(uid, c.get('stats')), tier=tier(uid), skin=store.kv_get(f'skin:{uid}'))


def ref_link(uid):
    return f'https://t.me/{BOT_USER["u"]}?start=ref_{uid}'


def show_ref(chat, uid):
    n = ref_count(uid)
    left = max(0, DIAMOND_AT - n)
    status = '💎 Kartangiz BRILLIANT!' if not left else f'Brilliant kartagacha yana <b>{left}</b> ta do‘st kerak.'
    share = 'https://t.me/share/url?' + urllib.parse.urlencode({'url': ref_link(uid), 'text': '⚽ O‘z futbolchi kartangni yasa — Beruniy FC boti!'})
    send(chat, f'🎁 <b>Do‘stlaringni taklif qil</b>\n\nSening havolang:\n<code>{ref_link(uid)}</code>\n\n'
               f'Taklif qilganlaring: <b>{n}</b>\n{status}\n\n'
               f'Havola orqali kelgan do‘stlar avtomatik jamoangga qo‘shiladi 👥',
         reply_markup={'inline_keyboard': [[{'text': '📤 Do‘stlarga yuborish', 'url': share}]]})


# ---------------------------------------------------------------- channel gate
def channel_url():
    return f'https://t.me/{CHANNEL.lstrip("@")}' if CHANNEL else ''


def is_member(uid):
    if not CHANNEL:
        return True
    r = tg('getChatMember', chat_id=CHANNEL, user_id=uid)
    if r is None:
        return True  # bot not admin / channel misconfigured: don't block users
    return r.get('status') in ('creator', 'administrator', 'member') or bool(r.get('is_member'))


def ask_join(chat):
    send(chat, '📢 Kartani olish uchun avval kanalimizga obuna bo‘ling, keyin «✅ Tekshirish» ni bosing.',
         reply_markup={'inline_keyboard': [[{'text': '📢 Kanalga o‘tish', 'url': channel_url()}],
                                           [{'text': '✅ Tekshirish', 'callback_data': 'chk'}]]})


# ---------------------------------------------------------------- cards
def card_info(uid):
    return store.kv_get(f'card:{uid}')


def deliver_card(uid, name, pos, num, stats, photo=None, chat=None):
    chat = chat or uid
    t = tier(uid)
    img = card.render(name, pos, num, photo=photo, stats=eff_stats(uid, stats), tier=t, skin=store.kv_get(f'skin:{uid}'))
    store.upsert('cards', ['id'], {'id': uid, 'name': name, 'pos': pos, 'num': num, 'made': iso()})
    cap = (f'🃏 <b>{esc(name.upper())}</b> — {pos}{f" · #{num}" if num is not None else ""}'
           f'{"  💎" if t == "diamond" else ""}\n'
           'Kartangni do‘stlaringga ulash, bizni Instagram’da kuzat: @beruniyfcc')
    r = tg('sendPhoto', files={'photo': ('karta.jpg', img, 'image/jpeg')}, chat_id=chat, caption=cap, parse_mode='HTML',
           reply_markup=app_btn())
    fid = r['photo'][-1]['file_id'] if r and r.get('photo') else None
    store.kv_set(f'card:{uid}', {'name': name, 'pos': pos, 'num': num, 'stats': stats, 'fid': fid, 'made': iso()})
    return r


def ask_card(chat, uid):
    if WEBAPP_URL:
        return send(chat, '🃏 Kartangni yasash uchun tugmani bosing:',
                    reply_markup={'inline_keyboard': [[{'text': '🃏 Kartani yasash', 'web_app': {'url': WEBAPP_URL}}]]})
    if not is_member(uid):
        return ask_join(chat)
    STATE[uid] = {'step': 'card'}
    send(chat, 'Ismingiz, pozitsiyangiz va raqamingizni yozing.\n\nMasalan: <code>Jamshid, ST, 10</code>')


def card_text(chat, uid, text):
    p = card.parse(text)
    if not p:
        return send(chat, 'Masalan: <code>Jamshid, ST, 10</code>')
    STATE[uid] = {'step': 'stats', 'p': p}
    labs = card.labels_for(p[1])
    send(chat, '📊 6 ta ko‘rsatkichingizni yozing (1–99):\n' + '\n'.join(f'{i + 1}. {l}' for i, l in enumerate(labs)) +
         '\n\nMasalan: <code>88 85 76 82 45 79</code>')


def stats_text(chat, uid, text):
    nums = card.parse_stats(text)
    if not nums:
        return send(chat, '6 ta son yozing, har biri 1–99. Masalan: <code>88 85 76 82 45 79</code>')
    STATE[uid] = dict(STATE[uid], step='photo', stats=nums)
    send(chat, '📸 Endi rasmingizni yuboring — kartaga qo‘yaman.',
         reply_markup={'keyboard': [[{'text': B_NOPHOTO}]], 'resize_keyboard': True, 'one_time_keyboard': True})


def download_photo(m):
    ph = (m.get('photo') or [None])[-1]
    doc = m.get('document') or {}
    fid = ph['file_id'] if ph else (doc.get('file_id') if str(doc.get('mime_type', '')).startswith('image/') else None)
    fp = tg('getFile', file_id=fid) if fid else None
    return requests.get(f'{FILE_API}/{fp["file_path"]}', timeout=60).content if fp else None


# ---------------------------------------------------------------- votes
def poll_markup(p, counts):
    return {'inline_keyboard': [[{'text': f'{o}  ·  {counts.get(i, 0)}', 'callback_data': f'v:{p["id"]}:{i}'}]
                                for i, o in enumerate(p['opts'])]}


def counts_of(pid):
    return {int(o): int(n) for o, n in store.q('SELECT opt, COUNT(*) FROM votes WHERE poll=? GROUP BY opt', (pid,), True)}


def show_vote(chat):
    p = store.kv_get('poll')
    if not p:
        return send(chat, 'Hozir ochiq ovoz berish yo‘q. Yangi qism chiqishi bilan e’lon qilamiz! ⚽')
    send(chat, f'🗳 <b>{esc(p["q"])}</b>\n\nVariantni tanlang (o‘zgartirsa bo‘ladi):', reply_markup=poll_markup(p, counts_of(p['id'])))


def on_vote(cq, pid, opt):
    p = store.kv_get('poll')
    if not p or p['id'] != pid:
        return tg('answerCallbackQuery', callback_query_id=cq['id'], text='Bu ovoz berish yopilgan.')
    store.upsert('votes', ['poll', 'uid'], {'poll': pid, 'uid': cq['from']['id'], 'opt': opt})
    tg('answerCallbackQuery', callback_query_id=cq['id'], text=f'✅ Ovozingiz: {p["opts"][opt]}')
    m = cq.get('message')
    if m:
        tg('editMessageReplyMarkup', chat_id=m['chat']['id'], message_id=m['message_id'], reply_markup=poll_markup(p, counts_of(pid)))


def new_poll(q, opts):
    p = {'id': hashlib.md5((q + iso()).encode()).hexdigest()[:8], 'q': q, 'opts': opts[:10]}
    store.kv_set('poll', p)
    return p


# ---------------------------------------------------------------- quiz + leaderboard
def today():
    return now().astimezone(TZ).date()


def quiz_of(day):
    return QUIZ[(day.toordinal() * 7919) % len(QUIZ)]


def show_quiz(chat, uid):
    d = today()
    q = quiz_of(d)
    done = store.q('SELECT ok FROM quiz WHERE uid=? AND day=?', (uid, d.isoformat()), True)
    if done:
        ok = done[0][0]
        return send(chat, f'🧠 Bugungi savolga javob bergansiz — {"✅ to‘g‘ri (+10)" if ok else "❌ noto‘g‘ri"}.\n'
                          f'To‘g‘ri javob: <b>{esc(q["o"][q["a"]])}</b>\n\nErtaga yangi savol! {B_TOP}')
    order = list(range(len(q['o'])))
    random.Random(d.toordinal()).shuffle(order)
    send(chat, f'🧠 <b>Kunning savoli</b>\n\n{esc(q["q"])}\n\nTo‘g‘ri javob = +10 ball',
         reply_markup={'inline_keyboard': [[{'text': q['o'][i], 'callback_data': f'q:{d.isoformat()}:{i}'}] for i in order]})


def on_quiz(cq, day, i):
    uid = cq['from']['id']
    d = today().isoformat()
    if day != d:
        return tg('answerCallbackQuery', callback_query_id=cq['id'], text='Bu savol eskirgan — bugungisini oching.')
    if store.q('SELECT 1 FROM quiz WHERE uid=? AND day=?', (uid, d), True):
        return tg('answerCallbackQuery', callback_query_id=cq['id'], text='Siz allaqachon javob bergansiz.')
    q = quiz_of(today())
    ok = int(i == q['a'])
    store.q('INSERT INTO quiz (uid, day, ok) VALUES (?, ?, ?)', (uid, d, ok))
    if ok:
        store.add_points(uid, quiz=10)
    tg('answerCallbackQuery', callback_query_id=cq['id'], text='✅ To‘g‘ri! +10 ball' if ok else '❌ Noto‘g‘ri')
    m = cq.get('message')
    if m:
        tg('editMessageText', chat_id=m['chat']['id'], message_id=m['message_id'], parse_mode='HTML',
           text=f'🧠 {esc(q["q"])}\n\n{"✅ To‘g‘ri! +10 ball" if ok else "❌ Noto‘g‘ri."}\n'
                f'Javob: <b>{esc(q["o"][q["a"]])}</b>\n\nErtaga yangi savol!')


def leaderboard(limit=10):
    return store.q('SELECT p.uid, u.name, p.quiz + p.pred AS s FROM points p LEFT JOIN bfc_users u ON u.id = p.uid '
                   'ORDER BY s DESC LIMIT ?', (limit,), True)


def show_top(chat, uid):
    rows = leaderboard()
    medal = ['🥇', '🥈', '🥉']
    lines = [f'{medal[i] if i < 3 else f"{i + 1}."} {esc(n or "—")} — <b>{s}</b>' for i, (u, n, s) in enumerate(rows)]
    me = store.q('SELECT quiz, pred FROM points WHERE uid=?', (uid,), True)
    my = f'\n\nSizda: <b>{sum(me[0])}</b> ball (viktorina/duel {me[0][0]}, taxmin {me[0][1]})' if me else '\n\nHali ballingiz yo‘q.'
    send(chat, '🏆 <b>Reyting</b> (viktorina, duel + hisob taxmini)\n\n' + ('\n'.join(lines) or 'Hali hech kim yo‘q.') + my)


# ---------------------------------------------------------------- predictions
def open_matches():
    return store.q('SELECT id, home, away, kickoff FROM matches WHERE result IS NULL AND kickoff > ? ORDER BY kickoff', (iso(),), True)


def fmt_ko(k):
    return dt.datetime.fromisoformat(k).astimezone(TZ).strftime('%d.%m %H:%M')


def show_pred(chat, uid):
    ms = open_matches()
    if not ms:
        return send(chat, '🔮 Hozir taxmin uchun o‘yin yo‘q. Tez orada qo‘shamiz!')
    mine = {m: (h, a) for m, h, a in store.q('SELECT mid, h, a FROM preds WHERE uid=?', (uid,), True)}
    rows = [[{'text': f'{h} – {a} · {fmt_ko(k)}' + (f'  ✅ {mine[i][0]}:{mine[i][1]}' if i in mine else ''),
              'callback_data': f'pm:{i}'}] for i, h, a, k in ms]
    send(chat, '🔮 <b>Hisobni taxmin qiling</b>\nAniq hisob = 5 ball, g‘olibni topish = 2 ball.\nO‘yinni tanlang:',
         reply_markup={'inline_keyboard': rows})


def pick_match(chat, uid, mid):
    m = store.q('SELECT home, away, kickoff FROM matches WHERE id=? AND result IS NULL', (mid,), True)
    if not m or m[0][2] <= iso():
        return send(chat, 'Bu o‘yinga taxmin qabul qilinmaydi.')
    STATE[uid] = {'step': 'pred', 'mid': mid}
    send(chat, f'⚽ <b>{esc(m[0][0])} – {esc(m[0][1])}</b>\nHisobni yozing, masalan: <code>2:1</code>')


def pred_text(chat, uid, text):
    mid = STATE[uid]['mid']
    mm = re.search(r'(\d{1,2})\s*[:\-–]\s*(\d{1,2})', text)
    if not mm:
        return send(chat, 'Hisobni shunday yozing: <code>2:1</code>')
    m = store.q('SELECT home, away, kickoff FROM matches WHERE id=? AND result IS NULL', (mid,), True)
    STATE.pop(uid, None)
    if not m or m[0][2] <= iso():
        return send(chat, 'O‘yin boshlanib ketdi — taxmin qabul qilinmadi.')
    store.upsert('preds', ['mid', 'uid'], {'mid': mid, 'uid': uid, 'h': int(mm[1]), 'a': int(mm[2]), 'pts': None})
    send(chat, f'✅ Taxmin qabul qilindi: <b>{esc(m[0][0])} {mm[1]}:{mm[2]} {esc(m[0][1])}</b>\nNatija chiqqach ballaringizni yozaman!',
         reply_markup=kb())


def settle(mid, h, a):
    m = store.q('SELECT home, away FROM matches WHERE id=?', (mid,), True)
    if not m:
        return 0
    store.q('UPDATE matches SET result=? WHERE id=?', (f'{h}:{a}', mid))
    sgn = (h > a) - (h < a)
    n = 0
    for uid, ph, pa in store.q('SELECT uid, h, a FROM preds WHERE mid=?', (mid,), True):
        pts = 5 if (ph, pa) == (h, a) else (2 if ((ph > pa) - (ph < pa)) == sgn else 0)
        if str(mid).startswith('ts'):
            pts *= 2  # real-match day: double reward
        store.q('UPDATE preds SET pts=? WHERE mid=? AND uid=?', (pts, mid, uid))
        if pts:
            store.add_points(uid, pred=pts)
        send(uid, f'⚽ {esc(m[0][0])} {h}:{a} {esc(m[0][1])}\nSizning taxmin: {ph}:{pa} → <b>+{pts} ball</b>')
        n += 1
        time.sleep(0.04)
    return n


# ---------------------------------------------------------------- team
def team_members(uid):
    return [r[0] for r in store.q('SELECT member FROM team WHERE uid=?', (uid,), True)]


def show_team(chat, uid):
    me = card_info(uid)
    if not me:
        return send(chat, f'👥 Jamoa tuzish uchun avval o‘z kartangizni yasang: {B_CARD}')
    mem = [m for m in team_members(uid) if card_info(m)][:4]
    cards = [my_card(uid)] + [my_card(m) for m in mem]
    img = card.team_image(cards)
    names = ', '.join(esc(c['name']) for c in cards[1:]) or 'hali yo‘q'
    tg('sendPhoto', files={'photo': ('jamoa.jpg', img, 'image/jpeg')}, chat_id=chat, parse_mode='HTML',
       caption=f'👥 <b>{esc(me["name"].upper())} jamoasi</b> ({len(cards)}/5)\nJamoadoshlar: {names}\n\n'
               f'Sening jamoa kodingiz: <code>{uid}</code>',
       reply_markup={'inline_keyboard': [[{'text': '➕ Kod bilan qo‘shish', 'callback_data': 'tadd'},
                                          {'text': '🎁 Taklif havolasi', 'callback_data': 'ref'}]]})


def team_add(chat, uid, text):
    STATE.pop(uid, None)
    m = re.search(r'\d{5,15}', text)
    if not m:
        return send(chat, 'Kodni raqam ko‘rinishida yozing.', reply_markup=kb())
    fid = int(m[0])
    if fid == uid or not card_info(fid):
        return send(chat, 'Bu kod bo‘yicha karta topilmadi (do‘stingiz avval karta yasashi kerak).', reply_markup=kb())
    if len(team_members(uid)) >= 4 and fid not in team_members(uid):
        return send(chat, 'Jamoa to‘la (5/5).', reply_markup=kb())
    store.q('INSERT INTO team (uid, member) VALUES (?, ?) ON CONFLICT DO NOTHING', (uid, fid))
    send(chat, f'✅ {esc(card_info(fid)["name"])} jamoangizga qo‘shildi!', reply_markup=kb())
    show_team(chat, uid)


# ---------------------------------------------------------------- series
def episodes(all_=False):
    try:
        eps = json.load(open(EPS, encoding='utf-8'))
    except Exception:
        return []
    t = now().replace(tzinfo=None).isoformat()
    return eps if all_ else [e for e in eps if e.get('release', '') <= t]


def show_eps(chat):
    eps = episodes()
    if not eps:
        return send(chat, 'Qismlar tez orada qo‘shiladi.')
    send(chat, '🎬 <b>«Noldan yulduzgacha»</b> — qismni tanlang:',
         reply_markup={'inline_keyboard': [[{'text': f'▶ {e["n"]}-qism · {e["title"]}', 'callback_data': f'e:{e["n"]}'}] for e in eps]})


def send_ep(chat, n):
    e = next((e for e in episodes() if str(e['n']) == str(n)), None)
    if not e:
        return send(chat, 'Qism topilmadi.')
    cap = f'🎬 <b>{e["n"]}-qism · {esc(e["title"])}</b>\n{esc(e.get("text", ""))}\n\nInstagram: {e.get("instagram") or IG}'
    cache = store.kv_get(f'fid:{e["video"]}')
    if cache:
        return tg('sendVideo', chat_id=chat, video=cache, caption=cap, parse_mode='HTML', supports_streaming=True)
    tg('sendChatAction', chat_id=chat, action='upload_video')
    data = requests.get(e['video'], timeout=120).content
    r = tg('sendVideo', files={'video': (f'qism{e["n"]}.mp4', data, 'video/mp4')}, chat_id=chat, caption=cap,
           parse_mode='HTML', supports_streaming=True, width=1080, height=1920)
    if r and r.get('video'):
        store.kv_set(f'fid:{e["video"]}', r['video']['file_id'])


def broadcast(text, markup=None):
    ids = [r[0] for r in store.q('SELECT id FROM users', (), True)]
    ok = 0
    for i in ids:
        if send(i, text, **({'reply_markup': markup} if markup else {})):
            ok += 1
        time.sleep(0.05)
    return ok, len(ids)


def notify_episode(n):
    e = next((e for e in episodes(True) if str(e['n']) == str(n)), None)
    if not e:
        return None
    return broadcast(f'🔥 <b>«Noldan yulduzgacha» — {e["n"]}-qism chiqdi!</b>\n{esc(e.get("text", ""))}',
                     {'inline_keyboard': [[{'text': f'▶ {e["n"]}-qismni ko‘rish', 'callback_data': f'e:{e["n"]}'}]]})



# ---------------------------------------------------------------- daily pack + collection
POOL = json.load(open(os.path.join(HERE, 'pool.json'), encoding='utf-8'))
RAR = [('silver', 65, (60, 78)), ('gold', 28, (74, 88)), ('diamond', 7, (85, 97)), ('snow', 0, (88, 99)), ('legend', 0, (93, 99))]
POOL_BY = {it['id']: it for it in POOL}
RAR_UZ = {'silver': '⚪ ODDIY', 'gold': '🟡 OLTIN', 'diamond': '💎 BRILLIANT', 'snow': '❄️ YANGI YIL', 'legend': '🟣 AFSONAVIY'}
RORDER = {'legend': -1, 'snow': 0, 'diamond': 1, 'gold': 2, 'silver': 3}


def get_item(iid):
    return POOL_BY.get(iid) or (store.kv_get('xitems') or {}).get(iid)


def item_stats(item, rarity):
    if item.get('stats'):
        return list(item['stats'])
    lo, hi = next(r[2] for r in RAR if r[0] == rarity)
    rnd = random.Random(f'{item["id"]}|{rarity}')
    return [rnd.randint(lo, hi) for _ in range(6)]


def open_pack(chat, uid):
    d = today().isoformat()
    done = store.q('SELECT item FROM packs WHERE uid=? AND day=?', (uid, d), True)
    if done:
        return send(chat, '📦 Bugungi paketingizni ochib bo‘lgansiz. Ertaga yangisi! Hozircha 📚 kolleksiyangizni ko‘ring.',
                    reply_markup={'inline_keyboard': [[{'text': '📚 Kolleksiyam', 'callback_data': 'coll'}]]})
    rnd = random.Random()
    rarity = rnd.choices([r[0] for r in RAR], [r[1] for r in RAR])[0]
    item = rnd.choice(POOL)
    st = item_stats(item, rarity)
    store.q('INSERT INTO packs (uid, day, item) VALUES (?, ?, ?)', (uid, d, f'{item["id"]}:{rarity}'))
    key = f'{item["id"]}:{rarity}'
    store.q('INSERT INTO coll (uid, item, rarity, cnt) VALUES (?, ?, ?, 1) ON CONFLICT (uid, item) DO UPDATE SET cnt = bfc_coll.cnt + 1',
            (uid, key, rarity))
    img = card.render(item['name'], item['pos'], item['num'], stats=st, tier=rarity)
    n = store.q('SELECT COUNT(*) FROM coll WHERE uid=?', (uid,), True)[0][0]
    tg('sendPhoto', files={'photo': ('paket.jpg', img, 'image/jpeg')}, chat_id=chat, parse_mode='HTML',
       caption=f'📦 <b>Paket ochildi!</b>\n{RAR_UZ[rarity]} — <b>{esc(item["name"])}</b> · {item["pos"]} · {round(sum(st) / 6)}'
               f'{"  ⭐ serial qahramoni!" if item.get("star") else ""}\n\nKolleksiyangizda: {n}/{len(POOL) * 3} ta karta. Ertaga yangi paket!',
       reply_markup={'inline_keyboard': [[{'text': '📚 Kolleksiyam', 'callback_data': 'coll'}, {'text': '⚔️ Duel', 'callback_data': 'duel'}]]})


def show_coll(chat, uid):
    rows = store.q('SELECT item, rarity, cnt FROM coll WHERE uid=?', (uid,), True)
    if not rows:
        return send(chat, '📚 Kolleksiyangiz bo‘sh. 📦 Paket ochib boshlang!')
    by = {it['id']: it for it in POOL}
    order = RORDER
    rows = sorted(rows, key=lambda r: (order.get(r[1], 9), r[0]))
    lines = []
    for key, rar, cnt in rows[:40]:
        it = by.get(key.split(':')[0])
        if it:
            lines.append(f'{RAR_UZ[rar].split()[0]} {esc(it["name"])} · {it["pos"]} · {round(sum(item_stats(it, rar)) / 6)}{f"  ×{cnt}" if cnt > 1 else ""}')
    cnt = {r: sum(1 for x in rows if x[1] == r) for r in order}
    send(chat, f'📚 <b>Kolleksiyangiz</b> — {len(rows)}/{len(POOL) * 3}\n❄️ {cnt["snow"]} · 💎 {cnt["diamond"]} · 🟡 {cnt["gold"]} · ⚪ {cnt["silver"]}\n\n' + '\n'.join(lines))


# ---------------------------------------------------------------- duels
DUEL_LIMIT = 15


def duel_menu(chat, uid):
    if not card_info(uid):
        return send(chat, f'⚔️ Duel uchun avval o‘z kartangizni yasang: {B_CARD}')
    left = DUEL_LIMIT - store.q('SELECT COUNT(*) FROM duels WHERE a=? AND day=?', (uid, today().isoformat()), True)[0][0]
    send(chat, f'⚔️ <b>Kartalar dueli</b>\n3 raund: har raundda tasodifiy ko‘rsatkich solishtiriladi. G‘olib +5 ball!\nBugun qolgan duellar: <b>{max(0, left)}</b>',
         reply_markup={'inline_keyboard': [[{'text': '🎲 Tasodifiy raqib', 'callback_data': 'dr'}],
                                           [{'text': '🔢 Do‘stni kod bilan chaqirish', 'callback_data': 'dc'}]]})


def duel_image(a, b, res, win):
    from PIL import Image, ImageDraw, ImageFont
    W_, H_ = 1080, 1350
    im = Image.new('RGB', (W_, H_), (8, 9, 12))
    d = ImageDraw.Draw(im)
    for i, (c, x) in enumerate([(a, 265), (b, 815)]):
        ci = Image.open(io.BytesIO(card.render(c['name'], c['pos'], c.get('num'), stats=c.get('stats'), tier=c.get('tier', 'neon'), skin=c.get('skin')))).convert('RGB').crop((110, 70, 970, 1280))
        ci.thumbnail((400, 600))
        im.paste(ci, (int(x - ci.width / 2), 170))
        if (i == 0) != win:
            ov = Image.new('RGBA', ci.size, (0, 0, 0, 150))
            im.paste(Image.alpha_composite(ci.convert('RGBA'), ov).convert('RGB'), (int(x - ci.width / 2), 170))
    fA = ImageFont.truetype(os.path.join(ASSETS, 'Anton.ttf'), 120)
    fM = ImageFont.truetype(os.path.join(ASSETS, 'Montserrat.ttf'), 40)
    try:
        fM.set_variation_by_axes([800])
    except Exception:
        pass
    d.text((540 - d.textlength('VS', font=fA) / 2, 380), 'VS', font=fA, fill=(255, 45, 70))
    t = 'G‘ALABA!' if win else 'MAG‘LUBIYAT'
    d.text((540 - d.textlength(t, font=fA) / 2, 20), t, font=fA, fill=(255, 45, 70) if win else (255, 80, 80))
    y = 880
    for lab, va, vb in res:
        s = f'{lab}:  {va}  —  {vb}'
        d.text((540 - d.textlength(s, font=fM) / 2, y), s, font=fM, fill=(255, 45, 70) if va > vb else (230, 230, 235))
        y += 80
    s = '@BERUNIYFCC'
    d.text((540 - d.textlength(s, font=fM) / 2, H_ - 90), s, font=fM, fill=(255, 45, 70))
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=90)
    return out.getvalue()


def run_duel(chat, uid, opp):
    d = today().isoformat()
    if store.q('SELECT COUNT(*) FROM duels WHERE a=? AND day=?', (uid, d), True)[0][0] >= DUEL_LIMIT:
        return send(chat, f'⚔️ Bugungi {DUEL_LIMIT} ta duel tugadi. Ertaga davom etamiz!')
    me, op = card_info(uid), card_info(opp)
    if not me or not op:
        return send(chat, 'Raqibning kartasi topilmadi.')
    me, op = my_card(uid), my_card(opp)
    sa = me.get('stats') or [75] * 6
    sb = op.get('stats') or [75] * 6
    labs = card.labels_for(me['pos'])
    rnd = random.Random()
    idx = rnd.sample(range(6), 3)
    res, wa = [], 0
    for i in idx:
        va, vb = sa[i] + rnd.randint(-6, 6), sb[i] + rnd.randint(-6, 6)
        if va == vb:
            va += 1
        res.append((labs[i], va, vb))
        wa += va > vb
    win = wa >= 2
    store.q('INSERT INTO duels (id, a, b, winner, day, at) VALUES (?, ?, ?, ?, ?, ?)',
            (hashlib.md5(f'{uid}{opp}{iso()}{rnd.random()}'.encode()).hexdigest()[:10], uid, opp, uid if win else opp, d, iso()))
    store.add_points(uid if win else opp, quiz=5)
    img = duel_image(me, op, res, win)
    tg('sendPhoto', files={'photo': ('duel.jpg', img, 'image/jpeg')}, chat_id=chat, parse_mode='HTML',
       caption=f'⚔️ <b>{esc(me["name"])}</b> vs <b>{esc(op["name"])}</b> — {"🏆 Siz yutdingiz! +5 ball" if win else "😤 Raqib yutdi (+5 ball unga)"}',
       reply_markup={'inline_keyboard': [[{'text': '🔁 Yana duel', 'callback_data': 'dr'}]]})
    send(opp, f'⚔️ <b>{esc(me["name"])}</b> sizning kartangizni duelga chaqirdi — '
              f'{"u yutdi 😤 Qasos oling: ⚔️ Duel" if win else "siz yutdingiz! 🏆 +5 ball"}')


def duel_random(chat, uid):
    rows = store.q("SELECT k FROM kv WHERE k LIKE 'card:%' AND k <> ?", (f'card:{uid}',), True)
    if not rows:
        return send(chat, 'Hozircha raqib yo‘q — do‘stlaringizni taklif qiling! 🎁')
    run_duel(chat, uid, int(random.choice(rows)[0].split(':')[1]))


# ---------------------------------------------------------------- Instagram comment codes
def redeem_code(chat, uid, code):
    p = store.kv_get(f'igcode:{code}')
    if not p:
        return False
    url = WEBAPP_URL + '?' + urllib.parse.urlencode({k: v for k, v in {'n': p.get('name'), 'p': p.get('pos'), 'k': p.get('num')}.items() if v})
    send(chat, f'🎉 Kod qabul qilindi! <b>{esc(p.get("name", ""))}</b>, kartang tayyorlanmoqda — ko‘rsatkichlaringni kiritib, rasmingni qo‘sh:',
         reply_markup={'inline_keyboard': [[{'text': '🃏 Kartamni ochish', 'web_app': {'url': url}}]]})
    return True


# ---------------------------------------------------------------- admin actions (chat + web panel)
def admin_action(uid, a, b):
    if a == 'promo_list':
        rows = []
        for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'promo:%'", (), True):
            p = json.loads(v)
            if p:
                rows.append(dict(p, code=k.split(':', 1)[1]))
        return {'promos': sorted(rows, key=lambda p: p.get('at', ''), reverse=True)}
    if a == 'promo_new':
        code = re.sub(r'[^A-Z0-9_-]', '', str(b.get('code') or '').upper())[:20]
        if len(code) < 3:
            return {'error': 'Kod kamida 3 belgi'}
        try:
            pts, mx = int(b.get('pts') or 0), int(b.get('max') or 1)
        except ValueError:
            return {'error': 'Raqamlarni to‘g‘ri yozing'}
        crd = b.get('card') if b.get('card') in ('silver', 'gold', 'diamond', 'legend') else None
        if not pts and not crd:
            return {'error': 'Ball yoki karta tanlang'}
        store.kv_set(f'promo:{code}', {'pts': pts, 'card': crd, 'max': max(1, mx), 'used': 0, 'until': b.get('until') or None, 'at': iso()})
        return {'ok': True}
    if a == 'promo_del':
        store.kv_set(f'promo:{b.get("code")}', None)
        return {'ok': True}
    if a == 'sponsor':
        if 'text' in b:
            store.kv_set('sponsor', {'on': bool(b.get('on')), 'text': (b.get('text') or '')[:120], 'sub': (b.get('sub') or '')[:120],
                                     'img': (b.get('img') or '')[:500], 'url': (b.get('url') or '')[:500]})
        return {'sponsor': store.kv_get('sponsor') or {}, 'clicks': store.kv_get('sp_clicks') or 0}
    if a == 'live_new':
        opts = [o.strip() for o in b.get('opts', []) if o.strip()]
        if not (b.get('q') or '').strip() or len(opts) < 2:
            return {'error': 'Savol va kamida 2 variant kerak'}
        mins = max(1, min(120, int(b.get('mins') or 10)))
        store.kv_set('live', {'id': os.urandom(3).hex(), 'q': b['q'].strip()[:200], 'opts': opts[:6], 'status': 'open', 'reward': int(b.get('reward') or 20),
                              'until': (now() + dt.timedelta(minutes=mins)).isoformat(timespec='seconds'), 'ans': {}})
        if b.get('notify'):
            threading.Thread(target=broadcast, args=(f'🔴 <b>JONLI SAVOL:</b> {esc(b["q"].strip())}\n{mins} daqiqa ichida javob ber — to‘g‘ri topsang +{int(b.get("reward") or 20)} ball!',
                                                     app_btn('🔴 Javob berish', 'games')), daemon=True).start()
        return {'ok': True}
    if a == 'live_get':
        L = store.kv_get('live') or {}
        return {'live': {k: L.get(k) for k in ('q', 'opts', 'status', 'until', 'correct', 'reward')} if L else None, 'n': len(L.get('ans') or {}),
                'dist': [sum(1 for v in (L.get('ans') or {}).values() if v == i) for i in range(len(L.get('opts') or []))]}
    if a == 'live_resolve':
        with MKT_LOCK:
            L = store.kv_get('live') or {}
            if not L or L.get('status') == 'done':
                return {'error': 'Ochiq savol yo‘q'}
            c = int(b.get('correct'))
            L.update(status='done', correct=c)
            store.kv_set('live', L)
        win = [int(u) for u, v in (L.get('ans') or {}).items() if v == c]
        for u in win:
            store.add_points(u, quiz=L.get('reward', 20))
        threading.Thread(target=lambda: [send(u, f'✅ Jonli savolga to‘g‘ri javob berdingiz! +{L.get("reward", 20)} ball') or time.sleep(0.05) for u in win], daemon=True).start()
        return {'ok': True, 'winners': len(win)}
    if a == 'live_clear':
        store.kv_set('live', None)
        return {'ok': True}
    if a == 'totw_set':
        cands = {}
        for line in str(b.get('text') or '').splitlines():
            m = re.match(r'\s*(GK|DEF|MID|FWD)\s*[:\-]\s*(.+)', line, re.I)
            if m:
                cands.setdefault(m.group(1).upper(), []).append(m.group(2).strip()[:24])
        for pos, k in TOTW_SLOTS:
            if len(cands.get(pos, [])) < k:
                return {'error': f'{pos} uchun kamida {k} ta nomzod kerak'}
        store.kv_set('totw', {'title': (b.get('title') or 'Haftaning jamoasi')[:40], 'cands': cands, 'votes': {}, 'open': True, 'at': iso()})
        return {'ok': True}
    if a == 'totw_get':
        T = store.kv_get('totw') or {}
        return {'totw': {'title': T.get('title'), 'n': len(T.get('votes') or {}), 'open': T.get('open', True), 'result': totw_result(T) if T.get('cands') else None}}
    if a == 'totw_close':
        T = store.kv_get('totw') or {}
        if not T.get('cands'):
            return {'error': 'Ovoz berish yo‘q'}
        T['open'] = False
        store.kv_set('totw', T)
        img = totw_image(T)
        if b.get('post') and CHANNEL:
            tg('sendPhoto', files={'photo': ('jamoa.jpg', img, 'image/jpeg')}, chat_id=CHANNEL, caption=f'⭐ <b>{esc(T.get("title") or "Haftaning jamoasi")}</b> — muxlislar ovozi bilan! Sen ham ovoz ber 👇',
               parse_mode='HTML', reply_markup={'inline_keyboard': [[{'text': '🗳 Ovoz berish', 'url': f'https://t.me/{BOT_USER["u"]}?start=totw'}]]})
        return {'ok': True, 'img': b64img(img)}
    if a == 'holidays':
        if 'list' in b:
            hs = []
            for h in b.get('list') or []:
                if h.get('name') and h.get('start') and h.get('end'):
                    hs.append({'id': h.get('id') or os.urandom(3).hex(), 'name': h['name'][:40], 'emoji': (h.get('emoji') or '🎉')[:4],
                               'start': h['start'], 'end': h['end'], 'gift': int(h.get('gift') or 100)})
            store.kv_set('holidays', hs)
        return {'custom': store.kv_get('holidays') or [], 'all': holidays(), 'now': holiday_now()}
    if a == 'broadcast2':
        txt = (b.get('text') or '').strip()
        if not txt:
            return {'error': 'Matn bo‘sh'}
        threading.Thread(target=broadcast2, args=(esc(txt), (b.get('img') or '').strip() or None, (b.get('btn') or '').strip() or None,
                                                  (b.get('url') or '').strip() or None), daemon=True).start()
        return {'ok': True, 'queued': store.q('SELECT COUNT(*) FROM users', (), True)[0][0]}
    if a == 'autopost':
        if 'on' in b:
            store.kv_set('ap_on', {'on': bool(b.get('on'))})
        if b.get('now'):
            return autopost(force=True) or {'ok': False}
        return {'on': (store.kv_get('ap_on') or {}).get('on', True), 'last': store.kv_get('ap_done')}
    if a == 'season_info':
        return {'last': store.kv_get('season_last'), 'refc': ref_contest(), 'refc_last': store.kv_get('refc_last'), 'theme': theme_week()}
    if a == 'stats2':
        return admin_stats()
    if a == 'ad_cfg':
        if 'int' in b:
            v = re.sub(r'[^A-Za-z0-9_-]', '', str(b.get('int') or ''))[:30]
            store.kv_set('ad_int', v)
            store.kv_set('ad_gap', max(5, min(720, int(b.get('gap') or 30))))
            store.kv_set('ad_rw', max(1, min(100000, int(b.get('rw') or AD_REWARD))))
            store.kv_set('ad_lim', max(1, min(100, int(b.get('lim') or AD_LIMIT))))
        return {'int': store.kv_get('ad_int') or '', 'gap': store.kv_get('ad_gap') or 30, 'reward_block': AD_BLOCK, 'rw': ad_reward_amt(), 'lim': ad_limit()}
    if a == 'fx':
        return {'src': fx_sources(), 'last': store.kv_get('fx_last')}
    if a == 'fx_set':
        ids = lambda s: [x for x in re.split(r'[\s,]+', str(s or '')) if x.isdigit()][:10]
        store.kv_set('fx_src', {'leagues': ids(b.get('leagues')), 'teams': ids(b.get('teams'))})
        return {'ok': True, 'src': fx_sources()}
    if a == 'fx_sync':
        return dict(fx_sync(), ok=True)
    if a == 'refund':
        p = store.kv_get(f'pay:{b.get("cid")}')
        if not p:
            return {'error': 'To‘lov topilmadi'}
        r = tg('refundStarPayment', user_id=p['uid'], telegram_payment_charge_id=p['cid'])
        return {'ok': bool(r)} if r else {'error': 'Qaytarib bo‘lmadi (allaqachon qaytarilgan bo‘lishi mumkin)'}
    if a == 'users_find':
        qq = (b.get('q') or '').strip().lstrip('@')
        if qq.isdigit():
            rows = store.q('SELECT id, name, username FROM users WHERE id=?', (int(qq),), True)
        elif qq:
            rows = store.q('SELECT id, name, username FROM users WHERE LOWER(name) LIKE ? OR LOWER(username) LIKE ? LIMIT 20',
                           (f'%{qq.lower()}%', f'%{qq.lower()}%'), True)
        else:
            rows = store.q('SELECT id, name, username FROM users ORDER BY joined DESC LIMIT 20', (), True)
        return {'users': [{'id': i, 'name': n, 'username': u, 'points': balance(i), 'card': (card_info(i) or {}).get('name')} for i, n, u in rows]}
    if a == 'give_points':
        try:
            to, amt = int(b.get('uid')), int(b.get('amount'))
        except (TypeError, ValueError):
            return {'error': 'Miqdorni raqam bilan yozing'}
        if amt == 0 or abs(amt) > 100000:
            return {'error': 'Miqdor 1 dan 100000 gacha (minus bilan ayirish mumkin)'}
        if not store.q('SELECT 1 FROM users WHERE id=?', (to,), True):
            return {'error': 'Foydalanuvchi topilmadi'}
        note = (b.get('note') or '').strip()[:200]
        store.add_points(to, quiz=amt)
        log = [{'to': uname(to), 'uid': to, 'amt': amt, 'note': note, 'at': now().astimezone(TZ).strftime('%d.%m %H:%M')}] + (store.kv_get('gives') or [])
        store.kv_set('gives', log[:40])
        if b.get('notify') and amt > 0:
            threading.Thread(target=send, args=(to, f'🎁 Sizga <b>{amt} ball</b> sovg‘a qilindi!' + (f'\n{esc(note)}' if note else '')),
                             kwargs={'reply_markup': app_btn()}, daemon=True).start()
        return {'ok': True, 'balance': balance(to)}
    if a == 'gives':
        return {'gives': store.kv_get('gives') or []}
    if a == 'pool':
        xi = store.kv_get('xitems') or {}
        return {'pool': [{'id': it['id'], 'name': it['name'], 'pos': it['pos'], 'num': it.get('num'), 'star': bool(it.get('star')), 'special': False} for it in POOL] +
                        [{'id': k, 'name': v['name'], 'pos': v['pos'], 'num': v.get('num'), 'star': True, 'special': True} for k, v in xi.items()]}
    if a == 'item_new':
        name = (b.get('name') or '').strip()[:16]
        pos = (b.get('pos') or '').strip().upper()[:3]
        try:
            stats = [max(1, min(99, int(x))) for x in b.get('stats', [])]
            num = int(b['num']) if str(b.get('num') or '').strip() else None
        except (TypeError, ValueError):
            return {'error': 'Ko‘rsatkichlar raqam bo‘lishi kerak'}
        if not name or not pos or len(stats) != 6:
            return {'error': 'Ism, pozitsiya va 6 ta ko‘rsatkich kerak'}
        xi = store.kv_get('xitems') or {}
        iid = 'x' + os.urandom(3).hex()
        xi[iid] = {'id': iid, 'name': name, 'pos': pos, 'num': num, 'stats': stats, 'star': True, 'special': True}
        store.kv_set('xitems', xi)
        return {'ok': True, 'id': iid}
    if a == 'item_preview':
        it = get_item(b.get('id', ''))
        if not it:
            return {'error': 'Karta topilmadi'}
        return {'img': b64img(card.render(it['name'], it['pos'], it.get('num'), stats=item_stats(it, b.get('rarity', 'gold')), tier=b.get('rarity', 'gold')))}
    if a == 'auc_new':
        it = get_item(b.get('id', ''))
        rar = b.get('rarity')
        if not it or rar not in RORDER:
            return {'error': 'Karta va noyoblikni tanlang'}
        try:
            start, step, hours = int(b.get('start')), int(b.get('step') or 5), float(b.get('hours'))
        except (TypeError, ValueError):
            return {'error': 'Narx va muddat raqam bo‘lishi kerak'}
        if start < 1 or step < 1 or not (0.1 <= hours <= 168):
            return {'error': 'Narx ≥1, qadam ≥1, muddat 0.1–168 soat'}
        aid = os.urandom(5).hex()
        ends = (now() + dt.timedelta(hours=hours)).isoformat(timespec='seconds')
        store.q('INSERT INTO auctions (id, item, rarity, start, step, ends, top_bid, top_uid, bids, status, created) VALUES (?, ?, ?, ?, ?, ?, 0, NULL, 0, ?, ?)',
                (aid, f"{it['id']}:{rar}", rar, start, step, ends, 'open', iso()))
        if b.get('notify'):
            threading.Thread(target=broadcast, args=(f'🔨 <b>Auksion ochildi!</b>\n{esc(it["name"])} — {RAR_UZ[rar]}\nBoshlang‘ich narx: {start} ball. '
                                                     f'{hours:g} soatdan keyin yopiladi. Eng ko‘p taklif bergan oladi!', app_btn('🔨 Auksionda qatnashish', 'market')), daemon=True).start()
        return {'ok': True, 'id': aid}
    if a == 'auc_list':
        return {'open': auctions('open'), 'done': auctions('done', 15)}
    if a == 'auc_cancel':
        with MKT_LOCK:
            r = store.q("SELECT top_bid, top_uid FROM auctions WHERE id=? AND status='open'", (b.get('id'),), True)
            if not r:
                return {'error': 'Ochiq auksion topilmadi'}
            if r[0][1]:
                store.add_points(r[0][1], pred=r[0][0])
            store.q("UPDATE auctions SET status='cancelled' WHERE id=?", (b.get('id'),))
        return {'ok': True}
    if a == 'auc_end':
        store.q("UPDATE auctions SET ends=? WHERE id=? AND status='open'", (iso(), b.get('id')))
        settle_auctions()
        return {'ok': True}
    if a == 'stats':
        one = lambda sql, args=(): store.q(sql, args, True)[0][0]
        p = store.kv_get('poll')
        return {'users': one('SELECT COUNT(*) FROM users'), 'cards': one('SELECT COUNT(*) FROM cards'),
                'refs': one('SELECT COUNT(*) FROM refs'), 'casting': one('SELECT COUNT(*) FROM casting'),
                'quiz_today': one('SELECT COUNT(*) FROM quiz WHERE day=?', (today().isoformat(),)),
                'poll': p, 'poll_counts': counts_of(p['id']) if p else {},
                'top': [{'name': n, 'score': s} for _, n, s in leaderboard(10)]}
    if a == 'poll_new':
        opts = [o.strip() for o in b.get('opts', []) if o.strip()]
        if not (b.get('q') or '').strip() or len(opts) < 2:
            return {'error': 'Savol va kamida 2 variant kerak'}
        return {'poll': new_poll(b['q'].strip(), opts)}
    if a == 'poll_close':
        store.kv_set('poll', None)
        return {'ok': True}
    if a == 'broadcast':
        txt = (b.get('text') or '').strip()
        if not txt:
            return {'error': 'Matn bo‘sh'}
        threading.Thread(target=broadcast, args=(esc(txt),), daemon=True).start()
        return {'ok': True, 'queued': store.q('SELECT COUNT(*) FROM users', (), True)[0][0]}
    if a == 'matches':
        rows = store.q('SELECT id, home, away, kickoff, result FROM matches ORDER BY kickoff DESC LIMIT 30', (), True)
        return {'matches': [{'id': i, 'home': h, 'away': w, 'kickoff': fmt_ko(k), 'result': r,
                             'preds': store.q('SELECT COUNT(*) FROM preds WHERE mid=?', (i,), True)[0][0]} for i, h, w, k, r in rows]}
    if a == 'match_add':
        try:
            ko = dt.datetime.strptime(b['kickoff'].strip(), '%Y-%m-%dT%H:%M').replace(tzinfo=TZ).astimezone(dt.timezone.utc)
        except Exception:
            return {'error': 'Sana/vaqt noto‘g‘ri'}
        if not b.get('home', '').strip() or not b.get('away', '').strip():
            return {'error': 'Jamoalar nomini yozing'}
        mid = hashlib.md5((b['home'] + b['away'] + b['kickoff']).encode()).hexdigest()[:8]
        store.upsert('matches', ['id'], {'id': mid, 'home': b['home'].strip()[:30], 'away': b['away'].strip()[:30],
                                         'kickoff': ko.isoformat(timespec='seconds'), 'result': None})
        return {'ok': True, 'id': mid}
    if a == 'match_result':
        threading.Thread(target=settle, args=(b['id'], int(b['h']), int(b['a'])), daemon=True).start()
        return {'ok': True}
    if a == 'cards_recent':
        rows = store.q('SELECT id, name, pos, num, made FROM cards ORDER BY made DESC LIMIT 40', (), True)
        return {'cards': [{'uid': i, 'name': n, 'pos': p, 'num': k, 'made': (m or '')[:16].replace('T', ' ')} for i, n, p, k, m in rows]}
    if a == 'weekly_pick':
        cu = int(b['uid'])
        c = card_info(cu)
        if not c:
            return {'error': 'Karta topilmadi'}
        send(cu, '🏆 Tabriklaymiz! Sizning kartangiz <b>HAFTANING KARTASI</b> bo‘ldi — '
                 'tez orada @beruniyfcc sahifasida chiqadi! 🔥')
        if c.get('fid'):
            tg('sendPhoto', chat_id=uid, photo=c['fid'], caption=f'🏆 Haftaning kartasi: {c["name"]} — Instagram uchun saqlab oling.')
        store.kv_set('weekly', {'uid': cu, 'at': iso()})
        return {'ok': True}
    if a == 'casting':
        rows = store.q('SELECT c.uid, u.name, u.username, c.at FROM casting c LEFT JOIN bfc_users u ON u.id = c.uid ORDER BY c.at DESC LIMIT 100', (), True)
        out = []
        for i, n, un, at in rows:
            ci = card_info(i) or {}
            out.append({'uid': i, 'name': ci.get('name') or n, 'username': un, 'pos': ci.get('pos'), 'at': (at or '')[:16].replace('T', ' ')})
        return {'casting': out}
    if a == 'igcode':
        code = f'{random.randint(1000, 9999)}'
        while store.kv_get(f'igcode:{code}'):
            code = f'{random.randint(1000, 9999)}'
        store.kv_set(f'igcode:{code}', {'name': (b.get('name') or '')[:16], 'pos': b.get('pos'), 'num': b.get('num'), 'ig': b.get('ig'), 'at': iso()})
        return {'code': code}
    if a == 'episodes':
        return {'episodes': [{'n': e['n'], 'title': e['title']} for e in episodes(True)]}
    if a == 'notify_episode':
        threading.Thread(target=notify_episode, args=(b['n'],), daemon=True).start()
        return {'ok': True}
    return {'error': 'unknown action'}


ADMIN_HELP = ('Admin: /panel — boshqaruv paneli\n/ovoz_yangi Savol | A | B\n/natija  /ovoz_yop  /stat\n'
              '/xabar matn — hammaga xabar\nVideo yuborsangiz — GitHub’ga yuklayman (20 MB gacha).')


def admin_cmd(chat, uid, text):
    if text.startswith('/panel') or text.startswith('/admin'):
        if ADMIN_URL:
            send(chat, '🛠 Boshqaruv paneli:', reply_markup={'inline_keyboard': [[{'text': '🛠 Panelni ochish', 'web_app': {'url': ADMIN_URL}}]]})
        else:
            send(chat, ADMIN_HELP)
        return True
    if text.startswith('/ovoz_yangi'):
        parts = [x.strip() for x in text[len('/ovoz_yangi'):].split('|') if x.strip()]
        if len(parts) < 3:
            send(chat, 'Format: <code>/ovoz_yangi Savol | Variant 1 | Variant 2</code>')
            return True
        new_poll(parts[0], parts[1:])
        send(chat, '✅ Ovoz berish ochildi.')
        show_vote(chat)
        return True
    if text.startswith('/ovoz_yop'):
        store.kv_set('poll', None)
        send(chat, 'Ovoz berish yopildi.')
        return True
    if text.startswith('/natija'):
        p = store.kv_get('poll')
        if not p:
            send(chat, 'Ochiq ovoz berish yo‘q.')
            return True
        c = counts_of(p['id'])
        lines = sorted(((c.get(i, 0), o) for i, o in enumerate(p['opts'])), reverse=True)
        send(chat, f'📊 <b>{esc(p["q"])}</b>\n\n' + '\n'.join(f'{n} — {esc(o)}' for n, o in lines))
        return True
    if text.startswith('/stat'):
        s = admin_action(uid, 'stats', {})
        send(chat, f'👥 Foydalanuvchilar: {s["users"]}\n🃏 Kartalar: {s["cards"]}\n🎁 Taklif orqali: {s["refs"]}\n'
                   f'🎬 Kastingga yozilgan: {s["casting"]}\n🧠 Bugun viktorina: {s["quiz_today"]}')
        return True
    if text.startswith('/xabar'):
        body = text[len('/xabar'):].strip()
        if not body:
            send(chat, 'Format: <code>/xabar matn</code>')
            return True
        ok, n = broadcast(esc(body))
        send(chat, f'Yuborildi: {ok}/{n}')
        return True
    return False


def gh_put(path, data, message):
    url = f'https://api.github.com/repos/{GH_REPO}/contents/{path}'
    h = {'Authorization': f'Bearer {GH_TOKEN}', 'Accept': 'application/vnd.github+json'}
    ex = requests.get(url, headers=h, timeout=30)
    body = {'message': message, 'content': base64.b64encode(data).decode()}
    if ex.status_code == 200:
        body['sha'] = ex.json()['sha']
    requests.put(url, headers=h, json=body, timeout=300).raise_for_status()
    return f'https://raw.githubusercontent.com/{GH_REPO}/main/{path}'


def admin_upload(chat, m):
    f = m.get('video') or m.get('document')
    if not GH_TOKEN:
        return send(chat, 'GITHUB_TOKEN sozlanmagan — yuklash o‘chiq.')
    if f.get('file_size', 0) > 20 * 1024 * 1024:
        return send(chat, '⚠️ Telegram botlarga 20 MB dan katta faylni olishga ruxsat bermaydi.')
    send(chat, '⏳ Yuklanmoqda…')
    fp = tg('getFile', file_id=f['file_id'])['file_path']
    data = requests.get(f'{FILE_API}/{fp}', timeout=300).content
    name = re.sub(r'[^A-Za-z0-9._-]+', '_', (m.get('document') or {}).get('file_name') or 'video' + (os.path.splitext(fp)[1] or '.mp4'))
    url = gh_put(f'media/{now():%Y%m%d_%H%M%S}_{name}', data, f'bot upload {name}')
    send(chat, f'✅ Yuklandi ({len(data) / 1e6:.1f} MB):\n<code>{url}</code>')


# ---------------------------------------------------------------- update router
START_TEXT = ("Assalomu alaykum, <b>{name}</b>! ⚽\n\n<b>BFC</b> — futbolchi kartang, kunlik paketlar, duellar, viktorina va reyting. "
              "Hammasi bitta ilovada 👇")


# ---------------------------------------------------------------- simple mode: code -> card, nothing else
SIMPLE_HELLO = ('Assalomu alaykum, <b>{name}</b>! ⚽\n\n'
                '<b>Beruniy FC</b> kartangizni olish uchun Instagram’dagi izohimizda berilgan <b>kodni</b> shu yerga yuboring.\n'
                'Masalan: <code>4827</code>')


def simple_card(chat, uid, code):
    p = store.kv_get(f'igcode:{code}')
    if not p:
        return send(chat, '❌ Bunday kod topilmadi. Instagram’dagi izohimizda berilgan kodni aynan o‘zini yuboring.\nMasalan: <code>4827</code>')
    if p.get('uid') and p['uid'] != uid:
        return send(chat, '⚠️ Bu kod allaqachon ishlatilgan. Kod har bir kishiga alohida beriladi.')
    name, pos, num = p.get('name') or 'BFC', p.get('pos') or 'ST', p.get('num')
    img = card.render(name, pos, num)
    cap = (f'🃏 <b>{esc(name.upper())}</b> — {esc(pos)}{f" · #{num}" if num not in (None, "") else ""}\n\n'
           'Bu sizning Beruniy FC kartangiz! Do‘stlaringizga ulashing va bizni Instagram’da kuzating: @beruniyfcc')
    r = tg('sendPhoto', files={'photo': ('karta.jpg', img, 'image/jpeg')}, chat_id=chat, caption=cap, parse_mode='HTML')
    if r:
        p.update(uid=uid, used=iso())
        store.kv_set(f'igcode:{code}', p)
        store.upsert('cards', ['id'], {'id': uid, 'name': name, 'pos': pos, 'num': num, 'made': iso()})
    return r


# ---- video course application (the episodes' "learn to make videos" ad leads here)
KURS_BTN = '🎬 Video yasashni o‘rganish'
KURS_LEVELS = ['Umuman bilmayman', 'Biroz bilaman', 'Tajribam bor']


def kurs_start(chat, uid):
    if store.kv_get(f'paid:{uid}'):
        return kurs_access(chat, uid)
    if store.kv_get(f'lead:{uid}') and PAY_TOKEN:
        send(chat, f'🎬 Video yasash kursi — <b>{som(COURSE_PRICE)} so‘m</b>. To‘lov tugmasi 👇')
        return kurs_invoice(chat, uid)
    STATE[uid] = {'step': 'kurs_name'}
    send(chat, '🎬 <b>Video yasash kursi</b>\n\nShunaqa multfilm va Reels videolarini o‘zingiz yasashni o‘rganing! '
               'Arizangizni qoldiring — biz siz bilan bog‘lanamiz.\n\n1/3. <b>Ismingiz?</b>',
         reply_markup={'remove_keyboard': True})


def kurs_step(chat, uid, m, st):
    text = (m.get('text') or '').strip()
    if st['step'] == 'kurs_name':
        if not text or text.startswith('/'):
            return send(chat, 'Ismingizni yozing:')
        STATE[uid] = {'step': 'kurs_phone', 'name': text[:40]}
        return send(chat, '2/3. <b>Telefon raqamingiz?</b> Pastdagi tugmani bosing yoki yozing:',
                    reply_markup={'keyboard': [[{'text': '📱 Raqamimni yuborish', 'request_contact': True}]],
                                  'resize_keyboard': True, 'one_time_keyboard': True})
    if st['step'] == 'kurs_phone':
        phone = (m.get('contact') or {}).get('phone_number') or text
        if len(re.sub(r'\D', '', phone)) < 9:
            return send(chat, 'Raqamni to‘liq yozing, masalan: <code>+998 90 123 45 67</code>')
        STATE[uid] = dict(st, step='kurs_level', phone=phone[:20])
        send(chat, '✅', reply_markup={'remove_keyboard': True})
        return send(chat, '3/3. <b>Video montaj bo‘yicha darajangiz?</b>',
                    reply_markup={'inline_keyboard': [[{'text': t, 'callback_data': f'kl{i}'}] for i, t in enumerate(KURS_LEVELS)]})
    return send(chat, 'Pastdagi tugmalardan birini tanlang 👆')


def kurs_finish(chat, uid, frm, level_i):
    st = STATE.get(uid) or {}
    if st.get('step') != 'kurs_level':
        return
    STATE.pop(uid, None)
    lead = {'name': st['name'], 'phone': st['phone'], 'level': KURS_LEVELS[level_i], 'username': frm.get('username'), 'at': iso()}
    store.kv_set(f'lead:{uid}', lead)
    if PAY_TOKEN:
        send(chat, f'🎉 Rahmat, <b>{esc(lead["name"])}</b>! Kurs narxi — <b>{som(COURSE_PRICE)} so‘m</b>.'
                   + '\nPastdagi tugma orqali Click/Payme bilan to‘lang — kursga kirish havolasi darhol keladi 👇')
        kurs_invoice(chat, uid)
    else:
        send(chat, f'🎉 Rahmat, <b>{esc(lead["name"])}</b>! Arizangiz qabul qilindi — tez orada siz bilan bog‘lanamiz.\n\n'
                   'Shu orada Beruniy FC serialini kuzatib boring: @beruniyfcc')
    un = f'@{lead["username"]}' if lead['username'] else f'<a href="tg://user?id={uid}">profil</a>'
    for a in ADMINS:
        send(a, f'🎬 <b>Yangi kurs arizasi</b>\n👤 {esc(lead["name"])} ({un})\n📱 <code>{esc(lead["phone"])}</code>\n📊 {lead["level"]}')


def som(n):
    return f'{int(n):,}'.replace(',', ' ')


def kurs_invoice(chat, uid):
    if not PAY_TOKEN:
        return False
    tg('sendInvoice', chat_id=chat, title='Video yasash kursi',
       description='Beruniy FC uslubidagi multfilm va Reels videolarini yasashni o‘rganing. To‘lovdan keyin kursga kirish havolasi darhol keladi.',
       payload=f'kurs|{uid}', provider_token=PAY_TOKEN, currency='UZS',
       prices=[{'label': 'Video yasash kursi', 'amount': COURSE_PRICE * 100}], need_name=False)
    return True


def kurs_access(chat, uid):
    if COURSE_CHAT:
        r = tg('createChatInviteLink', chat_id=COURSE_CHAT, member_limit=1, name=f'kurs {uid}'[:32])
        if r and r.get('invite_link'):
            return send(chat, f'🎓 Kursga xush kelibsiz! Mana sizning shaxsiy havolangiz (faqat bir kishi uchun):\n{r["invite_link"]}')
    send(chat, '🎓 To‘lov qabul qilindi! Kursga qo‘shish uchun tez orada siz bilan bog‘lanamiz.')


def kurs_precheckout(q):
    pl = q.get('invoice_payload') or ''
    ok = pl.startswith('kurs|') and q.get('currency') == 'UZS' and q.get('total_amount') == COURSE_PRICE * 100
    tg('answerPreCheckoutQuery', pre_checkout_query_id=q['id'], ok=ok, **({} if ok else {'error_message': 'To‘lov ma’lumotlari mos kelmadi, qaytadan urinib ko‘ring.'}))


def kurs_paid(m):
    chat, uid, sp = m['chat']['id'], m['from']['id'], m['successful_payment']
    rec = {'amount': sp['total_amount'] // 100, 'currency': sp['currency'], 'charge': sp.get('provider_payment_charge_id'),
           'tg_charge': sp.get('telegram_payment_charge_id'), 'username': m['from'].get('username'), 'at': iso()}
    store.kv_set(f'paid:{uid}', rec)
    kurs_access(chat, uid)
    lead = store.kv_get(f'lead:{uid}') or {}
    un = f'@{rec["username"]}' if rec['username'] else f'<a href="tg://user?id={uid}">profil</a>'
    for a in ADMINS:
        send(a, f'💰 <b>Kurs to‘landi: {som(rec["amount"])} so‘m</b>\n👤 {esc(lead.get("name") or m["from"].get("first_name", ""))} ({un})\n'
                f'📱 <code>{esc(lead.get("phone") or "—")}</code>\n🧾 {esc(rec["charge"] or "")}')


def simple_admin(chat, text):
    if text.startswith('/tolovlar'):
        rows = store.q("SELECT k, v FROM kv WHERE k LIKE 'paid:%'", (), True)
        ps = sorted((dict(json.loads(v), uid=k.split(':', 1)[1]) for k, v in rows), key=lambda x: x.get('at', ''), reverse=True)
        tot = sum(p.get('amount', 0) for p in ps)
        lines = [f'{i + 1}. {("@" + p["username"]) if p.get("username") else p["uid"]} · {som(p.get("amount", 0))} so‘m · {p["at"][:10]}' for i, p in enumerate(ps[:40])]
        return send(chat, f'💰 <b>To‘lovlar: {len(ps)} ta, jami {som(tot)} so‘m</b>' + ('\n\n' + '\n'.join(lines) if lines else ''))
    if text.startswith('/arizalar'):
        rows = store.q("SELECT k, v FROM kv WHERE k LIKE 'lead:%'", (), True)
        leads = sorted((json.loads(v) for k, v in rows), key=lambda x: x.get('at', ''), reverse=True)
        if not leads:
            return send(chat, 'Hozircha ariza yo‘q.')
        lines = [f'{i + 1}. {esc(l["name"])} · <code>{esc(l["phone"])}</code> · {l["level"]}{" · @" + l["username"] if l.get("username") else ""} · {l["at"][:10]}'
                 for i, l in enumerate(leads[:40])]
        return send(chat, f'🎬 <b>Kurs arizalari: {len(leads)} ta</b>\n\n' + '\n'.join(lines))
    if text.startswith('/kod'):
        q = card.parse(text[4:].strip())
        if not q:
            return send(chat, 'Yangi kod: <code>/kod Ism, POZITSIYA, raqam</code>\nMasalan: <code>/kod Murod, ST, 10</code>')
        code = f'{random.randint(1000, 9999)}'
        while store.kv_get(f'igcode:{code}'):
            code = f'{random.randint(1000, 9999)}'
        store.kv_set(f'igcode:{code}', {'name': q[0][:16], 'pos': q[1], 'num': q[2], 'at': iso()})
        return send(chat, f'✅ Kod: <code>{code}</code> — {esc(q[0])}, {q[1]}{f", #{q[2]}" if q[2] is not None else ""}\n\n'
                          f'Instagram javobi uchun:\n<code>⚽ {esc(q[0])}, kartang tayyor! Telegram’da @{BOT_USER.get("u", "BeruniyFc_bot")} ga {code} kodini yubor — havola profilda 👆</code>')
    return None


def simple_handle(u):
    if 'pre_checkout_query' in u:
        return kurs_precheckout(u['pre_checkout_query'])
    if (u.get('message') or {}).get('successful_payment'):
        return kurs_paid(u['message'])
    cq = u.get('callback_query')
    if cq:
        tg('answerCallbackQuery', callback_query_id=cq['id'])
        d = cq.get('data') or ''
        if d.startswith('kl') and d[2:].isdigit() and int(d[2:]) < len(KURS_LEVELS):
            return kurs_finish(cq['message']['chat']['id'], cq['from']['id'], cq['from'], int(d[2:]))
        if d == 'kurs':
            return kurs_start(cq['message']['chat']['id'], cq['from']['id'])
        return
    m = u.get('message')
    if not m or 'from' not in m:
        return
    chat, uid = m['chat']['id'], m['from']['id']
    if m['chat'].get('type') != 'private':
        return
    text = (m.get('text') or '').strip()
    register(m['from'])
    if text.startswith('/start') or text in ('/kurs', KURS_BTN):
        STATE.pop(uid, None)
    st = STATE.get(uid) or {}
    if st.get('step', '').startswith('kurs_'):
        return kurs_step(chat, uid, m, st)
    if text in ('/kurs', KURS_BTN):
        return kurs_start(chat, uid)
    if text.startswith('/start'):
        arg = re.sub(r'[^0-9A-Za-z]', '', text[6:])
        if arg.lower() == 'kurs':
            return kurs_start(chat, uid)
        if arg:
            return simple_card(chat, uid, arg.upper())
        return send(chat, SIMPLE_HELLO.format(name=esc(m['from'].get('first_name', ''))), reply_markup={'keyboard': [[{'text': KURS_BTN}]], 'resize_keyboard': True})
    if text.startswith('/id'):
        return send(chat, f'Sizning ID: <code>{uid}</code>')
    if is_admin(uid) and text.startswith('/') and simple_admin(chat, text) is not None:
        return
    code = re.sub(r'[^0-9A-Za-z]', '', text).upper()
    if 3 <= len(code) <= 20:
        return simple_card(chat, uid, code)
    return send(chat, 'Kartangizni olish uchun Instagram’dagi izohimizda berilgan kodni yuboring.\nMasalan: <code>4827</code>')


def simple_scheduler():
    while True:
        try:
            tgq_tick()
        except Exception:
            traceback.print_exc()
        time.sleep(300)


def handle(u):
    if SIMPLE:
        try:
            return simple_handle(u)
        except Exception:
            traceback.print_exc()
            return
    try:
        if 'callback_query' in u:
            return on_callback(u['callback_query'])
        if 'pre_checkout_query' in u:
            return on_precheckout(u['pre_checkout_query'])
        if 'inline_query' in u:
            return on_inline(u['inline_query'])
        m = u.get('message')
        if not m:
            return
        if m.get('successful_payment'):
            return on_paid(m)
        chat, uid = m['chat']['id'], m['from']['id']
        text = (m.get('text') or '').strip()
        if text.startswith('/start'):
            arg = text[6:].strip()
            ref = int(arg[4:]) if arg.startswith('ref_') and arg[4:].isdigit() else None
            register(m['from'], ref)
            STATE.pop(uid, None)
            if re.fullmatch(r'ag_[0-9a-f]{12}', arg):       # «Futbol Agenti» iPhone app → link to this Telegram user
                store.kv_set('agl:' + arg[3:], uid)
                return send(chat, '✅ <b>Futbol Agenti</b> ilovasi Telegram hisobingizga ulandi!\nIlovaga qayting — boyligingiz endi agentlar reytingida ko‘rinadi.',
                            reply_markup=app_btn())
            send(chat, '⚽', reply_markup=kb())
            return send(chat, START_TEXT.format(name=esc(m['from'].get('first_name', ''))), reply_markup=app_btn())
        if text.startswith('/id'):
            return send(chat, f'Sizning ID: <code>{uid}</code>')
        register(m['from'])
        st = STATE.get(uid) or {}
        if st.get('step') == 'photo':
            if text == B_NOPHOTO:
                STATE.pop(uid, None)
                return deliver_card(uid, *st['p'], st.get('stats'), chat=chat)
            if m.get('photo') or str((m.get('document') or {}).get('mime_type', '')).startswith('image/'):
                STATE.pop(uid, None)
                return deliver_card(uid, *st['p'], st.get('stats'), photo=download_photo(m), chat=chat)
        if is_admin(uid):
            if (m.get('video') or m.get('document')) and not st:
                return admin_upload(chat, m)
            if text.startswith('/') and admin_cmd(chat, uid, text):
                return
        routes = {B_CARD: lambda: ask_card(chat, uid), B_VOTE: lambda: show_vote(chat), B_QUIZ: lambda: show_quiz(chat, uid),
                  B_PRED: lambda: show_pred(chat, uid), B_TEAM: lambda: show_team(chat, uid), B_REF: lambda: show_ref(chat, uid),
                  B_EPS: lambda: show_eps(chat), B_TOP: lambda: show_top(chat, uid),
                  B_PACK: lambda: open_pack(chat, uid), B_DUEL: lambda: duel_menu(chat, uid),
                  B_APP: lambda: send(chat, '🎮 Hamma narsa bitta ilovada: karta, paket, duel, viktorina, taxmin, reyting va boshqalar 👇',
                                      reply_markup={'inline_keyboard': [[{'text': '🎮 Ilovani ochish', 'web_app': {'url': WEBAPP_URL}}]]})}
        cmds = {'/karta': B_CARD, '/ovoz': B_VOTE, '/viktorina': B_QUIZ, '/taxmin': B_PRED, '/jamoa': B_TEAM,
                '/taklif': B_REF, '/qismlar': B_EPS, '/reyting': B_TOP, '/paket': B_PACK, '/duel': B_DUEL}
        key = text if text in routes else cmds.get(text.split()[0] if text else '')
        if key:
            STATE.pop(uid, None)
            return routes[key]()
        step = st.get('step')
        if step == 'duel_code' and text:
            STATE.pop(uid, None)
            m2 = re.search(r'\d{5,15}', text)
            return run_duel(chat, uid, int(m2[0])) if m2 and int(m2[0]) != uid else send(chat, 'Kod noto‘g‘ri.')
        cm = re.fullmatch(r'(?:kod\s*)?#?(\d{4})', text.lower()) if text else None
        if cm and not step and redeem_code(chat, uid, cm[1]):
            return
        if text and step in ('card', 'stats', 'pred', 'team_add'):
            return {'card': card_text, 'stats': stats_text, 'pred': pred_text, 'team_add': team_add}[step](chat, uid, text)
        if step == 'photo':
            return send(chat, '📸 Rasm yuboring yoki «Rasmsiz davom etish» ni bosing.')
        if text:
            send(chat, 'Hamma narsa ilovada 👇', reply_markup=app_btn())
    except Exception:
        traceback.print_exc()


def on_callback(cq):
    d = cq.get('data', '')
    uid = cq['from']['id']
    chat = cq['message']['chat']['id'] if cq.get('message') else uid
    if d.startswith('v:'):
        _, pid, opt = d.split(':')
        return on_vote(cq, pid, int(opt))
    if d.startswith('q:'):
        _, day, i = d.split(':')
        return on_quiz(cq, day, int(i))
    tg('answerCallbackQuery', callback_query_id=cq['id'])
    if d.startswith('e:'):
        return send_ep(chat, d[2:])
    if d.startswith('pm:'):
        return pick_match(chat, uid, d[3:])
    if d == 'story':
        return send_story(uid, chat)
    if d == 'mute':
        store.kv_set(f'mute:{uid}', True)
        return send(chat, '🔕 Ertalabki eslatmalar o‘chirildi.')
    if d == 'coll':
        return show_coll(chat, uid)
    if d == 'duel':
        return duel_menu(chat, uid)
    if d == 'dr':
        return duel_random(chat, uid)
    if d == 'dc':
        STATE[uid] = {'step': 'duel_code'}
        return send(chat, 'Do‘stingizning jamoa kodini yozing (u «👥 Jamoam» bo‘limida ko‘rinadi):')
    if d == 'cast':
        store.q('INSERT INTO casting (uid, at) VALUES (?, ?) ON CONFLICT DO NOTHING', (uid, iso()))
        return send(chat, '🎬 Yozib oldik! Ismingiz «Noldan yulduzgacha» serialining keyingi qismlarida futbolchi bo‘lib chiqishi mumkin. Kuzatib boring: @beruniyfcc')
    if d == 'team':
        return show_team(chat, uid)
    if d == 'ref':
        return show_ref(chat, uid)
    if d == 'tadd':
        STATE[uid] = {'step': 'team_add'}
        return send(chat, 'Do‘stingizning jamoa kodini yozing (u o‘z «Jamoam» bo‘limida ko‘radi):')
    if d == 'chk':
        if is_member(uid):
            send(chat, '✅ Obuna tasdiqlandi!')
            return ask_card(chat, uid)
        return send(chat, '❌ Hali obuna bo‘lmagansiz.', reply_markup={'inline_keyboard': [[{'text': '📢 Kanalga o‘tish', 'url': channel_url()}], [{'text': '✅ Tekshirish', 'callback_data': 'chk'}]]})


# ---------------------------------------------------------------- web app (http)
def check_init_data(init_data):
    try:
        pairs = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
        h = pairs.pop('hash', '')
        dcs = '\n'.join(f'{k}={v}' for k, v in sorted(pairs.items()))
        secret = hmac.new(b'WebAppData', TOKEN.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest(), h):
            return None
        if time.time() - int(pairs.get('auth_date', '0')) > 86400:
            return None
        return json.loads(pairs.get('user', '{}'))
    except Exception:
        return None


def web_card(body):
    name = re.sub(r'\s+', ' ', str(body.get('name') or '')).strip()[:16] or 'Ism'
    pos = str(body.get('pos') or 'ST').upper()
    pos = pos if pos in card.POS else 'ST'
    num = body.get('num')
    num = int(num) if isinstance(num, (int, float)) and 0 < int(num) < 100 else None
    st = body.get('stats') or []
    st = [max(1, min(99, int(x))) for x in st] if len(st) == 6 else None
    ph = body.get('photo')
    photo = base64.b64decode(ph.split(',', 1)[1]) if isinstance(ph, str) and ph.startswith('data:image') else None
    return name, pos, num, st, photo



# ---------------------------------------------------------------- stories card
def send_story(uid, chat=None):
    c = my_card(uid)
    if not c:
        return send(chat or uid, f'Avval kartangizni yasang: {B_CARD}')
    img = card.story_image(card.render(c['name'], c['pos'], c.get('num'), stats=c.get('stats'), tier=c['tier'], skin=c.get('skin')))
    return tg('sendPhoto', files={'photo': ('story.jpg', img, 'image/jpeg')}, chat_id=chat or uid, parse_mode='HTML',
              caption='📲 Stories uchun kartang! Saqlab, Instagram Stories’ga qo‘y va <b>@beruniyfcc</b> ni belgila — eng zo‘rlarini repost qilamiz 🔥')


# ---------------------------------------------------------------- background jobs: morning reminder + weekly tournament
def morning_reminder():
    d = today().isoformat()
    if store.kv_get('remind_day') == d:
        return
    store.kv_set('remind_day', d)
    q = quiz_of(today())
    kbm = {'inline_keyboard': [[{'text': '🎮 Ilovani ochish', 'web_app': {'url': WEBAPP_URL}}] if WEBAPP_URL else [],
                               [{'text': '🔕 Eslatmalarni o‘chirish', 'callback_data': 'mute'}]]}
    for (uid,) in store.q('SELECT id FROM users', (), True):
        if store.kv_get(f'mute:{uid}'):
            continue
        send(uid, f'☀️ <b>Xayrli tong!</b>\n📦 Bugungi paketing tayyor\n🧠 Savol: {esc(q["q"])}\n⚔️ {DUEL_LIMIT} ta duel seni kutyapti', reply_markup=kbm)
        time.sleep(0.05)


def weekly_tournament():
    wk = week_id()
    if store.kv_get('tourney_week') == wk:
        return
    store.kv_set('tourney_week', wk)
    now_scores = {u: s for u, s in store.q('SELECT uid, quiz + pred FROM points', (), True)}
    snap = store.kv_get('tourney_snap') or {}
    delta = {u: s - int(snap.get(str(u), 0)) for u, s in now_scores.items()}
    store.kv_set('tourney_snap', {str(u): s for u, s in now_scores.items()})
    if not snap or not delta or max(delta.values()) <= 0:
        return
    win = max(delta, key=delta.get)
    store.kv_set('champion', {'uid': win, 'week': wk, 'score': delta[win]})
    name = (card_info(win) or {}).get('name') or 'Chempion'
    send(win, f'👑 <b>TABRIKLAYMIZ!</b> O‘tgan haftaning chempionisiz ({delta[win]} ball)! Bu hafta kartangiz <b>CHEMPION</b> dizaynida. '
              'Tez orada @beruniyfcc sahifasida chiqasiz!')
    for a in ADMINS:
        send(a, f'👑 Haftalik turnir g‘olibi: {esc(name)} (id {win}) — {delta[win]} ball.')


def scheduler():
    while True:
        try:
            n = now().astimezone(TZ)
            if n.hour >= 9:
                morning_reminder()
            if n.weekday() == 0 and n.hour >= 10:
                weekly_tournament()
            if n.hour >= T_HOUR:
                run_tournament(n.date().isoformat())
            if n.weekday() == 0 and n.hour >= 10:
                club_weekly()
                region_weekly()
                cw_weekly()
            try:
                fx_tick()
            except Exception:
                traceback.print_exc()
            lotto_tick()
            if n.weekday() == 0 and n.hour >= 10:
                mg_weekly()
            x25_tick()
        except Exception:
            traceback.print_exc()
        time.sleep(300)


# ---------------------------------------------------------------- Mini App API
def b64img(jpeg):
    return 'data:image/jpeg;base64,' + base64.b64encode(jpeg).decode()


# ---------------------------------------------------------------- transfer market
QUICK = {'silver': 5, 'gold': 15, 'diamond': 40, 'snow': 60, 'legend': 120}
MAX_LISTINGS, FEE = 5, 0.10
MKT_LOCK = threading.Lock()


def balance(uid):
    r = store.q('SELECT quiz + pred FROM points WHERE uid=?', (uid,), True)
    return r[0][0] if r else 0


def item_info(key):
    if ':' not in key:
        return None
    iid, rar = key.split(':', 1)
    it = get_item(iid)
    if not it:
        return None
    st = item_stats(it, rar)
    return {'key': key, 'name': it['name'], 'pos': it['pos'], 'num': it.get('num'), 'rarity': rar,
            'ovr': round(sum(st) / 6), 'star': bool(it.get('star')), 'stats': st}


def quick_price(key):
    i = item_info(key)
    return QUICK[i['rarity']] * (2 if i['star'] else 1)


def coll_take(uid, key):
    r = store.q('SELECT cnt FROM coll WHERE uid=? AND item=?', (uid, key), True)
    if not r or r[0][0] < 1:
        return False
    if r[0][0] == 1:
        store.q('DELETE FROM coll WHERE uid=? AND item=?', (uid, key))
    else:
        store.q('UPDATE coll SET cnt = cnt - 1 WHERE uid=? AND item=?', (uid, key))
    return True


def coll_give(uid, key):
    store.q('INSERT INTO coll (uid, item, rarity, cnt) VALUES (?, ?, ?, 1) ON CONFLICT (uid, item) DO UPDATE SET cnt = bfc_coll.cnt + 1',
            (uid, key, key.split(':')[1]))


def uname(uid):
    r = store.q('SELECT name FROM users WHERE id=?', (uid,), True)
    return (r[0][0] if r and r[0][0] else 'Futbolchi')


def market_state(uid):
    rows = store.q('SELECT id, seller, item, price, at FROM market ORDER BY at DESC LIMIT 200', (), True)
    lst = []
    for mid, seller, key, price, at in rows:
        i = item_info(key)
        if i:
            i.pop('stats')
            lst.append(dict(i, id=mid, price=price, seller=uname(seller), mine=seller == uid))
    tr = []
    for seller, buyer, key, price in store.q('SELECT seller, buyer, item, price FROM trades ORDER BY at DESC LIMIT 10', (), True):
        i = item_info(key)
        if i:
            tr.append({'name': i['name'], 'rarity': i['rarity'], 'price': price, 'from': uname(seller), 'to': uname(buyer)})
    return {'listings': lst, 'trades': tr, 'balance': balance(uid), 'quick': QUICK, 'fee': int(FEE * 100), 'max': MAX_LISTINGS}


def market_action(uid, a, b):
    key = str(b.get('key') or '')
    with MKT_LOCK:
        if a == 'quick_sell':
            if not item_info(key) or not coll_take(uid, key):
                return {'error': 'Bu karta kolleksiyangizda yo‘q'}
            p = quick_price(key)
            store.add_points(uid, pred=p)
            return {'ok': True, 'got': p, 'balance': balance(uid)}
        if a == 'list':
            if not item_info(key):
                return {'error': 'Karta topilmadi'}
            try:
                price = int(b.get('price'))
            except (TypeError, ValueError):
                return {'error': 'Narxni raqam bilan yozing'}
            lo = quick_price(key)
            if price < lo or price > 9999:
                return {'error': f'Narx {lo} dan 9999 gacha bo‘lishi kerak'}
            if store.q('SELECT COUNT(*) FROM market WHERE seller=?', (uid,), True)[0][0] >= MAX_LISTINGS:
                return {'error': f'Bir vaqtda {MAX_LISTINGS} tadan ko‘p karta qo‘yib bo‘lmaydi'}
            if not coll_take(uid, key):
                return {'error': 'Bu karta kolleksiyangizda yo‘q'}
            store.q('INSERT INTO market (id, seller, item, rarity, price, at) VALUES (?, ?, ?, ?, ?, ?)',
                    (os.urandom(6).hex(), uid, key, key.split(':')[1], price, iso()))
            return {'ok': True}
        if a == 'unlist':
            r = store.q('SELECT item FROM market WHERE id=? AND seller=?', (b.get('id'), uid), True)
            if not r:
                return {'error': 'E’lon topilmadi'}
            store.q('DELETE FROM market WHERE id=?', (b.get('id'),))
            coll_give(uid, r[0][0])
            return {'ok': True}
        if a == 'buy':
            r = store.q('SELECT seller, item, price FROM market WHERE id=?', (b.get('id'),), True)
            if not r:
                return {'error': 'Bu karta allaqachon sotilgan'}
            seller, key, price = r[0]
            if seller == uid:
                return {'error': 'O‘z kartangizni sotib ololmaysiz'}
            if balance(uid) < price:
                return {'error': f'Ball yetmaydi: kerak {price}, sizda {balance(uid)}'}
            store.q('DELETE FROM market WHERE id=?', (b.get('id'),))
            net = price - int(price * FEE)
            store.add_points(uid, pred=-price)
            store.add_points(seller, pred=net)
            coll_give(uid, key)
            store.q('INSERT INTO trades (id, seller, buyer, item, rarity, price, at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                    (os.urandom(6).hex(), seller, uid, key, key.split(':')[1], price, iso()))
            i = item_info(key)
            threading.Thread(target=send, args=(seller, f'💸 <b>{esc(i["name"])}</b> kartangiz {price} ballga sotildi! Sizga +{net} ball.'),
                             kwargs={'reply_markup': app_btn('🛒 Bozorni ochish', 'market')}, daemon=True).start()
            return {'ok': True, 'name': i['name'], 'rarity': i['rarity'], 'balance': balance(uid)}
    return {'error': 'unknown'}


# ---------------------------------------------------------------- upgrade: 3 same -> 1 higher rarity
UP = {'silver': 'gold', 'gold': 'diamond'}


def upgrade(uid, key):
    i = item_info(key)
    if not i or i['rarity'] not in UP:
        return {'error': 'Bu kartani yaxshilab bo‘lmaydi'}
    with MKT_LOCK:
        r = store.q('SELECT cnt FROM coll WHERE uid=? AND item=?', (uid, key), True)
        if not r or r[0][0] < 3:
            return {'error': 'Yaxshilash uchun 3 ta bir xil karta kerak'}
        for _ in range(3):
            coll_take(uid, key)
        nk = key.split(':')[0] + ':' + UP[i['rarity']]
        coll_give(uid, nk)
    n = item_info(nk)
    return {'ok': True, 'key': nk, 'rarity': n['rarity'], 'name': n['name'], 'ovr': n['ovr'],
            'img': b64img(card.render(n['name'], n['pos'], n['num'], stats=n['stats'], tier=n['rarity']))}


# ---------------------------------------------------------------- missions
MISSIONS = [
    # id, period, title, target, reward
    ('d_pack', 'd', 'Kunlik paketni och', 1, 5),
    ('d_quiz', 'd', 'Kunning savoliga to‘g‘ri javob ber', 1, 5),
    ('d_duel3', 'd', '3 ta duelda yut', 3, 20),
    ('w_duel10', 'w', 'Hafta davomida 10 ta duelda yut', 10, 50),
    ('w_pack5', 'w', 'Haftada 5 marta paket och', 5, 25),
    ('w_trade', 'w', 'Bozorda 1 ta karta sot yoki sotib ol', 1, 15),
    ('w_up', 'w', 'Bitta kartani yaxshila', 1, 20),
]


def period_range(p):
    d = today()
    if p == 'd':
        return d.isoformat(), d.isoformat(), d.isoformat()
    mon = d - dt.timedelta(days=d.weekday())
    return mon.isoformat(), (mon + dt.timedelta(days=6)).isoformat(), 'w' + mon.isoformat()


def mission_progress(uid, mid, p):
    a, z, _ = period_range(p)
    one = lambda sql, args: store.q(sql, args, True)[0][0] or 0
    if mid in ('d_pack', 'w_pack5'):
        return one('SELECT COUNT(*) FROM packs WHERE uid=? AND day BETWEEN ? AND ?', (uid, a, z))
    if mid == 'd_quiz':
        return one('SELECT COUNT(*) FROM quiz WHERE uid=? AND day BETWEEN ? AND ? AND ok=1', (uid, a, z))
    if mid in ('d_duel3', 'w_duel10'):
        return one('SELECT COUNT(*) FROM duels WHERE winner=? AND day BETWEEN ? AND ?', (uid, a, z))
    if mid == 'w_trade':
        return one('SELECT COUNT(*) FROM trades WHERE (seller=? OR buyer=?) AND substr(at,1,10) BETWEEN ? AND ?', (uid, uid, a, z))
    if mid == 'w_up':
        return len(store.kv_get(f'ups:{uid}:{period_range("w")[2]}') or [])
    return 0


def missions(uid):
    out = []
    for mid, p, title, target, reward in MISSIONS:
        tag = period_range(p)[2]
        done = mission_progress(uid, mid, p)
        out.append({'id': mid, 'period': p, 'title': title, 'target': target, 'reward': reward, 'progress': min(done, target),
                    'claimed': bool(store.kv_get(f'mc:{uid}:{mid}:{tag}'))})
    return out


def claim_mission(uid, mid):
    m = next((x for x in MISSIONS if x[0] == mid), None)
    if not m:
        return {'error': 'Vazifa topilmadi'}
    with MKT_LOCK:
        k = f'mc:{uid}:{mid}:{period_range(m[1])[2]}'
        if store.kv_get(k):
            return {'error': 'Mukofot olingan'}
        if mission_progress(uid, mid, m[1]) < m[3]:
            return {'error': 'Vazifa hali bajarilmagan'}
        store.kv_set(k, 1)
        store.add_points(uid, quiz=m[4])
    return {'ok': True, 'reward': m[4], 'balance': balance(uid)}


# ---------------------------------------------------------------- auctions (admin creates, players bid)
SNIPE = 120  # a bid in the last 2 minutes extends the auction by 2 minutes


def ptime(s):
    return dt.datetime.fromisoformat(s)


def auc_row(r):
    aid, key, rar, start, step, ends, top, top_uid, bids, status, created = r
    i = item_info(key) or {}
    i.pop('stats', None)
    return dict(i, id=aid, start=start, step=step, ends=ends, top=top, top_uid=top_uid, bids=bids or 0, status=status,
                top_name=uname(top_uid) if top_uid else None, min_bid=(top + step) if top else start,
                left=max(0, int((ptime(ends) - now()).total_seconds())))


def auctions(status='open', limit=20):
    settle_auctions()
    return [auc_row(r) for r in store.q('SELECT id, item, rarity, start, step, ends, top_bid, top_uid, bids, status, created FROM auctions '
                                        'WHERE status=? ORDER BY ends' + (' DESC' if status != 'open' else '') + ' LIMIT ?', (status, limit), True)]


def bid(uid, aid, amount):
    with MKT_LOCK:
        r = store.q('SELECT id, item, rarity, start, step, ends, top_bid, top_uid, bids, status, created FROM auctions WHERE id=?', (aid,), True)
        if not r:
            return {'error': 'Auksion topilmadi'}
        a = auc_row(r[0])
        if a['status'] != 'open' or a['left'] <= 0:
            return {'error': 'Auksion tugagan'}
        try:
            amount = int(amount)
        except (TypeError, ValueError):
            return {'error': 'Taklifni raqam bilan yozing'}
        if amount < a['min_bid']:
            return {'error': f'Eng kam taklif: {a["min_bid"]} ball'}
        refund = a['top'] if a['top_uid'] == uid else 0
        if balance(uid) + refund < amount:
            return {'error': f'Ball yetmaydi: sizda {balance(uid) + refund}'}
        prev = a['top_uid'] if a['top_uid'] and a['top_uid'] != uid else None
        if a['top_uid']:
            store.add_points(a['top_uid'], pred=a['top'])  # return escrow to the previous leader
        store.add_points(uid, pred=-amount)               # hold the new bid
        ends = a['ends']
        if a['left'] < SNIPE:
            ends = (now() + dt.timedelta(seconds=SNIPE)).isoformat(timespec='seconds')
        store.q('UPDATE auctions SET top_bid=?, top_uid=?, bids=COALESCE(bids,0)+1, ends=? WHERE id=?', (amount, uid, ends, aid))
    if prev:
        threading.Thread(target=send, args=(prev, f'⚠️ <b>{esc(a["name"])}</b> auksionida taklifingiz oshib ketildi: endi {amount} ball. Ballaringiz qaytarildi.'),
                         kwargs={'reply_markup': app_btn('🔨 Auksionga qaytish', 'market')}, daemon=True).start()
    return {'ok': True, 'balance': balance(uid)}


def settle_auctions():
    due = store.q("SELECT id, item, rarity, start, step, ends, top_bid, top_uid, bids, status, created FROM auctions WHERE status='open'", (), True)
    for r in due:
        a = auc_row(r)
        if a['left'] > 0:
            continue
        with MKT_LOCK:
            if store.q("SELECT status FROM auctions WHERE id=?", (a['id'],), True)[0][0] != 'open':
                continue
            store.q("UPDATE auctions SET status='done' WHERE id=?", (a['id'],))
            if a['top_uid']:
                coll_give(a['top_uid'], a['key'])
        if a['top_uid']:
            send(a['top_uid'], f'🏆 Tabriklaymiz! <b>{esc(a["name"])}</b> ({RAR_UZ[a["rarity"]]}) auksionda {a["top"]} ballga sizniki bo‘ldi. Karta kolleksiyangizda.',
                 reply_markup=app_btn('📚 Kolleksiyani ochish', 'pack'))
        for ad in ADMINS:
            send(ad, f'🔨 Auksion tugadi: {esc(a["name"])} — ' + (f'{esc(a["top_name"])}, {a["top"]} ball ({a["bids"]} ta taklif)' if a['top_uid'] else 'taklif bo‘lmadi'))


def auction_loop():
    while True:
        try:
            settle_auctions()
        except Exception:
            traceback.print_exc()
        time.sleep(30)


# ---------------------------------------------------------------- lucky wheel
WHEEL = [('pts', 5, 15), ('pts', 10, 12.5), ('none', 0, 20), ('pts', 25, 12), ('pts', 5, 15), ('gold', 0, 9), ('pts', 10, 12.5), ('diamond', 0, 2)]
SPIN_COST, SPIN_MAX = 10, 10


def wheel_state(uid):
    n = store.kv_get(f'spin:{uid}:{today().isoformat()}') or 0
    xs = store.kv_get(f'xspin:{uid}') or 0
    return {'spins': n, 'free': n == 0 or xs > 0, 'extra': xs, 'cost': 0 if n == 0 or xs else SPIN_COST, 'left': max(0, SPIN_MAX + 1 - n) + xs}


def spin(uid):
    with MKT_LOCK:
        k = f'spin:{uid}:{today().isoformat()}'
        n = store.kv_get(k) or 0
        xs = store.kv_get(f'xspin:{uid}') or 0
        if n > SPIN_MAX and not xs:
            return {'error': 'Bugungi aylantirishlar tugadi. Ertaga yana!'}
        cost = 0 if n == 0 or xs else SPIN_COST
        if n and xs:
            store.kv_set(f'xspin:{uid}', xs - 1)
        if cost and balance(uid) < cost:
            return {'error': f'Ball yetmaydi: {cost} ball kerak'}
        if cost:
            store.add_points(uid, pred=-cost)
        store.kv_set(k, n + 1)
        idx = random.SystemRandom().choices(range(len(WHEEL)), [w[2] for w in WHEEL])[0]
        kind, val, _ = WHEEL[idx]
        out = {'ok': True, 'idx': idx, 'kind': kind, 'val': val}
        if kind == 'pts':
            store.add_points(uid, quiz=val)
        elif kind in ('gold', 'diamond'):
            key = f"{random.choice(POOL)['id']}:{kind}"
            coll_give(uid, key)
            i = item_info(key)
            out.update(name=i['name'], ovr=i['ovr'], img=b64img(card.render(i['name'], i['pos'], i['num'], stats=i['stats'], tier=kind)))
    out.update(wheel_state(uid), balance=balance(uid))
    return out


# ---------------------------------------------------------------- player stock exchange
STOCK_IDS = ([it['id'] for it in POOL if it.get('star')] + [it['id'] for it in POOL if not it.get('star')])[:12]
SELL_FEE = 0.05


def stock_roll():
    st = store.kv_get('stock') or {}
    d = today().isoformat()
    if st.get('day') == d:
        return st
    px, hist, flow = st.get('px') or {}, st.get('hist') or {}, st.get('flow') or {}
    new = {}
    for iid in STOCK_IDS:
        p = px.get(iid) or (40 if POOL_BY[iid].get('star') else 20)
        if st.get('day'):
            r = random.Random(f'{d}|{iid}').uniform(-0.12, 0.12)
            dem = max(-0.15, min(0.15, flow.get(iid, 0) * 0.02))
            p = max(3, round(p * (1 + r + dem)))
        new[iid] = p
        hist[iid] = (hist.get(iid) or [])[-13:] + [p]
    st = {'day': d, 'px': new, 'prev': {i: px.get(i, new[i]) for i in STOCK_IDS}, 'flow': {}, 'hist': hist}
    store.kv_set('stock', st)
    return st


def stocks_view(uid):
    with MKT_LOCK:
        st = stock_roll()
    held = {i: (q, c) for i, q, c in store.q('SELECT item, qty, cost FROM stocks WHERE uid=?', (uid,), True)}
    rows = []
    for iid in STOCK_IDS:
        it, p = POOL_BY[iid], st['px'][iid]
        pv = st['prev'].get(iid) or p
        q, c = held.get(iid, (0, 0))
        rows.append({'id': iid, 'name': it['name'], 'pos': it['pos'], 'price': p, 'chg': round((p - pv) / pv * 100, 1),
                     'hist': st['hist'].get(iid, []), 'qty': q, 'cost': c})
    return {'stocks': rows, 'value': sum(r['price'] * r['qty'] for r in rows), 'balance': balance(uid), 'fee': int(SELL_FEE * 100)}


def stock_trade(uid, iid, qty, side):
    if iid not in STOCK_IDS:
        return {'error': 'Futbolchi topilmadi'}
    try:
        qty = int(qty)
    except (TypeError, ValueError):
        return {'error': 'Sonini yozing'}
    if not 1 <= qty <= 100:
        return {'error': 'Bir martada 1 tadan 100 tagacha'}
    with MKT_LOCK:
        st = stock_roll()
        p = st['px'][iid]
        r = store.q('SELECT qty, cost FROM stocks WHERE uid=? AND item=?', (uid, iid), True)
        q0, c0 = r[0] if r else (0, 0)
        if side == 'buy':
            cost = p * qty
            if balance(uid) < cost:
                return {'error': f'Ball yetmaydi: {cost} kerak, sizda {balance(uid)}'}
            store.add_points(uid, pred=-cost)
            store.upsert('stocks', ['uid', 'item'], {'uid': uid, 'item': iid, 'qty': q0 + qty, 'cost': c0 + cost})
            st['flow'][iid] = st['flow'].get(iid, 0) + qty
            msg = f'{qty} ta aksiya {cost} ballga olindi'
        else:
            if qty > q0:
                return {'error': f'Sizda faqat {q0} ta bor'}
            got = int(p * qty * (1 - SELL_FEE))
            store.add_points(uid, pred=got)
            if qty == q0:
                store.q('DELETE FROM stocks WHERE uid=? AND item=?', (uid, iid))
            else:
                store.upsert('stocks', ['uid', 'item'], {'uid': uid, 'item': iid, 'qty': q0 - qty, 'cost': c0 - round(c0 * qty / q0)})
            st['flow'][iid] = st['flow'].get(iid, 0) - qty
            msg = f'{qty} ta aksiya sotildi: +{got} ball'
        store.kv_set('stock', st)
    return dict(stocks_view(uid), ok=True, msg=msg)


# ---------------------------------------------------------------- daily tournament
T_FEE, T_HOUR = 10, 20


def tday():
    n = now().astimezone(TZ)
    return (n.date() + dt.timedelta(days=1 if n.hour >= T_HOUR else 0)).isoformat()


def t_name(uid):
    return (card_info(uid) or {}).get('name') or uname(uid)


def t_join(uid):
    if not card_info(uid):
        return {'error': 'Avval kartangizni yasang'}
    d = tday()
    with MKT_LOCK:
        if store.q('SELECT 1 FROM tourn WHERE day=? AND uid=?', (d, uid), True):
            return {'error': 'Siz allaqachon ro‘yxatdasiz'}
        if balance(uid) < T_FEE:
            return {'error': f'Ball yetmaydi: {T_FEE} kerak'}
        store.add_points(uid, pred=-T_FEE)
        store.q('INSERT INTO tourn (day, uid) VALUES (?, ?)', (d, uid))
    return dict(t_state(uid), ok=True)


def t_state(uid):
    d = tday()
    ps = [r[0] for r in store.q('SELECT uid FROM tourn WHERE day=?', (d,), True)]
    start = dt.datetime.fromisoformat(d).replace(hour=T_HOUR, tzinfo=TZ)
    last = store.kv_get('tlast')
    return {'day': d, 'n': len(ps), 'pot': len(ps) * T_FEE, 'joined': uid in ps, 'fee': T_FEE, 'hour': T_HOUR,
            'left': max(0, int((start - now()).total_seconds())), 'players': [t_name(u) for u in ps[:30]],
            'last': store.kv_get(f'tres:{last}') if last else None}


def t_match(a, b, rnd):
    sa = eff_stats(a, (card_info(a) or {}).get('stats') or [70] * 6)
    sb = eff_stats(b, (card_info(b) or {}).get('stats') or [70] * 6)
    idx = rnd.sample(range(6), 3)
    xa, xb = sum(sa[i] for i in idx) + rnd.randint(0, 40), sum(sb[i] for i in idx) + rnd.randint(0, 40)
    return (a, b, xa, xb) if xa >= xb else (b, a, xa, xb)


def run_tournament(d):
    if store.kv_get(f'tres:{d}'):
        return
    ps = [r[0] for r in store.q('SELECT uid FROM tourn WHERE day=?', (d,), True)]
    if len(ps) < 2:
        store.kv_set(f'tres:{d}', {'day': d, 'cancel': True, 'n': len(ps)})
        for u in ps:
            store.add_points(u, pred=T_FEE)
            send(u, f'🏆 Bugungi turnirga yetarli ishtirokchi to‘planmadi. {T_FEE} ball qaytarildi.')
        return
    rnd = random.Random(f'tourn|{d}')
    rnd.shuffle(ps)
    cur, rounds, runner = ps[:], [], None
    while len(cur) > 1:
        bye = cur.pop() if len(cur) % 2 else None
        nxt, games = [], []
        for i in range(0, len(cur), 2):
            w, l, xa, xb = t_match(cur[i], cur[i + 1], rnd)
            games.append({'a': t_name(cur[i]), 'b': t_name(cur[i + 1]), 'sa': xa, 'sb': xb, 'w': t_name(w)})
            nxt.append(w)
            runner = l
        if bye:
            games.append({'a': t_name(bye), 'b': None, 'w': t_name(bye)})
            nxt.append(bye)
        rounds.append(games)
        cur = nxt
    champ, pot = cur[0], len(ps) * T_FEE
    p1 = int(pot * 0.7)
    p2 = pot - p1
    res = {'day': d, 'n': len(ps), 'pot': pot, 'champ': t_name(champ), 'runner': t_name(runner), 'p1': p1, 'p2': p2, 'rounds': rounds}
    store.kv_set(f'tres:{d}', res)
    store.kv_set('tlast', d)
    store.add_points(champ, quiz=p1)
    give_random(champ, 'legend')
    store.add_points(runner, quiz=p2)
    for u in ps:
        t = (f'🏆 Siz bugungi turnir chempionisiz! +{p1} ball va 🟣 AFSONAVIY karta!' if u == champ else
             f'🥈 Finalga chiqdingiz! +{p2} ball' if u == runner else
             f'🏆 Turnir yakunlandi. Chempion: {esc(res["champ"])}. Ertaga yana omad!')
        send(u, t, reply_markup=app_btn('🏆 Natijalarni ko‘rish', 'games'))


# ---------------------------------------------------------------- who is this player?
GUESS = json.load(open(os.path.join(HERE, 'guess.json'), encoding='utf-8'))
G_MAX, G_REW = 5, [15, 10, 5]


def g_view(s):
    out = {'played': s['n'], 'max': G_MAX}
    c = s.get('cur')
    if c:
        q = GUESS[c['q']]
        out['q'] = {'hints': q['hints'][:c['h']], 'opts': c['opts'], 'more': c['h'] < 3 and not c.get('done'),
                    'reward': G_REW[c['h'] - 1], 'next': G_REW[c['h']] if c['h'] < 3 else None,
                    'done': bool(c.get('done')), 'ok': c.get('ok'), 'pick': c.get('pick'), 'answer': q['name'] if c.get('done') else None}
    return out


def guess_action(uid, a, b):
    k = f'gs:{uid}:{today().isoformat()}'
    with MKT_LOCK:
        s = store.kv_get(k) or {'n': 0, 'cur': None, 'seen': []}
        c = s.get('cur')
        if a == 'guess_new':
            if c and not c.get('done'):
                return g_view(s)
            if s['n'] >= G_MAX:
                return dict(g_view(s), error='Bugungi savollar tugadi. Ertaga yana 5 ta!')
            left = [i for i in range(len(GUESS)) if i not in s['seen']] or list(range(len(GUESS)))
            qi = random.choice(left)
            opts = [GUESS[qi]['name']] + random.sample([g['name'] for j, g in enumerate(GUESS) if j != qi], 3)
            random.shuffle(opts)
            s.update(n=s['n'] + 1, cur={'q': qi, 'h': 1, 'opts': opts}, seen=s['seen'] + [qi])
        elif a == 'guess_hint' and c and not c.get('done') and c['h'] < 3:
            c['h'] += 1
        elif a == 'guess_answer' and c and not c.get('done'):
            try:
                i = int(b.get('i'))
            except (TypeError, ValueError):
                return {'error': 'Variantni tanlang'}
            ok = c['opts'][i] == GUESS[c['q']]['name']
            c.update(done=True, ok=ok, pick=i)
            if ok:
                store.add_points(uid, quiz=G_REW[c['h'] - 1])
        store.kv_set(k, s)
    return dict(g_view(s), balance=balance(uid))


# ---------------------------------------------------------------- card value (price tag on every card)
VAL = {'silver': 10, 'gold': 30, 'diamond': 80, 'snow': 160}


def recent_sales():
    out = {}
    for key, p in store.q('SELECT item, price FROM trades ORDER BY at DESC LIMIT 600', (), True):
        if len(out.setdefault(key, [])) < 5:
            out[key].append(p)
    return out


def card_value(key, sales=None):
    """Estimated price: rarity base x rating curve x star bonus, blended with recent market sales."""
    i = item_info(key)
    if not i:
        return 0
    v = VAL.get(i['rarity'], 10) * (i['ovr'] / 80) ** 2 * (1.5 if i['star'] else 1)
    sold = sales.get(key, []) if sales is not None else \
        [p for (p,) in store.q('SELECT price FROM trades WHERE item=? ORDER BY at DESC LIMIT 5', (key,), True)]
    if sold:
        v = 0.5 * v + 0.5 * sum(sold) / len(sold)
    return max(quick_price(key) + 1, int(round(v)))


# ---------------------------------------------------------------- shop: unlimited packs for points
SHOP = [
    # id, title, price, odds, event_only
    ('std', 'Oddiy paket', 25, [('silver', 65), ('gold', 28), ('diamond', 7)], False),
    ('gold', 'Oltin paket', 70, [('gold', 80), ('diamond', 20)], False),
    ('diamond', 'Brilliant paket', 180, [('diamond', 100)], False),
    ('snow', 'Yangi yil paketi', 140, [('snow', 30), ('diamond', 30), ('gold', 40)], True),
]


def shop_view(uid):
    ev = event_on()
    return {'packs': [{'id': i, 'title': t, 'price': p, 'odds': [[r, w] for r, w in o], 'event': e}
                      for i, t, p, o, e in SHOP if ev or not e], 'balance': balance(uid)}


def give_random(uid, rarity, rnd=None):
    rnd = rnd or random.SystemRandom()
    key = f'{rnd.choice(POOL)["id"]}:{rarity}'
    coll_give(uid, key)
    return key


def card_out(key):
    i = item_info(key)
    rarity = i['rarity']
    return {'key': key, 'rarity': rarity, 'name': i['name'], 'pos': i['pos'], 'ovr': i['ovr'], 'star': i['star'],
            'value': card_value(key), 'img': b64img(card.render(i['name'], i['pos'], i['num'], stats=i['stats'], tier=rarity))}


def shop_buy(uid, pid):
    p = next((x for x in SHOP if x[0] == pid), None)
    if not p or (p[4] and not event_on()):
        return {'error': 'Bu paket hozir sotuvda yo‘q'}
    _, title, price, odds, _ = p
    with MKT_LOCK:
        if balance(uid) < price:
            return {'error': f'Ball yetmaydi: {price} kerak, sizda {balance(uid)}'}
        store.add_points(uid, pred=-price)
        rnd = random.SystemRandom()
        rarity = rnd.choices([r for r, _ in odds], [w for _, w in odds])[0]
        key = give_random(uid, rarity, rnd)
        store.q('INSERT INTO buys (id, uid, kind, item, price, day, at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (os.urandom(6).hex(), uid, pid, key, price, today().isoformat(), iso()))
    return dict(card_out(key), ok=True, title=title, balance=balance(uid))


# ---------------------------------------------------------------- gifts: send a card from your collection to a friend
GIFT_DAY = 3


def gifts_left(uid):
    n = store.q('SELECT COUNT(*) FROM gifts WHERE src=? AND day=?', (uid, today().isoformat()), True)[0][0]
    return max(0, GIFT_DAY - n)


def gift(uid, key, code, sender_name):
    m = re.search(r'\d{5,15}', str(code or ''))
    if not m:
        return {'error': 'Do‘stingizning kodini yozing (u «Maydon» bo‘limida ko‘rinadi)'}
    to = int(m[0])
    if to == uid:
        return {'error': 'O‘zingizga sovg‘a qilib bo‘lmaydi'}
    if not store.q('SELECT 1 FROM users WHERE id=?', (to,), True):
        return {'error': 'Bu kod bo‘yicha foydalanuvchi topilmadi'}
    i = item_info(key)
    if not i:
        return {'error': 'Karta topilmadi'}
    with MKT_LOCK:
        if gifts_left(uid) <= 0:
            return {'error': f'Bugun {GIFT_DAY} ta sovg‘a yuborildi. Ertaga yana!'}
        if not coll_take(uid, key):
            return {'error': 'Bu karta kolleksiyangizda yo‘q'}
        coll_give(to, key)
        store.q('INSERT INTO gifts (id, src, dst, item, day, at) VALUES (?, ?, ?, ?, ?, ?)',
                (os.urandom(6).hex(), uid, to, key, today().isoformat(), iso()))
    img = card.render(i['name'], i['pos'], i['num'], stats=i['stats'], tier=i['rarity'])
    threading.Thread(target=tg, args=('sendPhoto',), kwargs={
        'files': {'photo': ('sovga.jpg', img, 'image/jpeg')}, 'chat_id': to, 'parse_mode': 'HTML',
        'caption': f'🎁 <b>{esc(sender_name)}</b> sizga karta sovg‘a qildi: {RAR_UZ[i["rarity"]]} <b>{esc(i["name"])}</b> · {i["ovr"]}\nKarta kolleksiyangizda!',
        'reply_markup': app_btn('📚 Kolleksiyani ochish', 'pack')}, daemon=True).start()
    return {'ok': True, 'to': uname(to), 'left': gifts_left(uid)}


# ---------------------------------------------------------------- levels + achievements
LEVELS = [(0, 'Havaskor'), (100, 'Akademiya'), (300, 'Dubl'), (700, 'Asosiy tarkib'), (1500, 'Kapitan'), (3000, 'Yulduz'), (6000, 'Afsona')]
LVL_REWARD = 25  # x level number, paid once when the level is reached
ACH = [
    # id, emoji, title, description, stat, target, reward
    ('card', '🃏', 'Birinchi qadam', 'O‘z kartangni yarat', 'card', 1, 10),
    ('coll25', '📚', 'Kolleksioner', '25 xil karta yig‘', 'kinds', 25, 30),
    ('coll60', '🗂', 'Ensiklopediya', '60 xil karta yig‘', 'kinds', 60, 100),
    ('dia5', '💎', 'Brilliant ovchi', '5 xil brilliant karta', 'dia', 5, 50),
    ('snow1', '❄️', 'Qor bobo', 'Yangi yil kartasini ol', 'snow', 1, 30),
    ('duel25', '⚔️', 'Gladiator', '25 ta duelda yut', 'duels', 25, 40),
    ('duel100', '🗡', 'Afsonaviy jangchi', '100 ta duelda yut', 'duels', 100, 120),
    ('quiz15', '🧠', 'Bilimdon', 'Kunning savoliga 15 marta to‘g‘ri javob ber', 'quiz', 15, 40),
    ('streak14', '🔥', 'Temir iroda', '14 kun ketma-ket kir', 'streak', 14, 50),
    ('trade10', '🤝', 'Savdogar', 'Bozorda 10 ta savdo qil', 'trades', 10, 40),
    ('gift5', '🎁', 'Saxiy', 'Do‘stlarga 5 ta karta sovg‘a qil', 'gifts', 5, 30),
    ('ref3', '👥', 'Lider', '3 ta do‘st taklif qil', 'refs', 3, 50),
    ('pred1', '🔮', 'Bashoratchi', 'O‘yin hisobini aniq top', 'exact', 1, 25),
    ('shop10', '🛍', 'Paket ishqibozi', 'Do‘kondan 10 ta paket och', 'buys', 10, 30),
]


def prog_stats(uid):
    one = lambda sql, args=(uid,): store.q(sql, args, True)[0][0] or 0
    rar = {r: n for r, n in store.q('SELECT rarity, COUNT(*) FROM coll WHERE uid=? GROUP BY rarity', (uid,), True)}
    return {'card': 1 if card_info(uid) else 0, 'kinds': sum(rar.values()), 'dia': rar.get('diamond', 0), 'snow': rar.get('snow', 0),
            'duels': one('SELECT COUNT(*) FROM duels WHERE winner=?'), 'quiz': one('SELECT COUNT(*) FROM quiz WHERE uid=? AND ok=1'),
            'streak': (store.kv_get(f'streak:{uid}') or {}).get('n', 0), 'trades': one('SELECT COUNT(*) FROM trades WHERE seller=? OR buyer=?', (uid, uid)),
            'gifts': one('SELECT COUNT(*) FROM gifts WHERE src=?'), 'refs': ref_count(uid),
            'exact': one('SELECT COUNT(*) FROM preds WHERE uid=? AND pts=5'), 'buys': one('SELECT COUNT(*) FROM buys WHERE uid=?'),
            'packs': one('SELECT COUNT(*) FROM packs WHERE uid=?')}


def xp_of(s, badges):
    return (10 * s['quiz'] + 4 * s['duels'] + 3 * s['packs'] + 5 * s['buys'] + 25 * s['refs'] + 10 * s['gifts'] +
            8 * s['trades'] + 15 * s['exact'] + 5 * s['kinds'] + 20 * badges + 2 * min(s['streak'], 60))


def progress(uid):
    """Returns level + badges. Unlocks are remembered (a broken streak keeps its badge); level-ups pay out once."""
    s = prog_stats(uid)
    with MKT_LOCK:
        st = store.kv_get(f'prog:{uid}') or {'u': [], 'c': [], 'lvl': 0}
        new_u = [a[0] for a in ACH if a[0] not in st['u'] and s[a[4]] >= a[5]]
        st['u'] += new_u
        xp = xp_of(s, len(st['u']))
        lvl = max(i for i, (t, _) in enumerate(LEVELS) if xp >= t)
        paid = 0
        if lvl > st['lvl']:
            paid = sum(LVL_REWARD * k for k in range(st['lvl'] + 1, lvl + 1))
            store.add_points(uid, quiz=paid)
            st['lvl'] = lvl
        if new_u or paid:
            store.kv_set(f'prog:{uid}', st)
    nxt = LEVELS[lvl + 1][0] if lvl + 1 < len(LEVELS) else None
    return {'xp': xp, 'level': lvl + 1, 'title': LEVELS[lvl][1], 'from': LEVELS[lvl][0], 'to': nxt,
            'next_title': LEVELS[lvl + 1][1] if nxt else None, 'levelup': paid, 'new': new_u,
            'badges': [{'id': i, 'e': e, 't': t, 'd': d, 'p': min(s[k], n), 'n': n, 'r': r,
                        'u': i in st['u'], 'c': i in st['c']} for i, e, t, d, k, n, r in ACH]}


def claim_badge(uid, bid_):
    a = next((x for x in ACH if x[0] == bid_), None)
    if not a:
        return {'error': 'Yutuq topilmadi'}
    progress(uid)
    with MKT_LOCK:
        st = store.kv_get(f'prog:{uid}') or {'u': [], 'c': [], 'lvl': 0}
        if bid_ not in st['u']:
            return {'error': 'Bu yutuq hali ochilmagan'}
        if bid_ in st['c']:
            return {'error': 'Mukofot olingan'}
        st['c'].append(bid_)
        store.kv_set(f'prog:{uid}', st)
        store.add_points(uid, quiz=a[6])
    return dict(progress(uid), ok=True, reward=a[6], balance=balance(uid))


def level_of(uid):
    st = store.kv_get(f'prog:{uid}') or {}
    return st.get('lvl', 0) + 1


# ---------------------------------------------------------------- New Year event: 1 Dec – 7 Jan, daily gift box, snow cards
def event_on(d=None):
    d = d or today()
    return d.month == 12 or (d.month == 1 and d.day <= 7)


def advent_prize(day):
    if day in (25, 31):
        return {'kind': 'snow', 'pts': 100 if day == 31 else 30}
    if day % 7 == 0:
        return {'kind': 'diamond', 'pts': 0}
    if day % 3 == 0:
        return {'kind': 'gold', 'pts': 0}
    return {'kind': 'pts', 'pts': 10 + day}


def new_year_at():
    d = today()
    y = d.year + 1 if d.month == 12 else d.year
    return dt.datetime(y, 1, 1, tzinfo=TZ)


def advent_view(uid):
    d = today()
    got = {k.rsplit(':', 1)[1] for (k,) in store.q('SELECT k FROM kv WHERE k LIKE ?', (f'adv:{uid}:%',), True)}
    days = []
    if d.month == 12:
        for n in range(1, 32):
            iso_d = dt.date(d.year, 12, n).isoformat()
            days.append({'n': n, 'prize': advent_prize(n), 'got': iso_d in got,
                         'state': 'today' if n == d.day else ('past' if n < d.day else 'soon')})
    return {'on': event_on(), 'today': d.day if d.month == 12 else None, 'days': days,
            'left': max(0, int((new_year_at() - now()).total_seconds())), 'got_today': d.isoformat() in got}


def advent_open(uid):
    d = today()
    if d.month != 12:
        return {'error': 'Sovg‘a qutilari faqat dekabrda'}
    k = f'adv:{uid}:{d.isoformat()}'
    with MKT_LOCK:
        if store.kv_get(k):
            return {'error': 'Bugungi qutini ochib bo‘lgansiz. Ertaga yangisi!'}
        store.kv_set(k, 1)
        p = advent_prize(d.day)
        out = {'ok': True, 'day': d.day, 'kind': p['kind'], 'pts': p['pts']}
        if p['pts']:
            store.add_points(uid, quiz=p['pts'])
        key = give_random(uid, p['kind']) if p['kind'] != 'pts' else None
    if key:
        out['card'] = card_out(key)
    out['balance'] = balance(uid)
    return out


# ---------------------------------------------------------------- duel 2.0: 3 collection cards, ELO rating, leagues
LEAGUES = [(0, 'Bronza', '🥉'), (1100, 'Kumush', '🥈'), (1250, 'Oltin', '🥇'), (1400, 'Platina', '💠'), (1600, 'Olmos', '💎')]
ELO0, ELO_K = 1000, 32


def elo(uid):
    return int(store.kv_get(f'elo:{uid}') or ELO0)


def league(r):
    n, e = next((n, e) for t, n, e in reversed(LEAGUES) if r >= t)
    return {'name': n, 'e': e}


def duel_cap(uid):
    return DUEL_LIMIT + (store.kv_get(f'xduel:{uid}:{today().isoformat()}') or 0)


def duels_today(uid):
    return store.q('SELECT COUNT(*) FROM duels WHERE a=? AND day=?', (uid, today().isoformat()), True)[0][0]


def coll_cards(uid):
    out = []
    for key, rar, cnt in store.q('SELECT item, rarity, cnt FROM coll WHERE uid=?', (uid,), True):
        i = item_info(key)
        if i:
            out.append(dict(i, cnt=cnt))
    return out


def lineup(uid):
    """3 cards for duels: the saved picks that are still owned, topped up with the strongest cards."""
    cards = {c['key']: c for c in coll_cards(uid)}
    keys = [k for k in (store.kv_get(f'lineup:{uid}') or []) if k in cards][:3]
    for c in sorted(cards.values(), key=lambda c: -c['ovr']):
        if len(keys) >= 3:
            break
        if c['key'] not in keys:
            keys.append(c['key'])
    out = [cards[k] for k in keys]
    if len(out) < 3 and card_info(uid):
        m = my_card(uid)
        st = m.get('stats') or [75] * 6
        own = {'key': 'own', 'name': m['name'], 'pos': m['pos'], 'num': m.get('num'), 'rarity': 'own',
               'ovr': round(sum(st) / 6), 'stats': st, 'star': False}
        out += [own] * (3 - len(out))
    while out and len(out) < 3:
        out.append(out[-1])
    return out


def pick_opponent(uid):
    ids = {r[0] for r in store.q('SELECT DISTINCT uid FROM coll', (), True)}
    ids |= {int(k.split(':')[1]) for (k,) in store.q("SELECT k FROM kv WHERE k LIKE 'card:%'", (), True)}
    ids.discard(uid)
    if not ids:
        return None
    ratings = {int(k.split(':')[1]): int(json.loads(v)) for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'elo:%'", (), True)}
    me = elo(uid)
    near = sorted(ids, key=lambda i: abs(ratings.get(i, ELO0) - me) + random.random() * 60)[:8]
    return random.choice(near)


def pub(c):
    return {k: c.get(k) for k in ('key', 'name', 'pos', 'rarity', 'ovr', 'star')}


def duel2(uid, code=None):
    if duels_today(uid) >= duel_cap(uid):
        return {'error': 'Bugungi duellar tugadi. Reklama ko‘rib +3 duel ol yoki ertaga qayt!', 'need_ad': True}
    A = lineup(uid)
    if not A:
        return {'error': 'Duel uchun karta kerak: kartangni yarat yoki paket och'}
    if code:
        opp = int(re.sub(r'\D', '', str(code)) or 0)
        if opp == uid or not store.q('SELECT 1 FROM users WHERE id=?', (opp,), True):
            return {'error': 'Bu kod bo‘yicha o‘yinchi topilmadi'}
    else:
        opp = pick_opponent(uid)
        if not opp:
            return {'error': 'Hozircha raqib yo‘q — do‘stlaringni taklif qil!'}
    B = lineup(opp)
    if not B:
        return {'error': 'Raqibda hali karta yo‘q'}
    rnd = random.SystemRandom()
    rounds, wa = [], 0
    for a, b_ in zip(A, B):
        i = rnd.randrange(6)
        th = theme_week()['pos']
        va, vb = a['stats'][i] + rnd.randint(-5, 5) + (4 if a['pos'] in th else 0), b_['stats'][i] + rnd.randint(-5, 5) + (4 if b_['pos'] in th else 0)
        if va == vb:
            va += rnd.choice([-1, 1])
        rounds.append({'a': pub(a), 'b': pub(b_), 'lab': card.labels_for(a['pos'])[i], 'lab_b': card.labels_for(b_['pos'])[i], 'va': va, 'vb': vb})
        wa += va > vb
    win = wa >= 2
    with MKT_LOCK:
        ra, rb = elo(uid), elo(opp)
        ea = 1 / (1 + 10 ** ((rb - ra) / 400))
        dlt = round(ELO_K * ((1 if win else 0) - ea))
        if win and dlt < 1:
            dlt = 1
        if not win and dlt > -1:
            dlt = -1
        store.kv_set(f'elo:{uid}', max(100, ra + dlt))
        store.kv_set(f'elo:{opp}', max(100, rb - dlt))
        store.q('INSERT INTO duels (id, a, b, winner, day, at) VALUES (?, ?, ?, ?, ?, ?)',
                (os.urandom(5).hex(), uid, opp, uid if win else opp, today().isoformat(), iso()))
        store.add_points(uid if win else opp, quiz=5)
        store.kv_set(f'lastloss:{uid}', None if win else {'d': -dlt, 'at': iso()})
    me_name, op_name = t_name(uid), t_name(opp)
    threading.Thread(target=send, args=(opp, f'⚔️ <b>{esc(me_name)}</b> tarkibingizni duelga chaqirdi — '
                                         f'{"u yutdi 😤 Reytingingiz " + str(-dlt) + " ga tushdi" if win else "siz yutdingiz! 🏆 +5 ball, reyting +" + str(dlt)}'),
                     kwargs={'reply_markup': app_btn('⚔️ Qasos olish', 'duel')}, daemon=True).start()
    r = elo(uid)
    return {'win': win, 'opp': op_name, 'opp_elo': elo(opp), 'rounds': rounds, 'elo': r, 'delta': dlt, 'league': league(r),
            'left': max(0, duel_cap(uid) - duels_today(uid)), 'balance': balance(uid), 'can_save': not win}


def duel_view(uid):
    r = elo(uid)
    rows = sorted(((int(k.split(':')[1]), int(json.loads(v))) for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'elo:%'", (), True)),
                  key=lambda x: -x[1])
    rank = next((i + 1 for i, (u, _) in enumerate(rows) if u == uid), None)
    nxt = next(((t, n) for t, n, _ in LEAGUES if t > r), None)
    return {'elo': r, 'league': league(r), 'next': {'at': nxt[0], 'name': nxt[1]} if nxt else None, 'rank': rank,
            'theme': theme_week(), 'left': max(0, duel_cap(uid) - duels_today(uid)), 'limit': duel_cap(uid), 'saveable': bool(store.kv_get(f'lastloss:{uid}')),
            'lineup': [pub(c) for c in lineup(uid)], 'saved': store.kv_get(f'lineup:{uid}') or [],
            'top': [{'name': t_name(u), 'elo': e, 'league': league(e), 'me': u == uid} for u, e in rows[:15]]}


def set_lineup(uid, keys):
    have = {c['key'] for c in coll_cards(uid)}
    keys = [k for k in (keys or []) if k in have]
    if len(set(keys)) != len(keys):
        return {'error': 'Bitta kartani ikki marta qo‘yib bo‘lmaydi'}
    store.kv_set(f'lineup:{uid}', keys[:3])
    return dict(duel_view(uid), ok=True)


# ---------------------------------------------------------------- penalty shoot-out vs the bot
PEN_STAKES, PEN_DAY, PEN_ROUNDS, PEN_SD = (0, 10, 25, 50), 10, 5, 3
SAVE_P, MISS_P = 0.8, 0.07  # keeper guessed right -> saves 80%; any shot misses the frame 7%


def pen_played(uid):
    return store.q('SELECT COUNT(*) FROM pens WHERE uid=? AND day=?', (uid, today().isoformat()), True)[0][0]


def pen_view(uid, s=None):
    s = s if s is not None else store.kv_get(f'pen:{uid}')
    return {'game': s, 'played': pen_played(uid), 'max': PEN_DAY, 'stakes': PEN_STAKES, 'balance': balance(uid)}


def pen_decided(s):
    me, bot_ = sum(s['me']), sum(s['bot'])
    n_me, n_bot = len(s['me']), len(s['bot'])
    if n_me <= PEN_ROUNDS and n_bot <= PEN_ROUNDS and max(n_me, n_bot) <= PEN_ROUNDS:
        if me + (PEN_ROUNDS - n_me) < bot_ or bot_ + (PEN_ROUNDS - n_bot) < me:
            return True
        return n_me == n_bot == PEN_ROUNDS and me != bot_
    # sudden death: decided after each full pair
    return n_me == n_bot and me != bot_ or n_me == n_bot == PEN_ROUNDS + PEN_SD


def pen_finish(uid, s):
    me, bot_ = sum(s['me']), sum(s['bot'])
    res = 'win' if me > bot_ else 'lose' if me < bot_ else 'draw'
    pay = 2 * s['stake'] + 5 if res == 'win' else s['stake'] if res == 'draw' else 0
    if pay:
        store.add_points(uid, quiz=pay)
    s.update(done=True, res=res, pay=pay)
    store.q('INSERT INTO pens (id, uid, day, win, stake) VALUES (?, ?, ?, ?, ?)',
            (os.urandom(5).hex(), uid, today().isoformat(), int(res == 'win'), s['stake']))


def pen_action(uid, a, b):
    k = f'pen:{uid}'
    with MKT_LOCK:
        s = store.kv_get(k)
        if a == 'pen':
            return pen_view(uid, s)
        if a == 'pen_start':
            if s and not s.get('done'):
                return pen_view(uid, s)
            try:
                stake = int(b.get('stake') or 0)
            except (TypeError, ValueError):
                stake = -1
            if stake not in PEN_STAKES:
                return dict(pen_view(uid, s), error='Tikish miqdorini tanlang')
            if pen_played(uid) >= PEN_DAY:
                return dict(pen_view(uid, s), error=f'Bugungi {PEN_DAY} ta o‘yin tugadi. Ertaga yana!')
            if stake and balance(uid) < stake:
                return dict(pen_view(uid, s), error=f'Ball yetmaydi: {stake} kerak')
            if stake:
                store.add_points(uid, pred=-stake)
            s = {'stake': stake, 'me': [], 'bot': [], 'turn': 'shoot', 'last': None, 'done': False}
        elif a in ('pen_shoot', 'pen_keep') and s and not s.get('done'):
            try:
                d = int(b.get('dir'))
            except (TypeError, ValueError):
                d = -1
            if d not in (0, 1, 2):
                return dict(pen_view(uid, s), error='Tomonni tanlang')
            rnd = random.SystemRandom()
            if a == 'pen_shoot' and s['turn'] == 'shoot':
                dive = rnd.randrange(3)
                miss = rnd.random() < MISS_P
                goal = not miss and (dive != d or rnd.random() > SAVE_P)
                s['me'].append(int(goal))
                s['last'] = {'who': 'me', 'shot': d, 'dive': dive, 'goal': goal, 'miss': miss}
                s['turn'] = 'keep'
            elif a == 'pen_keep' and s['turn'] == 'keep':
                shot = rnd.choices([0, 1, 2], [40, 20, 40])[0]
                miss = rnd.random() < MISS_P
                goal = not miss and (shot != d or rnd.random() > SAVE_P)
                s['bot'].append(int(goal))
                s['last'] = {'who': 'bot', 'shot': shot, 'dive': d, 'goal': goal, 'miss': miss}
                s['turn'] = 'shoot'
            else:
                return pen_view(uid, s)
            if pen_decided(s):
                pen_finish(uid, s)
        else:
            return pen_view(uid, s)
        store.kv_set(k, s)
    return pen_view(uid, s)


# ---------------------------------------------------------------- clubs: weekly team competition
CLUB_COST, CLUB_MAX = 100, 20
CLUB_PRIZES = (50, 25, 10)
CLUB_EMOJI = ['⚽', '🦁', '🐺', '🦅', '🔥', '⚡', '👑', '🐉', '🌙', '⭐', '🛡', '🚀']


def week_bounds(d=None):
    d = d or today()
    mon = d - dt.timedelta(days=d.weekday())
    return mon.isoformat(), (mon + dt.timedelta(days=6)).isoformat()


def activity_scores(a, z):
    """Weekly activity points per user: duel win 3, quiz 5, penalty win 2, daily pack 2."""
    sc = {}
    for sql, w in (('SELECT winner, COUNT(*) FROM duels WHERE day BETWEEN ? AND ? GROUP BY winner', 3),
                   ('SELECT uid, COUNT(*) FROM quiz WHERE ok=1 AND day BETWEEN ? AND ? GROUP BY uid', 5),
                   ('SELECT uid, COUNT(*) FROM pens WHERE win=1 AND day BETWEEN ? AND ? GROUP BY uid', 2),
                   ('SELECT uid, COUNT(*) FROM packs WHERE day BETWEEN ? AND ? GROUP BY uid', 2)):
        for u, n in store.q(sql, (a, z), True):
            sc[u] = sc.get(u, 0) + w * n
    return sc


def club_table(a=None, z=None):
    if a is None:
        a, z = week_bounds()
    sc = activity_scores(a, z)
    clubs = {c: {'id': c, 'name': n, 'emoji': e, 'owner': o, 'members': [], 'score': 0}
             for c, n, e, o in store.q('SELECT id, name, emoji, owner FROM clubs', (), True)}
    for u, c in store.q('SELECT uid, club FROM clubm', (), True):
        if c in clubs:
            clubs[c]['members'].append({'uid': u, 'name': t_name(u), 'score': sc.get(u, 0)})
            clubs[c]['score'] += sc.get(u, 0)
    out = sorted(clubs.values(), key=lambda c: (-c['score'], c['name']))
    for i, c in enumerate(out):
        c['rank'] = i + 1
        c['members'].sort(key=lambda m: -m['score'])
    return out


def my_club_id(uid):
    r = store.q('SELECT club FROM clubm WHERE uid=?', (uid,), True)
    return r[0][0] if r else None


def club_view(uid):
    t = club_table()
    mine = my_club_id(uid)
    a, z = week_bounds()
    end = dt.datetime.fromisoformat(z).replace(hour=23, minute=59, tzinfo=TZ)
    return {'clubs': [{k: c[k] for k in ('id', 'name', 'emoji', 'score', 'rank')} | {'n': len(c['members'])} for c in t],
            'mine': next((dict(c, me=uid, owner_me=c['owner'] == uid) for c in t if c['id'] == mine), None),
            'cost': CLUB_COST, 'max': CLUB_MAX, 'prizes': CLUB_PRIZES, 'emoji': CLUB_EMOJI, 'balance': balance(uid),
            'left': max(0, int((end - now()).total_seconds())), 'last': store.kv_get('club_last')}


def club_action(uid, a, b):
    with MKT_LOCK:
        mine = my_club_id(uid)
        if a == 'club_new':
            name = re.sub(r'\s+', ' ', str(b.get('name') or '')).strip()[:20]
            emo = b.get('emoji') if b.get('emoji') in CLUB_EMOJI else '⚽'
            if mine:
                return {'error': 'Siz allaqachon klubdasiz'}
            if len(name) < 3:
                return {'error': 'Klub nomi kamida 3 harf'}
            if any(n.lower() == name.lower() for (n,) in store.q('SELECT name FROM clubs', (), True)):
                return {'error': 'Bu nom band'}
            if balance(uid) < CLUB_COST:
                return {'error': f'Klub ochish uchun {CLUB_COST} ball kerak'}
            store.add_points(uid, pred=-CLUB_COST)
            cid = os.urandom(4).hex()
            store.q('INSERT INTO clubs (id, name, emoji, owner, created) VALUES (?, ?, ?, ?, ?)', (cid, name, emo, uid, iso()))
            store.q('INSERT INTO clubm (uid, club, joined) VALUES (?, ?, ?)', (uid, cid, iso()))
        elif a == 'club_join':
            cid = str(b.get('id') or '')
            if mine:
                return {'error': 'Avval hozirgi klubingizdan chiqing'}
            if not store.q('SELECT 1 FROM clubs WHERE id=?', (cid,), True):
                return {'error': 'Klub topilmadi'}
            if store.q('SELECT COUNT(*) FROM clubm WHERE club=?', (cid,), True)[0][0] >= CLUB_MAX:
                return {'error': f'Klub to‘la ({CLUB_MAX} kishi)'}
            store.q('INSERT INTO clubm (uid, club, joined) VALUES (?, ?, ?)', (uid, cid, iso()))
            own = store.q('SELECT owner, name FROM clubs WHERE id=?', (cid,), True)[0]
            threading.Thread(target=send, args=(own[0], f'🛡 <b>{esc(t_name(uid))}</b> «{esc(own[1])}» klubiga qo‘shildi!'), daemon=True).start()
        elif a == 'club_leave':
            if not mine:
                return {'error': 'Siz klubda emassiz'}
            store.q('DELETE FROM clubm WHERE uid=?', (uid,))
            rest = store.q('SELECT uid FROM clubm WHERE club=? ORDER BY joined', (mine,), True)
            if not rest:
                store.q('DELETE FROM clubs WHERE id=?', (mine,))
            elif store.q('SELECT owner FROM clubs WHERE id=?', (mine,), True)[0][0] == uid:
                store.q('UPDATE clubs SET owner=? WHERE id=?', (rest[0][0], mine))
    return dict(club_view(uid), ok=True)


def club_weekly():
    """Monday: pay last week's top 3 clubs (every member) and announce."""
    a, z = week_bounds(today() - dt.timedelta(days=7))
    if store.kv_get('club_paid') == a:
        return
    store.kv_set('club_paid', a)
    top = [c for c in club_table(a, z) if c['score'] > 0][:3]
    if not top:
        return
    store.kv_set('club_last', {'week': a, 'top': [{'name': c['name'], 'emoji': c['emoji'], 'score': c['score'], 'prize': p}
                                                  for c, p in zip(top, CLUB_PRIZES)]})
    for c, p in zip(top, CLUB_PRIZES):
        for m in c['members']:
            store.add_points(m['uid'], quiz=p)
            send(m['uid'], f'🛡 Klubingiz <b>{esc(c["emoji"])} {esc(c["name"])}</b> o‘tgan haftada {c["rank"]}-o‘rinni oldi! Sizga +{p} ball 🎉',
                 reply_markup=app_btn('🛡 Klubni ochish', 'games'))
            time.sleep(0.05)


# ---------------------------------------------------------------- weekly lottery (draw Sunday 20:00 Tashkent)
TICKET, MAX_TICKETS, LOTTO_BONUS, L_HOUR = 10, 50, 50, 20


def lotto_week():
    n = now().astimezone(TZ)
    d = n.date() + dt.timedelta(days=1 if n.weekday() == 6 and n.hour >= L_HOUR else 0)
    return week_id(d)


def lotto_draw_at(wk):
    y, w = wk.split('-W')
    sun = dt.date.fromisocalendar(int(y), int(w), 7)
    return dt.datetime(sun.year, sun.month, sun.day, L_HOUR, tzinfo=TZ)


def lotto_view(uid):
    wk = lotto_week()
    rows = store.q('SELECT uid, n FROM lotto WHERE week=?', (wk,), True)
    tickets = sum(n for _, n in rows)
    last = store.kv_get('llast')
    return {'week': wk, 'tickets': tickets, 'players': len(rows), 'mine': next((n for u, n in rows if u == uid), 0),
            'pot': tickets * TICKET + LOTTO_BONUS if rows else LOTTO_BONUS, 'price': TICKET, 'max': MAX_TICKETS,
            'left': max(0, int((lotto_draw_at(wk) - now()).total_seconds())), 'balance': balance(uid),
            'last': store.kv_get(f'lres:{last}') if last else None}


def lotto_buy(uid, n):
    try:
        n = int(n)
    except (TypeError, ValueError):
        return {'error': 'Chiptalar sonini yozing'}
    if not 1 <= n <= MAX_TICKETS:
        return {'error': f'1 dan {MAX_TICKETS} tagacha'}
    wk = lotto_week()
    with MKT_LOCK:
        r = store.q('SELECT n FROM lotto WHERE week=? AND uid=?', (wk, uid), True)
        have = r[0][0] if r else 0
        if have + n > MAX_TICKETS:
            return {'error': f'Haftasiga ko‘pi bilan {MAX_TICKETS} ta chipta. Sizda {have} ta bor'}
        cost = n * TICKET
        if balance(uid) < cost:
            return {'error': f'Ball yetmaydi: {cost} kerak'}
        store.add_points(uid, pred=-cost)
        store.upsert('lotto', ['week', 'uid'], {'week': wk, 'uid': uid, 'n': have + n})
    return dict(lotto_view(uid), ok=True)


def lotto_draw(wk):
    if store.kv_get(f'lres:{wk}') or now() < lotto_draw_at(wk):
        return
    rows = store.q('SELECT uid, n FROM lotto WHERE week=?', (wk,), True)
    if not rows:
        store.kv_set(f'lres:{wk}', {'week': wk, 'empty': True})
        return
    tickets = sum(n for _, n in rows)
    if len(rows) < 2:
        u, n = rows[0]
        store.add_points(u, pred=n * TICKET)
        store.kv_set(f'lres:{wk}', {'week': wk, 'cancel': True})
        send(u, f'🎟 Lotereyada boshqa ishtirokchi bo‘lmadi — {n * TICKET} ball qaytarildi.')
        return
    pot = tickets * TICKET + LOTTO_BONUS
    rnd = random.SystemRandom()
    w1 = rnd.choices([u for u, _ in rows], [n for _, n in rows])[0]
    rest = [(u, n) for u, n in rows if u != w1]
    w2 = rnd.choices([u for u, _ in rest], [n for _, n in rest])[0]
    p1 = int(pot * 0.8)
    p2 = pot - p1
    res = {'week': wk, 'pot': pot, 'players': len(rows), 'tickets': tickets, 'w1': t_name(w1), 'p1': p1, 'w2': t_name(w2), 'p2': p2}
    store.kv_set(f'lres:{wk}', res)
    store.kv_set('llast', wk)
    store.add_points(w1, quiz=p1)
    store.add_points(w2, quiz=p2)
    for u, n in rows:
        t = (f'🎰 <b>JEKPOT!</b> Siz haftalik lotereyada yutdingiz: <b>+{p1} ball</b> 🎉' if u == w1 else
             f'🎟 Lotereyada 2-o‘rin! <b>+{p2} ball</b>' if u == w2 else
             f'🎟 Lotereya o‘ynaldi. Jekpot ({p1} ball) — {esc(res["w1"])}. Keyingi hafta omad sizga kulib boqsin!')
        send(u, t, reply_markup=app_btn('🎟 Lotereya', 'games'))
        time.sleep(0.05)
    players = {u for u, _ in rows}
    for (u,) in store.q('SELECT id FROM users', (), True):
        if u not in players and not store.kv_get(f'mute:{u}'):
            send(u, f'🎰 Haftalik lotereya jekpoti <b>{p1} ball</b> — g‘olib {esc(res["w1"])}! Yangi hafta chiptalari sotuvda.',
                 reply_markup=app_btn('🎟 Chipta olish', 'games'))
            time.sleep(0.05)


def lotto_tick():
    for back in (7, 0):
        lotto_draw(week_id(today() - dt.timedelta(days=back)))


# ================================================================ Telegram Stars shop
STARS = {  # sku: (title, description, stars)
    'pts300': ('300 ball', 'Hisobingizga darhol 300 ball qo‘shiladi', 25),
    'pts1500': ('1500 ball', 'Hisobingizga darhol 1500 ball qo‘shiladi — eng foydali', 100),
    'pk_gold': ('Oltin paket', 'Kafolatlangan oltin karta, 15% ehtimol bilan brilliant', 30),
    'pk_dia': ('Brilliant paket', '100% brilliant karta', 75),
    'spin10': ('10 ta aylantirish', 'Omadli g‘ildirakni 10 marta bepul aylantirish', 20),
    'pass': ('Premium mavsum yo‘li', 'Shu oyning premium mukofotlari ochiladi', 150),
}


def stars_view(uid):
    return {'items': [{'sku': k, 'title': t, 'desc': d, 'stars': p, 'owned': k == 'pass' and pass_premium(uid)} for k, (t, d, p) in STARS.items()]}


def stars_link(uid, sku):
    it = STARS.get(sku)
    if not it:
        return {'error': 'Mahsulot topilmadi'}
    if sku == 'pass' and pass_premium(uid):
        return {'error': 'Premium yo‘l shu oy uchun allaqachon ochilgan'}
    link = tg('createInvoiceLink', title=it[0], description=it[1], payload=f'{sku}|{uid}|{os.urandom(4).hex()}',
              currency='XTR', prices=[{'label': it[0], 'amount': it[2]}])
    return {'link': link} if link else {'error': 'To‘lov havolasini yaratib bo‘lmadi. Keyinroq urinib ko‘ring'}


def on_precheckout(q):
    sku = (q.get('invoice_payload') or '').split('|')[0]
    ok = sku in STARS and q.get('currency') == 'XTR' and q.get('total_amount') == STARS[sku][2]
    tg('answerPreCheckoutQuery', pre_checkout_query_id=q['id'], ok=ok, **({} if ok else {'error_message': 'Mahsulot topilmadi'}))


def grant(uid, sku):
    if sku == 'pts300':
        store.add_points(uid, quiz=300)
        return '💰 +300 ball hisobingizga qo‘shildi!'
    if sku == 'pts1500':
        store.add_points(uid, quiz=1500)
        return '💰 +1500 ball hisobingizga qo‘shildi!'
    if sku in ('pk_gold', 'pk_dia'):
        rnd = random.SystemRandom()
        rar = 'diamond' if sku == 'pk_dia' or rnd.random() < 0.15 else 'gold'
        key = give_random(uid, rar, rnd)
        i = item_info(key)
        tg('sendPhoto', files={'photo': ('karta.jpg', card.render(i['name'], i['pos'], i['num'], stats=i['stats'], tier=rar), 'image/jpeg')},
           chat_id=uid, caption=f'📦 {RAR_UZ[rar]}: <b>{esc(i["name"])}</b> {i["ovr"]} — kolleksiyangizga qo‘shildi!', parse_mode='HTML')
        return None
    if sku == 'spin10':
        store.kv_set(f'xspin:{uid}', (store.kv_get(f'xspin:{uid}') or 0) + 10)
        return '🎰 +10 ta g‘ildirak aylantirish qo‘shildi!'
    if sku == 'pass':
        store.kv_set(f'passp:{uid}:{season()}', 1)
        return '🎫 Premium mavsum yo‘li ochildi! Mukofotlaringizni oling.'


def on_paid(m):
    sp, uid = m['successful_payment'], m['from']['id']
    cid = sp['telegram_payment_charge_id']
    with MKT_LOCK:
        if store.kv_get(f'pay:{cid}'):
            return
        sku = sp['invoice_payload'].split('|')[0]
        rec = {'uid': uid, 'name': uname(uid), 'sku': sku, 'stars': sp['total_amount'], 'cid': cid, 'at': now().astimezone(TZ).strftime('%d.%m %H:%M')}
        store.kv_set(f'pay:{cid}', rec)
        store.kv_set('payments', [rec] + (store.kv_get('payments') or [])[:299])
    txt = grant(uid, sku)
    if txt:
        send(uid, txt, reply_markup=app_btn())


# ================================================================ season pass (monthly, 30 tiers)
PASS_TIERS, TIER_XP = 30, 40


def season():
    return today().strftime('%Y-%m')


def pass_premium(uid):
    return bool(store.kv_get(f'passp:{uid}:{season()}'))


def pass_reward(i, prem):
    if prem:
        return ('card', 'diamond') if i % 10 == 0 else ('card', 'gold') if i % 3 == 0 else ('pts', 15 + i)
    return ('card', 'diamond') if i == 30 else ('card', 'gold') if i % 5 == 0 else ('pts', 5 + i // 2)


def pass_view(uid):
    s = season()
    xp = progress(uid)['xp']
    base = store.kv_get(f'pbase:{uid}:{s}')
    if base is None:
        base = xp
        store.kv_set(f'pbase:{uid}:{s}', base)
    px = max(0, xp - base)
    cl = store.kv_get(f'pcl:{uid}:{s}') or {'f': [], 'p': []}
    tier = min(PASS_TIERS, px // TIER_XP)
    y, mo = map(int, s.split('-'))
    end = dt.datetime(y + (mo == 12), mo % 12 + 1, 1, tzinfo=TZ)
    return {'season': s, 'xp': px, 'tier': tier, 'per': TIER_XP, 'premium': pass_premium(uid), 'price': STARS['pass'][2],
            'left': max(0, int((end - now()).total_seconds())),
            'tiers': [{'i': i, 'f': pass_reward(i, False), 'p': pass_reward(i, True), 'fc': i in cl['f'], 'pc': i in cl['p']} for i in range(1, PASS_TIERS + 1)]}


def pass_claim(uid, i, prem):
    s = season()
    v = pass_view(uid)
    if not 1 <= i <= v['tier']:
        return {'error': 'Bu bosqich hali ochilmagan'}
    if prem and not v['premium']:
        return {'error': 'Premium yo‘l ochilmagan'}
    with MKT_LOCK:
        cl = store.kv_get(f'pcl:{uid}:{s}') or {'f': [], 'p': []}
        k = 'p' if prem else 'f'
        if i in cl[k]:
            return {'error': 'Mukofot olingan'}
        cl[k].append(i)
        store.kv_set(f'pcl:{uid}:{s}', cl)
        kind, val = pass_reward(i, prem)
        out = {'ok': True, 'kind': kind}
        if kind == 'pts':
            store.add_points(uid, quiz=val)
            out['val'] = val
        else:
            out.update(card_out(give_random(uid, val)))
    out.update(balance=balance(uid))
    return out


# ================================================================ daily login calendar (7-day cycle)
CAL = [('pts', 5), ('pts', 10), ('pts', 15), ('pts', 20), ('pts', 30), ('card', 'gold'), ('card', 'diamond')]


def cal_view(uid):
    st = store.kv_get(f'cal:{uid}') or {}
    d = today()
    claimed = st.get('last') == d.isoformat()
    if claimed:
        day = st['n']
    elif st.get('last') == (d - dt.timedelta(days=1)).isoformat():
        day = st['n'] % 7 + 1
    else:
        day = 1
    return {'day': day, 'claimed': claimed, 'days': [{'d': i + 1, 'kind': k, 'val': v} for i, (k, v) in enumerate(CAL)]}


def cal_claim(uid):
    with MKT_LOCK:
        v = cal_view(uid)
        if v['claimed']:
            return {'error': 'Bugungi sovg‘a olingan. Ertaga qayt!'}
        store.kv_set(f'cal:{uid}', {'last': today().isoformat(), 'n': v['day']})
        kind, val = CAL[v['day'] - 1]
        out = {'ok': True, 'kind': kind, 'day': v['day']}
        if kind == 'pts':
            store.add_points(uid, quiz=val)
            out['val'] = val
        else:
            out.update(card_out(give_random(uid, val)))
    out.update(balance=balance(uid))
    return out


# ================================================================ regions battle (weekly)
REGIONS = ['Toshkent sh.', 'Toshkent vil.', 'Andijon', 'Farg‘ona', 'Namangan', 'Samarqand', 'Buxoro', 'Navoiy',
           'Qashqadaryo', 'Surxondaryo', 'Jizzax', 'Sirdaryo', 'Xorazm', 'Qoraqalpog‘iston']
REG_PRIZE = 30


def region_table(a=None, z=None):
    if a is None:
        a, z = week_bounds()
    sc = activity_scores(a, z)
    t = {r: {'name': r, 'score': 0, 'n': 0, 'active': 0} for r in REGIONS}
    for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'reg:%'", (), True):
        r = json.loads(v)
        if r in t:
            u = int(k.split(':')[1])
            t[r]['n'] += 1
            t[r]['score'] += sc.get(u, 0)
            t[r]['active'] += sc.get(u, 0) > 0
    return sorted(t.values(), key=lambda x: (-x['score'], -x['n'], x['name']))


def region_view(uid):
    a, z = week_bounds()
    end = dt.datetime.fromisoformat(z).replace(hour=23, minute=59, tzinfo=TZ)
    return {'mine': store.kv_get(f'reg:{uid}'), 'table': region_table(), 'regions': REGIONS, 'prize': REG_PRIZE,
            'my_score': activity_scores(a, z).get(uid, 0), 'left': max(0, int((end - now()).total_seconds())), 'last': store.kv_get('reg_last')}


def region_set(uid, r):
    if r not in REGIONS:
        return {'error': 'Viloyatni tanlang'}
    at = store.kv_get(f'regat:{uid}')
    if store.kv_get(f'reg:{uid}') and at and (now() - ptime(at)).days < 30:
        return {'error': 'Viloyatni oyiga 1 marta o‘zgartirish mumkin'}
    store.kv_set(f'reg:{uid}', r)
    store.kv_set(f'regat:{uid}', iso())
    return dict(region_view(uid), ok=True)


def region_weekly():
    a, z = week_bounds(today() - dt.timedelta(days=7))
    if store.kv_get('reg_paid') == a:
        return
    store.kv_set('reg_paid', a)
    t = region_table(a, z)
    if not t or t[0]['score'] <= 0:
        return
    w = t[0]
    store.kv_set('reg_last', {'week': a, 'name': w['name'], 'score': w['score'], 'second': t[1]['name'] if len(t) > 1 else None})
    sc = activity_scores(a, z)
    for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'reg:%'", (), True):
        u = int(k.split(':')[1])
        if json.loads(v) == w['name'] and sc.get(u, 0) > 0:
            store.add_points(u, quiz=REG_PRIZE)
            send(u, f'🗺 <b>{esc(w["name"])}</b> o‘tgan haftada viloyatlar bellashuvida 1-o‘rinni oldi! Sizga +{REG_PRIZE} ball 🎉',
                 reply_markup=app_btn('🗺 Reytingni ko‘rish', 'games'))
            time.sleep(0.05)


# ================================================================ real fixtures auto-sync (TheSportsDB)
TSDB = 'https://www.thesportsdb.com/api/v1/json/123'


def fx_sources():
    return store.kv_get('fx_src') or {'leagues': ['4794'], 'teams': []}


def fx_get(path):
    try:
        j = requests.get(f'{TSDB}/{path}', timeout=20).json() or {}
        return j.get('events') or j.get('results') or []
    except Exception as e:
        print('FX', path, e)
        return []


def fx_kick(e):
    ts = e.get('strTimestamp') or f"{e.get('dateEvent')}T{(e.get('strTime') or '00:00:00')[:8]}"
    d = dt.datetime.fromisoformat(ts.replace('Z', '')[:19])
    return d.replace(tzinfo=dt.timezone.utc)


def fx_sync():
    src = fx_sources()
    nxt, past = [], []
    for lid in src['leagues']:
        nxt += fx_get(f'eventsnextleague.php?id={lid}')
        past += fx_get(f'eventspastleague.php?id={lid}')
    for tid in src['teams']:
        nxt += fx_get(f'eventsnext.php?id={tid}')
        past += fx_get(f'eventslast.php?id={tid}')
    added = settled = 0
    for e in nxt:
        if e.get('strSport', 'Soccer') != 'Soccer' or not e.get('idEvent'):
            continue
        try:
            ko = fx_kick(e)
        except Exception:
            continue
        if ko <= now() or ko > now() + dt.timedelta(days=14):
            continue
        mid = 'ts' + e['idEvent']
        if not store.q('SELECT 1 FROM matches WHERE id=?', (mid,), True):
            store.upsert('matches', ['id'], {'id': mid, 'home': (e.get('strHomeTeam') or '?')[:30], 'away': (e.get('strAwayTeam') or '?')[:30],
                                             'kickoff': ko.isoformat(timespec='seconds'), 'result': None})
            added += 1
    for e in past:
        mid = 'ts' + str(e.get('idEvent'))
        h, a = e.get('intHomeScore'), e.get('intAwayScore')
        if h in (None, '') or a in (None, ''):
            continue
        r = store.q('SELECT result FROM matches WHERE id=?', (mid,), True)
        if r and r[0][0] is None:
            settle(mid, int(h), int(a))
            settled += 1
    store.kv_set('fx_last', {'at': now().astimezone(TZ).strftime('%d.%m %H:%M'), 'added': added, 'settled': settled})
    return {'added': added, 'settled': settled}


def fx_tick():
    last = store.kv_get('fx_tick')
    if last and (now() - ptime(last)).total_seconds() < 3600:
        return
    store.kv_set('fx_tick', iso())
    fx_sync()


# ================================================================ card swaps between players
def coll_of(code):
    try:
        u = int(re.sub(r'\D', '', str(code)) or 0)
    except ValueError:
        u = 0
    if not store.q('SELECT 1 FROM users WHERE id=?', (u,), True):
        return {'error': 'Bu kod bo‘yicha o‘yinchi topilmadi'}
    return {'uid': u, 'name': t_name(u), 'cards': [{k: c[k] for k in ('key', 'name', 'pos', 'rarity', 'ovr', 'star')} for c in coll_cards(u)]}


def swap_view(uid):
    def row(r):
        sid, a, b_, ka, kb, st, at = r
        ia, ib = item_info(ka) or {}, item_info(kb) or {}
        return {'id': sid, 'from': t_name(a), 'to': t_name(b_), 'mine': a == uid, 'status': st,
                'give': {'name': ia.get('name'), 'rarity': ia.get('rarity'), 'ovr': ia.get('ovr')},
                'get': {'name': ib.get('name'), 'rarity': ib.get('rarity'), 'ovr': ib.get('ovr')}}
    rows = store.q("SELECT id, a, b, ka, kb, status, at FROM swaps WHERE (a=? OR b=?) ORDER BY at DESC LIMIT 30", (uid, uid), True)
    return {'swaps': [row(r) for r in rows], 'code': uid}


def swap_action(uid, a, b):
    with MKT_LOCK:
        if a == 'swap_new':
            v = coll_of(b.get('code'))
            if v.get('error'):
                return v
            to, ka, kb = v['uid'], str(b.get('give') or ''), str(b.get('get') or '')
            if to == uid:
                return {'error': 'O‘zingiz bilan almashib bo‘lmaydi'}
            mine = {c['key'] for c in coll_cards(uid)}
            if ka not in mine or kb not in {c['key'] for c in v['cards']}:
                return {'error': 'Kartalarni qayta tanlang'}
            if store.q("SELECT COUNT(*) FROM swaps WHERE a=? AND status='open'", (uid,), True)[0][0] >= 5:
                return {'error': 'Bir vaqtda 5 tadan ko‘p taklif yuborib bo‘lmaydi'}
            sid = os.urandom(5).hex()
            store.q('INSERT INTO swaps (id, a, b, ka, kb, status, at) VALUES (?, ?, ?, ?, ?, ?, ?)', (sid, uid, to, ka, kb, 'open', iso()))
            ia, ib = item_info(ka), item_info(kb)
            threading.Thread(target=send, args=(to, f'🔁 <b>{esc(t_name(uid))}</b> almashuv taklif qildi: uning <b>{esc(ia["name"])}</b> ({ia["ovr"]}) '
                                                    f'kartasini sizning <b>{esc(ib["name"])}</b> ({ib["ovr"]}) kartangizga.'),
                             kwargs={'reply_markup': app_btn('🔁 Taklifni ko‘rish', 'games')}, daemon=True).start()
            return dict(swap_view(uid), ok=True)
        r = store.q("SELECT a, b, ka, kb FROM swaps WHERE id=? AND status='open'", (b.get('id'),), True)
        if not r:
            return {'error': 'Taklif topilmadi yoki yopilgan'}
        sa, sb, ka, kb = r[0]
        if a == 'swap_accept' and sb == uid:
            if not coll_take(sa, ka):
                store.q("UPDATE swaps SET status='failed' WHERE id=?", (b['id'],))
                return {'error': 'Taklif qilgan odamda bu karta endi yo‘q'}
            if not coll_take(sb, kb):
                coll_give(sa, ka)
                store.q("UPDATE swaps SET status='failed' WHERE id=?", (b['id'],))
                return {'error': 'Sizda bu karta endi yo‘q'}
            coll_give(sa, kb)
            coll_give(sb, ka)
            store.q("UPDATE swaps SET status='done' WHERE id=?", (b['id'],))
            threading.Thread(target=send, args=(sa, f'🤝 <b>{esc(t_name(sb))}</b> almashuvni qabul qildi! Yangi kartangiz kolleksiyada.'), daemon=True).start()
        elif a == 'swap_decline' and uid in (sa, sb):
            store.q("UPDATE swaps SET status=? WHERE id=?", ('cancelled' if uid == sa else 'declined', b['id']))
        else:
            return {'error': 'Ruxsat yo‘q'}
    return dict(swap_view(uid), ok=True)


# ================================================================ private leagues with friends
PL_MAX, PL_PER_USER = 30, 3


def pl_view(uid):
    a, z = week_bounds()
    sc = activity_scores(a, z)
    out = []
    for lid, name, owner in store.q('SELECT l.id, l.name, l.owner FROM pleague l JOIN bfc_plm m ON m.lid = l.id WHERE m.uid=?', (uid,), True):
        mem = [u for (u,) in store.q('SELECT uid FROM plm WHERE lid=?', (lid,), True)]
        rows = sorted(({'name': t_name(u), 'score': sc.get(u, 0), 'elo': elo(u), 'me': u == uid} for u in mem), key=lambda x: (-x['score'], -x['elo']))
        out.append({'id': lid, 'name': name, 'owner_me': owner == uid, 'members': rows})
    return {'leagues': out, 'max': PL_MAX}


def pl_action(uid, a, b):
    with MKT_LOCK:
        if a == 'pl_new':
            name = (b.get('name') or '').strip()[:24]
            if len(name) < 2:
                return {'error': 'Liga nomini yozing'}
            if store.q('SELECT COUNT(*) FROM plm WHERE uid=?', (uid,), True)[0][0] >= PL_PER_USER:
                return {'error': f'Ko‘pi bilan {PL_PER_USER} ta ligada bo‘lish mumkin'}
            lid = os.urandom(3).hex().upper()
            store.q('INSERT INTO pleague (id, name, owner, at) VALUES (?, ?, ?, ?)', (lid, name, uid, iso()))
            store.q('INSERT INTO plm (lid, uid) VALUES (?, ?)', (lid, uid))
        elif a == 'pl_join':
            lid = (b.get('code') or '').strip().upper()
            if not store.q('SELECT 1 FROM pleague WHERE id=?', (lid,), True):
                return {'error': 'Bunday kodli liga yo‘q'}
            if store.q('SELECT 1 FROM plm WHERE lid=? AND uid=?', (lid, uid), True):
                return {'error': 'Siz allaqachon shu ligadasiz'}
            if store.q('SELECT COUNT(*) FROM plm WHERE uid=?', (uid,), True)[0][0] >= PL_PER_USER:
                return {'error': f'Ko‘pi bilan {PL_PER_USER} ta ligada bo‘lish mumkin'}
            if store.q('SELECT COUNT(*) FROM plm WHERE lid=?', (lid,), True)[0][0] >= PL_MAX:
                return {'error': 'Liga to‘lgan'}
            store.q('INSERT INTO plm (lid, uid) VALUES (?, ?)', (lid, uid))
        elif a == 'pl_leave':
            store.q('DELETE FROM plm WHERE lid=? AND uid=?', (b.get('id'), uid))
    return dict(pl_view(uid), ok=True)


# ================================================================ club wars (weekly 1v1 pairing)
CW_PRIZE = 20


def cw_pairs(a):
    p = store.kv_get(f'cw:{a}')
    if p is None:
        ids = sorted(c for (c,) in store.q('SELECT id FROM clubs', (), True))
        random.Random(f'cw|{a}').shuffle(ids)
        p = [ids[i:i + 2] for i in range(0, len(ids) - 1, 2)]
        store.kv_set(f'cw:{a}', p)
    return p


def cw_view(uid):
    a, z = week_bounds()
    mine = my_club_id(uid)
    if not mine:
        return None
    t = {c['id']: c for c in club_table(a, z)}
    for pr in cw_pairs(a):
        if mine in pr and len(pr) == 2:
            o = pr[0] if pr[1] == mine else pr[1]
            if o in t and mine in t:
                return {'me': {k: t[mine][k] for k in ('name', 'emoji', 'score')}, 'opp': {k: t[o][k] for k in ('name', 'emoji', 'score')}, 'prize': CW_PRIZE}
    return {'me': {k: t[mine][k] for k in ('name', 'emoji', 'score')} if mine in t else None, 'opp': None, 'prize': CW_PRIZE}


def cw_weekly():
    a, z = week_bounds(today() - dt.timedelta(days=7))
    if store.kv_get('cw_paid') == a:
        return
    store.kv_set('cw_paid', a)
    t = {c['id']: c for c in club_table(a, z)}
    for pr in store.kv_get(f'cw:{a}') or []:
        if len(pr) != 2 or pr[0] not in t or pr[1] not in t:
            continue
        x, y = t[pr[0]], t[pr[1]]
        if x['score'] == y['score']:
            continue
        w, l = (x, y) if x['score'] > y['score'] else (y, x)
        for m in w['members']:
            if m['score'] > 0:
                store.add_points(m['uid'], quiz=CW_PRIZE)
                send(m['uid'], f'⚔️ Klublar urushi: <b>{esc(w["emoji"])} {esc(w["name"])}</b> {w["score"]}:{l["score"]} {esc(l["name"])} — g‘alaba! +{CW_PRIZE} ball')
                time.sleep(0.05)


# ================================================================ admin analytics
def admin_stats():
    d = today()
    one = lambda sql, args=(): store.q(sql, args, True)[0][0] or 0
    td, wk = d.isoformat(), (d - dt.timedelta(days=6)).isoformat()
    a, z = week_bounds()
    sc = activity_scores(wk, td)
    pays = store.kv_get('payments') or []
    sus = []
    for ref, n in store.q('SELECT ref_by, COUNT(*) FROM refs GROUP BY ref_by HAVING COUNT(*) >= 3', (), True):
        refs = [u for (u,) in store.q('SELECT uid FROM refs WHERE ref_by=?', (ref,), True)]
        dead = sum(1 for u in refs if not card_info(u) and not store.q('SELECT 1 FROM coll WHERE uid=?', (u,), True))
        if dead / len(refs) >= 0.6:
            sus.append({'uid': ref, 'name': uname(ref), 'refs': len(refs), 'dead': dead})
    return {'users': one('SELECT COUNT(*) FROM users'), 'new_today': one('SELECT COUNT(*) FROM users WHERE joined >= ?', (td,)),
            'new_week': one('SELECT COUNT(*) FROM users WHERE joined >= ?', (wk,)),
            'dau': one("SELECT COUNT(*) FROM kv WHERE k LIKE 'streak:%' AND v LIKE ?", (f'%{td}%',)), 'wau': len(sc),
            'points': one('SELECT SUM(quiz + pred) FROM points'), 'duels_today': one('SELECT COUNT(*) FROM duels WHERE day=?', (td,)),
            'packs_today': one('SELECT COUNT(*) FROM packs WHERE day=?', (td,)), 'trades_week': one('SELECT COUNT(*) FROM trades WHERE at >= ?', (wk,)),
            'stars_total': sum(p['stars'] for p in pays), 'ads_today': store.kv_get(f'ads:{td}') or 0, 'pay_n': len(pays),
            'payments': pays[:15], 'suspicious': sus[:20],
            'rich': [{'name': n or '—', 'score': s} for _, n, s in leaderboard(5)]}


# ================================================================ rewarded ads (AdsGram) — everywhere in the app
AD_BLOCK, AD_LIMIT, AD_REWARD, AD_MIN_SEC = '63285', 30, 500, 8
AD_KINDS = {  # kind: daily cap
    'pts': None,   # cap = admin limit
    'pack': 3,     # extra daily pack
    'duel': 3,     # +3 duels
    'elo': 3,      # undo rating loss of the last lost duel
    'spin': 5,     # +1 free wheel spin
    'cal': 1,      # double today's calendar gift
}


def ad_reward_amt():
    return int(store.kv_get('ad_rw') or AD_REWARD)


def ad_limit():
    return int(store.kv_get('ad_lim') or AD_LIMIT)


def ad_key(uid, kind):
    d = today().isoformat()
    return f'ad:{uid}:{d}' if kind == 'pts' else f'adk:{uid}:{d}:{kind}'


def ad_cap(kind):
    return ad_limit() if kind == 'pts' else AD_KINDS[kind]


def ad_state(uid):
    n = store.kv_get(ad_key(uid, 'pts')) or 0
    kinds = {k: {'n': store.kv_get(ad_key(uid, k)) or 0, 'cap': ad_cap(k)} for k in AD_KINDS}
    return {'n': n, 'limit': ad_limit(), 'left': max(0, ad_limit() - n), 'reward': ad_reward_amt(), 'block': AD_BLOCK,
            'int': store.kv_get('ad_int') or '', 'gap': store.kv_get('ad_gap') or 30, 'kinds': kinds}


def ad_start(uid, kind='pts'):
    if kind not in AD_KINDS:
        return {'error': 'Noma’lum mukofot'}
    if (store.kv_get(ad_key(uid, kind)) or 0) >= ad_cap(kind):
        return {'error': 'Bugun bu mukofot uchun reklamalar tugadi. Ertaga yana!'}
    if kind == 'elo' and not store.kv_get(f'lastloss:{uid}'):
        return {'error': 'Qaytariladigan reyting yo‘q'}
    if kind == 'cal' and not cal_view(uid)['claimed']:
        return {'error': 'Avval bugungi sovg‘ani ol'}
    tok = os.urandom(6).hex()
    store.kv_set(f'adtok:{uid}', {'tok': tok, 'at': iso(), 'kind': kind})
    return {'tok': tok, 'block': AD_BLOCK}


def ad_reward(uid, tok):
    with MKT_LOCK:
        t = store.kv_get(f'adtok:{uid}')
        if not t or t.get('tok') != tok:
            return {'error': 'Reklama topilmadi'}
        if (now() - ptime(t['at'])).total_seconds() < AD_MIN_SEC:
            return {'error': 'Reklamani oxirigacha ko‘ring'}
        kind = t.get('kind', 'pts')
        store.kv_set(f'adtok:{uid}', None)
        k = ad_key(uid, kind)
        n = store.kv_get(k) or 0
        if n >= ad_cap(kind):
            return {'error': 'Bugungi reklamalar tugadi'}
        store.kv_set(k, n + 1)
        g = f'ads:{today().isoformat()}'
        store.kv_set(g, (store.kv_get(g) or 0) + 1)
        out = {'ok': True, 'kind': kind}
        if kind == 'pts':
            amt = ad_reward_amt()
            store.add_points(uid, quiz=amt)
            out['got'] = amt
        elif kind == 'pack':
            rnd = random.SystemRandom()
            rar = rnd.choices([r[0] for r in RAR], [r[1] for r in RAR])[0]
            out.update(card_out(give_random(uid, rar, rnd)))
        elif kind == 'duel':
            dk = f'xduel:{uid}:{today().isoformat()}'
            store.kv_set(dk, (store.kv_get(dk) or 0) + 3)
            out['msg'] = '+3 duel qo‘shildi!'
        elif kind == 'elo':
            ll = store.kv_get(f'lastloss:{uid}')
            if ll:
                store.kv_set(f'elo:{uid}', elo(uid) + int(ll['d']))
                store.kv_set(f'lastloss:{uid}', None)
                out['msg'] = f'Reyting qaytarildi: +{ll["d"]}'
        elif kind == 'spin':
            store.kv_set(f'xspin:{uid}', (store.kv_get(f'xspin:{uid}') or 0) + 1)
            out['msg'] = '+1 bepul aylantirish!'
        elif kind == 'cal':
            kd, val = CAL[cal_view(uid)['day'] - 1]
            if kd == 'pts':
                store.add_points(uid, quiz=val)
                out['msg'] = f'Sovg‘a 2 barobar: yana +{val} ball!'
            else:
                out.update(card_out(give_random(uid, val)))
    out.update(ad_state(uid), balance=balance(uid))
    return out


# ================================================================ 25 FEATURES PACK
# ---- 21. themed week (positions get +4 in duels)
THEMES = [('Hujumchilar haftasi', '⚡', ['ST', 'CF']), ('Yarim himoyachilar haftasi', '🎯', ['CM', 'CAM', 'CDM']),
          ('Himoyachilar haftasi', '🛡', ['CB', 'LB', 'RB']), ('Qanotlar haftasi', '🪽', ['LW', 'RW']), ('Darvozabonlar haftasi', '🧤', ['GK'])]


def theme_week():
    y, w, _ = today().isocalendar()
    n, e, p = THEMES[w % len(THEMES)]
    return {'name': n, 'emoji': e, 'pos': p}


# ---- 4. language
def lang(uid):
    return store.kv_get(f'lang:{uid}') or 'uz'


# ---- 3. comeback message (3 days away -> gift)
COMEBACK = 100


def comeback_tick():
    d = today()
    if store.kv_get('cb_day') == d.isoformat() or now().astimezone(TZ).hour < 12:
        return
    store.kv_set('cb_day', d.isoformat())
    lim = (d - dt.timedelta(days=3)).isoformat()
    for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'streak:%'", (), True):
        try:
            last = json.loads(v).get('last', '')
        except Exception:
            continue
        uid = int(k.split(':')[1])
        if not last or last > lim or store.kv_get(f'mute:{uid}'):
            continue
        sent = store.kv_get(f'cbsent:{uid}')
        if sent and (d - dt.date.fromisoformat(sent)).days < 7:
            continue
        store.kv_set(f'cbsent:{uid}', d.isoformat())
        store.kv_set(f'cbgift:{uid}', COMEBACK)
        send(uid, f'🎁 Seni sog‘indik! Ilovaga kir — <b>{COMEBACK} ball</b> sovg‘a seni kutyapti. Bugun yangi paket ham tayyor ⚽',
             reply_markup=app_btn('🎁 Sovg‘ani olish'))
        time.sleep(0.05)


def comeback_claim(uid):
    g = store.kv_get(f'cbgift:{uid}')
    if not g:
        return 0
    store.kv_set(f'cbgift:{uid}', None)
    store.add_points(uid, quiz=int(g))
    return int(g)


# ---- 2. monthly referral contest
def month_bounds(d=None):
    d = d or today()
    a = d.replace(day=1)
    z = (a + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
    return a.isoformat(), z.isoformat()


def ref_contest(a=None, z=None):
    if a is None:
        a, z = month_bounds()
    rows = store.q('SELECT r.ref_by, COUNT(*) FROM refs r JOIN bfc_users u ON u.id = r.uid WHERE u.joined >= ? AND u.joined <= ? '
                   'GROUP BY r.ref_by ORDER BY COUNT(*) DESC LIMIT 10', (a, z + 'T23:59:59'), True)
    return [{'uid': u, 'name': t_name(u), 'n': n} for u, n in rows if u]


REF_PRIZES = [('legend', 'Afsonaviy karta + Premium yo‘l'), ('diamond', 'Brilliant karta + 500 ball'), ('gold', 'Oltin karta + 200 ball')]


def ref_contest_monthly():
    d = today()
    if d.day != 1:
        return
    a, z = month_bounds(d - dt.timedelta(days=1))
    if store.kv_get('refc_paid') == a:
        return
    store.kv_set('refc_paid', a)
    top = ref_contest(a, z)[:3]
    store.kv_set('refc_last', {'month': a[:7], 'top': top})
    for i, t in enumerate(top):
        give_random(t['uid'], REF_PRIZES[i][0])
        if i == 0:
            store.kv_set(f'passp:{t["uid"]}:{season()}', 1)
        else:
            store.add_points(t['uid'], quiz=500 if i == 1 else 200)
        send(t['uid'], f'🏆 Taklif tanlovida {i + 1}-o‘rin ({t["n"]} ta do‘st)! Sovrin: {REF_PRIZES[i][1]} 🎉', reply_markup=app_btn())


# ---- 11. monthly season reset (ELO) + exclusive legend card for top-10
def season_reset():
    d = today()
    if d.day != 1:
        return
    key = d.strftime('%Y-%m')
    if store.kv_get('elo_reset') == key:
        return
    store.kv_set('elo_reset', key)
    rows = sorted(((int(k.split(':')[1]), int(json.loads(v))) for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'elo:%'", (), True)),
                  key=lambda x: -x[1])[:10]
    prev = (d - dt.timedelta(days=1)).strftime('%Y-%m')
    xi = store.kv_get('xitems') or {}
    for i, (u, e) in enumerate(rows):
        c = card_info(u) or {}
        iid = f's{prev.replace("-", "")}{u}'
        xi[iid] = {'id': iid, 'name': (c.get('name') or t_name(u))[:16], 'pos': c.get('pos') or 'ST', 'num': c.get('num'),
                   'stats': [min(99, 88 + (10 - i))] * 6, 'star': True, 'special': True}
        store.kv_set('xitems', xi)
        coll_give(u, f'{iid}:legend')
        send(u, f'🟣 Mavsum {prev} yakunlandi! Siz duel reytingida {i + 1}-o‘rin ({e}). Sizga shu mavsumning AFSONAVIY kartasi berildi!',
             reply_markup=app_btn('🟣 Kartani ko‘rish', 'pack'))
    store.kv_set('season_last', {'month': prev, 'top': [{'name': t_name(u), 'elo': e} for u, e in rows]})
    store.q("DELETE FROM kv WHERE k LIKE 'elo:%'")


# ---- 5. promo codes
def promo_redeem(uid, code):
    code = re.sub(r'[^A-Z0-9_-]', '', str(code or '').upper())[:20]
    with MKT_LOCK:
        p = store.kv_get(f'promo:{code}')
        if not code or not p:
            return {'error': 'Bunday promo-kod yo‘q'}
        if p.get('until') and today().isoformat() > p['until']:
            return {'error': 'Promo-kod muddati tugagan'}
        if p.get('used', 0) >= p.get('max', 1):
            return {'error': 'Promo-kod tugagan'}
        if store.kv_get(f'promou:{code}:{uid}'):
            return {'error': 'Siz bu koddan foydalangansiz'}
        p['used'] = p.get('used', 0) + 1
        store.kv_set(f'promo:{code}', p)
        store.kv_set(f'promou:{code}:{uid}', 1)
        out = {'ok': True}
        if p.get('pts'):
            store.add_points(uid, quiz=int(p['pts']))
            out['pts'] = p['pts']
        if p.get('card'):
            out.update(card_out(give_random(uid, p['card'])))
    out['balance'] = balance(uid)
    return out


# ---- 6. sponsor banner
def sponsor():
    s = store.kv_get('sponsor') or {}
    return s if s.get('on') else None


# ---- 7, 8, 15. mini-games with anti-cheat (server-timed sessions)
MG = {  # game: (title, max score per second, reward divisor, reward cap per game, plays/day)
    'jg': ('Jonglyor', 3.0, 3, 20, 10),
    'gk': ('Darvozabon', 1.2, 2, 20, 10),
    'fk': ('Erkin zarba', 0.6, 1, 15, 10),
}


def mg_week(g, wk=None):
    return store.kv_get(f'mg:{g}:{wk or week_id()}') or {}


def mg_view(uid, g):
    t, *_r, plays = MG[g]
    wk = mg_week(g)
    top = sorted(wk.items(), key=lambda x: -x[1])[:10]
    n = store.kv_get(f'mgp:{g}:{uid}:{today().isoformat()}') or 0
    return {'game': g, 'title': t, 'best': wk.get(str(uid), 0), 'played': n, 'max': plays,
            'top': [{'name': t_name(int(u)), 'score': s, 'me': int(u) == uid} for u, s in top]}


def mg_start(uid, g):
    if g not in MG:
        return {'error': 'O‘yin topilmadi'}
    tok = os.urandom(6).hex()
    store.kv_set(f'mgt:{uid}', {'tok': tok, 'g': g, 'at': now().timestamp()})
    return {'tok': tok}


def mg_end(uid, g, tok, score):
    t = store.kv_get(f'mgt:{uid}')
    if not t or t.get('tok') != tok or t.get('g') != g:
        return {'error': 'O‘yin sessiyasi topilmadi'}
    store.kv_set(f'mgt:{uid}', None)
    el = now().timestamp() - t['at']
    try:
        score = max(0, int(score))
    except (TypeError, ValueError):
        return {'error': 'Natija noto‘g‘ri'}
    title, rate, div, cap, plays = MG[g]
    if el > 900 or score > rate * el + 3:
        return {'error': 'Natija tekshiruvdan o‘tmadi'}
    with MKT_LOCK:
        wk = mg_week(g)
        rec = score > wk.get(str(uid), 0)
        if rec:
            wk[str(uid)] = score
            store.kv_set(f'mg:{g}:{week_id()}', wk)
        pk = f'mgp:{g}:{uid}:{today().isoformat()}'
        n = store.kv_get(pk) or 0
        store.kv_set(pk, n + 1)
        got = min(cap, score // div) if n < plays else 0
        if got:
            store.add_points(uid, quiz=got)
    return dict(mg_view(uid, g), ok=True, score=score, record=rec, got=got, balance=balance(uid))


def mg_weekly():
    wk = week_id(today() - dt.timedelta(days=7))
    if store.kv_get('mg_paid') == wk:
        return
    store.kv_set('mg_paid', wk)
    for g, (title, *_x) in MG.items():
        top = sorted(mg_week(g, wk).items(), key=lambda x: -x[1])[:3]
        for i, (u, s) in enumerate(top):
            pr = (50, 30, 20)[i]
            store.add_points(int(u), quiz=pr)
            send(int(u), f'🏅 {title}: o‘tgan haftada {i + 1}-o‘rin ({s} ochko)! +{pr} ball')


# ---- 16. 60-second quiz blitz
QZ_SEC, QZ_PLAYS = 60, 3


def qz_pool():
    qs = [{'q': q['q'], 'o': q['o'], 'a': q['a']} for q in QUIZ]
    for g in GUESS:
        others = random.sample([x['name'] for x in GUESS if x['name'] != g['name']], 3)
        opts = others + [g['name']]
        random.shuffle(opts)
        qs.append({'q': '❓ ' + g['hints'][-1], 'o': opts, 'a': opts.index(g['name'])})
    return qs


def qz_view(uid):
    wk = mg_week('qz')
    top = sorted(wk.items(), key=lambda x: -x[1])[:10]
    return {'best': wk.get(str(uid), 0), 'played': store.kv_get(f'mgp:qz:{uid}:{today().isoformat()}') or 0, 'max': QZ_PLAYS, 'sec': QZ_SEC,
            'top': [{'name': t_name(int(u)), 'score': s, 'me': int(u) == uid} for u, s in top]}


def qz_start(uid):
    qs = qz_pool()
    random.shuffle(qs)
    qs = qs[:40]
    store.kv_set(f'qzs:{uid}', {'at': now().timestamp(), 'qs': qs, 'i': 0, 'ok': 0})
    return {'q': {'q': qs[0]['q'], 'o': qs[0]['o']}, 'i': 0, 'sec': QZ_SEC}


def qz_answer(uid, i, opt):
    s = store.kv_get(f'qzs:{uid}')
    if not s:
        return {'error': 'Viktorina boshlanmagan'}
    left = QZ_SEC + 2 - (now().timestamp() - s['at'])
    if left <= 0 or s['i'] >= len(s['qs']):
        return qz_finish(uid, s)
    if int(i) != s['i']:
        return {'error': 'Savol tartibi noto‘g‘ri'}
    q = s['qs'][s['i']]
    ok = int(opt) == q['a']
    s['ok'] += ok
    s['i'] += 1
    store.kv_set(f'qzs:{uid}', s)
    if s['i'] >= len(s['qs']):
        return qz_finish(uid, s)
    n = s['qs'][s['i']]
    return {'ok': ok, 'correct': q['a'], 'score': s['ok'], 'i': s['i'], 'q': {'q': n['q'], 'o': n['o']}, 'left': int(left)}


def qz_finish(uid, s):
    store.kv_set(f'qzs:{uid}', None)
    score = s['ok']
    with MKT_LOCK:
        wk = mg_week('qz')
        rec = score > wk.get(str(uid), 0)
        if rec:
            wk[str(uid)] = score
            store.kv_set(f'mg:qz:{week_id()}', wk)
        pk = f'mgp:qz:{uid}:{today().isoformat()}'
        n = store.kv_get(pk) or 0
        store.kv_set(pk, n + 1)
        got = min(40, score * 2) if n < QZ_PLAYS else 0
        if got:
            store.add_points(uid, quiz=got)
    return dict(qz_view(uid), done=True, score=score, record=rec, got=got, balance=balance(uid))


# ---- 17. coach mode: 5-card team, simulated match with commentary
COACH_DAY = 5


def coach_team(uid):
    cards = sorted(coll_cards(uid), key=lambda c: -c['ovr'])
    keys = [k for k in (store.kv_get(f'coach:{uid}') or []) if k in {c['key'] for c in cards}][:5]
    by = {c['key']: c for c in cards}
    team = [by[k] for k in keys]
    for c in cards:
        if len(team) >= 5:
            break
        if c['key'] not in keys:
            team.append(c)
    if len(team) < 5 and card_info(uid):
        m = my_card(uid)
        st = m.get('stats') or [75] * 6
        team.append({'key': 'own', 'name': m['name'], 'pos': m['pos'], 'rarity': 'own', 'ovr': round(sum(st) / 6), 'stats': st, 'star': False})
    return team[:5]


def coach_play(uid):
    k = f'coachn:{uid}:{today().isoformat()}'
    n = store.kv_get(k) or 0
    if n >= COACH_DAY:
        return {'error': f'Bugungi {COACH_DAY} ta o‘yin tugadi. Ertaga yana!'}
    A = coach_team(uid)
    if len(A) < 3:
        return {'error': 'Jamoa uchun kamida 3 ta karta kerak: paket och yoki kartangni yarat'}
    opp = pick_opponent(uid)
    B = coach_team(opp) if opp else []
    if len(B) < 3:
        B = [dict(item_info(f'{it["id"]}:silver'), key='bot') for it in random.sample(POOL, 5)]
        oname = 'BFC Akademiya'
    else:
        oname = t_name(opp) + ' FC'
    rnd = random.SystemRandom()
    pa, pb = sum(c['ovr'] for c in A) / len(A), sum(c['ovr'] for c in B) / len(B)
    ev, ga, gb = [], 0, 0
    mins = sorted(rnd.sample(range(3, 90), 9))
    for m in mins:
        att_a = rnd.random() < pa / (pa + pb)
        team, other = (A, B) if att_a else (B, A)
        s = rnd.choice(team)
        gk = max(other, key=lambda c: c['ovr'] if c['pos'] == 'GK' else 0)
        chance = 0.28 + (s['ovr'] - gk['ovr']) / 200
        if rnd.random() < chance:
            if att_a:
                ga += 1
            else:
                gb += 1
            ev.append({'m': m, 'side': 'a' if att_a else 'b', 'goal': True,
                       't': rnd.choice([f'{s["name"]} darvozaga aniq zarba berdi — GOL!', f'{s["name"]} burchakka urdi — to‘p to‘rda!',
                                        f'Ajoyib kombinatsiya va {s["name"]} gol urdi!', f'{s["name"]} jarima maydonida yolg‘iz — GOL!'])})
        else:
            ev.append({'m': m, 'side': 'a' if att_a else 'b', 'goal': False,
                       't': rnd.choice([f'{s["name"]} zarba berdi, lekin to‘p ustundan uchib ketdi', f'{gk["name"]} {s["name"]}ning zarbasini qaytardi!',
                                        f'{s["name"]} xavfli hujum qildi, himoya to‘xtatib qoldi', f'{s["name"]}ning zarbasi darvoza yonidan o‘tdi'])})
    store.kv_set(k, n + 1)
    res = 'win' if ga > gb else 'draw' if ga == gb else 'loss'
    got = {'win': 10, 'draw': 3, 'loss': 0}[res]
    if got:
        store.add_points(uid, quiz=got)
    return {'events': ev, 'ga': ga, 'gb': gb, 'res': res, 'got': got, 'opp': oname, 'me': t_name(uid) + ' FC',
            'teamA': [pub(c) for c in A], 'teamB': [pub(c) for c in B], 'left': COACH_DAY - n - 1, 'balance': balance(uid)}


# ---- 13. fusion: 2 cards -> 1 random card (up/same/down)
FUSE_DAY = 5
RANK = ['silver', 'gold', 'diamond', 'legend']


def fuse(uid, k1, k2):
    dk = f'fuse:{uid}:{today().isoformat()}'
    if (store.kv_get(dk) or 0) >= FUSE_DAY:
        return {'error': f'Bugun {FUSE_DAY} marta birlashtirildi. Ertaga yana!'}
    i1, i2 = item_info(str(k1 or '')), item_info(str(k2 or ''))
    if not i1 or not i2:
        return {'error': 'Ikki kartani tanlang'}
    if 'legend' in (i1['rarity'], i2['rarity']) or 'snow' in (i1['rarity'], i2['rarity']):
        return {'error': 'Afsonaviy va bayram kartalarini birlashtirib bo‘lmaydi'}
    with MKT_LOCK:
        if not coll_take(uid, k1):
            return {'error': 'Birinchi karta topilmadi'}
        if not coll_take(uid, k2):
            coll_give(uid, k1)
            return {'error': 'Ikkinchi karta topilmadi'}
        r = (RANK.index(i1['rarity']) + RANK.index(i2['rarity'])) / 2
        base = int(r + 0.5)
        rnd = random.SystemRandom()
        x = rnd.random()
        lvl = base + 1 if x < 0.25 else base - 1 if x > 0.80 else base
        if lvl >= 3 and not (i1['rarity'] == i2['rarity'] == 'diamond' and rnd.random() < 0.4):
            lvl = 2
        lvl = max(0, min(3, lvl))
        store.kv_set(dk, (store.kv_get(dk) or 0) + 1)
        out = card_out(give_random(uid, RANK[lvl], rnd))
    out.update(ok=True, change='up' if lvl > r else 'down' if lvl < r else 'same')
    return out


# ---- 18. friends ranking
def friends_of(uid):
    f = {r[0] for r in store.q('SELECT uid FROM refs WHERE ref_by=?', (uid,), True)}
    f |= {r[0] for r in store.q('SELECT ref_by FROM refs WHERE uid=?', (uid,), True) if r[0]}
    f |= set(team_members(uid))
    for (lid,) in store.q('SELECT lid FROM plm WHERE uid=?', (uid,), True):
        f |= {r[0] for r in store.q('SELECT uid FROM plm WHERE lid=?', (lid,), True)}
    f.add(uid)
    return f


def friends_rank(uid):
    a, z = week_bounds()
    sc = activity_scores(a, z)
    rows = sorted(({'name': t_name(u), 'elo': elo(u), 'week': sc.get(u, 0), 'points': balance(u), 'me': u == uid} for u in friends_of(uid)),
                  key=lambda x: (-x['week'], -x['elo']))
    return {'friends': rows, 'code': uid}


# ---- 19. gifts to friends
GIFT_OUT, GIFT_IN = 300, 1000


def gift(uid, code, amount=None, key=None):
    try:
        to = int(re.sub(r'\D', '', str(code)) or 0)
    except ValueError:
        to = 0
    if to == uid or not store.q('SELECT 1 FROM users WHERE id=?', (to,), True):
        return {'error': 'Do‘st kodi noto‘g‘ri'}
    d = today().isoformat()
    with MKT_LOCK:
        if key:
            i = item_info(str(key))
            if not i or not coll_take(uid, key):
                return {'error': 'Bu karta sizda yo‘q'}
            coll_give(to, key)
            what = f'{i["name"]} ({RAR_UZ[i["rarity"]]}) kartasini'
        else:
            try:
                amount = int(amount)
            except (TypeError, ValueError):
                return {'error': 'Miqdorni yozing'}
            if amount < 10:
                return {'error': 'Kamida 10 ball'}
            so, si = f'gout:{uid}:{d}', f'gin:{to}:{d}'
            if (store.kv_get(so) or 0) + amount > GIFT_OUT:
                return {'error': f'Kuniga ko‘pi bilan {GIFT_OUT} ball sovg‘a qilish mumkin'}
            if (store.kv_get(si) or 0) + amount > GIFT_IN:
                return {'error': 'Do‘stingiz bugun ko‘p sovg‘a oldi, ertaga urinib ko‘ring'}
            if balance(uid) < amount:
                return {'error': 'Ball yetmaydi'}
            store.add_points(uid, pred=-amount)
            store.add_points(to, pred=amount)
            store.kv_set(so, (store.kv_get(so) or 0) + amount)
            store.kv_set(si, (store.kv_get(si) or 0) + amount)
            what = f'{amount} ball'
    threading.Thread(target=send, args=(to, f'🎁 <b>{esc(t_name(uid))}</b> sizga {what} sovg‘a qildi!'), kwargs={'reply_markup': app_btn()}, daemon=True).start()
    return {'ok': True, 'balance': balance(uid)}


# ---- 20. card gallery + reactions
def gallery(uid):
    ids = [int(k.split(':')[1]) for (k,) in store.q("SELECT k FROM kv WHERE k LIKE 'card:%'", (), True)]
    random.shuffle(ids)
    likes = store.kv_get(f'likes:{week_id()}') or {}
    mine = set(store.kv_get(f'liked:{week_id()}:{uid}') or [])
    out = []
    for u in ids[:24]:
        c = my_card(u)
        if c:
            out.append({'uid': u, 'name': c['name'], 'pos': c['pos'], 'ovr': round(sum(c.get('stats') or [75] * 6) / 6), 'tier': c['tier'],
                        'likes': likes.get(str(u), 0), 'liked': u in mine, 'me': u == uid})
    top = sorted(likes.items(), key=lambda x: -x[1])[:5]
    return {'cards': out, 'top': [{'name': t_name(int(u)), 'likes': n} for u, n in top]}


def like(uid, target):
    try:
        target = int(target)
    except (TypeError, ValueError):
        return {'error': 'Karta topilmadi'}
    if target == uid:
        return {'error': 'O‘z kartangizga ovoz berib bo‘lmaydi'}
    with MKT_LOCK:
        lk = f'liked:{week_id()}:{uid}'
        mine = store.kv_get(lk) or []
        if target in mine:
            return {'error': 'Siz bu kartaga ovoz bergansiz'}
        if len(mine) >= 20:
            return {'error': 'Haftada 20 ta ovoz berish mumkin'}
        store.kv_set(lk, mine + [target])
        likes = store.kv_get(f'likes:{week_id()}') or {}
        likes[str(target)] = likes.get(str(target), 0) + 1
        store.kv_set(f'likes:{week_id()}', likes)
    return {'ok': True, 'likes': likes[str(target)]}


def card_img_of(uid):
    c = my_card(uid)
    if not c:
        return None
    return card.render(c['name'], c['pos'], c.get('num'), stats=c.get('stats'), tier=c['tier'], skin=c.get('skin'))


# ---- 12. cosmetics (skins) for own card
SKIN_PRICE = 300


def skins_view(uid):
    own = store.kv_get(f'skins:{uid}') or []
    return {'skins': [{'id': k, 'name': v, 'owned': k in own} for k, v in card.SKINS.items()], 'on': store.kv_get(f'skin:{uid}'), 'price': SKIN_PRICE}


def skin_action(uid, a, sid):
    if sid and sid not in card.SKINS:
        return {'error': 'Bezak topilmadi'}
    own = store.kv_get(f'skins:{uid}') or []
    with MKT_LOCK:
        if a == 'skin_buy':
            if sid in own:
                return {'error': 'Bu bezak sizda bor'}
            if balance(uid) < SKIN_PRICE:
                return {'error': f'Ball yetmaydi: {SKIN_PRICE} kerak'}
            store.add_points(uid, pred=-SKIN_PRICE)
            store.kv_set(f'skins:{uid}', own + [sid])
            store.kv_set(f'skin:{uid}', sid)
        elif a == 'skin_set':
            if sid and sid not in own:
                return {'error': 'Avval bezakni oching'}
            store.kv_set(f'skin:{uid}', sid or None)
    out = skins_view(uid)
    img = card_img_of(uid)
    if img:
        out['img'] = b64img(img)
    out['balance'] = balance(uid)
    return out


# ---- 9. live questions (admin-run during matches)
def live_view(uid):
    L = store.kv_get('live') or {}
    if not L:
        return {'live': None}
    ans = (L.get('ans') or {}).get(str(uid))
    pub_ = {k: L.get(k) for k in ('id', 'q', 'opts', 'until', 'status', 'correct', 'reward')}
    pub_['my'] = ans
    pub_['left'] = max(0, int((ptime(L['until']) - now()).total_seconds())) if L.get('until') else 0
    pub_['n'] = len(L.get('ans') or {})
    return {'live': pub_}


def live_answer(uid, i):
    with MKT_LOCK:
        L = store.kv_get('live') or {}
        if not L or L.get('status') != 'open' or now() > ptime(L['until']):
            return {'error': 'Savol yopilgan'}
        ans = L.setdefault('ans', {})
        if str(uid) in ans:
            return {'error': 'Siz javob bergansiz'}
        try:
            i = int(i)
        except (TypeError, ValueError):
            return {'error': 'Variantni tanlang'}
        if not 0 <= i < len(L['opts']):
            return {'error': 'Variantni tanlang'}
        ans[str(uid)] = i
        store.kv_set('live', L)
    return live_view(uid)


# ---- 10. team of the week (vote)
TOTW_SLOTS = [('GK', 1), ('DEF', 4), ('MID', 3), ('FWD', 3)]


def totw_view(uid):
    T = store.kv_get('totw') or {}
    if not T.get('cands'):
        return {'totw': None}
    votes = T.get('votes') or {}
    tally = {}
    for v in votes.values():
        for n in v:
            tally[n] = tally.get(n, 0) + 1
    return {'totw': {'title': T.get('title'), 'cands': T['cands'], 'slots': TOTW_SLOTS, 'my': votes.get(str(uid)), 'n': len(votes),
                     'open': T.get('open', True), 'tally': tally, 'result': totw_result(T)}}


def totw_result(T):
    votes = (T or {}).get('votes') or {}
    tally = {}
    for v in votes.values():
        for n in v:
            tally[n] = tally.get(n, 0) + 1
    res = {}
    for pos, k in TOTW_SLOTS:
        c = sorted(T['cands'].get(pos, []), key=lambda n: -tally.get(n, 0))[:k]
        res[pos] = [{'name': n, 'votes': tally.get(n, 0)} for n in c]
    return res


def totw_vote(uid, picks):
    with MKT_LOCK:
        T = store.kv_get('totw') or {}
        if not T.get('cands') or not T.get('open', True):
            return {'error': 'Ovoz berish yopiq'}
        sel = []
        for pos, k in TOTW_SLOTS:
            p = [n for n in (picks or {}).get(pos, []) if n in T['cands'].get(pos, [])]
            if len(set(p)) != k:
                return {'error': f'{pos}: {k} ta futbolchi tanlang'}
            sel += p
        first = str(uid) not in (T.get('votes') or {})
        T.setdefault('votes', {})[str(uid)] = sel
        store.kv_set('totw', T)
    if first:
        store.add_points(uid, quiz=5)
    return totw_view(uid)


def totw_image(T):
    from PIL import Image, ImageDraw
    W, H = 1080, 1350
    im = Image.new('RGB', (W, H), (12, 12, 14))
    d = ImageDraw.Draw(im)
    for i in range(10):
        d.rectangle((0, i * 135, W, i * 135 + 67), fill=(14, 30, 18))
    d.rectangle((60, 170, W - 60, H - 60), outline=(255, 255, 255), width=4)
    d.line((60, 715, W - 60, 715), fill=(255, 255, 255), width=4)
    d.ellipse((W / 2 - 100, 615, W / 2 + 100, 815), outline=(255, 255, 255), width=4)
    f1, f2, f3 = card.font(64, 900), card.font(30, 800), card.font(22, 700)
    t = (T.get('title') or 'HAFTANING JAMOASI').upper()
    d.text((W / 2 - d.textlength(t, font=f1) / 2, 50), t, font=f1, fill=(255, 45, 70))
    res = totw_result(T)
    rows = [('FWD', 300), ('MID', 560), ('DEF', 860), ('GK', 1150)]
    for pos, y in rows:
        ps = res.get(pos, [])
        for j, p in enumerate(ps):
            x = W * (j + 1) / (len(ps) + 1)
            d.ellipse((x - 46, y - 46, x + 46, y + 46), fill=(255, 45, 70))
            d.text((x - d.textlength(pos, font=f3) / 2, y - 12), pos, font=f3, fill=(255, 255, 255))
            nm = p['name'][:14]
            d.text((x - d.textlength(nm, font=f2) / 2, y + 56), nm, font=f2, fill=(255, 255, 255))
    s = '@BERUNIYFCC · @BeruniyFc_bot'
    d.text((W / 2 - d.textlength(s, font=f3) / 2, H - 46), s, font=f3, fill=(160, 160, 170))
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=92)
    return out.getvalue()


# ---- 22. holiday events (admin-managed + seeded) with daily gift
def holidays():
    y = today().year
    seed = [{'id': f'navruz{y}', 'name': 'Navro‘z bayrami', 'emoji': '🌷', 'start': f'{y}-03-19', 'end': f'{y}-03-23', 'gift': 100},
            {'id': f'mustaqil{y}', 'name': 'Mustaqillik kuni', 'emoji': '🇺🇿', 'start': f'{y}-08-30', 'end': f'{y}-09-02', 'gift': 100}]
    return seed + (store.kv_get('holidays') or [])


def holiday_now():
    d = today().isoformat()
    return next((h for h in holidays() if h['start'] <= d <= h['end']), None)


def holiday_claim(uid):
    h = holiday_now()
    if not h:
        return {'error': 'Hozir bayram tadbiri yo‘q'}
    k = f'hol:{h["id"]}:{uid}:{today().isoformat()}'
    with MKT_LOCK:
        if store.kv_get(k):
            return {'error': 'Bugungi bayram sovg‘asi olingan'}
        store.kv_set(k, 1)
        store.add_points(uid, quiz=int(h.get('gift') or 100))
    return {'ok': True, 'got': h.get('gift') or 100, 'balance': balance(uid)}


# ---- 23. real match day bonus
def matchday():
    d = today()
    a = dt.datetime.combine(d, dt.time(0), TZ).astimezone(dt.timezone.utc).isoformat(timespec='seconds')
    z = dt.datetime.combine(d, dt.time(23, 59), TZ).astimezone(dt.timezone.utc).isoformat(timespec='seconds')
    rows = store.q("SELECT home, away, kickoff FROM matches WHERE id LIKE 'ts%' AND kickoff >= ? AND kickoff <= ?", (a, z), True)
    return [{'home': h, 'away': w, 'ko': ptime(k).astimezone(TZ).strftime('%H:%M')} for h, w, k in rows]


def matchday_claim(uid):
    if not matchday():
        return {'error': 'Bugun Superliga o‘yini yo‘q'}
    k = f'mday:{uid}:{today().isoformat()}'
    with MKT_LOCK:
        if store.kv_get(k):
            return {'error': 'Bugungi bonus olingan'}
        store.kv_set(k, 1)
        store.add_points(uid, quiz=30)
    return {'ok': True, 'got': 30, 'balance': balance(uid)}


# ---- 25. autopost: card of the week to the channel
def autopost(force=False):
    if not CHANNEL:
        return {'error': 'Kanal sozlanmagan'}
    n = now().astimezone(TZ)
    wk = week_id()
    if not force:
        if not (store.kv_get('ap_on') or {}).get('on', True) or n.weekday() != 6 or n.hour < 18 or store.kv_get('ap_done') == wk:
            return None
    likes = store.kv_get(f'likes:{wk}') or {}
    if likes:
        u = int(max(likes.items(), key=lambda x: x[1])[0])
        why = f'❤️ {likes[str(u)]} ta ovoz bilan haftaning eng sevimli kartasi'
    else:
        rows = sorted(((int(k.split(':')[1]), int(json.loads(v))) for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'elo:%'", (), True)),
                      key=lambda x: -x[1])
        if not rows:
            return {'error': 'Hali karta yo‘q'}
        u = rows[0][0]
        why = f'⚔️ Duel reytingi yetakchisi ({rows[0][1]})'
    img = card_img_of(u)
    if not img:
        return {'error': 'Karta topilmadi'}
    store.kv_set('ap_done', wk)
    r = tg('sendPhoto', files={'photo': ('karta.jpg', img, 'image/jpeg')}, chat_id=CHANNEL,
           caption=f'🏆 <b>HAFTANING KARTASI</b>\n\n{esc(t_name(u))} — {why}!\n\nSen ham kartangni yarat 👇', parse_mode='HTML',
           reply_markup={'inline_keyboard': [[{'text': '🎮 Kartangni yarat', 'url': f'https://t.me/{BOT_USER["u"]}?start=post'}]]})
    if r:
        send(u, '🏆 Sizning kartangiz kanalda «Haftaning kartasi» bo‘ldi! +50 ball 🎉')
        store.add_points(u, quiz=50)
    return {'ok': bool(r)}


# ---- 24. broadcast with image + button
def broadcast2(text, img=None, btn=None, url=None):
    ids = [r[0] for r in store.q('SELECT id FROM users', (), True)]
    mk = None
    if btn:
        mk = {'inline_keyboard': [[{'text': btn, 'url': url}]]} if url else app_btn(btn)
    ok = 0
    for i in ids:
        if img:
            r = tg('sendPhoto', chat_id=i, photo=img, caption=text, parse_mode='HTML', **({'reply_markup': mk} if mk else {}))
        else:
            r = send(i, text, **({'reply_markup': mk} if mk else {}))
        ok += bool(r)
        time.sleep(0.05)
    store.kv_set('bc_last', {'at': now().astimezone(TZ).strftime('%d.%m %H:%M'), 'ok': ok, 'n': len(ids)})
    return ok


# ---- 1. inline mode: share your card in any chat
def on_inline(q):
    uid = q['from']['id']
    c = my_card(uid)
    res = []
    link = f'https://t.me/{BOT_USER["u"]}?start=ref_{uid}'
    if c and BASE:
        v = int(time.time() // 600)
        url = f'{BASE}/card/{uid}.jpg?v={v}'
        res.append({'type': 'photo', 'id': f'c{uid}{v}', 'photo_url': url, 'thumbnail_url': url, 'photo_width': 1080, 'photo_height': 1350,
                    'caption': f'⚽ Mening BFC kartam: <b>{esc(c["name"])}</b> · {c["pos"]}\nSen ham yarat 👇', 'parse_mode': 'HTML',
                    'reply_markup': {'inline_keyboard': [[{'text': '🎮 Kartangni yarat', 'url': link}]]}})
    res.append({'type': 'article', 'id': f'i{uid}', 'title': '⚽ Do‘stni BFC ga taklif qilish', 'description': 'Futbol kartalari o‘yini — bepul',
                'input_message_content': {'message_text': '⚽ BFC — o‘z futbolchi kartangni yarat, duel o‘yna, turnirda yut! Bepul 👇'},
                'reply_markup': {'inline_keyboard': [[{'text': '🎮 O‘ynash', 'url': link}]]}})
    tg('answerInlineQuery', inline_query_id=q['id'], results=res, cache_time=60, is_personal=True)


# ---- 26. Futbol agenti 2.0 (agency management game, logic in agency.py)
import agency
agency.kv_get, agency.kv_set = store.kv_get, store.kv_set
AG_WEEK_PRIZES = (100, 60, 40)


def ag_week(wk=None):
    return store.kv_get(f'agw:{wk or week_id()}') or {}


# ---- Web Push for the «Futbol Agenti» PWA (daily reminder)
def vapid_keys():
    k = store.kv_get('vapid')
    if k:
        return k
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    priv = ec.generate_private_key(ec.SECP256R1())
    pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    raw = priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    k = {'pub': base64.urlsafe_b64encode(raw).decode().rstrip('='), 'pem': pem}
    store.kv_set('vapid', k)
    return k


def push_save(b):
    sub = b.get('sub') or {}
    ep = str(sub.get('endpoint') or '')
    if not ep.startswith('https://') or len(ep) > 600 or not isinstance(sub.get('keys'), dict):
        return {'error': 'bad'}
    key = 'agpush:' + hashlib.sha1(ep.encode()).hexdigest()[:16]
    store.kv_set(key, {'sub': {'endpoint': ep, 'keys': {k: str(v)[:200] for k, v in sub['keys'].items()}},
                       'lang': 'ru' if b.get('lang') == 'ru' else 'uz', 'seen': today().isoformat(), 'on': bool(b.get('on', True))})
    return {'ok': True}


PUSH_TXT = {'uz': ('⚽ Futbol Agenti', 'Bugungi vazifa sizni kutmoqda — mijozlaringiz yangi takliflar kutyapti!'),
            'ru': ('⚽ Футбольный агент', 'Задание дня ждёт вас — клиенты ждут новых предложений!')}


def push_tick():
    n = now().astimezone(TZ)
    d = n.date().isoformat()
    if n.hour < 18 or store.kv_get('agpush_day') == d:
        return
    store.kv_set('agpush_day', d)
    try:
        from pywebpush import webpush, WebPushException
    except Exception:
        return
    k = vapid_keys()
    for key, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'agpush:%'", (), True):
        p = json.loads(v)
        if not p or not p.get('on') or p.get('seen') == d:
            continue
        t, body = PUSH_TXT[p.get('lang', 'uz')]
        try:
            webpush(p['sub'], json.dumps({'title': t, 'body': body, 'url': '/agent/'}), vapid_private_key=k['pem'],
                    vapid_claims={'sub': 'mailto:admin@beruniyfc.uz'}, ttl=86400)
        except WebPushException as e:
            if getattr(e, 'response', None) is not None and e.response.status_code in (404, 410):
                store.kv_set(key, None)
        except Exception:
            traceback.print_exc()


AG3_ACH = {'deal1', 'deal10', 'deal50', 'tier3', 'tier6', 'tier10', 'sp1', 'sp10', 'ovr80', 'ovr90', 'w250k', 'w1m', 'w5m', 'w20m', 'w50m', 'cl8', 'cl16',
           'honest3', 'bribe1', 'scandal', 'caps1', 'caps10', 'rival1', 'goals20', 'season5', 'season10', 'jet', 'staff', 'retire'}
AG3_ACH_PTS = 10


def ag3_action(uid, a, b):
    """Telegram Mini App version of the «Futbol Agenti» PWA: same JS engine, save kept on the server."""
    if a == 'ag3_load':
        sv = store.kv_get(f'ag3:{uid}')
        out = {'save': sv, 'name': t_name(uid)}
        if not sv:
            old = store.kv_get(f'ag2:{uid}') or {}
            out['legacy_cash'] = int(min(max(0, old.get('cash', 0)) * 0.5, 2_000_000))
        return out
    sv = b.get('save')
    raw = json.dumps(sv, ensure_ascii=False) if isinstance(sv, dict) else ''
    if not raw or len(raw) > 400_000 or not isinstance(sv.get('clients'), list):
        return {'error': 'Saqlash xatosi'}
    with MKT_LOCK:
        store.kv_set(f'ag3:{uid}', sv)
        try:
            w = max(0, min(int(float(b.get('worth') or 0)), 10_000_000_000))
        except (TypeError, ValueError):
            w = 0
        store.kv_set(f'agpwa:{uid}', {'w': w, 's': int(sv.get('season') or 1), 'at': iso(), 'tg': 1})
        got = set(store.kv_get(f'ag3ach:{uid}') or [])
        new = [x for x in (sv.get('ach') or []) if x in AG3_ACH and x not in got]
        pts = 0
        if new:
            got.update(new)
            store.kv_set(f'ag3ach:{uid}', sorted(got))
            pts = AG3_ACH_PTS * len(new)
            store.add_points(uid, quiz=pts)
    return {'ok': True, 'pts': pts, 'balance': balance(uid)}


def pwa_top(n=20):
    rows = [(int(k.split(':')[1]), json.loads(v)) for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'agpwa:%'", (), True)]
    rows.sort(key=lambda x: -x[1].get('w', 0))
    return [{'name': t_name(u), 'worth': d.get('w', 0), 'uid': u} for u, d in rows[:n]]


def ag_top():
    rows = [(int(k.split(':')[1]), json.loads(v)) for k, v in store.q("SELECT k, v FROM kv WHERE k LIKE 'ag2w:%'", (), True)]
    rows.sort(key=lambda x: -x[1])
    return rows


def ag_action(uid, a, b):
    with MKT_LOCK:
        s = agency.load(uid, today().isoformat())
        if not store.kv_get(f'ag2r:{uid}'):          # refund points spent in the first (v1) agent game
            store.kv_set(f'ag2r:{uid}', 1)
            old = store.kv_get(f'ag:{uid}') or {}
            back = sum(int(c.get('paid', 0)) for c in old.get('clients', []))
            if back:
                store.add_points(uid, quiz=back)
                agency.note(s, '🎁', f'Eski agent o‘yinidagi mijozlar uchun to‘lagan {back} ballingiz qaytarildi')
        e0 = s['earned']
        res = {}
        if a == 'ag':
            pass
        elif a == 'ag_next':
            res = agency.act_next(s)
        elif a == 'ag_sign':
            res = agency.act_sign(s, b.get('id'))
        elif a == 'ag_scout':
            res = agency.act_rescout(s)
        elif a == 'ag_pitch':
            res = agency.act_pitch(s, b.get('cid'), b.get('club'))
        elif a == 'ag_release':
            res = agency.act_release(s, b.get('cid'))
        elif a == 'ag_offer':
            try:
                pct = int(b.get('pct') or 0)
            except (TypeError, ValueError):
                pct = 0
            res = agency.act_offer(s, b.get('oid'), b.get('act'), pct)
        elif a == 'ag_sponsor':
            res = agency.act_sponsor(s, b.get('oid'), bool(b.get('yes')))
        elif a == 'ag_raise':
            res = agency.act_raise(s, b.get('cid'))
        elif a == 'ag_up':
            res = agency.act_upgrade(s, b.get('k'))
        elif a == 'ag_buy':
            res = agency.act_buy(s, b.get('id'))
        elif a == 'ag_retire':
            res = agency.act_retire(s)
            if res.get('new'):
                s = res.pop('new')
        else:
            return {'error': 'Noma’lum amal'}
        if res.get('error'):
            return res
        pts = []
        for p, why in agency.rewards(s):
            store.add_points(uid, quiz=p)
            pts.append({'pts': p, 'why': why})
        got = s['earned'] - e0
        if got > 0:
            wk = ag_week()
            wk[str(uid)] = wk.get(str(uid), 0) + got
            store.kv_set(f'agw:{week_id()}', wk)
        agency.save(uid, s)
        store.kv_set(f'ag2w:{uid}', agency.worth(s))
    out = agency.view(s)
    wk = ag_week()
    top = ag_top()[:10]
    out.update(res, rewards=pts, week=wk.get(str(uid), 0), balance=balance(uid), prizes=AG_WEEK_PRIZES,
               top=[{'name': t_name(u), 'score': agency.money(v), 'me': u == uid} for u, v in top],
               ptop=[{'name': x['name'], 'score': agency.money(x['worth']), 'me': x['uid'] == uid} for x in pwa_top(10)],
               wtop=[{'name': t_name(int(u)), 'score': agency.money(v), 'me': int(u) == uid}
                     for u, v in sorted(wk.items(), key=lambda x: -x[1])[:10]])
    return out


def ag_weekly():
    n = now().astimezone(TZ)
    if n.weekday() != 0 or n.hour < 10:
        return
    wk = week_id(today() - dt.timedelta(days=7))
    if store.kv_get('ag_paid') == wk:
        return
    store.kv_set('ag_paid', wk)
    top = sorted(ag_week(wk).items(), key=lambda x: -x[1])[:3]
    for i, (u, v) in enumerate(top):
        pr = AG_WEEK_PRIZES[i]
        store.add_points(int(u), quiz=pr)
        send(int(u), f'💼 Agentlar reytingi: o‘tgan haftada {i + 1}-o‘rin (daromad {agency.money(v)})! Mukofot: +{pr} ball', reply_markup=app_btn())


# ---- Telegram channel queue: posts committed to telegram/queue.json in the repo are sent to the channel
TGQ_URL = f'https://raw.githubusercontent.com/{GH_REPO}/main/telegram/queue.json'


def tgq_tick():
    """Send not-yet-sent items of telegram/queue.json (id, chat?, video|photo|text, caption?, at?)."""
    r = requests.get(TGQ_URL, params={'t': int(time.time())}, timeout=30)
    if r.status_code != 200:
        return
    items = r.json()
    done = set(store.kv_get('tgq_done') or [])
    fails = store.kv_get('tgq_fail') or {}
    for it in items if isinstance(items, list) else []:
        pid = str(it.get('id') or '')
        chat = it.get('chat') or CHANNEL
        if not pid or pid in done or not chat:
            continue
        if it.get('at'):
            try:
                if now() < dt.datetime.fromisoformat(it['at']):
                    continue
            except ValueError:
                continue
        cap = (it.get('caption') or '')[:1024]
        kw = dict(chat_id=chat, caption=cap, parse_mode='HTML')
        if it.get('video'):
            res = tg('sendVideo', video=it['video'], supports_streaming=True, **kw)
        elif it.get('photo'):
            res = tg('sendPhoto', photo=it['photo'], **kw)
        else:
            res = tg('sendMessage', chat_id=chat, text=it.get('text') or cap, parse_mode='HTML')
        if res or fails.get(pid, 0) >= 2:
            done.add(pid)
            store.kv_set('tgq_done', sorted(done))
            for a in ADMINS:
                send(a, ('✅ Kanalga post chiqdi: ' if res else '❌ Kanalga post chiqmadi (3 urinish): ') + esc(pid))
        else:
            fails[pid] = fails.get(pid, 0) + 1
            store.kv_set('tgq_fail', fails)


def x25_tick():
    for f in (comeback_tick, ref_contest_monthly, season_reset, mg_weekly, ag_weekly, autopost, push_tick, tgq_tick):
        try:
            f()
        except Exception:
            traceback.print_exc()


def app_action(user, a, b):
    uid = int(user['id'])
    if a in ('ag3_load', 'ag3_save'):
        return ag3_action(uid, a, b)
    if a.startswith('ag'):
        return ag_action(uid, a, b)
    if a in ('duel_view', 'lineup_set'):
        return duel_view(uid) if a == 'duel_view' else set_lineup(uid, b.get('keys'))
    if a in ('pen', 'pen_start', 'pen_shoot', 'pen_keep'):
        return pen_action(uid, a, b)
    if a == 'clubs':
        return club_view(uid)
    if a in ('club_new', 'club_join', 'club_leave'):
        return club_action(uid, a, b)
    if a == 'lotto':
        return lotto_view(uid)
    if a == 'lotto_buy':
        return lotto_buy(uid, b.get('n'))
    if a == 'shop':
        return shop_view(uid)
    if a == 'shop_buy':
        return shop_buy(uid, b.get('id'))
    if a == 'gift':
        return gift(uid, str(b.get('key') or ''), b.get('to'), user.get('first_name') or uname(uid))
    if a == 'prog':
        return progress(uid)
    if a == 'badge':
        return claim_badge(uid, b.get('id'))
    if a == 'advent':
        return advent_view(uid)
    if a == 'advent_open':
        return advent_open(uid)
    if a == 'me':
        c = card_info(uid)
        pts = store.q('SELECT quiz, pred FROM points WHERE uid=?', (uid,), True)
        total = sum(pts[0]) if pts else 0
        rank = store.q('SELECT COUNT(*) FROM points WHERE quiz + pred > ?', (total,), True)[0][0] + 1 if pts else None
        st = store.kv_get(f'streak:{uid}') or {}
        ch = store.kv_get('champion') or {}
        return {'name': user.get('first_name', ''), 'tier': tier(uid), 'refs': ref_count(uid), 'need': DIAMOND_AT, 'card': c,
                'member': bool(is_member(uid)), 'channel': channel_url(), 'points': total, 'rank': rank,
                'streak': st.get('n', 0), 'bonus': bonus(uid),
                'pack_today': bool(store.q('SELECT 1 FROM packs WHERE uid=? AND day=?', (uid, today().isoformat()), True)),
                'duels_left': max(0, duel_cap(uid) - duels_today(uid)),
                'muted': bool(store.kv_get(f'mute:{uid}')), 'cast': bool(store.q('SELECT 1 FROM casting WHERE uid=?', (uid,), True)),
                'event': event_on(), 'level': level_of(uid),
                'auction': (auctions() or [None])[0], 'cal': not cal_view(uid)['claimed'], 'comeback': comeback_claim(uid), 'lang': lang(uid), 'sponsor': sponsor(), 'theme': theme_week(), 'holiday': holiday_now(), 'matchday': matchday(), 'live_on': bool((store.kv_get('live') or {}).get('status') == 'open'), 'evo': evo(uid), 'region': store.kv_get(f'reg:{uid}'), 'reflink': ref_link(uid), 'code': uid, 'champion': {'name': (card_info(ch['uid']) or {}).get('name'), 'week': ch.get('week')} if ch.get('uid') else None}
    if a == 'card_img':
        c = my_card(uid)
        if not c:
            return {'error': 'no card'}
        return {'img': b64img(card.render(c['name'], c['pos'], c.get('num'), stats=c.get('stats'), tier=c['tier'], skin=c.get('skin')))}
    if a == 'pack_open':
        d = today().isoformat()
        if store.q('SELECT 1 FROM packs WHERE uid=? AND day=?', (uid, d), True):
            return {'error': 'Bugungi paket ochilgan. Ertaga yangisi!'}
        rnd = random.Random()
        rarity = rnd.choices([r[0] for r in RAR], [r[1] for r in RAR])[0]
        item = rnd.choice(POOL)
        st = item_stats(item, rarity)
        key = f'{item["id"]}:{rarity}'
        store.q('INSERT INTO packs (uid, day, item) VALUES (?, ?, ?)', (uid, d, key))
        store.q('INSERT INTO coll (uid, item, rarity, cnt) VALUES (?, ?, ?, 1) ON CONFLICT (uid, item) DO UPDATE SET cnt = bfc_coll.cnt + 1', (uid, key, rarity))
        return {'rarity': rarity, 'name': item['name'], 'pos': item['pos'], 'ovr': round(sum(st) / 6), 'star': bool(item.get('star')),
                'img': b64img(card.render(item['name'], item['pos'], item['num'], stats=st, tier=rarity))}
    if a == 'mkt':
        return dict(market_state(uid), auctions=auctions())
    if a == 'bid':
        return bid(uid, b.get('id'), b.get('amount'))
    if a == 'auc_done':
        return {'auctions': auctions('done', 10)}
    if a == 'lang':
        v = b.get('v')
        if v in ('uz', 'ru'):
            store.kv_set(f'lang:{uid}', v)
        return {'lang': lang(uid)}
    if a == 'refc':
        return {'top': ref_contest(), 'prizes': [p[1] for p in REF_PRIZES], 'last': store.kv_get('refc_last'), 'mine': next((t['n'] for t in ref_contest() if t['uid'] == uid), 0)}
    if a == 'promo':
        return promo_redeem(uid, b.get('code'))
    if a == 'sp_click':
        store.kv_set('sp_clicks', (store.kv_get('sp_clicks') or 0) + 1)
        return {'ok': True}
    if a == 'mg':
        return mg_view(uid, b.get('g'))
    if a == 'mg_start':
        return mg_start(uid, b.get('g'))
    if a == 'mg_end':
        return mg_end(uid, b.get('g'), b.get('tok'), b.get('score'))
    if a == 'qz':
        return qz_view(uid)
    if a == 'qz_start':
        return qz_start(uid)
    if a == 'qz_ans':
        return qz_answer(uid, b.get('i', -1), b.get('o', -1))
    if a == 'coach':
        return {'team': [pub(c) for c in coach_team(uid)], 'left': COACH_DAY - (store.kv_get(f'coachn:{uid}:{today().isoformat()}') or 0)}
    if a == 'coach_play':
        return coach_play(uid)
    if a == 'fuse':
        return fuse(uid, b.get('a'), b.get('b'))
    if a == 'friends':
        return friends_rank(uid)
    if a == 'gift_send':
        return gift(uid, b.get('code'), b.get('amount'), b.get('key'))
    if a == 'gallery':
        return gallery(uid)
    if a == 'gal_img':
        img = card_img_of(int(b.get('u') or 0))
        return {'img': b64img(img)} if img else {'error': 'Karta topilmadi'}
    if a == 'like':
        return like(uid, b.get('u'))
    if a == 'skins':
        return skins_view(uid)
    if a in ('skin_buy', 'skin_set'):
        return skin_action(uid, a, b.get('id'))
    if a == 'live':
        return live_view(uid)
    if a == 'live_ans':
        return live_answer(uid, b.get('i'))
    if a == 'totw':
        return totw_view(uid)
    if a == 'totw_vote':
        return totw_vote(uid, b.get('picks'))
    if a == 'holiday_claim':
        return holiday_claim(uid)
    if a == 'matchday_claim':
        return matchday_claim(uid)
    if a == 'ad':
        return ad_state(uid)
    if a == 'ad_start':
        return ad_start(uid, b.get('kind') or 'pts')
    if a == 'ad_reward':
        return ad_reward(uid, b.get('tok'))
    if a == 'stars':
        return stars_view(uid)
    if a == 'stars_link':
        return stars_link(uid, b.get('sku'))
    if a == 'pass':
        return pass_view(uid)
    if a == 'pass_claim':
        return pass_claim(uid, int(b.get('i') or 0), bool(b.get('prem')))
    if a == 'cal':
        return cal_view(uid)
    if a == 'cal_claim':
        return cal_claim(uid)
    if a == 'evo':
        return evo(uid)
    if a == 'region':
        return region_view(uid)
    if a == 'region_set':
        return region_set(uid, b.get('r'))
    if a == 'coll_of':
        return coll_of(b.get('code'))
    if a == 'swaps':
        return swap_view(uid)
    if a in ('swap_new', 'swap_accept', 'swap_decline'):
        return swap_action(uid, a, b)
    if a == 'pl':
        return pl_view(uid)
    if a in ('pl_new', 'pl_join', 'pl_leave'):
        return pl_action(uid, a, b)
    if a == 'cw':
        return {'war': cw_view(uid)}
    if a == 'wheel':
        return wheel_state(uid)
    if a == 'spin':
        return spin(uid)
    if a == 'stocks':
        return stocks_view(uid)
    if a in ('stock_buy', 'stock_sell'):
        return stock_trade(uid, b.get('id'), b.get('qty'), a[6:])
    if a == 'tour':
        return t_state(uid)
    if a == 'tour_join':
        return t_join(uid)
    if a in ('guess', 'guess_new', 'guess_hint', 'guess_answer'):
        return guess_action(uid, a, b)
    if a == 'missions':
        return {'missions': missions(uid)}
    if a == 'claim':
        return claim_mission(uid, b.get('id'))
    if a == 'upgrade':
        r = upgrade(uid, str(b.get('key') or ''))
        if r.get('ok'):
            k = f'ups:{uid}:{period_range("w")[2]}'
            store.kv_set(k, (store.kv_get(k) or []) + [r['key']])
        return r
    if a in ('quick_sell', 'list', 'unlist', 'buy'):
        return market_action(uid, a, b)
    if a == 'item_img':
        i = item_info(str(b.get('key') or ''))
        if not i:
            return {'error': 'Karta topilmadi'}
        cnt = store.q('SELECT cnt FROM coll WHERE uid=? AND item=?', (uid, i['key']), True)
        last = [p for (p,) in store.q('SELECT price FROM trades WHERE item=? ORDER BY at DESC LIMIT 5', (i['key'],), True)]
        return {'img': b64img(card.render(i['name'], i['pos'], i['num'], stats=i['stats'], tier=i['rarity'])), 'quick': quick_price(i['key']),
                'cnt': cnt[0][0] if cnt else 0, 'rarity': i['rarity'], 'up': UP.get(i['rarity']), 'value': card_value(i['key']),
                'last': last, 'gifts_left': gifts_left(uid)}
    if a == 'coll':
        items = []
        for key, rar, cnt in store.q('SELECT item, rarity, cnt FROM coll WHERE uid=?', (uid,), True):
            it = get_item(key.split(':')[0])
            if it:
                items.append({'key': key, 'name': it['name'], 'pos': it['pos'], 'rarity': rar, 'ovr': round(sum(item_stats(it, rar)) / 6), 'cnt': cnt, 'star': bool(it.get('star')), 'special': bool(it.get('special'))})
        items.sort(key=lambda x: (RORDER.get(x['rarity'], 9), -x['ovr']))
        sales = recent_sales()
        for x in items:
            x['value'] = card_value(x['key'], sales)
        return {'items': items, 'max': len(POOL) * 3, 'have': sum(1 for x in items if x['rarity'] != 'snow'),
                'worth': sum(x['value'] * x['cnt'] for x in items)}
    if a == 'duel':
        return duel2(uid, b.get('code'))
    if a == 'team_img':
        if not card_info(uid):
            return {'error': 'Avval kartangizni yasang'}
        mem = [m for m in team_members(uid) if card_info(m)][:4]
        cards = [my_card(uid)] + [my_card(m) for m in mem]
        return {'img': b64img(card.team_image(cards)), 'members': [c['name'] for c in cards[1:]]}
    if a == 'team_add':
        m = re.search(r'\d{5,15}', str(b.get('code', '')))
        if not m or int(m[0]) == uid or not card_info(int(m[0])):
            return {'error': 'Bu kod bo‘yicha karta topilmadi'}
        if len(team_members(uid)) >= 4:
            return {'error': 'Jamoa to‘la (5/5)'}
        store.q('INSERT INTO team (uid, member) VALUES (?, ?) ON CONFLICT DO NOTHING', (uid, int(m[0])))
        return {'ok': True}
    if a == 'quiz':
        dd = today()
        q = quiz_of(dd)
        done = store.q('SELECT ok FROM quiz WHERE uid=? AND day=?', (uid, dd.isoformat()), True)
        order = list(range(len(q['o'])))
        random.Random(dd.toordinal()).shuffle(order)
        return {'q': q['q'], 'opts': [{'i': i, 't': q['o'][i]} for i in order], 'answered': bool(done),
                'ok': bool(done[0][0]) if done else None, 'correct': q['a'] if done else None}
    if a == 'quiz_answer':
        dd = today().isoformat()
        if store.q('SELECT 1 FROM quiz WHERE uid=? AND day=?', (uid, dd), True):
            return {'error': 'Allaqachon javob bergansiz'}
        q = quiz_of(today())
        ok = int(int(b.get('i', -1)) == q['a'])
        store.q('INSERT INTO quiz (uid, day, ok) VALUES (?, ?, ?)', (uid, dd, ok))
        if ok:
            store.add_points(uid, quiz=10)
        return {'ok': bool(ok), 'correct': q['a']}
    if a == 'matches':
        mine = {m: (h, w) for m, h, w in store.q('SELECT mid, h, a FROM preds WHERE uid=?', (uid,), True)}
        return {'matches': [{'id': i, 'home': h, 'away': w, 'ko': fmt_ko(k), 'my': mine.get(i)} for i, h, w, k in open_matches()]}
    if a == 'pred':
        m = store.q('SELECT kickoff FROM matches WHERE id=? AND result IS NULL', (b.get('id'),), True)
        if not m or m[0][0] <= iso():
            return {'error': 'Bu o‘yinga taxmin qabul qilinmaydi'}
        store.upsert('preds', ['mid', 'uid'], {'mid': b['id'], 'uid': uid, 'h': int(b['h']), 'a': int(b['a']), 'pts': None})
        return {'ok': True}
    if a == 'top':
        return {'top': [{'name': n or '—', 'score': sc} for _, n, sc in leaderboard(20)]}
    if a == 'poll':
        p = store.kv_get('poll')
        if not p:
            return {'poll': None}
        my = store.q('SELECT opt FROM votes WHERE poll=? AND uid=?', (p['id'], uid), True)
        return {'poll': {'q': p['q'], 'opts': p['opts'], 'counts': counts_of(p['id']), 'my': my[0][0] if my else None}}
    if a == 'vote':
        p = store.kv_get('poll')
        if not p:
            return {'error': 'Ovoz berish yopilgan'}
        store.upsert('votes', ['poll', 'uid'], {'poll': p['id'], 'uid': uid, 'opt': int(b['i'])})
        return {'ok': True}
    if a == 'eps':
        return {'eps': [{'n': e['n'], 'title': e['title'], 'text': e.get('text', '')} for e in episodes()]}
    if a == 'ep_send':
        threading.Thread(target=send_ep, args=(uid, b.get('n')), daemon=True).start()
        return {'ok': True}
    if a == 'story':
        r = send_story(uid)
        return {'ok': bool(r)}
    if a == 'cast':
        store.q('INSERT INTO casting (uid, at) VALUES (?, ?) ON CONFLICT DO NOTHING', (uid, iso()))
        return {'ok': True}
    if a == 'mute':
        store.kv_set(f'mute:{uid}', bool(b.get('on')))
        return {'ok': True}
    return {'error': 'unknown'}


class H(BaseHTTPRequestHandler):
    def _send(self, code, data, ctype='text/plain; charset=utf-8', cache=None):
        if isinstance(data, (dict, list)):
            data, ctype = json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        if cache:
            self.send_header('Cache-Control', cache)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def do_GET(self):
        raw = self.path.split('?')[0]
        if SIMPLE:
            return self._send(200, b'Beruniy FC bot')
        if raw == '/agent/api/vapid':
            return self._send(200, {'key': vapid_keys()['pub']})
        if raw == '/agent/api/top':
            return self._send(200, {'top': [{'name': x['name'], 'worth': x['worth']} for x in pwa_top(20)]})
        if raw == '/agent':                      # standalone «Futbol Agenti» PWA (iPhone: Add to Home Screen)
            self.send_response(301)
            self.send_header('Location', '/agent/')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if raw.startswith('/agent/'):
            name = os.path.basename(raw[7:]) or 'index.html'
            fp = os.path.join(WEB, 'agent', name)
            if os.path.isfile(fp):
                ct = {'.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.png': 'image/png',
                      '.webmanifest': 'application/manifest+json'}.get(os.path.splitext(name)[1], 'application/octet-stream')
                return self._send(200, open(fp, 'rb').read(), ct, 'no-cache')
            return self._send(404, b'not found')
        p = raw.rstrip('/')
        pages = {'/app': 'index.html', '/admin': 'admin.html'}
        if p in pages:
            return self._send(200, open(os.path.join(WEB, pages[p]), 'rb').read(), 'text/html; charset=utf-8', 'no-cache')
        if p.startswith('/card/') and p.endswith('.jpg'):
            try:
                img = card_img_of(int(p[6:-4]))
            except ValueError:
                img = None
            if img:
                return self._send(200, img, 'image/jpeg', 'public, max-age=600')
            return self._send(404, b'not found')
        if p.startswith('/assets/'):
            fp = os.path.join(ASSETS, os.path.basename(p))
            if os.path.isfile(fp):
                ct = {'.ttf': 'font/ttf', '.png': 'image/png'}.get(os.path.splitext(fp)[1], 'application/octet-stream')
                return self._send(200, open(fp, 'rb').read(), ct, 'public, max-age=86400')
            return self._send(404, b'not found')
        self._send(200, b'Beruniy FC bot: ok')

    do_HEAD = do_GET

    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        if SIMPLE and self.path != '/tg':
            return self._send(404, b'no')
        if self.path == '/agent/api/push':
            try:
                return self._send(200, push_save(json.loads(self.rfile.read(min(n, 8192)) or b'{}')))
            except Exception:
                return self._send(400, {'error': 'bad'})
        if self.path == '/agent/api/score':
            try:
                b = json.loads(self.rfile.read(min(n, 4096)) or b'{}')
                code = str(b.get('code') or '')
                uid = store.kv_get('agl:' + code) if re.fullmatch(r'[0-9a-f]{12}', code) else None
                if not uid:
                    return self._send(200, {'linked': False})
                w = max(0, min(int(float(b.get('worth') or 0)), 10_000_000_000))
                store.kv_set(f'agpwa:{uid}', {'w': w, 's': int(b.get('season') or 1), 'at': iso()})
                return self._send(200, {'linked': True, 'name': t_name(int(uid))})
            except Exception:
                traceback.print_exc()
                return self._send(400, {'error': 'bad'})
        if self.path == '/tg':
            if self.headers.get('X-Telegram-Bot-Api-Secret-Token') != SECRET:
                return self._send(403, b'no')
            body = self.rfile.read(n)
            self._send(200, b'ok')
            try:
                threading.Thread(target=handle, args=(json.loads(body),), daemon=True).start()
            except Exception:
                traceback.print_exc()
            return
        if n > 6_000_000:
            return self._send(413, b'too large')
        try:
            body = json.loads(self.rfile.read(n) or b'{}')
        except Exception:
            return self._send(400, b'bad json')
        try:
            user = check_init_data(str(body.get('initData', '')))
            if self.path == '/api/preview':
                name, pos, num, st, photo = web_card(body)
                t = tier(int(user['id'])) if user else 'neon'
                from PIL import Image
                im = Image.open(io.BytesIO(card.render(name, pos, num, photo=photo, stats=st, tier=t))).crop((110, 70, 970, 1280))
                im.thumbnail((600, 900))
                out = io.BytesIO()
                im.save(out, 'JPEG', quality=85)
                return self._send(200, out.getvalue(), 'image/jpeg')
            if self.path == '/api/me':
                if not user:
                    return self._send(403, {'error': 'auth'})
                uid = int(user['id'])
                register(user)
                return self._send(200, {'tier': tier(uid), 'refs': ref_count(uid), 'need': DIAMOND_AT,
                                        'member': bool(is_member(uid)), 'channel': channel_url(), 'card': card_info(uid)})
            if self.path == '/api/card':
                if not user:
                    return self._send(403, {'error': 'auth'})
                uid = int(user['id'])
                register(user)
                if not is_member(uid):
                    return self._send(412, {'error': 'channel', 'channel': channel_url()})
                name, pos, num, st, photo = web_card(body)
                r = deliver_card(uid, name, pos, num, st, photo=photo)
                return self._send(200 if r else 502, {'ok': bool(r)})
            if self.path == '/api/app':
                if not user:
                    return self._send(403, {'error': 'auth'})
                register(user)
                return self._send(200, app_action(user, body.get('action', ''), body))
            if self.path == '/api/admin':
                if not user or not is_admin(int(user['id'])):
                    return self._send(403, {'error': 'admin only'})
                return self._send(200, admin_action(int(user['id']), body.get('action', ''), body))
        except Exception as e:
            traceback.print_exc()
            return self._send(400, {'error': str(e)[:200]})
        self._send(404, b'not found')

    def log_message(self, *a):
        pass


# ---------------------------------------------------------------- main
def main():
    store.init()
    if os.environ.get('MIGRATE_FROM'):
        try:
            print('MIGRATION:', store.migrate_from(os.environ['MIGRATE_FROM']), flush=True)
        except Exception as e:
            print('MIGRATION FAILED:', e, flush=True)
    me = tg('getMe') if TOKEN else None
    BOT_USER['u'] = (me or {}).get('username', 'BeruniyFc_bot')
    cmds = [{'command': 'start', 'description': 'BFC ilovasini ochish'}]
    if BASE and SIMPLE:
        if TOKEN:
            tg('setMyCommands', commands=[{'command': 'start', 'description': 'Kartani olish'}, {'command': 'kurs', 'description': 'Video yasashni o‘rganish'}])
            tg('setChatMenuButton', menu_button={'type': 'default'})
            tg('setWebhook', url=BASE + '/tg', secret_token=SECRET, allowed_updates=['message', 'callback_query', 'pre_checkout_query'])
        threading.Thread(target=simple_scheduler, daemon=True).start()
        port = int(os.environ.get('PORT', 10000))
        print('SIMPLE mode (code -> card), webhook on port', port, flush=True)
        ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()
    elif BASE:
        if TOKEN:
            tg('setMyCommands', commands=cmds)
            tg('setChatMenuButton', menu_button={'type': 'web_app', 'text': '🎮 BFC', 'web_app': {'url': WEBAPP_URL}})
            tg('setWebhook', url=BASE + '/tg', secret_token=SECRET, allowed_updates=['message', 'callback_query', 'pre_checkout_query', 'inline_query'])
        threading.Thread(target=scheduler, daemon=True).start()
        threading.Thread(target=auction_loop, daemon=True).start()
        port = int(os.environ.get('PORT', 10000))
        print('webhook mode on port', port, flush=True)
        ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()
    else:
        tg('deleteWebhook')
        off = 0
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
