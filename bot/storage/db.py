"""SQLite storage (stdlib sqlite3 only): users, audit log, settings."""
import os
import sqlite3
from datetime import datetime, timezone

from bot import config


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    folder = os.path.dirname(config.DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    return sqlite3.connect(config.DB_PATH)


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "user_id INTEGER PRIMARY KEY, first_seen TEXT, last_active TEXT)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS audit_log ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor_id INTEGER, action TEXT)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS settings ("
            "key TEXT PRIMARY KEY, value TEXT)"
        )
        conn.commit()


def touch_user(user_id: int) -> None:
    now = _now_iso()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO users (user_id, first_seen, last_active) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET last_active = excluded.last_active",
            (user_id, now, now),
        )
        conn.commit()


def count_users() -> int:
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
    return int(row[0]) if row else 0


def count_active_today() -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM users WHERE date(last_active) = ?", (today,)
        ).fetchone()
    return int(row[0]) if row else 0


def log_action(actor_id: int, action: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO audit_log (ts, actor_id, action) VALUES (?, ?, ?)",
            (_now_iso(), actor_id, action),
        )
        conn.commit()


def recent_actions(limit: int = 5) -> list:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT ts, actor_id, action FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return rows


def get_setting(key: str, default=None):
    with _connect() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
    return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        conn.commit()
