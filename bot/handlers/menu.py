"""Handler for bottom-menu button texts, section keyboards and callbacks."""
from telegram import Update
from telegram.ext import ContextTypes

from bot import config
from bot.handlers.admin import handle_lookup, is_admin
from bot.handlers.ai_chat import ai_chat_cancel, ai_chat_message, ai_chat_start
from bot.handlers.feedback import forward_feedback, start_feedback
from bot.handlers.reminders import handle_awaiting_reminder, show_reminders, start_reminder
from bot.keyboards import MAIN_MENU, SECTION_MENUS
from bot.storage.db import is_blocked, service_on, touch_user

QANDAY_ISHLAYDI_TEXT = (
    "Ta-lim.uz qanday ishlaydi:\n"
    "1. Pastdagi tugmalardan kerakli bo'limni tanlang.\n"
    "2. Savolingizni yozing yoki materialni yuboring.\n"
    "3. Javobni shu yerda oling.\n"
    "Savol yoki taklif uchun Profil > Adminga yozish tugmasini bosing."
)

PLACEHOLDER_TEXT = "Bu funksiya tez orada tayyor bo'ladi."
SERVICE_OFF_TEXT = "Bu xizmat vaqtincha o'chirilgan."
LIMIT_TEXT = "Kunlik limit: 10 ta so'rov. Taklif uchun bonuslar qo'shilishi mumkin."


def _all_reply_labels():
    labels = [button.text for row in MAIN_MENU.keyboard for button in row]
    for keyboard in SECTION_MENUS.values():
        for row in keyboard.keyboard:
            labels.extend(button.text for button in row)
    return labels


async def _send_reply_to(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Admin reply_to flow: send admin text to the stored user id."""
    target_id = context.user_data.get("reply_to")
    if target_id is None:
        return False
    user = update.effective_user
    if user is None or not is_admin(user.id):
        return False
    if not update.message or not update.message.text:
        return True
    text = update.message.text
    context.user_data.pop("reply_to", None)
    try:
        await context.bot.send_message(chat_id=target_id, text=f"Admin javobi:\n\n{text}")
    except Exception as exc:
        await update.message.reply_text(str(exc))
        return True
    await update.message.reply_text("Yuborildi.")
    return True


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is not None:
        touch_user(user.id, user.full_name, user.username)
        if is_blocked(user.id) and not is_admin(user.id):
            if update.message:
                await update.message.reply_text("Sizning hisobingiz cheklangan.")
            return
    if await _send_reply_to(update, context):
        return
    if await handle_lookup(update, context):
        return
    if context.user_data.get("awaiting_feedback"):
        await forward_feedback(update, context)
        return
    if await handle_awaiting_reminder(update, context):
        return
    if context.user_data.get("awaiting_ai"):
        if update.message and update.message.text == "/cancel":
            await ai_chat_cancel(update, context)
        else:
            await ai_chat_message(update, context)
        return
    if not update.message or not update.message.text:
        return
    text = update.message.text
    if text == "Orqaga":
        context.user_data.pop("section", None)
        await update.message.reply_text("Asosiy menyu", reply_markup=MAIN_MENU)
        return
    if text in SECTION_MENUS:
        context.user_data["section"] = text
        await update.message.reply_text(
            f"Bo'lim: {text}", reply_markup=SECTION_MENUS[text]
        )
        return
    if text == "AI Ustoz":
        await ai_chat_start(update, context)
        return
    if text == "Eslatma qo'yish":
        await start_reminder(update, context)
        return
    if text == "Eslatmalarim":
        await show_reminders(update, context)
        return
    if text == "Adminga yozish":
        await start_feedback(update, context)
        return
    if text == "Qanday ishlaydi":
        await update.message.reply_text(QANDAY_ISHLAYDI_TEXT, reply_markup=MAIN_MENU)
        return
    if text == "Limit":
        await update.message.reply_text(LIMIT_TEXT, reply_markup=MAIN_MENU)
        return
    if text not in _all_reply_labels():
        return
    if text in config.SERVICES and not service_on(text):
        await update.message.reply_text(SERVICE_OFF_TEXT, reply_markup=MAIN_MENU)
        return
    await update.message.reply_text(
        PLACEHOLDER_TEXT,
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
    if query.data in config.SERVICES and not service_on(query.data):
        await query.message.reply_text(SERVICE_OFF_TEXT, reply_markup=MAIN_MENU)
        return
    if query.data == "Qanday ishlaydi":
        await query.message.reply_text(QANDAY_ISHLAYDI_TEXT, reply_markup=MAIN_MENU)
    elif query.data == "Limit":
        await query.message.reply_text(LIMIT_TEXT, reply_markup=MAIN_MENU)
    else:
        await query.message.reply_text(
            PLACEHOLDER_TEXT,
            reply_markup=MAIN_MENU,
        )


menu_handler = menu
menu_command = menu
