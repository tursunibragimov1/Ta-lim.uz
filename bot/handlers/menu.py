"""Handler for bottom-menu button texts (placeholder reply)."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.keyboards import MAIN_MENU


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    labels = [button.text for row in MAIN_MENU.keyboard for button in row]
    if not update.message or update.message.text not in labels:
        return
    await update.message.reply_text(
        "Bu funksiya tez orada tayyor bo'ladi.",
        reply_markup=MAIN_MENU,
    )


menu_handler = menu
menu_command = menu
