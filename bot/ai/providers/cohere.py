# Cohere provider: Chat API v2.
import os

from bot import config

DEFAULT_MODEL = "command-a-03-2025"


class AIError(Exception):
    """Raised when the Cohere provider call fails."""


async def ask(system, user, model=None) -> str:
    """Send system+user messages to Cohere and return the reply text.

    Raises AIError on any failure (missing key, HTTP error, bad response).
    The API key is sent only in the Authorization header, never in the URL.
    """
    key = os.getenv("COHERE_API_KEY", "")
    if not key:
        raise AIError("COHERE_API_KEY is not set")

    import httpx

    url = "https://api.cohere.com/v2/chat"
    headers = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
    }
    payload = {
        "model": model or DEFAULT_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        content = data["message"]["content"][0]["text"]
    except AIError:
        raise
    except Exception as exc:
        raise AIError(type(exc).__name__) from exc

    if not isinstance(content, str) or not content:
        raise AIError("empty response")
    return content
