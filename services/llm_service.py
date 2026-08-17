"""
Thin wrapper around the Groq SDK — used directly (no LangChain) since the app
only needs simple chat completions. Swapping providers later still only means
editing this one file.

Also centralizes error handling so every caller gets a friendly message
instead of a raw SDK traceback when the API key is missing/invalid or a
request fails.
"""
from __future__ import annotations

from groq import Groq, APIError, AuthenticationError

from config import settings

_client: Groq | None = None


class LLMConfigError(RuntimeError):
    """Raised when the LLM cannot be used due to missing/invalid configuration."""


class LLMRequestError(RuntimeError):
    """Raised when a request to the LLM provider fails."""


def _get_client() -> Groq:
    global _client
    if _client is None:
        if not settings.groq_api_key:
            raise LLMConfigError(
                "GROQ_API_KEY is not set. Copy .env.example to .env and add your key "
                "(free key at https://console.groq.com/keys)."
            )
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def is_configured() -> bool:
    return bool(settings.groq_api_key)


def generate_reply(system_prompt: str, user_prompt: str, chat_history: list[dict] | None = None) -> str:
    """chat_history: list of {'role': 'user'|'assistant', 'content': str} in chronological order."""
    messages = [{"role": "system", "content": system_prompt}]
    for turn in (chat_history or []):
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": user_prompt})
    return _chat(messages)


def generate_simple(system_prompt: str, user_prompt: str) -> str:
    """One-shot generation with no history — used for follow-ups, summaries, extraction, etc."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    return _chat(messages)


def generate_json(system_prompt: str, user_prompt: str) -> str:
    """Same as generate_simple but requests a JSON-only response from the model."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    return _chat(messages, response_format={"type": "json_object"})


def _chat(messages: list[dict], response_format: dict | None = None) -> str:
    client = _get_client()
    kwargs = dict(model=settings.groq_model, messages=messages, temperature=0.4)
    if response_format:
        kwargs["response_format"] = response_format
    try:
        response = client.chat.completions.create(**kwargs)
    except AuthenticationError as e:
        raise LLMConfigError(
            "Groq rejected the API key — double check GROQ_API_KEY in your .env file."
        ) from e
    except APIError as e:
        raise LLMRequestError(f"The AI service returned an error: {e}") from e
    except Exception as e:  # network errors, timeouts, etc.
        raise LLMRequestError(f"Could not reach the AI service: {e}") from e

    return response.choices[0].message.content
