import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "apks.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Ma'lumotlar bazasini yaratadi va jadvallarni sozlaydi."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS apks (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT NOT NULL UNIQUE,
                file_id TEXT NOT NULL,
                added_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def add_apk(name: str, file_id: str) -> None:
    """Yangi APK qo'shadi yoki mavjudini yangilaydi."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO apks (name, file_id) VALUES (?, ?)"
            " ON CONFLICT(name) DO UPDATE SET file_id = excluded.file_id",
            (name, file_id),
        )
        conn.commit()


def get_all_apks() -> list[sqlite3.Row]:
    """Barcha APKlar ro'yxatini qaytaradi."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, name, file_id FROM apks ORDER BY added_at DESC"
        ).fetchall()


def get_apk_by_id(apk_id: int) -> sqlite3.Row | None:
    """ID bo'yicha APK ni qaytaradi."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, name, file_id FROM apks WHERE id = ?", (apk_id,)
        ).fetchone()
