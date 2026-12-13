"""Handler for bottom-menu button texts and inline sub-menu callbacks."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.handlers.admin import is_admin, normal_mode, owner_label
from bot.handlers.feedback import forward_feedback, start_feedback
from bot.keyboards import MAIN_MENU, OWNER_LABELS, SUB_MENUS
from bot.storage.db import touch_user

QANDAY_ISHLAYDI_TEXT = (
    "Ta-lim.uz qanday ishlaydi:\n"
    "1. Pastdagi tugmalardan kerakli bo'limni tanlang.\n"
    "2. Savolingizni yozing yoki materialni yuboring.\n"
    "3. Javobni shu yerda oling.\n"
    "Savol yoki taklif uchun Profil > Adminga yozish tugmasini bosing."
)

PLACEHOLDER_TEXT = "Bu funksiya tez orada tayyor bo'ladi."


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is not None:
        touch_user(user.id)
    if context.user_data.get("awaiting_feedback"):
        await forward_feedback(update, context)
        return
    if not update.message or not update.message.text:
        return
    text = update.message.text
    if user is not None and is_admin(user.id):
        if text in OWNER_LABELS:
            await owner_label(update, context)
            return
        if text == "Oddiy rejim":
            await normal_mode(update, context)
            return
    if text in SUB_MENUS:
        submenu = SUB_MENUS[text]
        if submenu.inline_keyboard:
            await update.message.reply_text("Bo'limni tanlang:", reply_markup=submenu)
        else:
            await update.message.reply_text(PLACEHOLDER_TEXT, reply_markup=MAIN_MENU)
        return
    labels = [button.text for row in MAIN_MENU.keyboard for button in row]
    if text not in labels:
        return
    await update.message.reply_text(
        PLACEHOLDER_TEXT,
        reply_markup=MAIN_MENU,
    )


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    if query.data and query.data.startswith("owner:"):
        from bot.handlers.admin import owner_callback

        await owner_callback(update, context)
        return
    if query.data == "Adminga yozish":
        await start_feedback(update, context)
        return
    await query.answer()
    if query.data == "Qanday ishlaydi":
        await query.message.reply_text(QANDAY_ISHLAYDI_TEXT, reply_markup=MAIN_MENU)
    elif query.data == "Limit":
        await query.message.reply_text(
            "Kunlik limit: 10 ta so'rov. Taklif uchun bonuslar qo'shilishi mumkin.",
            reply_markup=MAIN_MENU,
        )
    else:
        await query.message.reply_text(
            PLACEHOLDER_TEXT,
            reply_markup=MAIN_MENU,
        )


menu_handler = menu
menu_command = menu
