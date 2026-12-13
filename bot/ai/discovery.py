# Model auto-discovery: list, rank and cache models per provider.
import json
import logging
import os
from datetime import datetime, timedelta, timezone

from bot import config
from bot.storage.db import get_setting, set_setting

logger = logging.getLogger(__name__)

PREFERENCE = [
    "405b",
    "120b",
    "70b",
    "pro",
    "large",
    "plus",
    "flash",
    "versatile",
    "instruct",
    "8b",
]

_EXCLUDE = ("embed", "rerank", "whisper", "tts", "image", "moderation", "guard")
_CACHE_TTL = timedelta(hours=24)

_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models",
    "groq": "https://api.groq.com/openai/v1/models",
    "nvidia": "https://integrate.api.nvidia.com/v1/models",
    "openrouter": "https://openrouter.ai/api/v1/models",
    "cohere": "https://api.cohere.com/v1/models",
}


def _api_key(provider) -> str:
    if provider == "gemini":
        return config.GEMINI_API_KEY
    if provider == "groq":
        return config.GROQ_API_KEY
    if provider == "nvidia":
        return config.NVIDIA_API_KEY
    if provider == "cohere":
        return os.getenv("COHERE_API_KEY", "")
    if provider == "openrouter":
        return os.getenv("OPENROUTER_API_KEY", "")
    return ""


def _headers(provider, key) -> dict:
    if provider == "gemini":
        return {"x-goog-api-key": key, "Accept": "application/json"}
    return {"Authorization": f"Bearer {key}", "Accept": "application/json"}


def _excluded(model_id: str) -> bool:
    lowered = model_id.lower()
    return any(marker in lowered for marker in _EXCLUDE)


def _extract(provider, data) -> list:
    models = []
    if provider == "gemini":
        for entry in data.get("models", []) or []:
            methods = entry.get("supportedGenerationMethods") or []
            if "generateContent" not in methods:
                continue
            name = entry.get("name") or ""
            if name.startswith("models/"):
                name = name[len("models/"):]
            if name:
                models.append(name)
    elif provider == "cohere":
        for entry in data.get("models", []) or []:
            name = entry.get("name") or entry.get("id") or ""
            if name:
                models.append(name)
    else:
        for entry in data.get("data", []) or []:
            model_id = entry.get("id") or ""
            if model_id:
                models.append(model_id)
    return models


async def list_models(provider) -> list:
    """Fetch the provider's chat model ids. Returns [] on any failure.

    The API key is sent only in a header, never in the URL or logs.
    Only the provider name and the error class are logged on failure.
    """
    url = _URLS.get(provider)
    key = _api_key(provider)
    if not url or not key:
        return []
    try:
        import httpx

        async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
            response = await client.get(url, headers=_headers(provider, key))
            response.raise_for_status()
            data = response.json()
        models = _extract(provider, data)
    except Exception as exc:
        logger.warning(
            "model discovery failed for %s: %s", provider, type(exc).__name__
        )
        return []
    return [model for model in models if not _excluded(model)]


def rank(models) -> list:
    """Sort strongest first. Earlier PREFERENCE keyword means stronger.

    Models matching no keyword go last, in their original order.
    """
    def sort_key(item):
        index, model = item
        lowered = model.lower()
        for position, keyword in enumerate(PREFERENCE):
            if keyword in lowered:
                return (position, index)
        return (len(PREFERENCE), index)

    return [model for _, model in sorted(enumerate(models), key=sort_key)]


def _parse_list(raw):
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, list):
        return None
    return [str(item) for item in data]


def _is_fresh(raw_at) -> bool:
    if not raw_at:
        return False
    try:
        moment = datetime.fromisoformat(str(raw_at))
    except ValueError:
        return False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - moment < _CACHE_TTL


async def get_ranked(provider) -> list:
    """Return ranked models, using the 24-hour settings cache when fresh."""
    cached = _parse_list(get_setting(f"models:{provider}"))
    if cached is not None and _is_fresh(get_setting(f"models_at:{provider}")):
        return cached
    fresh = rank(await list_models(provider))
    if fresh:
        set_setting(f"models:{provider}", json.dumps(fresh))
        set_setting(
            f"models_at:{provider}",
            datetime.now(timezone.utc).isoformat(),
        )
        return fresh
    return cached or []


def remove_model(provider, model) -> None:
    """Remove one model from the cached list and save the cache."""
    models = _parse_list(get_setting(f"models:{provider}")) or []
    if model not in models:
        return
    models = [item for item in models if item != model]
    set_setting(f"models:{provider}", json.dumps(models))
    set_setting(
        f"models_at:{provider}",
        datetime.now(timezone.utc).isoformat(),
    )
