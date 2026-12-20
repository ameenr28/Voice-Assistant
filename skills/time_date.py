"""Skill for telling the current time and date."""

from datetime import datetime


def tell_time(user_text: str = "") -> str:
    """Return the current local time formatted for speech.

    Args:
        user_text: The user's input text (unused, kept for a uniform skill signature).

    Returns:
        A friendly sentence stating the current time.
    """
    now = datetime.now()
    # Format as e.g. "03:45 PM" and strip a leading zero for natural speech
    formatted_time = now.strftime("%I:%M %p").lstrip("0")
    return f"The current time is {formatted_time}."


def tell_date(user_text: str = "") -> str:
    """Return today's date formatted for speech.

    Args:
        user_text: The user's input text (unused, kept for a uniform skill signature).

    Returns:
        A friendly sentence stating today's day of the week and date.
    """
    today = datetime.now()
    formatted_date = today.strftime("%A, %B %d, %Y")
    return f"Today is {formatted_date}."
