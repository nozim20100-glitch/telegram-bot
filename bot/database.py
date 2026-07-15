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
        conn.commit()

    # Eski bazaga yangi ustunlar qo'shish (migration)
    _migrate()


def _migrate() -> None:
    """Eski apks jadvaliga yangi ustunlar qo'shadi."""
    with get_connection() as conn:
        existing = {
            row[1]
            for row in conn.execute("PRAGMA table_info(apks)").fetchall()
        }
        if "category_id" not in existing:
            conn.execute("ALTER TABLE apks ADD COLUMN category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL")
        if "description" not in existing:
            conn.execute("ALTER TABLE apks ADD COLUMN description TEXT")
        if "video_file_id" not in existing:
            conn.execute("ALTER TABLE apks ADD COLUMN video_file_id TEXT")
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
