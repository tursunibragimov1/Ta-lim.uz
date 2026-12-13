# AI router: fallback order Gemini, then Groq, then NVIDIA.
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bot import config
from bot.ai.providers import gemini, groq, nvidia
from bot.alerts import send_admin_alert

logger = logging.getLogger(__name__)

_bot = None


def set_bot(bot) -> None:
    global _bot
    _bot = bot


class AIUnavailable(Exception):
    """Raised when no AI provider is configured or all of them fail."""


def _providers():
    """Yield (name, module) for providers whose API key is set, in order."""
    if config.GEMINI_API_KEY:
        yield "gemini", gemini
    if config.GROQ_API_KEY:
        yield "groq", groq
    if config.NVIDIA_API_KEY:
        yield "nvidia", nvidia


def _is_auth_error(exc) -> bool:
    if getattr(exc, "kind", None) == "auth":
        return True
    for attr in ("status_code", "status", "code"):
        value = getattr(exc, attr, None)
        if value in (401, 403, "401", "403"):
            return True
    name = type(exc).__name__.lower()
    if "auth" in name or "unauthorized" in name or "permission" in name:
        return True
    text = str(exc).lower()
    return any(
        marker in text
        for marker in ("401", "403", "unauthorized", "invalid api key", "authentication")
    )


async def _notify(key, text) -> None:
    if _bot is None:
        return
    try:
        await send_admin_alert(_bot, key, text)
    except Exception as exc:
        logger.warning("AI alert failed: %s", type(exc).__name__)


async def ask(system, user) -> str:
    """Try each configured provider in order; raise AIUnavailable if none work.

    Only the provider name and the error class are logged, never keys or text.
    """
    attempted = False
    for name, provider in _providers():
        attempted = True
        try:
            return await provider.ask(system, user)
        except Exception as exc:
            logger.warning("AI provider %s failed: %s", name, type(exc).__name__)
            if _is_auth_error(exc):
                await _notify(
                    f"ai_auth_{name}",
                    f"Ogohlantirish: {name} kaliti noto'g'ri yoki bekor qilingan. "
                    "Environment'da yangilang.",
                )
    if attempted:
        retry_at = datetime.now(timezone.utc) + timedelta(
            minutes=config.ALERT_AI_ALL_DOWN_REPEAT_MINUTES
        )
        retry_text = retry_at.astimezone(ZoneInfo("Europe/Berlin")).strftime("%H:%M")
        await _notify(
            "ai_all_down",
            f"Ogohlantirish: barcha AI modellari band yoki kalit xato. "
            f"Qaytish vaqti: {retry_text}.",
        )
    raise AIUnavailable("no AI provider available")
