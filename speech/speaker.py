"""Offline text-to-speech (TTS) wrapper using pyttsx3."""

import logging
import threading
import pyttsx3
from config import VOICE_RATE

logger = logging.getLogger("voice_assistant")


class Speaker:
    """Speaks text aloud using pyttsx3, with a safe print fallback.

    A threading lock is used because both the main loop and the background
    reminder thread may call speak() at the same time.
    """

    def __init__(self, rate: int = VOICE_RATE, enabled: bool = True) -> None:
        """Initialize the TTS engine if audio output is enabled.

        Args:
            rate: Speaking speed in words per minute.
            enabled: If False (for example in pure text mode), only print replies.
        """
        self._lock = threading.Lock()
        self._enabled = enabled
        self._engine = None

        if not self._enabled:
            return

        try:
            # pyttsx3 automatically picks the OS driver:
            # SAPI5 on Windows, NSSpeechSynthesizer on macOS, espeak on Linux/RPi.
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", rate)
        except Exception as exc:
            # Do not crash if audio drivers or espeak are missing.
            logger.error("Failed to initialize pyttsx3 TTS engine: %s", exc)
            self._engine = None

    def speak(self, text: str) -> None:
        """Print the assistant's reply and speak it aloud if TTS is available.

        Args:
            text: The sentence or message to speak.
        """
        print(f"Assistant: {text}")

        if not self._enabled or self._engine is None:
            return

        with self._lock:
            try:
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception as exc:
                logger.error("TTS playback error: %s", exc)
