"""Entry point for the Python voice assistant.

Runs the wake-word / command loop in either voice mode (microphone + TTS)
or text mode (typed input, with optional TTS).
"""

import argparse
import logging
from typing import Callable, Dict, Tuple
from config import TEXT_MODE, WAKE_WORD, setup_logging
from db.database import init_db
from nlp.intent_matcher import IntentMatcher
from skills.apps import open_app
from skills.chat import ask_llm, is_llm_enabled
from skills.notes import add_note, delete_notes, list_notes
from skills.reminders import ReminderWatcher, list_reminders, set_reminder
from skills.small_talk import greet, identify, tell_joke
from skills.time_date import tell_date, tell_time
from skills.weather import get_weather
from skills.web_search import search_web
from speech.listener import Listener
from speech.speaker import Speaker

# Dictionary mapping each intent name to its skill function.
# Every skill function has the same signature: (user_text: str) -> str
SKILL_HANDLERS: Dict[str, Callable[[str], str]] = {
    "time": tell_time,
    "date": tell_date,
    "weather": get_weather,
    "note_add": add_note,
    "note_list": list_notes,
    "note_delete": delete_notes,
    "reminder_add": set_reminder,
    "reminder_list": list_reminders,
    "open_app": open_app,
    "web_search": search_web,
    "greeting": greet,
    "identity": identify,
    "joke": tell_joke,
}


def handle_command(user_text: str, matcher: IntentMatcher) -> Tuple[str, bool]:
    """Match user_text to an intent and run the corresponding skill.

    Args:
        user_text: The command text from speech or keyboard.
        matcher: Initialized IntentMatcher instance.

    Returns:
        A tuple of (reply_text, should_continue).
        should_continue is False when the user asks to stop/exit.
    """
    intent, score = matcher.match(user_text)

    if intent == "stop":
        return "Goodbye! Have a great day.", False

    if intent is not None and intent in SKILL_HANDLERS:
        handler = SKILL_HANDLERS[intent]
        return handler(user_text), True

    # Confidence was below the threshold: try optional LLM fallback if configured
    if is_llm_enabled():
        llm_reply = ask_llm(user_text)
        if llm_reply:
            return llm_reply, True

    return (
        f"I did not understand that (best match score: {score:.0f}). "
        "Please try phrasing it differently.",
        True,
    )


def _strip_wake_word(text: str, wake_word: str) -> str:
    """Remove the wake word from the start of a sentence if present."""
    lowered = text.lower().strip()
    if lowered.startswith(wake_word):
        return lowered[len(wake_word) :].strip(" ,.!?")
    return lowered


def parse_args() -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(description="Python Voice Assistant")
    parser.add_argument(
        "--text",
        action="store_true",
        help="Run in plain text mode (keyboard input instead of microphone).",
    )
    return parser.parse_args()


def main() -> None:
    """Initialize all components and run the assistant's main loop."""
    logger = setup_logging()
    args = parse_args()

    # Initialize SQLite tables (notes & reminders)
    init_db()

    use_text_mode = args.text or TEXT_MODE
    listener = Listener()

    # Automatically fall back to text mode if no microphone is available
    if not use_text_mode and not listener.is_microphone_available():
        print("No working microphone detected. Switching to text mode.")
        logger.warning("No microphone detected; falling back to text mode.")
        use_text_mode = True

    # In --text mode, keep TTS disabled if running headless, or enabled if audio works
    speaker = Speaker(enabled=not args.text)
    matcher = IntentMatcher()

    # Start background thread that checks SQLite for due reminders
    watcher = ReminderWatcher(notify_fn=speaker.speak)
    watcher.start()

    if use_text_mode:
        speaker.speak("Text mode ready. Type a command or 'exit' to quit.")
    else:
        speaker.speak(f"Voice assistant ready. Say '{WAKE_WORD}' to wake me up.")

    try:
        running = True
        while running:
            if use_text_mode:
                try:
                    user_input = input("You: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break

                if not user_input:
                    continue

                command = _strip_wake_word(user_input, WAKE_WORD)
            else:
                # Voice mode: wait for wake word first
                heard = listener.listen(timeout=5, phrase_time_limit=6)
                if not heard or WAKE_WORD not in heard:
                    continue

                # Support both "assistant" -> listen again, and "assistant what time is it"
                remainder = _strip_wake_word(heard, WAKE_WORD)
                if remainder:
                    command = remainder
                else:
                    speaker.speak("Yes? I am listening.")
                    command = listener.listen(timeout=5, phrase_time_limit=8) or ""
                    if not command:
                        speaker.speak("I did not catch that.")
                        continue

            reply, running = handle_command(command, matcher)
            speaker.speak(reply)
    except KeyboardInterrupt:
        print("\nStopping assistant...")
    finally:
        watcher.stop()
        logger.info("Voice assistant shut down cleanly.")


if __name__ == "__main__":
    main()
