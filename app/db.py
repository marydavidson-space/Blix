"""SQLite storage. All state lives in data/bot.db, one file."""

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    url TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    author TEXT NOT NULL DEFAULT '',
    tier TEXT NOT NULL DEFAULT 'aggregator',
    posted_at TEXT,
    links TEXT NOT NULL DEFAULT '',
    metrics TEXT NOT NULL DEFAULT '{}',
    fingerprint TEXT NOT NULL UNIQUE,
    project_key TEXT NOT NULL DEFAULT '',
    score INTEGER NOT NULL DEFAULT 0,
    reasons TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS seen_telegram (
    channel TEXT PRIMARY KEY,
    max_message_id INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS source_status (
    source TEXT PRIMARY KEY,
    last_ok TEXT,
    last_error TEXT,
    items INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def connect(db_path):
    """Open the database and create the tables if they are missing."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def insert_opportunity(conn, opp):
    """Insert one opportunity. Returns its id, or None if already seen."""
    import json
    try:
        cur = conn.execute(
            """INSERT INTO opportunities
               (source, source_id, url, canonical_url, title, body, author,
                tier, posted_at, links, metrics, fingerprint, project_key,
                score, reasons, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (opp.source, opp.source_id, opp.url, opp.canonical_url, opp.title,
             opp.body, opp.author, opp.tier,
             opp.posted_at.isoformat() if opp.posted_at else None,
             "\n".join(opp.links), json.dumps(opp.metrics), opp.fingerprint,
             opp.project_key, opp.score, "\n".join(opp.reasons), opp.status),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None  # fingerprint already exists: duplicate, skip it


def get_by_id(conn, opp_id):
    row = conn.execute("SELECT * FROM opportunities WHERE id = ?", (opp_id,)).fetchone()
    return dict(row) if row else None


def get_pending(conn, limit=20):
    rows = conn.execute(
        "SELECT * FROM opportunities WHERE status = 'queued' ORDER BY score DESC, id DESC LIMIT ?",
        (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_latest_published(conn, limit=5):
    rows = conn.execute(
        "SELECT * FROM opportunities WHERE status = 'published' ORDER BY id DESC LIMIT ?",
        (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_stats(conn):
    rows = conn.execute(
        "SELECT status, COUNT(*) AS n FROM opportunities GROUP BY status").fetchall()
    stats = {r["status"]: r["n"] for r in rows}
    total = conn.execute("SELECT COUNT(*) AS n FROM opportunities").fetchone()["n"]
    stats["total"] = total
    return stats


def update_status(conn, opp_id, status):
    conn.execute("UPDATE opportunities SET status = ? WHERE id = ?", (status, opp_id))
    conn.commit()


def update_score(conn, opp_id, score, reasons):
    conn.execute("UPDATE opportunities SET score = ?, reasons = ? WHERE id = ?",
                 (score, "\n".join(reasons), opp_id))
    conn.commit()


def get_seen_max(conn, channel):
    row = conn.execute("SELECT max_message_id FROM seen_telegram WHERE channel = ?",
                       (channel,)).fetchone()
    return row["max_message_id"] if row else 0


def set_seen_max(conn, channel, max_id):
    conn.execute(
        "INSERT INTO seen_telegram (channel, max_message_id) VALUES (?, ?) "
        "ON CONFLICT(channel) DO UPDATE SET max_message_id = excluded.max_message_id",
        (channel, max_id))
    conn.commit()


def record_source(conn, source, ok, items=0, error=""):
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO source_status (source, last_ok, last_error, items) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(source) DO UPDATE SET last_ok = excluded.last_ok, "
        "last_error = excluded.last_error, items = excluded.items",
        (source, now if ok else None, "" if ok else error, items))
    conn.commit()


def get_source_status(conn):
    rows = conn.execute("SELECT * FROM source_status ORDER BY source").fetchall()
    return [dict(r) for r in rows]


def get_setting(conn, key, default=""):
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn, key, value):
    conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                 (key, str(value)))
    conn.commit()


def get_mute_words(conn):
    raw = get_setting(conn, "mute_words", "")
    return [w.strip().lower() for w in raw.split(",") if w.strip()]


def add_mute_word(conn, word):
    words = get_mute_words(conn)
    word = word.strip().lower()
    if word and word not in words:
        words.append(word)
        set_setting(conn, "mute_words", ",".join(words))
    return words
