"""Scheduled jobs: admin reminder every REMINDER_EVERY_DAYS days at REMINDER_HOUR,
plus a periodic check that sends due user reminders."""
import datetime
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import ContextTypes

from bot import config
from bot.alerts import send_admin_alert
from bot.storage.db import (
    delete_setting,
    due_reminders,
    error_burst_add,
    get_setting,
    mark_sent,
    set_setting,
)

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


async def _telegram_watch(context: ContextTypes.DEFAULT_TYPE) -> None:
    bot = context.bot
    try:
        await bot.get_me()
    except Exception:
        error_burst_add("tg")
        try:
            failures = int(get_setting("tg_fail_count", "0") or "0")
        except (TypeError, ValueError):
            failures = 0
        failures += 1
        set_setting("tg_fail_count", str(failures))
        if failures >= 3:
            await send_admin_alert(
                bot,
                "tg_down",
                "Ogohlantirish: Telegram bilan aloqa uzilgan. Hosting va Bad Gateway holatini tekshiring.",
            )
        return
    was_down = get_setting("alert_last:tg_down") is not None
    delete_setting("tg_fail_count")
    if was_down:
        delete_setting("alert_last:tg_down")
        await send_admin_alert(bot, "tg_up", "Telegram bilan aloqa tiklandi.")


def register_jobs(application) -> None:
    application.job_queue.run_repeating(
        _send_due_reminders,
        interval=60,
        first=10,
        name="user_reminders",
    )
    application.job_queue.run_repeating(
        _telegram_watch,
        interval=60,
        first=30,
        name="telegram_watch",
    )
    if not config.ADMIN_IDS:
        print("ADMIN_IDS bo'sh, eslatma o'chirilgan")
        return
    application.job_queue.run_daily(
        _send_reminder,
        time=datetime.time(hour=config.REMINDER_HOUR, tzinfo=ZoneInfo(config.REMINDER_TZ)),
        name="admin_reminder",
    )
