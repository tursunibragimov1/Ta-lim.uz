# OpenRouter provider: OpenAI-compatible chat completions API.
import os

from bot import config

DEFAULT_MODEL = "meta-llama/llama-3.3-70b-instruct"


class AIError(Exception):
    """Raised when the OpenRouter provider call fails."""


async def ask(system, user, model=None) -> str:
    """Send system+user messages to OpenRouter and return the reply text.

    Raises AIError on any failure (missing key, HTTP error, bad response).
    The API key is sent only in the Authorization header, never in the URL.
    """
    key = os.getenv("OPENROUTER_API_KEY", "")
    if not key:
        raise AIError("OPENROUTER_API_KEY is not set")

    import httpx

    url = "https://openrouter.ai/api/v1/chat/completions"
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
