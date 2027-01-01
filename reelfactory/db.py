import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

STATUSES = ["idea", "research", "script", "script_checked", "scenes", "rendering", "voice",
            "sound", "editing", "qc", "done", "scheduled", "published"]
STATUS_LABELS = ["Idee gefunden", "Recherche läuft", "Drehbuch erstellt", "Drehbuch geprüft",
                 "Blender-Szenen", "Rendering", "Voiceover", "Sounddesign", "Videoschnitt",
                 "Qualitätskontrolle", "Fertig", "Geplant", "Veröffentlicht"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas(id INTEGER PRIMARY KEY, title TEXT NOT NULL, area TEXT, kind TEXT DEFAULT 'fiction',
  scores TEXT, priority INTEGER DEFAULT 0, state TEXT DEFAULT 'new', created TEXT);
CREATE TABLE IF NOT EXISTS reels(id INTEGER PRIMARY KEY, idea_id INTEGER, slug TEXT UNIQUE, title TEXT, topic TEXT,
  status TEXT DEFAULT 'idea', story TEXT, qc TEXT, score INTEGER, approved INTEGER DEFAULT 0,
  discarded INTEGER DEFAULT 0, duration REAL, render_seconds REAL DEFAULT 0, cost_chf REAL DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, kind TEXT, reel_id INTEGER, state TEXT DEFAULT 'queued',
  progress REAL DEFAULT 0, message TEXT, attempts INTEGER DEFAULT 0, created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS publications(id INTEGER PRIMARY KEY, reel_id INTEGER, platform TEXT, state TEXT,
  planned_at TEXT, published_at TEXT, remote_id TEXT, url TEXT, error TEXT, attempts INTEGER DEFAULT 0,
  UNIQUE(reel_id, platform));
CREATE TABLE IF NOT EXISTS metrics(id INTEGER PRIMARY KEY, reel_id INTEGER, platform TEXT, source TEXT,
  measured_at TEXT, views INTEGER, avg_watch_s REAL, watch_time_s REAL, retention REAL, likes INTEGER,
  comments INTEGER, shares INTEGER, saves INTEGER);
CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY, reel_id INTEGER, name TEXT, origin TEXT, license TEXT,
  terms TEXT, platforms TEXT, source TEXT, acquired TEXT, cleared INTEGER);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, at TEXT, level TEXT, reel_id INTEGER, message TEXT);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    config.DATA.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATA / "factory.db", timeout=30)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
        yield con
        con.commit()
    finally:
        con.close()


def q(sql, args=()):
    with connect() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def one(sql, args=()):
    rows = q(sql, args)
    return rows[0] if rows else None


def run(sql, args=()):
    with connect() as c:
        return c.execute(sql, args).lastrowid


def insert(table, **kw):
    cols = ",".join(kw)
    return run(f"INSERT INTO {table}({cols}) VALUES({','.join('?' * len(kw))})", tuple(kw.values()))


def update(table, row_id, **kw):
    run(f"UPDATE {table} SET {','.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), row_id))


def log(message, level="info", reel_id=None):
    insert("events", at=now(), level=level, reel_id=reel_id, message=str(message)[:2000])


def reel(reel_id):
    r = one("SELECT * FROM reels WHERE id=?", (reel_id,))
    if not r:
        raise KeyError(f"Reel {reel_id} gibt es nicht")
    r["story"] = json.loads(r["story"]) if r["story"] else None
    r["qc"] = json.loads(r["qc"]) if r["qc"] else None
    return r
