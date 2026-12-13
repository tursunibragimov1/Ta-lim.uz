"""OWNER HOME (admin only): /admin, owner labels, owner:home callback."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import ContextTypes

from bot import config
from bot.keyboards import ADMIN_MENU, MAIN_MENU, OWNER_BACK_KEYBOARD, OWNER_LABELS
from bot.storage.db import count_active_today, count_users, log_action, recent_actions

WELCOME_TEXT = (
    "Assalomu alaykum! Ta-lim.uz ga xush kelibsiz. "
    "Pastdagi tugmalardan birini tanlang."
)


def is_admin(user_id) -> bool:
    return user_id in config.ADMIN_IDS


def _format_started_at(started_at) -> str:
    if started_at is None:
        return "yo'q"
    if isinstance(started_at, str):
        try:
            started_at = datetime.fromisoformat(started_at)
        except ValueError:
            return started_at
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    return started_at.astimezone(ZoneInfo("Europe/Berlin")).strftime("%d.%m %H:%M")


def _format_recent_actions() -> str:
    rows = recent_actions(5)
    if not rows:
        return "yo'q"
    lines = []
    for ts, _actor_id, action in rows:
        try:
            moment = datetime.fromisoformat(ts)
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            stamp = moment.astimezone(ZoneInfo("Europe/Berlin")).strftime("%H:%M")
        except (TypeError, ValueError):
            stamp = str(ts)[:5]
        lines.append(f"{stamp} {action}")
    return "\n".join(lines)


def owner_home_text(context: ContextTypes.DEFAULT_TYPE) -> str:
    started_at = context.bot_data.get("started_at") if context else None
    return (
        "OWNER HOME\n"
        "Holat: ishlayapti\n"
        f"Ishga tushgan: {_format_started_at(started_at)}\n"
        f"Bugun faol: {count_active_today()}\n"
        f"Jami foydalanuvchi: {count_users()}\n"
        "AI: sozlanmagan\n"
        "Ogohlantirish: yo'q\n"
        f"Oxirgi amallar: {_format_recent_actions()}"
    )


async def send_owner_home(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = owner_home_text(context)
    if update.callback_query:
        await update.callback_query.message.reply_text(text, reply_markup=ADMIN_MENU)
    elif update.message:
        await update.message.reply_text(text, reply_markup=ADMIN_MENU)


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or not is_admin(user.id):
        if update.message:
            await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)
        return
    log_action(user.id, "admin_open")
    await send_owner_home(update, context)


async def owner_label(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or not is_admin(user.id):
        return
    if not update.message or not update.message.text:
        return
    label = update.message.text
    if label not in OWNER_LABELS:
        return
    log_action(user.id, f"open:{label}")
    await update.message.reply_text(
        f"{label}\nBu bo'lim keyingi bosqichda qo'shiladi.",
        reply_markup=OWNER_BACK_KEYBOARD,
    )


async def normal_mode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or not is_admin(user.id):
        return
    if not update.message:
        return
    await update.message.reply_text(
        WELCOME_TEXT + "\nOwner ekraniga qaytish uchun /admin yozing.",
        reply_markup=MAIN_MENU,
    )


async def owner_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    user = update.effective_user
    if user is None or not is_admin(user.id):
        return
    if query.data != "owner:home":
        return
    await query.answer()
    await send_owner_home(update, context)


admin_handler = admin_command
owner_home_handler = admin_command
