import sqlite3
from config import DB_PATH


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drive_file_id TEXT UNIQUE NOT NULL,
            filename TEXT NOT NULL,
            status TEXT DEFAULT 'queued',
            instagram_id TEXT,
            tiktok_id TEXT,
            caption TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            posted_at TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def add_file(drive_file_id: str, filename: str):
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO posts (drive_file_id, filename) VALUES (?, ?)",
            (drive_file_id, filename)
        )
        conn.commit()
    finally:
        conn.close()


def is_file_known(drive_file_id: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            "SELECT 1 FROM posts WHERE drive_file_id = ?", (drive_file_id,)
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def get_next_queued():
    conn = sqlite3.connect(DB_PATH)
    try:
        return conn.execute(
            "SELECT id, drive_file_id, filename FROM posts WHERE status = 'queued' ORDER BY created_at LIMIT 1"
        ).fetchone()
    finally:
        conn.close()


def mark_posted(post_id: int, instagram_id: str, tiktok_id: str, caption: str):
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """UPDATE posts SET status='posted', instagram_id=?, tiktok_id=?,
               caption=?, posted_at=CURRENT_TIMESTAMP WHERE id=?""",
            (instagram_id, tiktok_id, caption, post_id)
        )
        conn.commit()
    finally:
        conn.close()


def mark_failed(post_id: int):
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("UPDATE posts SET status='failed' WHERE id=?", (post_id,))
        conn.commit()
    finally:
        conn.close()
