"""Local Ollama Python SDK client wrapper for ZestRCM AI."""

import logging
from typing import Optional, Tuple

import ollama

from config import config

logger = logging.getLogger(__name__)


class OllamaConnectionError(RuntimeError):
    """Raised when the local Ollama service or configured model is unavailable."""


def get_client() -> ollama.Client:
    """Return an Ollama Client configured from environment settings."""
    return ollama.Client(host=config.ollama.host)


def check_ollama_health() -> Tuple[bool, str]:
    """Verify Ollama server is reachable and check if the configured model is pulled."""
    try:
        client = get_client()
        response = client.list()
        models = [m.model for m in response.models]
        target = config.ollama.model
        if any(m == target or m.startswith(f"{target}:") for m in models):
            return True, f"Ollama ready ({target})"
        if models:
            return False, f"Model '{target}' not pulled. Available: {', '.join(models)}"
        return False, f"No models pulled in Ollama. Run: ollama pull {target}"
    except Exception as exc:
        logger.warning("Ollama health check failed: %s", exc)
        return False, f"Ollama offline ({exc})"


def generate_chat_response(
    system_prompt: str,
    user_prompt: str,
    temperature: Optional[float] = None,
    model: Optional[str] = None,
) -> str:
    """Send a system + user prompt to the local Ollama model and return text."""
    chosen_model = model or config.ollama.model
    chosen_temp = config.ollama.temperature if temperature is None else temperature

    try:
        client = get_client()
        response = client.chat(
            model=chosen_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={"temperature": chosen_temp},
        )
        content = response.message.content or ""
        return content.strip()
    except Exception as exc:
        logger.error("Ollama inference failed for model '%s': %s", chosen_model, exc)
        raise OllamaConnectionError(
            f"Failed to get response from Ollama ({chosen_model}): {exc}"
        ) from exc
