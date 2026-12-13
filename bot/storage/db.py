"""SQLite storage (stdlib sqlite3 only): users, audit log, settings."""
import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

from bot import config


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    folder = os.path.dirname(config.DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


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
        conn.execute(
            "CREATE TABLE IF NOT EXISTS reminders ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
            "due_at TEXT, text TEXT, sent INTEGER DEFAULT 0)"
        )
        for column in ("full_name TEXT", "username TEXT"):
            try:
                conn.execute(f"ALTER TABLE users ADD COLUMN {column}")
            except sqlite3.OperationalError:
                pass
        conn.commit()


def touch_user(user_id: int, full_name=None, username=None) -> None:
    now = _now_iso()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO users (user_id, first_seen, last_active, full_name, username) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET "
            "last_active = excluded.last_active, "
            "full_name = COALESCE(excluded.full_name, users.full_name), "
            "username = COALESCE(excluded.username, users.username)",
            (user_id, now, now, full_name, username),
        )
        conn.commit()


def _row_to_user(row) -> dict:
    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "username": row["username"],
        "first_seen": row["first_seen"],
        "last_active": row["last_active"],
    }


def get_user(user_id: int):
    with _connect() as conn:
        row = conn.execute(
            "SELECT user_id, full_name, username, first_seen, last_active "
            "FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return _row_to_user(row) if row else None


def find_user(query):
    if query is None:
        return None
    text = str(query).strip()
    if not text:
        return None
    with _connect() as conn:
        if text.isdigit():
            row = conn.execute(
                "SELECT user_id, full_name, username, first_seen, last_active "
                "FROM users WHERE user_id = ?",
                (int(text),),
            ).fetchone()
        elif text.startswith("@"):
            row = conn.execute(
                "SELECT user_id, full_name, username, first_seen, last_active "
                "FROM users WHERE lower(username) = lower(?)",
                (text[1:],),
            ).fetchone()
        else:
            return None
    return _row_to_user(row) if row else None


def list_recent_users(limit: int = 5) -> list:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT user_id, full_name, username, first_seen, last_active "
            "FROM users ORDER BY first_seen DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row_to_user(row) for row in rows]


def count_users() -> int:
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
    return int(row[0]) if row else 0


def count_active_today() -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM users WHERE date(last_active) = ?",
            (today,),
        ).fetchone()
    return int(row[0]) if row else 0


def count_new_today() -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM users WHERE date(first_seen) = ?",
            (today,),
        ).fetchone()
    return int(row[0]) if row else 0


count_users_today = count_new_today


def count_blocked() -> int:
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM settings WHERE key LIKE 'blocked:%' AND value = '1'"
        ).fetchone()
    return int(row[0]) if row else 0


def log_action(actor_id: int, text: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO audit_log (ts, actor_id, action) VALUES (?, ?, ?)",
            (_now_iso(), actor_id, text),
        )
        conn.commit()


def recent_actions(limit: int = 5) -> list:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT ts, actor_id, action FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [(row["ts"], row["actor_id"], row["action"]) for row in rows]


def get_setting(key: str, default=None):
    with _connect() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?",
            (key,),
        ).fetchone()
    return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
        conn.commit()


def delete_setting(key: str) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM settings WHERE key = ?", (key,))
        conn.commit()


def _int_setting(key: str, default: int) -> int:
    value = get_setting(key)
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def daily_limit_default() -> int:
    return _int_setting("daily_limit_default", config.USER_DAILY_LIMIT)


def ref_bonus() -> int:
    return _int_setting("ref_bonus", config.REFERRAL_BONUS_PER_INVITE)


def user_limit(user_id: int) -> int:
    return _int_setting(f"limit:{user_id}", daily_limit_default())


def user_bonus(user_id: int) -> int:
    return _int_setting(f"bonus:{user_id}", 0)


def user_refs(user_id: int) -> int:
    return _int_setting(f"refs:{user_id}", 0)


def is_blocked(user_id: int) -> bool:
    return get_setting(f"blocked:{user_id}") == "1"


def service_on(name: str) -> bool:
    return get_setting(f"svc:{name}", "on") != "off"


def _reminder_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "due_at": row["due_at"],
        "text": row["text"],
        "sent": row["sent"],
    }


def add_reminder(user_id: int, due_at_utc, text: str) -> int:
    if isinstance(due_at_utc, datetime):
        due_text = due_at_utc.isoformat()
    else:
        due_text = str(due_at_utc)
    with _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO reminders (user_id, due_at, text, sent) VALUES (?, ?, ?, 0)",
            (user_id, due_text, text),
        )
        conn.commit()
        return int(cursor.lastrowid)


def count_active_reminders(user_id: int) -> int:
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM reminders WHERE user_id = ? AND sent = 0",
            (user_id,),
        ).fetchone()
    return int(row[0]) if row else 0


def list_active_reminders(user_id: int) -> list:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, user_id, due_at, text, sent FROM reminders "
            "WHERE user_id = ? AND sent = 0 ORDER BY due_at",
            (user_id,),
        ).fetchall()
    return [_reminder_to_dict(row) for row in rows]


def delete_reminder(user_id: int, reminder_id: int) -> bool:
    with _connect() as conn:
        cursor = conn.execute(
            "DELETE FROM reminders WHERE id = ? AND user_id = ?",
            (reminder_id, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def due_reminders(now_utc) -> list:
    if isinstance(now_utc, datetime):
        now_text = now_utc.isoformat()
    else:
        now_text = str(now_utc)
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, user_id, due_at, text, sent FROM reminders "
            "WHERE sent = 0 AND due_at <= ? ORDER BY due_at",
            (now_text,),
        ).fetchall()
    return [_reminder_to_dict(row) for row in rows]


def mark_sent(reminder_id: int) -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE reminders SET sent = 1 WHERE id = ?",
            (reminder_id,),
        )
        conn.commit()


is_service_on = service_on
get_daily_limit_default = daily_limit_default
get_ref_bonus = ref_bonus
get_user_limit = user_limit
get_limit = user_limit
get_user_bonus = user_bonus
get_bonus = user_bonus
get_user_refs = user_refs
get_refs = user_refs


def _parse_iso(value):
    if value is None:
        return None
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def should_send_alert(key: str) -> bool:
    raw = get_setting(f"alert_last:{key}")
    if raw is None:
        return True
    last = _parse_iso(raw)
    if last is None:
        return True
    return datetime.now(timezone.utc) - last >= timedelta(minutes=config.ALERT_DEDUP_MINUTES)


def mark_alert_sent(key: str) -> None:
    set_setting(f"alert_last:{key}", _now_iso())


def _burst_times(kind: str) -> list:
    raw = get_setting(f"burst:{kind}")
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=config.ALERT_ERROR_BURST_WINDOW_MINUTES)
    times = []
    for item in data:
        moment = _parse_iso(item)
        if moment is not None and moment >= cutoff:
            times.append(moment)
    return times


def error_burst_add(kind: str) -> None:
    times = _burst_times(kind)
    times.append(datetime.now(timezone.utc))
    set_setting(f"burst:{kind}", json.dumps([t.isoformat() for t in times]))


def error_burst_count(kind: str) -> int:
    return len(_burst_times(kind))


def recent_alerts(limit: int = 10) -> list:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT key, value FROM settings WHERE key LIKE 'alert_last:%' "
            "ORDER BY value DESC LIMIT ?",
            (limit,),
        ).fetchall()
    result = []
    for row in rows:
        key = row["key"][len("alert_last:"):]
        result.append((key, row["value"]))
    return result
