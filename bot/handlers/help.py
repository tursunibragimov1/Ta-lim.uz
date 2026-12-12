"""/help handler."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.keyboards import MAIN_MENU


async def help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Pastdagi tugmalardan birini bosing yoki /start ni yozing.",
        reply_markup=MAIN_MENU,
    )


help_handler = help
help_command = help
