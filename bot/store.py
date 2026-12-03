"""Tiny storage: Postgres when DATABASE_URL is set, else a local SQLite file."""
import json
import os
import sqlite3
import threading

URL = os.environ.get('DATABASE_URL')
_lock = threading.Lock()

if URL:
    import psycopg2

    def _conn():
        return psycopg2.connect(URL)
    PH = '%s'
else:
    _path = os.environ.get('DB_PATH', os.path.join(os.path.dirname(__file__), 'bot.db'))

    def _conn():
        return sqlite3.connect(_path)
    PH = '?'

SCHEMA = [
    'CREATE TABLE IF NOT EXISTS bfc_users (id BIGINT PRIMARY KEY, name TEXT, username TEXT, joined TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_cards (id BIGINT PRIMARY KEY, name TEXT, pos TEXT, num INTEGER, made TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_kv (k TEXT PRIMARY KEY, v TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_votes (poll TEXT, uid BIGINT, opt INTEGER, PRIMARY KEY (poll, uid))',
    'CREATE TABLE IF NOT EXISTS bfc_refs (uid BIGINT PRIMARY KEY, ref_by BIGINT, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_points (uid BIGINT PRIMARY KEY, quiz INTEGER, pred INTEGER)',
    'CREATE TABLE IF NOT EXISTS bfc_quiz (uid BIGINT, day TEXT, ok INTEGER, PRIMARY KEY (uid, day))',
    'CREATE TABLE IF NOT EXISTS bfc_matches (id TEXT PRIMARY KEY, home TEXT, away TEXT, kickoff TEXT, result TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_preds (mid TEXT, uid BIGINT, h INTEGER, a INTEGER, pts INTEGER, PRIMARY KEY (mid, uid))',
    'CREATE TABLE IF NOT EXISTS bfc_casting (uid BIGINT PRIMARY KEY, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_team (uid BIGINT, member BIGINT, PRIMARY KEY (uid, member))',
    'CREATE TABLE IF NOT EXISTS bfc_coll (uid BIGINT, item TEXT, rarity TEXT, cnt INTEGER, PRIMARY KEY (uid, item))',
    'CREATE TABLE IF NOT EXISTS bfc_packs (uid BIGINT, day TEXT, item TEXT, PRIMARY KEY (uid, day))',
    'CREATE TABLE IF NOT EXISTS bfc_duels (id TEXT PRIMARY KEY, a BIGINT, b BIGINT, winner BIGINT, day TEXT, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_market (id TEXT PRIMARY KEY, seller BIGINT, item TEXT, rarity TEXT, price INTEGER, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_auctions (id TEXT PRIMARY KEY, item TEXT, rarity TEXT, start INTEGER, step INTEGER, ends TEXT, top_bid INTEGER, top_uid BIGINT, bids INTEGER, status TEXT, created TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_stocks (uid BIGINT, item TEXT, qty INTEGER, cost INTEGER, PRIMARY KEY (uid, item))',
    'CREATE TABLE IF NOT EXISTS bfc_tourn (day TEXT, uid BIGINT, PRIMARY KEY (day, uid))',
    'CREATE TABLE IF NOT EXISTS bfc_swaps (id TEXT PRIMARY KEY, a BIGINT, b BIGINT, ka TEXT, kb TEXT, status TEXT, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_pleague (id TEXT PRIMARY KEY, name TEXT, owner BIGINT, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_plm (lid TEXT, uid BIGINT, PRIMARY KEY (lid, uid))',
    'CREATE TABLE IF NOT EXISTS bfc_trades (id TEXT PRIMARY KEY, seller BIGINT, buyer BIGINT, item TEXT, rarity TEXT, price INTEGER, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_buys (id TEXT PRIMARY KEY, uid BIGINT, kind TEXT, item TEXT, price INTEGER, day TEXT, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_gifts (id TEXT PRIMARY KEY, src BIGINT, dst BIGINT, item TEXT, day TEXT, at TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_pens (id TEXT PRIMARY KEY, uid BIGINT, day TEXT, win INTEGER, stake INTEGER)',
    'CREATE TABLE IF NOT EXISTS bfc_clubs (id TEXT PRIMARY KEY, name TEXT, emoji TEXT, owner BIGINT, created TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_clubm (uid BIGINT PRIMARY KEY, club TEXT, joined TEXT)',
    'CREATE TABLE IF NOT EXISTS bfc_lotto (week TEXT, uid BIGINT, n INTEGER, PRIMARY KEY (week, uid))',
]


import re as _re


def q(sql, args=(), fetch=False):
    sql = _re.sub(r'\b(INTO|FROM|UPDATE)\s+(users|cards|kv|votes|refs|points|quiz|matches|preds|casting|team|coll|packs|duels|market|trades|auctions|stocks|tourn|buys|gifts|pens|clubs|clubm|lotto|swaps|pleague|plm)\b', r'\1 bfc_\2', sql)
    if PH == '%s':
        sql = sql.replace('%', '%%')  # literal % (e.g. LIKE 'card:%') must be escaped for psycopg2
    sql = sql.replace('?', PH)
    with _lock:
        c = _conn()
        try:
            cur = c.cursor()
            cur.execute(sql, args)
            rows = cur.fetchall() if fetch else None
            c.commit()
            return rows
        finally:
            c.close()


def init():
    for s in SCHEMA:
        q(s)


def upsert(table, keycols, row):
    cols = list(row)
    vals = [row[c] for c in cols]
    ph = ','.join(['?'] * len(cols))
    upd = ','.join(f'{c}=excluded.{c}' for c in cols if c not in keycols)
    q(f'INSERT INTO {table} ({",".join(cols)}) VALUES ({ph}) ON CONFLICT ({",".join(keycols)}) DO UPDATE SET {upd}', vals)


def kv_get(k, default=None):
    r = q('SELECT v FROM kv WHERE k=?', (k,), True)
    return json.loads(r[0][0]) if r else default


def kv_set(k, v):
    upsert('kv', ['k'], {'k': k, 'v': json.dumps(v, ensure_ascii=False)})


def add_points(uid, quiz=0, pred=0):
    q('INSERT INTO bfc_points (uid, quiz, pred) VALUES (?, ?, ?) ON CONFLICT (uid) DO UPDATE SET '
      'quiz = bfc_points.quiz + excluded.quiz, pred = bfc_points.pred + excluded.pred', (uid, quiz, pred))


def migrate_from(old_url):
    """One-off copy of all bfc_ tables from another Postgres (MIGRATE_FROM) into the current DB, only if current is empty."""
    if not URL or not old_url or old_url == URL:
        return 'skip'
    import psycopg2
    if q('SELECT COUNT(*) FROM users', (), True)[0][0] > 0:
        return 'target not empty'
    src = psycopg2.connect(old_url)
    total = 0
    try:
        cur = src.cursor()
        for t in ['users', 'cards', 'kv', 'votes', 'refs', 'points', 'quiz', 'matches', 'preds', 'casting', 'team']:
            try:
                cur.execute(f'SELECT * FROM bfc_{t}')
            except Exception:
                src.rollback()
                continue
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            for r in rows:
                q(f'INSERT INTO bfc_{t} ({",".join(cols)}) VALUES ({",".join(["?"] * len(cols))}) ON CONFLICT DO NOTHING', tuple(r))
            total += len(rows)
    finally:
        src.close()
    return f'copied {total} rows'
