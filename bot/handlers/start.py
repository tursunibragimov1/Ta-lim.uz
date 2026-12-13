"""/start handler: normal welcome for everyone; blocked non-admins are stopped."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.handlers.admin import WELCOME_TEXT, is_admin
from bot.keyboards import MAIN_MENU
from bot.storage.db import is_blocked, log_action, touch_user


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is not None:
        touch_user(user.id, user.full_name, user.username)
        log_action(user.id, "start")
        if is_blocked(user.id) and not is_admin(user.id):
            if update.message:
                await update.message.reply_text("Sizning hisobingiz cheklangan.")
            return
    if update.message:
        await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)


start_handler = start
