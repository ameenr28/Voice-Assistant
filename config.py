"""Central configuration and logging setup for the voice assistant."""

import logging
import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project (so relative paths work from anywhere)
BASE_DIR: Path = Path(__file__).resolve().parent

# Load environment variables from .env if the file exists
load_dotenv(BASE_DIR / ".env")


def _str_to_bool(value: str) -> bool:
    """Convert common string representations of booleans into a Python bool."""
    return value.strip().lower() in ("1", "true", "yes", "on")


# --- Assistant Settings ---
WAKE_WORD: str = os.getenv("WAKE_WORD", "assistant").strip().lower()
LANGUAGE: str = os.getenv("LANGUAGE", "en-US").strip()
VOICE_RATE: int = int(os.getenv("VOICE_RATE", "175"))
TEXT_MODE: bool = _str_to_bool(os.getenv("TEXT_MODE", "false"))
DEFAULT_CITY: str = os.getenv("DEFAULT_CITY", "London").strip()
CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "65"))

# --- Storage & Logging Paths ---
DB_PATH: Path = BASE_DIR / os.getenv("DB_PATH", "voice_assistant.db")
LOG_FILE: Path = BASE_DIR / os.getenv("LOG_FILE", "voice_assistant.log")

# --- Optional LLM Fallback Settings ---
# If LLM_API_KEY is empty, the LLM fallback is automatically disabled.
LLM_API_KEY: str = os.getenv("LLM_API_KEY", "").strip()
LLM_API_URL: str = os.getenv(
    "LLM_API_URL", "https://api.openai.com/v1/chat/completions"
).strip()
LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()


def setup_logging(log_file: Path = LOG_FILE) -> logging.Logger:
    """Configure file logging for errors and important events.

    Args:
        log_file: Path to the log file.

    Returns:
        Configured root logger for the assistant.
    """
    logger = logging.getLogger("voice_assistant")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger
