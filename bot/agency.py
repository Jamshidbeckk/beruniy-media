"""Futbol agenti 2.0 — football agency management game (Mini App).

You run a football agency: scout and sign young players, place them at clubs across ten leagues, negotiate
their wages (you earn 10% of every client's weekly wage), find them sponsors (10% cut), meet their demands
before they walk to a rival agency, resist (or take) bribes, upgrade your office and staff, buy luxury and
retire rich. Time moves one game week per tap (daily cap). All clubs, brands and players are fictional.

Pure game logic: storage goes through the `kv_get` / `kv_set` functions injected by bot.py.
"""
import os
import random

SEASON_WEEKS = 20
WEEKS_PER_DAY = 10
COMM = 0.10            # agent cut of wages and sponsor deals
START_CASH = 30000
RETIRE_AT = 50_000_000

LEAGUES = [  # id, name, flag, tier, clubs (fictional)
    ('uz', 'O‘zbekiston', '🇺🇿', 1, ['Oltin Burgut', 'Registon Arslonlari', 'Amudaryo Sherlari', 'Chorvoq FC']),
    ('ru', 'Rossiya', '🇷🇺', 2, ['Volga Bo‘rilari', 'Neva Yelkani', 'Ural Temirchilari', 'Sibir Ayiqlari']),
    ('tr', 'Turkiya', '🇹🇷', 3, ['Bosfor Yulduzlari', 'Anadolu Burgutlari', 'Egey To‘lqini', 'Kapadokya FC']),
    ('pt', 'Portugaliya', '🇵🇹', 4, ['Dengiz Ritsarlari', 'Atlantika FC', 'Douro Qayiqchilari', 'Algarve Quyoshi']),
    ('nl', 'Niderlandiya', '🇳🇱', 5, ['Shimol Bo‘roni', 'Kanal Yulduzi', 'Lola Bog‘i FC', 'Tegirmon FC']),
    ('fr', 'Fransiya', '🇫🇷', 6, ['Sena Qirollari', 'Provans Lochinlari', 'Bretan Dengizchilari', 'Alp Burgutlari']),
    ('it', 'Italiya', '🇮🇹', 7, ['Rim Gladiatorlari', 'Toskana Arslonlari', 'Vezuviy FC', 'Laguna Ritsarlari']),
    ('de', 'Germaniya', '🇩🇪', 8, ['Reyn Burgutlari', 'Qora O‘rmon FC', 'Ruhr Konchilari', 'Elba Ritsarlari']),
    ('es', 'Ispaniya', '🇪🇸', 9, ['Qizil Qal’a FC', 'Janub Buqalari', 'Oltin Qirg‘oq', 'Tog‘ Ritsarlari']),
    ('en', 'Angliya', '🇬🇧', 10, ['Temza Qirollari', 'Shimol Sherlari', 'Port Dengizchilari', 'Ko‘mir Konchilari']),
]
CLUBS = {}
for _lg, _ln, _fl, _t, _cs in LEAGUES:
    for _i, _c in enumerate(_cs):
        CLUBS[f'{_lg}{_i}'] = {'id': f'{_lg}{_i}', 'name': _c, 'lg': _lg, 'league': _ln, 'flag': _fl, 'tier': _t,
                               'lvl': 54 + _t * 3 + (4, 1, -1, -4)[_i]}

FIRST = ['Aziz', 'Bobur', 'Doniyor', 'Elyor', 'Farhod', 'G‘ayrat', 'Husan', 'Ilhom', 'Jahongir', 'Kamron', 'Lochin', 'Mirjalol',
         'Nodir', 'Ravshan', 'Sherzod', 'Temur', 'Umid', 'Xurshid', 'Yusuf', 'Zafar', 'Javlon', 'Behruz', 'Sanjar', 'Asilbek',
         'Diyorbek', 'Islom', 'Muhammadali', 'Sardorbek', 'Abdulaziz', 'Ulug‘bek', 'Shahzod', 'Otabek', 'Firdavs', 'Akmal']
LAST = ['Karimov', 'Toshev', 'Rahimov', 'Qodirov', 'Ergashev', 'Yo‘ldoshev', 'Nazarov', 'Sobirov', 'Ismoilov', 'Xolmatov',
        'Mamatqulov', 'Rustamov', 'Jo‘rayev', 'Saidov', 'Abdullayev', 'Normatov', 'Haydarov', 'To‘xtayev', 'Ortiqov', 'Valiyev']
POS = ['GK', 'CB', 'CB', 'LB', 'RB', 'CDM', 'CM', 'CM', 'CAM', 'LW', 'RW', 'ST', 'ST']
ATT = {'ST': .35, 'LW': .22, 'RW': .22, 'CAM': .18, 'CM': .08, 'CDM': .04}
BRANDS = ['Shamol Sport', 'Lochin Krossovka', 'Bahor Sharbat', 'Nur Telekom', 'Tezkor Taksi', 'Oltin Vaqt Soatlari',
          'Samo Avia', 'Ipak Bank', 'Quvvat Energetik', 'Kosmo O‘yinlar']
