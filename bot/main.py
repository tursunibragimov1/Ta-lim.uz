"""Entry point: loads config, registers /start, /help and menu handlers, starts polling."""
import sys
from datetime import datetime, timezone

from telegram import BotCommand
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from bot import config
from bot.handlers.admin import admin_command, owner_callback
from bot.handlers.feedback import admin_reply
from bot.handlers.help import help as help_handler
from bot.handlers.menu import menu as menu_handler
from bot.handlers.menu import menu_callback
from bot.handlers.reminders import cancel as reminder_cancel
from bot.handlers.reminders import reminder_callback
from bot.handlers.start import start as start_handler
from bot.jobs import register_jobs, reminder_test
from bot.storage.db import init_db

print("Ta-lim.uz skeleton OK")


async def post_init(application) -> None:
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Botni boshlash"),
            BotCommand("help", "Yordam"),
        ]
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
