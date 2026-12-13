# Groq provider: OpenAI-compatible chat completions API.
from bot import config

DEFAULT_MODEL = "llama-3.3-70b-versatile"


class AIError(Exception):
    """Raised when the Groq provider call fails."""


async def ask(system, user, model=None) -> str:
    """Send system+user messages to Groq and return the reply text.

    Raises AIError on any failure (missing key, HTTP error, bad response).
    The API key is sent only in the Authorization header, never in the URL.
    """
    if not config.GROQ_API_KEY:
        raise AIError("GROQ_API_KEY is not set")

    import httpx

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.GROQ_API_KEY}",
        "Accept": "application/json",
    }
    payload = {
        "model": model or DEFAULT_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": config.AI_MAX_OUTPUT_TOKENS,
    }
    try:
        async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        content = data["choices"][0]["message"]["content"]
    except AIError:
        raise
    except Exception as exc:
        raise AIError(type(exc).__name__) from exc

    if not isinstance(content, str) or not content:
        raise AIError("empty response")
    return content
