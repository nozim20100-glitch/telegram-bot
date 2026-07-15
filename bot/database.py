import sqlite3
import os
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "apks.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL UNIQUE,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS apks (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL UNIQUE,
                file_id       TEXT NOT NULL,
                category_id   INTEGER REFERENCES categories(id) ON DELETE SET NULL,
                description   TEXT,
                video_file_id TEXT,
                added_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS videos (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                file_id     TEXT NOT NULL,
                description TEXT,
                added_at    DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                title         TEXT NOT NULL,
                content       TEXT,
                photo_file_id TEXT,
                added_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

    _migrate()


def _migrate() -> None:
    with get_connection() as conn:
        # apks migratsiyasi
        existing_apks = {
            row[1]
            for row in conn.execute("PRAGMA table_info(apks)").fetchall()
        }
        if "category_id" not in existing_apks:
            conn.execute("ALTER TABLE apks ADD COLUMN category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL")
        if "description" not in existing_apks:
            conn.execute("ALTER TABLE apks ADD COLUMN description TEXT")
        if "video_file_id" not in existing_apks:
            conn.execute("ALTER TABLE apks ADD COLUMN video_file_id TEXT")

        # videos migratsiyasi
        existing_videos = {
            row[1]
            for row in conn.execute("PRAGMA table_info(videos)").fetchall()
        }
        if "description" not in existing_videos:
            conn.execute("ALTER TABLE videos ADD COLUMN description TEXT")

        conn.commit()


# ─── Kategoriyalar ────────────────────────────────────────────────────────────

def add_category(name: str) -> bool:
    try:
        with get_connection() as conn:
            conn.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def get_all_categories() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, name FROM categories ORDER BY name"
        ).fetchall()


def get_category_by_id(cat_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, name FROM categories WHERE id = ?", (cat_id,)
        ).fetchone()


def delete_category(cat_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM categories WHERE id = ?", (cat_id,))
        conn.commit()


# ─── APKlar ───────────────────────────────────────────────────────────────────

def add_apk(name: str, file_id: str, category_id: Optional[int] = None,
            description: Optional[str] = None, video_file_id: Optional[str] = None) -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO apks (name, file_id, category_id, description, video_file_id)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(name) DO UPDATE SET
                   file_id       = excluded.file_id,
                   category_id   = excluded.category_id,
                   description   = excluded.description,
                   video_file_id = excluded.video_file_id""",
            (name, file_id, category_id, description, video_file_id),
        )
        conn.commit()


def get_all_apks() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT a.id, a.name, a.file_id, a.description, a.video_file_id,
                      a.category_id, c.name AS category_name
               FROM apks a
               LEFT JOIN categories c ON a.category_id = c.id
               ORDER BY a.added_at DESC"""
        ).fetchall()


def get_apks_by_category(category_id: int) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT a.id, a.name, a.file_id, a.description, a.video_file_id,
                      a.category_id, c.name AS category_name
               FROM apks a
               LEFT JOIN categories c ON a.category_id = c.id
               WHERE a.category_id = ?
               ORDER BY a.added_at DESC""",
            (category_id,),
        ).fetchall()


def get_apk_by_id(apk_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT a.id, a.name, a.file_id, a.description, a.video_file_id,
                      a.category_id, c.name AS category_name
               FROM apks a
               LEFT JOIN categories c ON a.category_id = c.id
               WHERE a.id = ?""",
            (apk_id,),
        ).fetchone()


def update_apk_field(apk_id: int, field: str, value) -> None:
    allowed = {"name", "file_id", "category_id", "description", "video_file_id"}
    if field not in allowed:
        raise ValueError(f"Noma'lum maydon: {field}")
    with get_connection() as conn:
        conn.execute(f"UPDATE apks SET {field} = ? WHERE id = ?", (value, apk_id))
        conn.commit()


def delete_apk(apk_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM apks WHERE id = ?", (apk_id,))
        conn.commit()


# ─── Videolar ─────────────────────────────────────────────────────────────────

def add_video(title: str, file_id: str, description: Optional[str] = None) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO videos (title, file_id, description) VALUES (?, ?, ?)",
            (title, file_id, description),
        )
        conn.commit()


def get_all_videos() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title, file_id, description FROM videos ORDER BY added_at DESC"
        ).fetchall()


def get_video_by_id(vid_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title, file_id, description FROM videos WHERE id = ?", (vid_id,)
        ).fetchone()


def update_video_field(vid_id: int, field: str, value) -> None:
    allowed = {"title", "file_id", "description"}
    if field not in allowed:
        raise ValueError(f"Noma'lum maydon: {field}")
    with get_connection() as conn:
        conn.execute(f"UPDATE videos SET {field} = ? WHERE id = ?", (value, vid_id))
        conn.commit()


def delete_video(vid_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM videos WHERE id = ?", (vid_id,))
        conn.commit()


# ─── Yozuvlar (Posts) ─────────────────────────────────────────────────────────

def add_post(title: str, content: Optional[str] = None,
             photo_file_id: Optional[str] = None) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO posts (title, content, photo_file_id) VALUES (?, ?, ?)",
            (title, content, photo_file_id),
        )
        conn.commit()


def get_all_posts() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title, content, photo_file_id FROM posts ORDER BY added_at DESC"
        ).fetchall()


def get_post_by_id(post_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title, content, photo_file_id FROM posts WHERE id = ?", (post_id,)
        ).fetchone()


def update_post_field(post_id: int, field: str, value) -> None:
    allowed = {"title", "content", "photo_file_id"}
    if field not in allowed:
        raise ValueError(f"Noma'lum maydon: {field}")
    with get_connection() as conn:
        conn.execute(f"UPDATE posts SET {field} = ? WHERE id = ?", (value, post_id))
        conn.commit()


def delete_post(post_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.commit()
