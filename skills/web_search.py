"""Skill for opening a Google search in the default web browser."""

import re
import urllib.parse
import webbrowser


def _extract_query(user_text: str) -> str:
    """Strip command phrases like 'search for' or 'google' to get the search query."""
    pattern = (
        r"^(?:please\s+)?(?:search(?:\s+the\s+web|\s+online)?(?:\s+for)?|"
        r"google(?:\s+search)?(?:\s+for)?|look\s+up|find(?:\s+information\s+about)?)\s*"
    )
    query = re.sub(pattern, "", user_text.strip(), flags=re.IGNORECASE).strip()
    return query


def search_web(user_text: str) -> str:
    """Open a Google search for the query inside user_text.

    Args:
        user_text: The user's command, e.g. "search for python tutorials".

    Returns:
        A confirmation message or a prompt if no search query was provided.
    """
    query = _extract_query(user_text)
    if not query:
        return "What would you like me to search for?"

    encoded_query = urllib.parse.quote_plus(query)
    url = f"https://www.google.com/search?q={encoded_query}"
    webbrowser.open(url)
    return f"Searching Google for {query}."
