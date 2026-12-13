# Gemini provider: Google Generative Language API (generateContent).
from bot import config

DEFAULT_MODEL = "gemini-2.0-flash"


class AIError(Exception):
    """Raised when the Gemini provider call fails."""


async def ask(system, user, model=None) -> str:
    """Send system+user text to Gemini and return the reply text.

    Raises AIError on any failure (missing key, HTTP error, bad response).
    The API key is sent only in the x-goog-api-key header, never in the URL.
    """
    if not config.GEMINI_API_KEY:
        raise AIError("GEMINI_API_KEY is not set")

    import httpx

    chosen = model or DEFAULT_MODEL
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{chosen}:generateContent"
    )
    headers = {
        "x-goog-api-key": config.GEMINI_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
    }
    try:
        async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        content = data["candidates"][0]["content"]["parts"][0]["text"]
    except AIError:
        raise
    except Exception as exc:
        raise AIError(type(exc).__name__) from exc

    if not isinstance(content, str) or not content:
        raise AIError("empty response")
    return content