RIVALS = ['Qora Mushuk Agentligi', 'Oltin Qo‘l Menejment', 'Shark Sport Group', 'Tulki & Hamkorlar']

STAFF = {  # key: (title, icon, what, prices per level from 1->2 ...)
    'office': ('Ofis', '🏢', 'mijozlar uchun joy', [60_000, 250_000, 1_000_000, 4_000_000]),
    'scout': ('Skaut', '🔎', 'kuchliroq iqtidorlar', [40_000, 180_000, 700_000, 3_000_000]),
    'coach': ('Murabbiy', '🏋️', 'futbolchilar tezroq o‘sadi', [50_000, 200_000, 800_000, 3_000_000]),
    'cm': ('Tijorat menejeri', '🤝', 'ko‘proq va kattaroq homiylar', [45_000, 190_000, 750_000, 3_000_000]),
    'academy': ('Akademiya', '🎓', 'har mavsum bepul iqtidor', [300_000, 1_500_000, 6_000_000]),
}
SLOTS = [3, 5, 8, 12, 16]
RENT = [150, 1200, 4000, 12000, 30000]
LUX = [  # id, icon, title, price
    ('watch', '⌚', 'Shveytsariya soati', 25_000), ('car', '🏎', 'Sport mashina', 250_000),
    ('flat', '🏙', 'Toshkentda penthaus', 1_200_000), ('yacht', '🛥', 'Yaxta', 8_000_000),
    ('villa', '🏝', 'Dengiz bo‘yida villa', 15_000_000), ('jet', '🛩', 'Shaxsiy samolyot', 35_000_000),
]
MILESTONES = [(250_000, 20), (1_000_000, 40), (5_000_000, 80), (20_000_000, 150), (RETIRE_AT, 400)]
TITLES = [(0, 'Yangi agent'), (10, 'Mahalliy agent'), (20, 'Shahar agenti'), (35, 'Milliy agent'), (50, 'Mashhur agent'),
          (65, 'Xalqaro agent'), (80, 'Super agent'), (92, 'Afsonaviy agent')]

kv_get = kv_set = None   # injected
R = random.SystemRandom()


# ------------------------------------------------------------------ formulas
def fair(ovr):
    return int(1500 * 1.12 ** (ovr - 50))


def value(p):
    f = 1.3 if p['age'] <= 20 else 1.15 if p['age'] <= 23 else 1.0 if p['age'] <= 28 else 0.7 if p['age'] <= 31 else 0.4
    return int(50_000 * 1.16 ** (p['ovr'] - 50) * f * (1 + max(0, p['pot'] - p['ovr']) / 40))


def stars(pot):
    return max(1, min(5, round((pot - 60) / 7)))


