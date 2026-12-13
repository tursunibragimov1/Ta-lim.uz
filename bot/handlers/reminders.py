"""User reminders: parse "DD.MM HH:MM matn", store in UTC, list and delete."""
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from bot import config
from bot.handlers.feedback import cancel as _feedback_cancel
from bot.keyboards import MAIN_MENU, SECTION_MENUS
from bot.storage.db import (
    add_reminder,
    count_active_reminders,
    delete_reminder,
    list_active_reminders,
)

USER_TZ = ZoneInfo(config.USER_TZ)
REMINDER_RE = re.compile(r"^(\d{2})\.(\d{2})\s+(\d{2}):(\d{2})(?:\s+(.*))?$", re.DOTALL)
FORMAT_ERROR = "Format: 25.12 21:00 matn"
PROMPT_TEXT = (
    "Sana, vaqt va matnni yozing. Masalan: 25.12 21:00 Hisobot topshirish. "
    "Bekor qilish: /cancel."
)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Clear awaiting_reminder too, then run the normal /cancel flow."""
    context.user_data.pop("awaiting_reminder", None)
    await _feedback_cancel(update, context)


def parse_reminder(text):
    """Parse "DD.MM HH:MM matn" in USER_TZ.

    Returns (due_at_utc, reminder_text) on success, or (None, error_text).
    Year is the current year in USER_TZ; a date already past rolls to next year.
    """
    if text is None:
        return None, FORMAT_ERROR
    match = REMINDER_RE.match(str(text).strip())
    if not match:
        return None, FORMAT_ERROR
    day, month, hour, minute = (int(match.group(i)) for i in range(1, 5))
    reminder_text = (match.group(5) or "").strip()
    if not reminder_text:
        return None, "Matn yozing."
    if len(reminder_text) > config.USER_REMINDER_TEXT_MAX:
        return None, "Matn juda uzun, qisqartirib yozing."
    now_local = datetime.now(USER_TZ)
    try:
        candidate = datetime(
            now_local.year, month, day, hour, minute, tzinfo=USER_TZ
        )
    except ValueError:
        return None, FORMAT_ERROR
    if candidate <= now_local:
        try:
            candidate = candidate.replace(year=candidate.year + 1)
        except ValueError:
            return None, FORMAT_ERROR
    if candidate <= now_local:
        return None, "Bu vaqt o'tib ketgan."
    return candidate.astimezone(timezone.utc), reminder_text


def format_due(due_at) -> str:
    """Format a stored ISO UTC due_at as "DD.MM HH:MM" in USER_TZ."""
    if isinstance(due_at, datetime):
        moment = due_at
    else:
        try:
            moment = datetime.fromisoformat(str(due_at))
        except ValueError:
            return str(due_at)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(USER_TZ).strftime("%d.%m %H:%M")


async def start_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["awaiting_reminder"] = True
    if update.message:
        await update.message.reply_text(
            PROMPT_TEXT, reply_markup=SECTION_MENUS["Reja va eslatma"]
        )


async def handle_awaiting_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Handle the next text while awaiting_reminder. Returns True if handled."""
    if not context.user_data.get("awaiting_reminder"):
        return False
    if not update.message or not update.message.text:
        if update.message:
            await update.message.reply_text("Hozircha faqat matn qabul qilinadi.")
        return True
    user = update.effective_user
    if user is None:
        return True
    due_at_utc, result = parse_reminder(update.message.text)
    if due_at_utc is None:
        await update.message.reply_text(result)
        return True
    if count_active_reminders(user.id) >= config.USER_REMINDERS_MAX:
        await update.message.reply_text(
            f"Eslatmalar limiti tugadi ({config.USER_REMINDERS_MAX} ta). "
            "Avval birini o'chiring."
        )
        return True
    add_reminder(user.id, due_at_utc, result)
    context.user_data.pop("awaiting_reminder", None)
    await update.message.reply_text(
        f"Eslatma qo'shildi: {format_due(due_at_utc)} {result}",
        reply_markup=SECTION_MENUS["Reja va eslatma"],
    )
    return True


def _list_text_and_keyboard(rows):
    lines = [f"{format_due(row['due_at'])} {row['text']}" for row in rows]
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("O'chirish", callback_data=f"rem:del:{row['id']}")]
            for row in rows
        ]
    )
    return "\n".join(lines), keyboard


async def show_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or not update.message:
        return
    rows = list_active_reminders(user.id)
    if not rows:
        await update.message.reply_text(
            "Faol eslatma yo'q.", reply_markup=SECTION_MENUS["Reja va eslatma"]
        )
        return
    text, keyboard = _list_text_and_keyboard(rows)
    await update.message.reply_text(text, reply_markup=keyboard)


async def reminder_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer()
    user = update.effective_user
    if user is None or not (query.data or "").startswith("rem:del:"):
        return
    try:
        reminder_id = int(query.data.split(":")[-1])
    except ValueError:
        return
    delete_reminder(user.id, reminder_id)
    if query.message is None:
        return
    rows = list_active_reminders(user.id)
    try:
        if not rows:
            await query.message.edit_text(
                "Faol eslatma yo'q.", reply_markup=InlineKeyboardMarkup([])
            )
            return
        text, keyboard = _list_text_and_keyboard(rows)
        await query.message.edit_text(text, reply_markup=keyboard)
    except Exception:
        return


__all__ = [
    "cancel",
    "parse_reminder",
    "format_due",
    "start_reminder",
    "handle_awaiting_reminder",
    "show_reminders",
    "reminder_callback",
    "MAIN_MENU",
]
