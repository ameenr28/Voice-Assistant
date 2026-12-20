"""Skill for opening desktop applications and websites across Windows, macOS, and Linux."""

import logging
import platform
import shutil
import subprocess
import webbrowser
from typing import Dict, List

logger = logging.getLogger("voice_assistant")

# Websites work identically across all operating systems via Python's webbrowser module.
WEBSITES: Dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://www.github.com",
    "wikipedia": "https://www.wikipedia.org",
}

# Desktop applications mapped per OS ("Windows", "Darwin" for macOS, "Linux" including Raspberry Pi).
# Each entry is a list of candidate commands; the first available one is launched.
APPS_BY_OS: Dict[str, Dict[str, List[List[str]]]] = {
    "Windows": {
        "chrome": [["cmd", "/c", "start", "chrome"]],
        "browser": [["cmd", "/c", "start", "https://www.google.com"]],
        "notepad": [["notepad.exe"]],
        "calculator": [["calc.exe"]],
        "terminal": [["cmd.exe"]],
    },
    "Darwin": {
        "chrome": [["open", "-a", "Google Chrome"]],
        "browser": [["open", "-a", "Safari"]],
        "notepad": [["open", "-a", "TextEdit"]],
        "calculator": [["open", "-a", "Calculator"]],
        "terminal": [["open", "-a", "Terminal"]],
    },
    "Linux": {
        "chrome": [["chromium-browser"], ["chromium"], ["google-chrome"], ["firefox"]],
        "browser": [["xdg-open", "https://www.google.com"]],
        "notepad": [["mousepad"], ["gedit"], ["leafpad"], ["nano"]],
        "calculator": [["galculator"], ["gnome-calculator"], ["kcalc"], ["xcalc"]],
        "terminal": [["lxterminal"], ["gnome-terminal"], ["x-terminal-emulator"]],
    },
}


def open_app(user_text: str) -> str:
    """Open a known website or desktop application mentioned in user_text.

    Args:
        user_text: The user's command, e.g. "open youtube" or "launch calculator".

    Returns:
        A confirmation or friendly error message.
    """
    text = user_text.lower()

    # 1. Check websites first
    for site_name, url in WEBSITES.items():
        if site_name in text:
            webbrowser.open(url)
            return f"Opening {site_name}."

    # 2. Check OS-specific desktop apps
    os_name = platform.system()
    os_apps = APPS_BY_OS.get(os_name, APPS_BY_OS["Linux"])

    for app_name, candidate_commands in os_apps.items():
        if app_name in text:
            for cmd in candidate_commands:
                executable = cmd[0]
                # On Linux, check if the binary exists before trying to launch it.
                if os_name == "Linux" and shutil.which(executable) is None:
                    continue
                try:
                    subprocess.Popen(cmd)
                    return f"Opening {app_name}."
                except Exception as exc:
                    logger.error("Failed to launch %s with %s: %s", app_name, cmd, exc)

            return f"I could not find {app_name} installed on this system."

    return "I am not sure which app or website you want me to open."
