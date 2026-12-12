"""Handler for bottom-menu button texts (placeholder reply)."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.handlers.feedback import forward_feedback, start_feedback
from bot.keyboards import MAIN_MENU, SUB_MENUS

QANDAY_ISHLAYDI_TEXT = (
    "Ta-lim.uz qanday ishlaydi:\n"
    "1. Pastdagi tugmalardan kerakli bo'limni tanlang.\n"
    "2. Savolingizni yozing yoki materialni yuboring.\n"
    "3. Javobni shu yerda oling.\n"
    "Savol yoki taklif uchun Profil > Adminga yozish tugmasini bosing."
)


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.user_data.get("awaiting_feedback"):
        await forward_feedback(update, context)
        return
    if not update.message or not update.message.text:
        return
    text = update.message.text
    if text == "Profil":
        await update.message.reply_text("Profil", reply_markup=SUB_MENUS["Profil"])
        return
    labels = [button.text for row in MAIN_MENU.keyboard for button in row]
    if text not in labels:
        return
    await update.message.reply_text(
        "Bu funksiya tez orada tayyor bo'ladi.",
        reply_markup=MAIN_MENU,
    )


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    if query.data == "Adminga yozish":
        await start_feedback(update, context)
        return
    await query.answer()
    if query.data == "Qanday ishlaydi":
        await query.message.reply_text(QANDAY_ISHLAYDI_TEXT, reply_markup=MAIN_MENU)
    elif query.data == "Kunlik limit":
        await query.message.reply_text(
            "Kunlik limit: 10 ta so'rov. Taklif uchun bonuslar qo'shilishi mumkin.",
            reply_markup=MAIN_MENU,
        )
    elif query.data == "Mening ma'lumotlarim":
        user = update.effective_user
        name = user.full_name if user else ""
        username = f"@{user.username}" if user and user.username else "yo'q"
        await query.message.reply_text(
            f"Ism: {name}\nUsername: {username}",
            reply_markup=MAIN_MENU,
        )
    else:
        await query.message.reply_text(
            "Bu funksiya tez orada tayyor bo'ladi.",
            reply_markup=MAIN_MENU,
        )


menu_handler = menu
menu_command = menu
