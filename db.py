import sqlite3
import logging
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wiki_cache.db")

log = logging.getLogger(__name__)


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = _connect()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS page_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_page TEXT NOT NULL,
                target_page TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_page, target_page)
            );

            CREATE TABLE IF NOT EXISTS fetched_pages (
                page_name TEXT PRIMARY KEY,
                outgoing_fetched BOOLEAN DEFAULT 0,
                incoming_fetched BOOLEAN DEFAULT 0,
                last_fetched TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_source ON page_links(source_page);
            CREATE INDEX IF NOT EXISTS idx_target ON page_links(target_page);
        """)
        conn.commit()
    finally:
        conn.close()


def is_outgoing_fetched(page):
    try:
        conn = _connect()
        row = conn.execute(
            "SELECT outgoing_fetched FROM fetched_pages WHERE page_name = ?",
            (page,),
        ).fetchone()
        conn.close()
        return row is not None and row[0] == 1
    except sqlite3.Error as e:
        log.warning("DB error in is_outgoing_fetched: %s", e)
        return False


def is_incoming_fetched(page):
    try:
        conn = _connect()
        row = conn.execute(
            "SELECT incoming_fetched FROM fetched_pages WHERE page_name = ?",
            (page,),
        ).fetchone()
        conn.close()
        return row is not None and row[0] == 1
    except sqlite3.Error as e:
        log.warning("DB error in is_incoming_fetched: %s", e)
        return False


def get_cached_outgoing(page):
    try:
        conn = _connect()
        rows = conn.execute(
            "SELECT target_page FROM page_links WHERE source_page = ?",
            (page,),
        ).fetchall()
        conn.close()
        return [r[0] for r in rows]
    except sqlite3.Error as e:
        log.warning("DB error in get_cached_outgoing: %s", e)
        return None


def get_cached_incoming(page):
    try:
        conn = _connect()
        rows = conn.execute(
            "SELECT source_page FROM page_links WHERE target_page = ?",
            (page,),
        ).fetchall()
        conn.close()
        return [r[0] for r in rows]
    except sqlite3.Error as e:
        log.warning("DB error in get_cached_incoming: %s", e)
        return None


def store_outgoing(page, links):
    try:
        conn = _connect()
        conn.executemany(
            "INSERT OR IGNORE INTO page_links (source_page, target_page) VALUES (?, ?)",
            [(page, link) for link in links],
        )
        conn.execute("""
            INSERT INTO fetched_pages (page_name, outgoing_fetched, incoming_fetched)
            VALUES (?, 1, 0)
            ON CONFLICT(page_name) DO UPDATE SET
                outgoing_fetched = 1,
                last_fetched = CURRENT_TIMESTAMP
        """, (page,))
        conn.commit()
        conn.close()
    except sqlite3.Error as e:
        log.warning("DB error in store_outgoing: %s", e)


def store_incoming(page, links):
    try:
        conn = _connect()
        conn.executemany(
            "INSERT OR IGNORE INTO page_links (source_page, target_page) VALUES (?, ?)",
            [(link, page) for link in links],
        )
        conn.execute("""
            INSERT INTO fetched_pages (page_name, outgoing_fetched, incoming_fetched)
            VALUES (?, 0, 1)
            ON CONFLICT(page_name) DO UPDATE SET
                incoming_fetched = 1,
                last_fetched = CURRENT_TIMESTAMP
        """, (page,))
        conn.commit()
        conn.close()
    except sqlite3.Error as e:
        log.warning("DB error in store_incoming: %s", e)
