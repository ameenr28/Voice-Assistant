"""Skill for adding, listing, and deleting notes in SQLite."""

import re
from datetime import datetime
from pathlib import Path
from config import DB_PATH
from db.database import get_connection


def _extract_note_content(user_text: str) -> str:
    """Strip common command prefixes to isolate the actual note text."""
    # Remove phrases like "take a note", "add a note that", "save a note", etc.
    pattern = (
        r"^(?:please\s+)?(?:take|add|save|make|write(?:\s+down)?|create)"
        r"\s+(?:a\s+)?(?:new\s+)?note(?:\s+(?:saying|that|about))?\s*"
    )
    content = re.sub(pattern, "", user_text.strip(), flags=re.IGNORECASE).strip()
    return content


def add_note(user_text: str, db_path: Path = DB_PATH) -> str:
    """Save a new note to the SQLite database.

    Args:
        user_text: The user's command, e.g. "take a note buy milk".
        db_path: Path to the SQLite database file.

    Returns:
        Confirmation message or a prompt if the note text was empty.
    """
    content = _extract_note_content(user_text)
    if not content:
        return "What would you like me to write in the note?"

    created_at = datetime.now().isoformat(timespec="seconds")
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO notes (content, created_at) VALUES (?, ?)",
            (content, created_at),
        )
        conn.commit()

    return f"Note saved: {content}"


def list_notes(user_text: str = "", db_path: Path = DB_PATH) -> str:
    """Read all saved notes from the SQLite database.

    Args:
        user_text: The user's input text (unused).
        db_path: Path to the SQLite database file.

    Returns:
        A spoken summary of all saved notes, or a message if none exist.
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, content FROM notes ORDER BY id ASC"
        ).fetchall()

    if not rows:
        return "You have no saved notes."

    items = [f"{idx}. {row['content']}" for idx, row in enumerate(rows, start=1)]
    return "Here are your notes: " + "; ".join(items)


def delete_notes(user_text: str = "", db_path: Path = DB_PATH) -> str:
    """Delete all saved notes from the SQLite database.

    Args:
        user_text: The user's input text (unused).
        db_path: Path to the SQLite database file.

    Returns:
        Confirmation of how many notes were deleted.
    """
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM notes")
        conn.commit()
        deleted_count = cursor.rowcount

    if deleted_count == 0:
        return "You had no notes to delete."
    return f"Deleted {deleted_count} note(s)."
