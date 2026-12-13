"""Critical admin alerts: deduplicated short Uzbek messages, no secrets or user text."""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from bot import config
from bot.storage.db import (
    error_burst_add,
    error_burst_count,
    mark_alert_sent,
    should_send_alert,
)

logger = logging.getLogger(__name__)

_bot = None


def set_bot(bot) -> None:
    global _bot
    _bot = bot


def get_bot():
    return _bot


def _alert_keyboard():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("Tushundim", callback_data="alert:ok")]]
    )


async def send_admin_alert(bot, key, text) -> None:
    """Send text to every admin unless deduped. Never includes secrets or user text."""
    if bot is None or not config.ADMIN_IDS:
        return
    if not should_send_alert(key):
        return
    keyboard = _alert_keyboard()
    sent_any = False
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(
                chat_id=admin_id, text=text, reply_markup=keyboard
            )
            sent_any = True
        except Exception as exc:
            logger.warning("alert send failed: %s", type(exc).__name__)
    if sent_any:
        mark_alert_sent(key)


async def alert_callback(update, context) -> None:
    query = update.callback_query
    if query is None:
        return
    try:
        await query.answer()
    except Exception:
        pass
    try:
        await query.delete_message()
    except Exception:
        pass


async def on_bot_error(update, context) -> None:
    error = getattr(context, "error", None)
    logger.warning("bot error: %s", type(error).__name__ if error else "unknown")
    try:
        error_burst_add("bot")
        if error_burst_count("bot") >= config.ALERT_ERROR_BURST_COUNT:
            await send_admin_alert(
                context.bot,
                "burst_bot",
                "Ogohlantirish: 10 daqiqada ko'p ichki xato bo'ldi. Tizim bo'limini tekshiring.",
            )
    except Exception as exc:
        logger.warning("alert burst check failed: %s", type(exc).__name__)
