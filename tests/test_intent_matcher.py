"""Unit tests for the fuzzy IntentMatcher."""

from nlp.intent_matcher import IntentMatcher


def test_match_time_intent() -> None:
    """Asking for the time should match the 'time' intent."""
    matcher = IntentMatcher()
    intent, score = matcher.match("what time is it right now")
    assert intent == "time"
    assert score >= matcher.threshold


def test_match_weather_intent() -> None:
    """Asking about weather in a city should match 'weather'."""
    matcher = IntentMatcher()
    intent, score = matcher.match("what is the weather in Tokyo")
    assert intent == "weather"
    assert score >= matcher.threshold


def test_match_note_add_intent() -> None:
    """Note-taking commands should match 'note_add'."""
    matcher = IntentMatcher()
    intent, score = matcher.match("take a note buy milk")
    assert intent == "note_add"
    assert score >= matcher.threshold


def test_match_reminder_intent() -> None:
    """Reminder commands should match 'reminder_add'."""
    matcher = IntentMatcher()
    intent, score = matcher.match("remind me to drink water in 10 minutes")
    assert intent == "reminder_add"
    assert score >= matcher.threshold


def test_match_stop_intent() -> None:
    """Exit phrases should match 'stop'."""
    matcher = IntentMatcher()
    intent, score = matcher.match("goodbye")
    assert intent == "stop"
    assert score >= matcher.threshold


def test_unknown_phrase_returns_none() -> None:
    """Unrelated gibberish or open-ended questions should not match any intent."""
    matcher = IntentMatcher()
    intent, score = matcher.match("quantum entanglement superconductivity")
    assert intent is None
    assert score < matcher.threshold


def test_empty_input_returns_none() -> None:
    """Empty or whitespace-only input should return (None, 0.0)."""
    matcher = IntentMatcher()
    intent, score = matcher.match("   ")
    assert intent is None
    assert score == 0.0
