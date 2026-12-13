"""User-to-admin feedback: collect a message, forward it to admins, /reply back."""
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import ContextTypes

from bot import config
from bot.keyboards import MAIN_MENU


async def start_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()
    context.user_data["awaiting_feedback"] = True
    if update.callback_query:
        await update.callback_query.message.reply_text(
            "Xabaringizni yozing. Xabaringiz adminga ismingiz va username'ingiz bilan yuboriladi. Bekor qilish uchun /cancel."
        )
    elif update.message:
        await update.message.reply_text(
            "Xabaringizni yozing. Xabaringiz adminga ismingiz va username'ingiz bilan yuboriladi. Bekor qilish uchun /cancel."
        )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("awaiting_feedback", None)
    context.user_data.pop("awaiting_lookup", None)
    context.user_data.pop("reply_to", None)
    if update.message:
        await update.message.reply_text("Bekor qilindi.", reply_markup=MAIN_MENU)


async def forward_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None:
        return
    text = message.text or ""
    if not text:
        await message.reply_text("Hozircha faqat matn qabul qilinadi.")
        return
    if len(text) > config.FEEDBACK_MAX_CHARS:
        await message.reply_text("Xabar juda uzun, qisqartirib yozing.")
        return

    user = update.effective_user
    user_id = user.id if user else 0
    now = datetime.now(timezone.utc)
    last_sent = context.bot_data.setdefault("feedback_last_sent", {})
    previous = last_sent.get(user_id)
    if previous is not None and (now - previous).total_seconds() < config.FEEDBACK_COOLDOWN_SECONDS:
        await message.reply_text("Iltimos, bir daqiqa kutib qayta yozing.")
        return

    full_name = user.full_name if user else ""
    username = user.username if user and user.username else "yo'q"
    admin_text = (
        "Yangi xabar\n"
        f"Kimdan: {full_name} (@{username})\n"
        f"ID: {user_id}\n"
        "\n"
        f"{text}\n"
        "\n"
        f"Javob: /reply {user_id} <matn>"
    )
    for admin_id in config.ADMIN_IDS:
        await context.bot.send_message(chat_id=admin_id, text=admin_text)

    last_sent[user_id] = now
    context.user_data.pop("awaiting_feedback", None)
    await message.reply_text("Xabaringiz yuborildi. Rahmat!", reply_markup=MAIN_MENU)


async def admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or user.id not in config.ADMIN_IDS:
        return
    if update.message is None:
        return
    args = context.args or []
    if len(args) < 2:
        await update.message.reply_text("Format: /reply <user_id> <matn>")
        return
    try:
        target_id = int(args[0])
    except (TypeError, ValueError):
        await update.message.reply_text("Format: /reply <user_id> <matn>")
        return
    text = " ".join(args[1:])
    if not text:
        await update.message.reply_text("Format: /reply <user_id> <matn>")
        return
    try:
        await context.bot.send_message(chat_id=target_id, text=f"Admin javobi:\n\n{text}")
    except Exception as exc:
        await update.message.reply_text(str(exc))
        return
    await update.message.reply_text("Yuborildi.")
