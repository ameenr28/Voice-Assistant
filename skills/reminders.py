"""Skill for setting, listing, and triggering reminders via SQLite + background thread."""

import logging
import re
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Optional, Tuple
from config import DB_PATH
from db.database import get_connection

logger = logging.getLogger("voice_assistant")


def _parse_reminder(user_text: str) -> Optional[Tuple[str, timedelta]]:
    """Extract the reminder message and delay from natural text.

    Supports patterns such as:
      - "remind me to drink water in 10 minutes"
      - "remind me in 5 minutes to call mom"
      - "set a reminder to stretch in 30 seconds"
    """
    text = user_text.strip()

    # Pattern 1: "... to <message> in <number> <unit>"
    match = re.search(
        r"(?:remind me(?:\s+to)?|reminder(?:\s+to)?)\s+(.+?)\s+in\s+(\d+)\s+"
        r"(second|seconds|minute|minutes|hour|hours)\b",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        message = match.group(1).strip()
        amount = int(match.group(2))
        unit = match.group(3).lower()
        return message, _to_timedelta(amount, unit)

    # Pattern 2: "... in <number> <unit> to <message>"
    match = re.search(
        r"in\s+(\d+)\s+(second|seconds|minute|minutes|hour|hours)\s+(?:to\s+)?(.+)$",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        amount = int(match.group(1))
        unit = match.group(2).lower()
        message = match.group(3).strip()
        return message, _to_timedelta(amount, unit)

    return None


def _to_timedelta(amount: int, unit: str) -> timedelta:
    """Convert an integer amount and unit string into a timedelta."""
    if unit.startswith("second"):
        return timedelta(seconds=amount)
    if unit.startswith("hour"):
        return timedelta(hours=amount)
    return timedelta(minutes=amount)


def set_reminder(user_text: str, db_path: Path = DB_PATH) -> str:
    """Parse a reminder command and store it in SQLite.

    Args:
        user_text: The user's command, e.g. "remind me to drink water in 10 minutes".
        db_path: Path to the SQLite database file.

    Returns:
        Confirmation message or usage hint if the time could not be parsed.
    """
    parsed = _parse_reminder(user_text)
    if parsed is None:
        return (
            "Please say what to remind you about and when, "
            "for example: remind me to drink water in 10 minutes."
        )

    message, delay = parsed
    remind_at = (datetime.now() + delay).isoformat(timespec="seconds")

    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO reminders (message, remind_at, is_done) VALUES (?, ?, 0)",
            (message, remind_at),
        )
        conn.commit()

    return f"Okay, I will remind you to {message}."


def list_reminders(user_text: str = "", db_path: Path = DB_PATH) -> str:
    """List all pending reminders from SQLite.

    Args:
        user_text: The user's input text (unused).
        db_path: Path to the SQLite database file.

    Returns:
        A spoken summary of pending reminders.
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT message, remind_at FROM reminders WHERE is_done = 0 ORDER BY remind_at ASC"
        ).fetchall()

    if not rows:
        return "You have no upcoming reminders."

    items = [f"{row['message']} at {row['remind_at'].replace('T', ' ')}" for row in rows]
    return "Your upcoming reminders are: " + "; ".join(items)


def check_due_reminders(
    notify_fn: Callable[[str], None], db_path: Path = DB_PATH
) -> int:
    """Check SQLite for due reminders, mark them done, and trigger notify_fn.

    Args:
        notify_fn: Callback function (such as speaker.speak) to announce the reminder.
        db_path: Path to the SQLite database file.

    Returns:
        Number of reminders triggered.
    """
    now_str = datetime.now().isoformat(timespec="seconds")
    triggered = 0

    with get_connection(db_path) as conn:
        due_rows = conn.execute(
            "SELECT id, message FROM reminders WHERE is_done = 0 AND remind_at <= ?",
            (now_str,),
        ).fetchall()

        for row in due_rows:
            conn.execute(
                "UPDATE reminders SET is_done = 1 WHERE id = ?",
                (row["id"],),
            )
            conn.commit()
            notify_fn(f"Reminder: {row['message']}")
            triggered += 1

    return triggered


class ReminderWatcher:
    """Background daemon thread that checks SQLite for due reminders."""

    def __init__(
        self,
        notify_fn: Callable[[str], None],
        db_path: Path = DB_PATH,
        poll_interval: float = 2.0,
    ) -> None:
        """Initialize the watcher thread.

        Args:
            notify_fn: Function called with the reminder text when a reminder is due.
            db_path: Path to the SQLite database file.
            poll_interval: How often (in seconds) to check for due reminders.
        """
        self.notify_fn = notify_fn
        self.db_path = db_path
        self.poll_interval = poll_interval
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        """Start the background reminder thread."""
        self._thread.start()

    def stop(self) -> None:
        """Signal the background thread to stop cleanly."""
        self._stop_event.set()
        self._thread.join(timeout=3.0)

    def _run(self) -> None:
        """Poll SQLite until stop() is called."""
        while not self._stop_event.is_set():
            try:
                check_due_reminders(self.notify_fn, db_path=self.db_path)
            except Exception as exc:
                logger.error("Error in reminder watcher thread: %s", exc)
            self._stop_event.wait(self.poll_interval)
