"""Entry point: loads config, registers /start, /help and menu handlers, starts polling."""
import sys
from datetime import datetime, timedelta, timezone

from telegram import BotCommand
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from bot import alerts, config
from bot.ai import router as ai_router
from bot.handlers.admin import admin_command, owner_callback
from bot.handlers.feedback import admin_reply
from bot.handlers.help import help as help_handler
from bot.handlers.menu import menu as menu_handler
from bot.handlers.menu import menu_callback
from bot.handlers.reminders import cancel as reminder_cancel
from bot.handlers.reminders import reminder_callback
from bot.handlers.start import start as start_handler
from bot.jobs import register_jobs, reminder_test
from bot.storage.db import get_setting, init_db, set_setting

print("Ta-lim.uz skeleton OK")


async def post_init(application) -> None:
    alerts.set_bot(application.bot)
    ai_router.set_bot(application.bot)
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Botni boshlash"),
            BotCommand("help", "Yordam"),
        ]
    )
    now = datetime.now(timezone.utc)
    last_start_raw = get_setting("last_start")
    should_alert = True
    if last_start_raw:
        try:
            last_start = datetime.fromisoformat(str(last_start_raw))
            if last_start.tzinfo is None:
                last_start = last_start.replace(tzinfo=timezone.utc)
            if now - last_start < timedelta(minutes=config.ALERT_TG_FAIL_MINUTES):
                should_alert = False
        except ValueError:
            should_alert = True
    set_setting("last_start", now.isoformat())
    if should_alert:
        await alerts.send_admin_alert(
            application.bot,
            "restart",
            "Ogohlantirish: bot qayta ishga tushdi.",
        )


def main() -> None:
    if not config.BOT_TOKEN:
        print("BOT_TOKEN topilmadi")
        sys.exit(1)

    application = (
        ApplicationBuilder()
        .token(config.BOT_TOKEN)
        .post_init(post_init)
        .build()
    )
    application.add_handler(CommandHandler("admin", admin_command))
    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(CommandHandler("help", help_handler))
    application.add_handler(CommandHandler("cancel", reminder_cancel))
    application.add_handler(CommandHandler("reply", admin_reply))
    application.add_handler(CommandHandler("eslatma_test", reminder_test))
    application.add_error_handler(alerts.on_bot_error)
    application.add_handler(CallbackQueryHandler(alerts.alert_callback, pattern="^alert:"))
    application.add_handler(CallbackQueryHandler(owner_callback, pattern="^ow:"))
    application.add_handler(CallbackQueryHandler(reminder_callback, pattern="^rem:"))
    application.add_handler(CallbackQueryHandler(menu_callback))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler)
    )
    init_db()
    application.bot_data["started_at"] = datetime.now(timezone.utc)
    register_jobs(application)
    application.run_polling()


if __name__ == "__main__":
    main()