def access(rep):
    """highest league tier that takes this agent seriously"""
    return int(max(1, min(10, 1 + rep // 9)))


def title(rep):
    return [t for r, t in TITLES if rep >= r][-1]


def W(s):
    return s['season'] * SEASON_WEEKS + s['wk']


def club_of(p):
    return CLUBS.get(p.get('club') or '')


def new_player(lo, hi, age=None, pot_bonus=0):
    ovr = R.randint(lo, hi)
    age = age or R.randint(16, 20)
    pot = min(95, ovr + R.randint(4, 16) + pot_bonus + max(0, 20 - age) * 2)
    return {'id': os.urandom(3).hex(), 'name': f'{R.choice(FIRST)} {R.choice(LAST)}', 'pos': R.choice(POS), 'age': age,
            'ovr': ovr, 'pot': pot, 'club': None, 'sal': 0, 'left': 0, 'happy': 70, 'form': 0.0, 'goals': 0, 'apps': 0,
            'want': None, 'sp': None}


def place_at_club(p, tier_max=1):
    """put a fresh prospect at a fitting (low) club with a starter wage"""
    cs = sorted([c for c in CLUBS.values() if c['tier'] <= tier_max], key=lambda c: abs(c['lvl'] - p['ovr'] - 4))
    c = cs[R.randint(0, min(2, len(cs) - 1))]
    p.update(club=c['id'], sal=int(fair(p['ovr']) * R.uniform(.8, 1.0)), left=SEASON_WEEKS * R.randint(1, 2))
    return p


def money(n):
    n = int(n)
    a = abs(n)
    s = f'{a / 1e6:.1f}M' if a >= 1e6 else f'{a / 1e3:.0f}K' if a >= 1e4 else f'{a / 1e3:.1f}K' if a >= 1e3 else str(a)
    return ('-' if n < 0 else '') + '$' + s.replace('.0M', 'M').replace('.0K', 'K')


# ------------------------------------------------------------------ state
def new_state(bonus=1):
    s = {'v': 2, 'cash': START_CASH * bonus, 'rep': 5, 'season': 1, 'wk': 1, 'day': '', 'wd': 0,
         'lv': {'office': 0, 'scout': 0, 'coach': 0, 'cm': 0, 'academy': 0}, 'lux': [], 'clients': [], 'scout': [],
         'rivals': [], 'inbox': [], 'log': [], 'ms': [], 'earned': 0, 'deals': 0, 'retired': 0, 'bribes': [],
         'pitches': 0, 'scout_at': 0, 'best': 0}
    first = place_at_club(new_player(54, 57, age=18, pot_bonus=6))
    s['clients'].append(first)
    note(s, '👋', f'Agentligingiz ochildi! Birinchi mijozingiz — {first["name"]} ({first["ovr"]}). Har hafta uning maoshidan 10% sizniki.')
    note(s, '💡', 'Maslahat: «Keyingi hafta» tugmasi vaqtni oldinga suradi. Mijozlaringizni kattaroq klublarga joylang — maosh qancha katta bo‘lsa, ulushingiz shuncha ko‘p.')
    refresh_scout(s)
    return s


def note(s, icon, t):
    s['log'].insert(0, {'i': icon, 't': t, 'w': f'{s["season"]}-mavsum, {s["wk"]}-hafta'})
    del s['log'][25:]


def load(uid, today_iso):
    s = kv_get(f'ag2:{uid}')
    if not s:
        s = new_state()
    if s.get('day') != today_iso:
        s['day'], s['wd'] = today_iso, 0
    return s


def save(uid, s):
    kv_set(f'ag2:{uid}', s)


def worth(s):
    return s['cash'] + sum(p for (i, _ic, _t, p) in LUX if i in s['lux'])


def slots(s):
    return SLOTS[s['lv']['office']]


def weekly_cost(s):
    return RENT[s['lv']['office']] + sum(350 * (s['lv'][k] ** 2) for k in ('scout', 'coach', 'cm', 'academy'))


# ------------------------------------------------------------------ scouting
def refresh_scout(s):
    sl = s['lv']['scout']
    n = 3 + sl
    s['scout'] = []
    for _ in range(n):
        p = new_player(49 + sl * 2, 57 + sl * 3, pot_bonus=sl * 2)
        place_at_club(p, tier_max=1 + sl // 2)
        p['cost'] = max(1000, int(value(p) * 0.02))
        p['req'] = max(0, (p['pot'] - 78) * 2)
        s['scout'].append(p)
    s['rivals'] = []
    acc = access(s['rep'])
    for _ in range(2):
        p = new_player(62, 66 + acc * 2, age=R.randint(21, 29))
        cs = [c for c in CLUBS.values() if c['tier'] <= acc and abs(c['lvl'] - p['ovr']) <= 6] or list(CLUBS.values())[:4]
        c = R.choice(cs)
        p.update(club=c['id'], sal=int(fair(p['ovr']) * R.uniform(.7, .9)), left=SEASON_WEEKS * R.randint(1, 3), happy=30)
        p['cost'] = int(value(p) * 0.03)
        p['req'] = max(0, (p['ovr'] - 60) * 2)
        p['rival'] = R.choice(RIVALS)
        s['rivals'].append(p)
    s['scout_at'] = W(s)


# ------------------------------------------------------------------ offers
def mk_offer(s, p, club, renew=False, pitched=False):
    f = fair(p['ovr']) * (1 + (club['lvl'] - p['ovr']) / 60)
    sal = int(f * R.uniform(.82, 1.05) * (1.1 if pitched else 1))
    o = {'id': os.urandom(3).hex(), 'type': 'offer', 'cid': p['id'], 'club': club['id'], 'sal': sal, 'start': sal,
         'max': int(sal * R.uniform(1.08, 1.38) * (1 + s['rep'] / 400)), 'yrs': R.randint(2, 4) if p['age'] < 30 else R.randint(1, 2),
         'exp': W(s) + 2, 'round': 0, 'renew': renew,
         'fee': 0 if (renew or not p.get('club')) else int(value(p) * R.uniform(.85, 1.25))}
    o['afee'] = int(max(o['fee'] * 0.08, sal * 3))
    if not renew and R.random() < 0.15 and s['rep'] >= 8:
        o['bribe'] = int(sal * R.uniform(4, 8))
    return o


def mood(p, club, sal):
    """predicted happiness at this club for this wage (0..100)"""
    h = 55 + (sal / max(1, fair(p['ovr'])) - 1) * 70
    gap = club['lvl'] - p['ovr']
    h += min(gap, 5) * 3 - max(0, gap - 6) * 5        # bigger club good, bench bad
    cur = club_of(p)
    if cur and cur['id'] != club['id']:
        h += (club['lvl'] - cur['lvl']) * 1.5
    return int(max(0, min(100, h)))


def gen_offers(s, p):
    acc = access(s['rep'])
    cur = club_of(p)
    pending = [o for o in s['inbox'] if o.get('cid') == p['id'] and o['type'] == 'offer']
    if len(pending) >= 2:
        return
    chance = 0.13 + max(0, p['form'] - 6.3) * 0.12 + (0.25 if not cur else 0) + (0.15 if p.get('want') == 'club' else 0)
    if R.random() > chance:
        return
    cs = [c for c in CLUBS.values() if c['tier'] <= acc and p['ovr'] - 10 <= c['lvl'] <= p['ovr'] + 4 and (not cur or c['id'] != cur['id'])]
    if not cs:
        return
    cs.sort(key=lambda c: -c['lvl'])
    club = cs[min(len(cs) - 1, int(R.random() ** 2 * len(cs)))]
    o = mk_offer(s, p, club)
    s['inbox'].insert(0, o)
    note(s, '📨', f'{club["flag"]} {club["name"]} {p["name"]}ga qiziqmoqda!')


# ------------------------------------------------------------------ the week
def play_week(s):
    ev = []
    s['pitches'] = 0
    coach = s['lv']['coach']
    for p in list(s['clients']):
        c = club_of(p)
        # match
        if c and p['ovr'] >= c['lvl'] - 7:
            r = 6.2 + (p['ovr'] - c['lvl']) / 9 + R.gauss(0, .75)
            r = round(max(4.0, min(10.0, r)), 1)
            p['form'] = round(p['form'] * .5 + r * .5, 1) if p['form'] else r
            p['apps'] += 1
            if R.random() < ATT.get(p['pos'], .01) * (1 + (r - 6) / 3):
                p['goals'] += 1
            if r >= 8.8:
                ev.append(f'⭐ {p["name"]} haftaning eng yaxshi o‘yinchisi bo‘ldi ({r})')
                s['rep'] = min(100, s['rep'] + 0.1)
        else:
            p['form'] = round(max(0, p['form'] - .5), 1)
        # growth / decline
        if p['age'] <= 24 and p['ovr'] < p['pot'] and R.random() < 0.16 + coach * 0.05 + max(0, p['form'] - 6) * 0.04:
            p['ovr'] += 1
            if p['ovr'] % 5 == 0:
                ev.append(f'📈 {p["name"]} reytingi {p["ovr"]} ga yetdi')
        if p['age'] >= 31 and R.random() < 0.07 + (p['age'] - 31) * 0.03:
            p['ovr'] -= 1
        # happiness
        if c:
            t = 62 + (p['sal'] / max(1, fair(p['ovr'])) - 1) * 60 + (8 if p['form'] else -22) - max(0, p['ovr'] - 6 - c['lvl']) * 4
        else:
            t = p['happy'] - 10
        if p.get('sp'):
            t += 6
        p['happy'] = int(max(0, min(100, p['happy'] + (t - p['happy']) * .25)))
        # demands
        if p.get('want'):
            if W(s) > p['want_by']:
                s['clients'].remove(p)
                rv = R.choice(RIVALS)
                s['rep'] = max(0, s['rep'] - 3)
                ev.append(f'💔 {p["name"]} talabi bajarilmadi — u «{rv}»ga o‘tib ketdi')
                continue
        elif p['happy'] < 33 and c:
            p['want'] = 'money' if p['sal'] < fair(p['ovr']) * .9 else 'club'
            p['want_by'] = W(s) + 5
            ev.append(f'😠 {p["name"]}: ' + ('«Menga ko‘proq maosh kerak!»' if p['want'] == 'money' else '«Men kattaroq klubda o‘ynashni xohlayman!»') + ' — 5 hafta muhlat')
        elif p['happy'] < 45 and R.random() < 0.04:
            s['clients'].remove(p)
            rv = R.choice(RIVALS)
            ev.append(f'🦊 «{rv}» norozi {p["name"]}ni o‘ziga og‘dirib oldi!')
            continue
        # contract
        if c:
            p['left'] -= 1
            if p['left'] == 4 and not any(o.get('renew') and o['cid'] == p['id'] for o in s['inbox']):
                s['inbox'].insert(0, mk_offer(s, p, c, renew=True))
                ev.append(f'📝 {c["name"]} {p["name"]} bilan shartnomani uzaytirmoqchi')
            if p['left'] <= 0:
                ev.append(f'📭 {p["name"]}ning shartnomasi tugadi — endi u erkin agent')
                p.update(club=None, sal=0, form=0)
                if p.get('want') == 'money':
                    p['want'] = None
        # sponsor
        sp = p.get('sp')
        if sp:
            sp['left'] -= 1
            if sp['left'] <= 0:
                p['sp'] = None
                ev.append(f'🔚 {p["name"]}ning «{sp["brand"]}» homiylik shartnomasi tugadi')
        elif p['ovr'] >= 58 and not any(o['type'] == 'sponsor' and o['cid'] == p['id'] for o in s['inbox']) \
                and R.random() < 0.03 + 0.03 * s['lv']['cm'] + max(0, p['form'] - 7) * 0.03:
            wk = int(fair(p['ovr']) * R.uniform(.25, .6) * (1 + .25 * s['lv']['cm']))
            s['inbox'].insert(0, {'id': os.urandom(3).hex(), 'type': 'sponsor', 'cid': p['id'], 'brand': R.choice(BRANDS),
                                  'weekly': wk, 'weeks': SEASON_WEEKS, 'exp': W(s) + 3})
            ev.append(f'🤝 «{s["inbox"][0]["brand"]}» {p["name"]}ga homiylik taklif qildi')
        gen_offers(s, p)
    # money
    inc = sum(int(p['sal'] * COMM) for p in s['clients']) + sum(int(p['sp']['weekly'] * COMM) for p in s['clients'] if p.get('sp'))
    cost = weekly_cost(s)
    s['cash'] += inc - cost
    s['earned'] += inc
    s['last'] = {'inc': inc, 'cost': cost}
    # bribe scandals
    for b in list(s['bribes']):
        if W(s) >= b['at']:
            s['bribes'].remove(b)
            if b['caught']:
                s['rep'] = max(0, s['rep'] - 15)
                s['cash'] -= b['amt'] * 2
                ev.append(f'📰 JANJAL! Gazetalar {b["club"]} bilan yashirin kelishuvingizni fosh qildi. Obro‘ −15, jarima {money(b["amt"] * 2)}')
    # expire inbox
    s['inbox'] = [o for o in s['inbox'] if o['exp'] >= W(s)]
    if W(s) - s.get('scout_at', 0) >= 4:
        refresh_scout(s)
        ev.append('🔎 Skautlaringiz yangi hisobot tayyorladi')
    # advance clock
    s['wk'] += 1
    if s['wk'] > SEASON_WEEKS:
        ev += season_end(s)
    for e in reversed(ev):
        ic, _sp, t = e.partition(' ')
        note(s, ic, t)
    return ev


def season_end(s):
    ev = [f'🏁 {s["season"]}-mavsum yakunlandi!']
    for p in list(s['clients']):
        if p['apps'] >= 12 and p['goals'] >= 10:
            ev.append(f'🥇 {p["name"]} mavsumda {p["goals"]} gol urdi!')
            s['rep'] = min(100, s['rep'] + 1)
        p['age'] += 1
        p['goals'] = p['apps'] = 0
        if p['age'] >= 34 and R.random() < (p['age'] - 33) * 0.3:
            s['clients'].remove(p)
            ev.append(f'👋 {p["name"]} {p["age"]} yoshida futbolni tark etdi')
    happy = sum(1 for p in s['clients'] if p['happy'] >= 60)
    s['rep'] = min(100, s['rep'] + happy / 5)
    for _ in range(s['lv']['academy']):
        p = new_player(55, 60, age=16, pot_bonus=8)
        place_at_club(p)
        p['cost'], p['req'], p['acad'] = 0, 0, True
        s['scout'].insert(0, p)
        ev.append(f'🎓 Akademiyangizdan iqtidor chiqdi: {p["name"]} ({stars(p["pot"])}★)')
    s['season'] += 1
    s['wk'] = 1
    s['season_reward'] = True
    return ev


# ------------------------------------------------------------------ actions (return (state, result) )
def act_next(s):
    if s['wd'] >= WEEKS_PER_DAY:
        return {'error': f'Bugun {WEEKS_PER_DAY} hafta o‘ynaldi. Ertaga davom etamiz!'}
    s['wd'] += 1
    ev = play_week(s)
    return {'ok': True, 'events': ev}


def find(s, cid):
    return next((p for p in s['clients'] if p['id'] == cid), None)


def act_sign(s, pid):
    pool = s['scout'] + s['rivals']
    p = next((x for x in pool if x['id'] == pid), None)
    if not p:
        return {'error': 'Bu futbolchi endi mavjud emas'}
    if len(s['clients']) >= slots(s):
        return {'error': 'Ofisda joy yo‘q. Ofisni kengaytiring yoki kimnidir qo‘yib yuboring'}
    if s['rep'] < p['req']:
        return {'error': f'Bu futbolchi sizni hali tanimaydi: obro‘ {p["req"]} kerak (sizda {int(s["rep"])})'}
    if s['cash'] < p['cost']:
        return {'error': f'Pul yetmaydi: {money(p["cost"])} kerak'}
    s['cash'] -= p['cost']
    for k in ('cost', 'req', 'rival', 'acad'):
        p.pop(k, None)
    if p['happy'] < 55:
        p['happy'] = 55
    s['scout'] = [x for x in s['scout'] if x['id'] != pid]
    s['rivals'] = [x for x in s['rivals'] if x['id'] != pid]
    s['clients'].append(p)
    note(s, '✍️', f'{p["name"]} agentligingiz mijoziga aylandi')
    return {'ok': True, 'msg': f'✍️ {p["name"]} bilan agentlik shartnomasi imzolandi!'}


def act_rescout(s):
    fee = 3000 * (1 + s['lv']['scout'])
    if s['cash'] < fee:
        return {'error': f'Pul yetmaydi: {money(fee)} kerak'}
    s['cash'] -= fee
    refresh_scout(s)
    return {'ok': True, 'msg': '🔎 Skautlar yangi ro‘yxat tayyorladi'}


def act_pitch(s, cid, club_id):
    p, c = find(s, cid), CLUBS.get(club_id)
    if not p or not c:
        return {'error': 'Topilmadi'}
    if c['tier'] > access(s['rep']):
        return {'error': f'{c["league"]} klublari bilan gaplashish uchun obro‘ yetmaydi'}
    if s['pitches'] >= 3:
        return {'error': 'Bu hafta 3 ta qo‘ng‘iroq qildingiz. Keyingi haftani kuting'}
    if any(o['type'] == 'offer' and o['cid'] == cid and o['club'] == club_id for o in s['inbox']):
        return {'error': 'Bu klubning taklifi allaqachon xabarlaringizda'}
    s['pitches'] += 1
    gap = c['lvl'] - p['ovr']
    ch = 0.75 - max(0, gap) * 0.09 - max(0, -gap - 8) * 0.05 + (p['form'] - 6) * 0.08 + s['rep'] / 400
    if p['ovr'] < c['lvl'] - 8 or R.random() > ch:
        return {'ok': True, 'pitched': False, 'msg': R.choice([f'📞 {c["name"]}: «Rahmat, hozircha bizga kerak emas.»',
                                                                f'📞 {c["name"]} sport direktori telefonni ko‘tarmadi…',
                                                                f'📞 {c["name"]}: «{p["name"]}? Uni yaxshi bilmaymiz.»'])}
    o = mk_offer(s, p, c, pitched=True)
    s['inbox'].insert(0, o)
    return {'ok': True, 'pitched': True, 'oid': o['id'], 'msg': f'📞 {c["name"]} qiziqdi va taklif yubordi!'}


def act_release(s, cid):
    p = find(s, cid)
    if not p:
        return {'error': 'Topilmadi'}
    s['clients'].remove(p)
    s['inbox'] = [o for o in s['inbox'] if o.get('cid') != cid]
    return {'ok': True, 'msg': f'{p["name"]} bilan hamkorlik tugadi'}


SAY = {
    'yes': ['Kelishdik! Qo‘l berib ko‘rishamiz 🤝', 'Mayli, shartlaringizga roziman!', 'Bu futbolchi bizga juda kerak — imzolaymiz!'],
    'counter': ['Qimmat… Lekin mana yangi taklifimiz:', 'Hmm. Biroz ko‘taramiz, ammo boshqa ko‘tarmaymiz:', 'Prezident bilan gaplashdim. Taklifimiz:'],
    'walk': ['Yo‘q, bu juda qimmat. Boshqa futbolchi qidiramiz.', 'Muzokara tugadi. Xayr!', 'Bu narxga butun jamoani olsa bo‘ladi 😤'],
}


def act_offer(s, oid, act, pct=None):
    o = next((x for x in s['inbox'] if x['id'] == oid and x['type'] == 'offer'), None)
    if not o:
        return {'error': 'Bu taklif endi amal qilmaydi'}
    p, c = find(s, o['cid']), CLUBS[o['club']]
    if not p:
        s['inbox'].remove(o)
        return {'error': 'Futbolchi endi sizning mijozingiz emas'}
    if act == 'reject':
        s['inbox'].remove(o)
        return {'ok': True, 'result': 'reject'}
    if act == 'counter':
        if pct not in (10, 20, 35, 50):
            return {'error': 'Foizni tanlang'}
        ask = int(o['sal'] * (1 + pct / 100))
        if ask <= o['max']:
            o['sal'] = ask
            return sign_deal(s, o, p, c)
        walk = 0.3 + 0.2 * o['round'] + (ask / o['max'] - 1) * 1.2
        if o['round'] >= 2 or R.random() < walk:
            s['inbox'].remove(o)
            return {'ok': True, 'result': 'walk', 'say': R.choice(SAY['walk'])}
        o['round'] += 1
        o['sal'] = max(o['sal'] + 1, int(o['sal'] + (o['max'] - o['sal']) * R.uniform(.35, .85)))
        return {'ok': True, 'result': 'counter', 'say': R.choice(SAY['counter'])}
    if act == 'bribe':
        if not o.get('bribe'):
            return {'error': 'Bunday taklif yo‘q'}
        b = o['bribe']
        o['sal'] = int(o['sal'] * 0.9)
        s['cash'] += b
        caught = R.random() < 0.3
        s['bribes'].append({'amt': b, 'club': c['name'], 'at': W(s) + R.randint(2, 10), 'caught': caught})
        r = sign_deal(s, o, p, c, bribed=True)
        r['bribe'] = b
        return r
    if act == 'accept':
        return sign_deal(s, o, p, c)
    return {'error': 'Noma’lum harakat'}


def sign_deal(s, o, p, c, bribed=False):
    m = mood(p, c, o['sal']) - (15 if bribed else 0)
    if m < 30 and not bribed:
        return {'ok': True, 'result': 'player_no', 'say': f'{p["name"]}: «{c["name"]}? Bu shartlarga rozi emasman!»'}
    s['inbox'] = [x for x in s['inbox'] if x['id'] != o['id'] and not (x['type'] == 'offer' and x['cid'] == p['id'] and not o['renew'] and x.get('renew'))]
    old = club_of(p)
    p.update(club=c['id'], sal=o['sal'], left=o['yrs'] * SEASON_WEEKS, happy=max(m, 40))
    if p.get('want') == 'money' and o['sal'] >= fair(p['ovr']) * .9:
        p['want'] = None
    if p.get('want') == 'club' and (not old or c['lvl'] >= old['lvl'] + 3):
        p['want'] = None
    s['cash'] += o['afee']
    s['earned'] += o['afee']
    s['deals'] += 1
    if not o['renew']:
        s['rep'] = min(100, s['rep'] + 0.3 + c['tier'] * 0.2)
        p['form'] = 0
    if not bribed and o.get('bribe'):
        s['rep'] = min(100, s['rep'] + 1)
    up = int((o['sal'] / o['start'] - 1) * 100)
    note(s, '🤝', f'{p["name"]} → {c["flag"]} {c["name"]}: {money(o["sal"])}/hafta, {o["yrs"]} yil' + (f', transfer {money(o["fee"])}' if o['fee'] else ''))
    return {'ok': True, 'result': 'deal', 'say': R.choice(SAY['yes']), 'afee': o['afee'], 'weekly': int(o['sal'] * COMM), 'up': up}


def act_sponsor(s, oid, yes):
    o = next((x for x in s['inbox'] if x['id'] == oid and x['type'] == 'sponsor'), None)
    if not o:
        return {'error': 'Bu taklif endi amal qilmaydi'}
    s['inbox'].remove(o)
    p = find(s, o['cid'])
    if not yes or not p:
        return {'ok': True, 'msg': 'Homiylik rad etildi'}
    p['sp'] = {'brand': o['brand'], 'weekly': o['weekly'], 'left': o['weeks']}
    p['happy'] = min(100, p['happy'] + 10)
    note(s, '🤝', f'{p["name"]} × «{o["brand"]}»: {money(o["weekly"])}/hafta')
    return {'ok': True, 'msg': f'🤝 Homiylik imzolandi! Sizga har hafta +{money(o["weekly"] * COMM)}'}


def act_raise(s, cid):
    p = find(s, cid)
    if not p or not club_of(p):
        return {'error': 'Topilmadi'}
    if p.get('raised') == W(s):
        return {'error': 'Bu hafta allaqachon gaplashdingiz'}
    p['raised'] = W(s)
    c = club_of(p)
    f = fair(p['ovr'])
    if p['sal'] >= f * 1.05:
        return {'ok': True, 'msg': f'{c["name"]}: «U allaqachon yaxshi maosh oladi!»'}
    ch = 0.35 + s['rep'] / 200 + (p['form'] - 6) * 0.1
    if R.random() < ch:
        p['sal'] = int(max(p['sal'], f * R.uniform(.95, 1.12)))
        p['happy'] = min(100, p['happy'] + 15)
        if p.get('want') == 'money':
            p['want'] = None
        return {'ok': True, 'msg': f'💰 {c["name"]} rozi bo‘ldi! Yangi maosh: {money(p["sal"])}/hafta'}
    p['happy'] = max(0, p['happy'] - 5)
    return {'ok': True, 'msg': f'❌ {c["name"]} maoshni oshirishdan bosh tortdi'}


def act_upgrade(s, k):
    if k not in STAFF:
        return {'error': 'Topilmadi'}
    lv = s['lv'][k]
    prices = STAFF[k][3]
    if lv >= len(prices):
        return {'error': 'Eng yuqori daraja'}
    if s['cash'] < prices[lv]:
        return {'error': f'Pul yetmaydi: {money(prices[lv])} kerak'}
    s['cash'] -= prices[lv]
    s['lv'][k] += 1
    if k == 'scout':
        refresh_scout(s)
    return {'ok': True, 'msg': f'{STAFF[k][1]} {STAFF[k][0]}: {s["lv"][k] + 1}-daraja!'}


def act_buy(s, item):
    it = next((x for x in LUX if x[0] == item), None)
    if not it:
        return {'error': 'Topilmadi'}
    if item in s['lux']:
        return {'error': 'Bu sizda bor'}
    if s['cash'] < it[3]:
        return {'error': f'Pul yetmaydi: {money(it[3])} kerak'}
    s['cash'] -= it[3]
    s['lux'].append(item)
    s['rep'] = min(100, s['rep'] + 1)
    note(s, it[1], f'Siz {it[2]} sotib oldingiz!')
    return {'ok': True, 'msg': f'{it[1]} {it[2]} — endi sizniki!'}


def act_retire(s):
    if worth(s) < RETIRE_AT:
        return {'error': f'Nafaqaga chiqish uchun boylik {money(RETIRE_AT)} bo‘lishi kerak'}
    n = s['retired'] + 1
    ns = new_state(bonus=1 + n)
    ns['retired'] = n
    ns['ms'] = []
    ns['day'], ns['wd'] = s['day'], s['wd']
    return {'ok': True, 'new': ns, 'msg': f'🏖 Tabriklaymiz! Siz {n}-marta boy bo‘lib nafaqaga chiqdingiz. Yangi karyera {money(ns["cash"])} bilan boshlanadi.'}


def rewards(s):
    """bot-point rewards earned since last call: list of (points, reason)"""
    out = []
    w = worth(s)
    s['best'] = max(s.get('best', 0), w)
    for lim, pts in MILESTONES:
        key = f'{s["retired"]}:{lim}'
        if w >= lim and key not in s['ms']:
            s['ms'].append(key)
            out.append((pts, f'boylik {money(lim)} ga yetdi'))
    if s.pop('season_reward', False):
        out.append((10 + int(s['rep']) // 10, f'{s["season"] - 1}-mavsum yakuni'))
    return out


# ------------------------------------------------------------------ public view
def pub_player(s, p):
    c = club_of(p)
    d = {k: p.get(k) for k in ('id', 'name', 'pos', 'age', 'ovr', 'sal', 'left', 'happy', 'form', 'goals', 'apps', 'want', 'cost', 'req', 'rival', 'acad')}
    d['stars'] = stars(p['pot'])
    d['value'] = value(p)
    d['fair'] = fair(p['ovr'])
    d['club'] = {'id': c['id'], 'name': c['name'], 'flag': c['flag'], 'lvl': c['lvl'], 'league': c['league']} if c else None
    d['sp'] = p.get('sp')
    if p.get('want'):
        d['want_left'] = p['want_by'] - W(s)
    return d


def pub_inbox(s, o):
    p = find(s, o['cid'])
    if not p:
        return None
    d = dict(o)
    d.pop('max', None)
    d['left'] = o['exp'] - W(s)
    d['player'] = {'name': p['name'], 'ovr': p['ovr'], 'pos': p['pos'], 'sal': p['sal']}
    if o['type'] == 'offer':
        c = CLUBS[o['club']]
        d['clubd'] = {'name': c['name'], 'flag': c['flag'], 'lvl': c['lvl'], 'league': c['league']}
        d['mood'] = mood(p, c, o['sal'])
    return d


def view(s):
    acc = access(s['rep'])
    return {
        'cash': s['cash'], 'worth': worth(s), 'rep': int(s['rep']), 'title': title(s['rep']), 'season': s['season'], 'wk': s['wk'],
        'weeks': SEASON_WEEKS, 'wd': s['wd'], 'wmax': WEEKS_PER_DAY, 'slots': slots(s), 'cost': weekly_cost(s),
        'income': sum(int(p['sal'] * COMM) for p in s['clients']) + sum(int(p['sp']['weekly'] * COMM) for p in s['clients'] if p.get('sp')),
        'last': s.get('last'), 'earned': s['earned'], 'deals': s['deals'], 'retired': s['retired'], 'retire_at': RETIRE_AT,
        'clients': [pub_player(s, p) for p in s['clients']],
        'inbox': [x for x in (pub_inbox(s, o) for o in s['inbox']) if x],
        'scout': [pub_player(s, p) for p in s['scout']], 'rivals': [pub_player(s, p) for p in s['rivals']],
        'rescout': 3000 * (1 + s['lv']['scout']), 'pitches': 3 - s['pitches'],
        'log': s['log'][:15], 'access': acc,
        'leagues': [{'id': lg, 'name': n, 'flag': f, 'tier': t, 'open': t <= acc, 'need': (t - 1) * 9,
                     'clubs': [CLUBS[f'{lg}{i}'] for i in range(4)]} for lg, n, f, t, _c in LEAGUES],
        'staff': [{'k': k, 'name': v[0], 'icon': v[1], 'what': v[2], 'lv': s['lv'][k] + (0 if k == 'academy' else 1),
                   'price': v[3][s['lv'][k]] if s['lv'][k] < len(v[3]) else None} for k, v in STAFF.items()],
        'lux': [{'id': i, 'icon': ic, 'name': t, 'price': pr, 'own': i in s['lux']} for i, ic, t, pr in LUX],
        'pct': [10, 20, 35, 50],
    }
