# AI Ustoz: text questions via the AI router.
from bot.ai import router

try:
    from bot.ai.prompts import STUDENT_SYSTEM
except ImportError:
    STUDENT_SYSTEM = (
        "Siz Ta-lim.uz botining o'zbekcha yordamchisisiz. Talabaga sodda, qisqa "
        "tushuntiring. Tayyor ishni topshirish uchun yozmang, reja va tushuntirish "
        "bering. Javob ishonchsiz bo'lsa, buni ayting."
    )


async def ai_chat_start(update, context):
    context.user_data["awaiting_ai"] = True
    await update.message.reply_text("Savolingizni yozing. Chiqish: /cancel.")


async def ai_chat_message(update, context):
    if not context.user_data.get("awaiting_ai"):
        return
    text = update.message.text or ""
    if len(text) > 1000:
        await update.message.reply_text("Savol juda uzun, qisqartirib yozing.")
        return
    try:
        answer = await router.ask(STUDENT_SYSTEM, text)
    except router.AIUnavailable:
        await update.message.reply_text(
            "AI hozir javob bera olmadi, keyinroq urinib ko'ring."
        )
        return
    await update.message.reply_text(answer)


async def ai_chat_cancel(update, context):
    context.user_data["awaiting_ai"] = False
    await update.message.reply_text("Bekor qilindi.")
