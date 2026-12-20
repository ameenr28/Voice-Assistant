"""SQLite database setup and connection helpers for notes and reminders."""

import sqlite3
from pathlib import Path
from config import DB_PATH


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open a connection to the SQLite database.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        An open sqlite3.Connection with Row factory enabled so columns
        can be accessed by name (for example, row["content"]).
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the notes and reminders tables if they do not exist yet.

    Args:
        db_path: Path to the SQLite database file.
    """
    with get_connection(db_path) as conn:
        # Table for user notes
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        # Table for scheduled reminders
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                remind_at TEXT NOT NULL,
                is_done INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()
