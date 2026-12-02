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
]


import re as _re


def q(sql, args=(), fetch=False):
    sql = _re.sub(r'\b(INTO|FROM|UPDATE)\s+(users|cards|kv|votes)\b', r'\1 bfc_\2', sql)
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
