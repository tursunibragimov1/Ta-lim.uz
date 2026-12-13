"""/start handler: admins see OWNER HOME, others the normal welcome."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.handlers.admin import WELCOME_TEXT, is_admin, send_owner_home
from bot.keyboards import MAIN_MENU
from bot.storage.db import log_action, touch_user


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is not None:
        touch_user(user.id)
        log_action(user.id, "start")
    if user is not None and is_admin(user.id):
        log_action(user.id, "admin_open")
        await send_owner_home(update, context)
        return
    if update.message:
        await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)


start_handler = start
