# AI router: fallback order Gemini, then Groq, then NVIDIA.
import logging

from bot import config
from bot.ai.providers import gemini, groq, nvidia

logger = logging.getLogger(__name__)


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


async def ask(system, user) -> str:
    """Try each configured provider in order; raise AIUnavailable if none work.

    Only the provider name and the error class are logged, never keys or text.
    """
    for name, provider in _providers():
        try:
            return await provider.ask(system, user)
        except Exception as exc:
            logger.warning("AI provider %s failed: %s", name, type(exc).__name__)
    raise AIUnavailable("no AI provider available")
