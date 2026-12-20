"""Unit tests for skills, database operations, and mocked I/O."""

from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
import requests
import speech_recognition as sr

from db.database import get_connection, init_db
from skills import apps, chat, notes, reminders, small_talk, time_date, weather, web_search
from speech.listener import Listener


def test_tell_time_and_date() -> None:
    """Time and date skills should return non-empty formatted strings."""
    time_reply = time_date.tell_time()
    date_reply = time_date.tell_date()
    assert "current time is" in time_reply.lower()
    assert "today is" in date_reply.lower()


def test_weather_mocked_success() -> None:
    """Weather skill should parse mocked Open-Meteo responses."""
    geocode_resp = MagicMock()
    geocode_resp.json.return_value = {
        "results": [{"name": "Paris", "latitude": 48.85, "longitude": 2.35}]
    }
    geocode_resp.raise_for_status.return_value = None

    forecast_resp = MagicMock()
    forecast_resp.json.return_value = {
        "current": {"temperature_2m": 18.5, "wind_speed_10m": 12.0, "weather_code": 1}
    }
    forecast_resp.raise_for_status.return_value = None

    with patch("skills.weather.requests.get", side_effect=[geocode_resp, forecast_resp]):
        reply = weather.get_weather("what is the weather in paris")

    assert "Paris" in reply
    assert "18.5" in reply
    assert "mainly clear" in reply


def test_weather_mocked_timeout() -> None:
    """Weather skill should return a friendly message on timeout."""
    with patch("skills.weather.requests.get", side_effect=requests.Timeout):
        reply = weather.get_weather("weather in berlin")

    assert "took too long" in reply.lower()


def test_notes_add_list_delete(tmp_path: Path) -> None:
    """Notes skill should add, list, and delete notes in SQLite."""
    db_file = tmp_path / "test_notes.db"
    init_db(db_file)

    add_reply = notes.add_note("take a note buy milk", db_path=db_file)
    assert "buy milk" in add_reply

    list_reply = notes.list_notes(db_path=db_file)
    assert "buy milk" in list_reply

    delete_reply = notes.delete_notes(db_path=db_file)
    assert "Deleted 1 note" in delete_reply

    empty_reply = notes.list_notes(db_path=db_file)
    assert "no saved notes" in empty_reply.lower()


def test_reminders_set_list_and_trigger(tmp_path: Path) -> None:
    """Reminders skill should store reminders and trigger due ones."""
    db_file = tmp_path / "test_reminders.db"
    init_db(db_file)

    set_reply = reminders.set_reminder(
        "remind me to drink water in 10 minutes", db_path=db_file
    )
    assert "drink water" in set_reply

    list_reply = reminders.list_reminders(db_path=db_file)
    assert "drink water" in list_reply

    # Insert a reminder that is already due in the past
    past_time = (datetime.now() - timedelta(seconds=5)).isoformat(timespec="seconds")
    with get_connection(db_file) as conn:
        conn.execute(
            "INSERT INTO reminders (message, remind_at, is_done) VALUES (?, ?, 0)",
            ("stretch legs", past_time),
        )
        conn.commit()

    spoken_messages = []
    triggered = reminders.check_due_reminders(spoken_messages.append, db_path=db_file)
    assert triggered == 1
    assert spoken_messages == ["Reminder: stretch legs"]


def test_open_app_website_mocked() -> None:
    """Opening a known website should call webbrowser.open."""
    with patch("skills.apps.webbrowser.open") as mock_open:
        reply = apps.open_app("open youtube")

    mock_open.assert_called_once_with("https://www.youtube.com")
    assert "Opening youtube" in reply


def test_web_search_mocked() -> None:
    """Web search skill should encode query and open Google in browser."""
    with patch("skills.web_search.webbrowser.open") as mock_open:
        reply = web_search.search_web("search for python tutorials")

    mock_open.assert_called_once_with(
        "https://www.google.com/search?q=python+tutorials"
    )
    assert "python tutorials" in reply


def test_small_talk_and_joke() -> None:
    """Small talk functions should return friendly strings and jokes."""
    assert "hello" in small_talk.greet().lower()
    assert "voice assistant" in small_talk.identify().lower()
    joke = small_talk.tell_joke()
    assert isinstance(joke, str) and len(joke) > 0


def test_llm_fallback_disabled_without_key(monkeypatch) -> None:
    """Optional LLM fallback should return None when no API key is set."""
    monkeypatch.setattr(chat, "LLM_API_KEY", "")
    assert chat.is_llm_enabled() is False
    assert chat.ask_llm("What is the meaning of life?") is None


def test_listener_handles_unknown_value_mocked() -> None:
    """Listener should return None without crashing when speech is not understood."""
    listener = Listener()
    mock_mic = MagicMock()
    mock_mic.__enter__.return_value = MagicMock()

    with patch("speech.listener.sr.Microphone", return_value=mock_mic):
        with patch.object(listener.recognizer, "adjust_for_ambient_noise"):
            with patch.object(listener.recognizer, "listen", return_value=MagicMock()):
                with patch.object(
                    listener.recognizer,
                    "recognize_google",
                    side_effect=sr.UnknownValueError,
                ):
                    result = listener.listen()

    assert result is None


def test_web_app_serves_ui_and_handles_command() -> None:
    """Web UI handler should serve HTML/CSS and handle POST /api/command."""
    import io
    import json
    from nlp.intent_matcher import IntentMatcher
    import web_app

    def make_handler(method: str, path: str, body: bytes = b""):
        handler = web_app.AssistantHTTPHandler.__new__(web_app.AssistantHTTPHandler)
        handler.path = path
        handler.command = method
        handler.rfile = io.BytesIO(body)
        handler.wfile = io.BytesIO()
        handler.headers = {"Content-Length": str(len(body))}
        handler.server = MagicMock()
        handler.server.matcher = IntentMatcher()
        handler.send_response = MagicMock()
        handler.send_header = MagicMock()
        handler.end_headers = MagicMock()
        handler.send_error = MagicMock()
        return handler

    # 1. Check HTML page
    html_handler = make_handler("GET", "/")
    html_handler.do_GET()
    html_handler.send_response.assert_called_once_with(200)
    assert b"Voice Assistant" in html_handler.wfile.getvalue()

    # 2. Check CSS file
    css_handler = make_handler("GET", "/style.css")
    css_handler.do_GET()
    css_handler.send_response.assert_called_once_with(200)
    assert b".app-container" in css_handler.wfile.getvalue()

    # 3. Check command API
    req_body = json.dumps({"command": "what time is it"}).encode("utf-8")
    post_handler = make_handler("POST", "/api/command", body=req_body)
    post_handler.do_POST()
    post_handler.send_response.assert_called_once_with(200)
    payload = json.loads(post_handler.wfile.getvalue().decode("utf-8"))
    assert "current time is" in payload["reply"].lower()
    assert payload["should_continue"] is True

    # 4. Check /api/listen with mocked Listener
    with patch("web_app.Listener") as mock_listener_cls:
        mock_listener = mock_listener_cls.return_value
        mock_listener.is_microphone_available.return_value = True
        mock_listener.listen.return_value = "what time is it"

        listen_handler = make_handler("POST", "/api/listen")
        listen_handler.do_POST()
        listen_handler.send_response.assert_called_once_with(200)
        listen_payload = json.loads(listen_handler.wfile.getvalue().decode("utf-8"))
        assert listen_payload["heard"] == "what time is it"
        assert "current time is" in listen_payload["reply"].lower()

