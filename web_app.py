"""Simple built-in HTTP server to serve the HTML/CSS frontend.

Uses Python's standard library http.server so no extra web framework
(like Flask or FastAPI) needs to be installed.
"""

import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

from config import setup_logging
from db.database import init_db
from main import handle_command
from nlp.intent_matcher import IntentMatcher
from skills.reminders import check_due_reminders
from speech.listener import Listener

logger = logging.getLogger("voice_assistant")

WEB_DIR: Path = Path(__file__).resolve().parent / "web"


class AssistantHTTPHandler(BaseHTTPRequestHandler):
    """Handles static HTML/CSS files and JSON API requests for the web UI."""

    # Shared IntentMatcher attached to the server instance
    matcher: IntentMatcher

    def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        """Serialize a dictionary as JSON and send the HTTP response."""
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path, content_type: str) -> None:
        """Read a static file from web/ and send it in the HTTP response."""
        if not file_path.exists():
            self.send_error(404, "File not found")
            return

        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        """Serve index.html, style.css, and due reminders."""
        if self.path == "/" or self.path == "/index.html":
            self._send_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
        elif self.path == "/style.css":
            self._send_file(WEB_DIR / "style.css", "text/css; charset=utf-8")
        elif self.path == "/api/due_reminders":
            due_messages: List[str] = []
            check_due_reminders(due_messages.append)
            self._send_json({"reminders": due_messages})
        else:
            self.send_error(404, "Not found")

    def do_POST(self) -> None:
        """Handle command and microphone listen requests from the web UI."""
        if self.path == "/api/listen":
            listener = Listener()
            if not listener.is_microphone_available():
                self._send_json(
                    {
                        "heard": None,
                        "reply": "No working microphone detected on this computer. Please type your command.",
                        "should_continue": True,
                    }
                )
                return

            heard = listener.listen(timeout=5, phrase_time_limit=8)
            if not heard:
                self._send_json(
                    {
                        "heard": None,
                        "reply": "I did not hear anything clearly. Please try again.",
                        "should_continue": True,
                    }
                )
                return

            reply, should_continue = handle_command(heard, self.server.matcher)  # type: ignore[attr-defined]
            self._send_json(
                {
                    "heard": heard,
                    "reply": reply,
                    "should_continue": should_continue,
                }
            )
            return

        if self.path != "/api/command":
            self.send_error(404, "Not found")
            return

        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length)

        try:
            data = json.loads(raw_body.decode("utf-8"))
            command = str(data.get("command", "")).strip()
        except Exception:
            self._send_json({"reply": "Invalid request payload.", "should_continue": True}, status=400)
            return

        if not command:
            self._send_json({"reply": "Please enter a command.", "should_continue": True}, status=400)
            return

        reply, should_continue = handle_command(command, self.server.matcher)  # type: ignore[attr-defined]
        self._send_json({"reply": reply, "should_continue": should_continue})

    def log_message(self, format: str, *args: Any) -> None:
        """Route HTTP access logs through Python logging instead of stderr."""
        logger.info("WebUI: " + format, *args)


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create and configure the HTTP server for the assistant web UI.

    Args:
        host: Host interface to bind (default localhost).
        port: TCP port to listen on (default 8000).

    Returns:
        Configured ThreadingHTTPServer instance.
    """
    init_db()
    server = ThreadingHTTPServer((host, port), AssistantHTTPHandler)
    server.matcher = IntentMatcher()  # type: ignore[attr-defined]
    return server


def main() -> None:
    """Start the web UI server and print its URL."""
    setup_logging()
    host = "127.0.0.1"
    port = 8000
    server = create_server(host=host, port=port)
    print(f"Voice Assistant Web UI running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Web UI server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
