import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import BASE_DIR

DB_PATH = BASE_DIR / "data" / "canal_dark.db"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fingerprint TEXT UNIQUE NOT NULL,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT,
                url TEXT,
                score REAL DEFAULT 0.0,
                status TEXT DEFAULT 'new', -- new, selected, produced, skipped
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS productions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL,
                lang TEXT NOT NULL,
                slug TEXT NOT NULL,
                output_dir TEXT NOT NULL,
                long_video_path TEXT,
                thumbnail_path TEXT,
                shorts_json TEXT,
                status TEXT DEFAULT 'pending', -- pending, rendered, uploaded, failed
                created_at TEXT NOT NULL,
                FOREIGN KEY (topic_id) REFERENCES topics(id)
            );

            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                production_id INTEGER NOT NULL,
                video_type TEXT NOT NULL, -- long, short
                youtube_video_id TEXT,
                title TEXT NOT NULL,
                privacy_status TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (production_id) REFERENCES productions(id)
            );
            """
        )


def save_topic(
    fingerprint: str,
    source: str,
    title: str,
    summary: str,
    url: str,
    score: float = 0.0,
) -> Optional[int]:
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO topics (fingerprint, source, title, summary, url, score, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'new', ?)
                """,
                (fingerprint, source, title, summary, url, score, now),
            )
            return cur.lastrowid
        except sqlite3.IntegrityError:
            return None


def get_next_topic() -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT * FROM topics
            WHERE status = 'new'
            ORDER BY score DESC, id DESC
            LIMIT 1
            """
        ).fetchone()
        return dict(row) if row else None


def update_topic_status(topic_id: int, status: str) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE topics SET status = ? WHERE id = ?", (status, topic_id))


def create_production(topic_id: int, lang: str, slug: str, output_dir: str) -> int:
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO productions (topic_id, lang, slug, output_dir, status, created_at)
            VALUES (?, ?, ?, ?, 'pending', ?)
            """,
            (topic_id, lang, slug, output_dir, now),
        )
        return cur.lastrowid


def update_production(
    production_id: int,
    long_video_path: Optional[str] = None,
    thumbnail_path: Optional[str] = None,
    shorts_json: Optional[str] = None,
    status: Optional[str] = None,
) -> None:
    fields = []
    values = []
    if long_video_path is not None:
        fields.append("long_video_path = ?")
        values.append(long_video_path)
    if thumbnail_path is not None:
        fields.append("thumbnail_path = ?")
        values.append(thumbnail_path)
    if shorts_json is not None:
        fields.append("shorts_json = ?")
        values.append(shorts_json)
    if status is not None:
        fields.append("status = ?")
        values.append(status)
    if not fields:
        return
    values.append(production_id)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE productions SET {', '.join(fields)} WHERE id = ?",
            values,
        )


def log_upload(
    production_id: int,
    video_type: str,
    youtube_video_id: str,
    title: str,
    privacy_status: str,
) -> None:
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO uploads (production_id, video_type, youtube_video_id, title, privacy_status, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (production_id, video_type, youtube_video_id, title, privacy_status, now),
        )
