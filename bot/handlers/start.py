"""/start handler."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.keyboards import MAIN_MENU


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Assalomu alaykum! Ta-lim.uz ga xush kelibsiz. Pastdagi tugmalardan birini tanlang.",
        reply_markup=MAIN_MENU,
    )


start_handler = start
