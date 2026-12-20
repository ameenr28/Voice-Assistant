"""Skill for small talk: greetings, assistant identity, and jokes."""

import pyjokes


def greet(user_text: str = "") -> str:
    """Return a friendly greeting."""
    return "Hello! How can I help you today?"


def identify(user_text: str = "") -> str:
    """Explain what the assistant is without claiming to be AI."""
    return (
        "I am your Python voice assistant. I use fuzzy intent matching and "
        "built-in skills to tell the time, check weather, manage notes and "
        "reminders, open apps, search the web, and tell jokes."
    )


def tell_joke(user_text: str = "") -> str:
    """Return a random programming joke using the pyjokes library."""
    return pyjokes.get_joke()
