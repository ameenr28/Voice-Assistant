"""Speech-to-text (STT) wrapper using SpeechRecognition and PyAudio."""

import logging
from typing import Optional
import speech_recognition as sr
from config import LANGUAGE

logger = logging.getLogger("voice_assistant")


class Listener:
    """Listens to the microphone and converts speech to text via Google Web Speech."""

    def __init__(self, language: str = LANGUAGE) -> None:
        """Set up the SpeechRecognition recognizer.

        Args:
            language: BCP-47 language code (for example 'en-US').
        """
        self.language = language
        self.recognizer = sr.Recognizer()
        # Pause threshold controls how long a silence marks the end of a phrase
        self.recognizer.pause_threshold = 0.8

    def is_microphone_available(self) -> bool:
        """Check whether a working microphone and PyAudio are available.

        Returns:
            True if a microphone can be opened, False otherwise.
        """
        try:
            with sr.Microphone() as source:
                # Quick ambient noise check to verify the audio stream works
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
            return True
        except Exception as exc:
            logger.warning("Microphone check failed: %s", exc)
            return False

    def listen(self, timeout: int = 5, phrase_time_limit: int = 8) -> Optional[str]:
        """Listen from the default microphone and return recognized lowercase text.

        Args:
            timeout: Seconds to wait for the user to start speaking.
            phrase_time_limit: Maximum seconds to record a single phrase.

        Returns:
            Recognized text in lowercase, or None if nothing was understood or an error occurred.
        """
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = self.recognizer.listen(
                    source, timeout=timeout, phrase_time_limit=phrase_time_limit
                )
        except sr.WaitTimeoutError:
            # Nobody spoke within the timeout window; this is normal when waiting for wake word
            return None
        except Exception as exc:
            logger.error("Microphone recording error: %s", exc)
            return None

        try:
            text = self.recognizer.recognize_google(audio, language=self.language)
            return text.strip().lower()
        except sr.UnknownValueError:
            # Audio was captured, but Google Web Speech could not understand the words
            logger.info("Speech could not be understood.")
            return None
        except sr.RequestError as exc:
            # Usually means no internet connection or Google API unreachable
            logger.error("Google Speech API request failed: %s", exc)
            print("Network error: Could not reach the speech recognition service.")
            return None
