"""Optional LLM fallback module for open-ended questions.

This module is intentionally isolated so it can be enabled or disabled
simply by setting or clearing LLM_API_KEY in the .env file.
"""

import logging
from typing import Optional
import requests
from config import LLM_API_KEY, LLM_API_URL, LLM_MODEL

logger = logging.getLogger("voice_assistant")


def is_llm_enabled() -> bool:
    """Return True if an LLM API key is configured in the environment."""
    return bool(LLM_API_KEY)


def ask_llm(user_text: str) -> Optional[str]:
    """Send an open-ended question to an OpenAI-compatible chat API.

    Args:
        user_text: The user's unmatched question or request.

    Returns:
        A short text answer suitable for speaking aloud, or None if the
        feature is disabled or the request fails.
    """
    if not is_llm_enabled():
        return None

    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful voice assistant. Reply in 1 or 2 short sentences suitable for speaking aloud.",
            },
            {"role": "user", "content": user_text},
        ],
        "max_tokens": 120,
    }

    try:
        response = requests.post(
            LLM_API_URL, headers=headers, json=payload, timeout=10
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except requests.Timeout:
        logger.error("LLM API request timed out.")
        return "The answer service took too long to respond."
    except Exception as exc:
        logger.error("LLM API error: %s", exc)
        return None
