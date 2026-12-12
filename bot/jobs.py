"""Scheduled jobs: admin reminder every REMINDER_EVERY_DAYS days at REMINDER_HOUR."""
import datetime
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import ContextTypes

from bot import config

REMINDER_TEXT = "Bot-Hosting: bepul tarifni yangilang. Muddat 4 kunda tugaydi."


async def send_reminder(bot) -> None:
    for admin_id in config.ADMIN_IDS:
        await bot.send_message(chat_id=admin_id, text=REMINDER_TEXT)


async def _send_reminder(context: ContextTypes.DEFAULT_TYPE) -> None:
    if datetime.date.today().toordinal() % 2 != 0:
        return
    await send_reminder(context.bot)


async def reminder_test(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id not in config.ADMIN_IDS:
        return
    await send_reminder(context.bot)
    await update.message.reply_text("Eslatma yuborildi.")


def register_jobs(application) -> None:
    if not config.ADMIN_IDS:
        print("ADMIN_IDS bo'sh, eslatma o'chirilgan")
        return
    application.job_queue.run_daily(
        _send_reminder,
        time=datetime.time(hour=config.REMINDER_HOUR, tzinfo=ZoneInfo(config.REMINDER_TZ)),
        name="admin_reminder",
    )
