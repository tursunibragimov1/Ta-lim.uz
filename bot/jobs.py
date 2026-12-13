"""Scheduled jobs: admin reminder every REMINDER_EVERY_DAYS days at REMINDER_HOUR,
plus a periodic check that sends due user reminders."""
import datetime
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import ContextTypes

from bot import config
from bot.storage.db import due_reminders, mark_sent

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


async def _send_due_reminders(context: ContextTypes.DEFAULT_TYPE) -> None:
    now = datetime.datetime.now(datetime.timezone.utc)
    for row in due_reminders(now):
        try:
            await context.bot.send_message(
                chat_id=row["user_id"],
                text=f"Eslatma: {row['text']}",
            )
        except Exception:
            continue
        mark_sent(row["id"])


def register_jobs(application) -> None:
    application.job_queue.run_repeating(
        _send_due_reminders,
        interval=60,
        first=10,
        name="user_reminders",
    )
    if not config.ADMIN_IDS:
        print("ADMIN_IDS bo'sh, eslatma o'chirilgan")
        return
    application.job_queue.run_daily(
        _send_reminder,
        time=datetime.time(hour=config.REMINDER_HOUR, tzinfo=ZoneInfo(config.REMINDER_TZ)),
        name="admin_reminder",
    )
