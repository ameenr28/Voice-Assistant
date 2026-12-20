# Python Voice Assistant

A clean, modular, **rule-based and similarity-based** voice assistant built in Python 3.10+ with an optional LLM fallback. It listens through a microphone, matches spoken or typed commands to intents using fuzzy string similarity (`rapidfuzz`), executes modular skills, and replies by voice (`pyttsx3`) or text.

---

## Features

- **Wake Word & Continuous Loop**: Waits for a configurable wake word (default: `assistant`), processes commands, speaks replies, and supports `stop` / `exit`.
- **Fuzzy Intent Matching**: Uses `rapidfuzz` (`fuzz.WRatio`) against `nlp/intents.json` with a configurable confidence threshold—no fragile `if/elif` chains.
- **Built-in Skills**:
  - **Time & Date**: Current local time and today's date.
  - **Weather**: Live weather via the free [Open-Meteo](https://open-meteo.com/) API (no API key required) with city extraction and a default city fallback.
  - **Notes**: Add, list, and delete notes stored in SQLite.
  - **Reminders**: Set and list timed reminders stored in SQLite, triggered automatically by a background daemon thread.
  - **Open Apps & Websites**: Cross-platform launcher for Chrome, Notepad/TextEdit, Calculator, Terminal, YouTube, Google, GitHub, and Wikipedia.
  - **Web Search**: Opens Google search results in the default browser.
  - **Small Talk & Jokes**: Greetings, assistant info, and programming jokes via `pyjokes`.
- **Optional LLM Fallback**: Isolated in `skills/chat.py`. If `LLM_API_KEY` is set in `.env`, unmatched open-ended questions are sent to an OpenAI-compatible API; if blank, the feature is cleanly disabled.
- **Plain Text Mode**: Run with `--text` (or automatic fallback when no microphone is detected) to test and use all skills from the keyboard.
- **Error Handling & Logging**: Gracefully handles missing microphones, offline networks, unrecognized speech, and API timeouts, logging errors to `voice_assistant.log`.

---

## Architecture

```text
voice_assistant/
├── main.py                  # Entry point, wake-word / text loop, intent dispatch
├── config.py                # Loads .env settings and configures file logging
├── speech/
│   ├── listener.py          # Speech-to-text (SpeechRecognition + PyAudio)
│   └── speaker.py           # Offline text-to-speech (pyttsx3 + thread lock)
├── nlp/
│   ├── intent_matcher.py    # Fuzzy intent matching with rapidfuzz
│   └── intents.json         # Intent names mapped to 8-10 example phrases each
├── skills/
│   ├── time_date.py         # Time and date skill
│   ├── weather.py           # Open-Meteo geocoding + weather forecast
│   ├── notes.py             # SQLite notes (add, list, delete)
│   ├── reminders.py         # SQLite reminders + ReminderWatcher background thread
│   ├── apps.py              # Cross-platform app & website launcher
│   ├── web_search.py        # Google search in default browser
│   ├── small_talk.py        # Greetings, identity, and pyjokes
│   └── chat.py              # Optional LLM fallback module
├── db/
│   └── database.py          # SQLite connection helper and table initialization
├── tests/
│   ├── test_intent_matcher.py
│   └── test_skills.py
├── requirements.txt         # Pinned dependencies
├── .env.example             # Sample configuration
└── README.md
```

### Why `rapidfuzz` instead of `scikit-learn`?

- **Easy to explain**: `rapidfuzz` compares the user's sentence to example phrases using edit-distance and token similarity scores from `0` to `100`, rather than building TF-IDF sparse matrices.
- **Lightweight & Raspberry Pi friendly**: `rapidfuzz` has no `numpy` or `scipy` dependency, so it installs in seconds on low-power ARM boards like the Raspberry Pi.

---

## Setup Instructions

### 1. Clone / Open the Project & Create a Virtual Environment

```bash
cd voice_assistant
python -m venv venv
```

Activate the virtual environment:
- **Windows (PowerShell)**: `.\venv\Scripts\Activate.ps1`
- **macOS / Linux / Raspberry Pi**: `source venv/bin/activate`

Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

### 2. OS-Specific System Dependencies & Python Packages

#### Windows
```powershell
pip install -r requirements.txt
```
*(If `PyAudio` fails on older Python versions, upgrade `pip` first: `python -m pip install --upgrade pip`.)*

#### macOS
Install `portaudio` with Homebrew so `PyAudio` can compile:
```bash
brew install portaudio
pip install -r requirements.txt
```

#### Linux (Ubuntu / Debian)
Install `portaudio` (for `PyAudio`) and `espeak` (for `pyttsx3`):
```bash
sudo apt update
sudo apt install -y portaudio19-dev python3-pyaudio espeak
pip install -r requirements.txt
```

#### Raspberry Pi (Raspberry Pi OS + USB Microphone & Speaker)
1. Plug in your USB microphone and 3.5mm/USB speaker, then verify ALSA sees them:
   ```bash
   arecord -l   # Check USB microphone
   aplay -l    # Check speaker output
   ```
2. Install system audio dependencies (`espeak` for offline TTS and `portaudio` for microphone capture):
   ```bash
   sudo apt update
   sudo apt install -y python3-venv portaudio19-dev python3-pyaudio espeak flac
   ```
3. Create the virtual environment and install Python packages:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
4. Test TTS audio from the terminal:
   ```bash
   espeak "Raspberry Pi audio is working"
   ```

---

## Running the Assistant

- **Voice Mode** (uses microphone + speaker, falls back to text mode if no mic is found):
  ```bash
  python main.py
  ```
- **Text Mode** (keyboard input, great for testing without a microphone):
  ```bash
  python main.py --text
  ```
- **Web UI Mode** (simple HTML/CSS browser interface):
  ```bash
  python web_app.py
  ```
  Then open `http://127.0.0.1:8000` in your browser.
- **Run Unit Tests**:
  ```bash
  pytest -v
  ```

---

## Example Commands

- `"assistant"` -> *"Yes? I am listening."*
- `"what time is it"`
- `"what is today's date"`
- `"what is the weather in Tokyo"`
- `"take a note buy milk"` / `"read my notes"` / `"delete my notes"`
- `"remind me to drink water in 10 minutes"` / `"list my reminders"`
- `"open youtube"` / `"open calculator"`
- `"search for python tutorials"`
- `"tell me a joke"`
- `"stop"` or `"exit"`

---

## How to Add a New Intent and Skill

1. **Add example phrases** in `nlp/intents.json`:
   ```json
   "coin_flip": [
     "flip a coin",
     "toss a coin",
     "heads or tails"
   ]
   ```
2. **Create a skill function** in `skills/` (e.g., `skills/coin.py`) taking `user_text: str` and returning a `str`:
   ```python
   import random

   def flip_coin(user_text: str = "") -> str:
       return f"It landed on {random.choice(['heads', 'tails'])}."
   ```
3. **Register it** in `SKILL_HANDLERS` inside `main.py`:
   ```python
   "coin_flip": flip_coin,
   ```

---

## How It Works (For Interviewers)

1. **Input Capture (`speech/listener.py` or `input()`)**: In voice mode, `SpeechRecognition` records audio from the microphone via `PyAudio` and sends it to the Google Web Speech API to get lowercase text. In `--text` mode (or if no microphone is present), `main.py` reads typed input instead.
2. **Intent Classification (`nlp/intent_matcher.py`)**: Instead of brittle `if/elif` keyword checks, `IntentMatcher` normalizes the text and uses `rapidfuzz.process.extractOne` with `fuzz.WRatio` to compare it against all example phrases in `intents.json`. If the top score meets `CONFIDENCE_THRESHOLD`, the corresponding intent name is returned.
3. **Skill Dispatch (`main.py`)**: `main.py` looks up the intent in the `SKILL_HANDLERS` dictionary and calls the matching function (`(user_text: str) -> str`). Unmatched phrases either trigger the optional `skills/chat.py` API fallback (if `LLM_API_KEY` is set) or return a polite fallback message.
4. **Persistence & Concurrency (`db/database.py`, `skills/reminders.py`)**: Notes and reminders are persisted in SQLite. A daemon `ReminderWatcher` thread polls SQLite every 2 seconds for due reminders and speaks them using a `threading.Lock` inside `Speaker` so background alerts never collide with main-loop speech.
5. **Voice Output (`speech/speaker.py`)**: `pyttsx3` speaks the returned string offline using the OS native speech engine (SAPI5 on Windows, NSSpeechSynthesizer on macOS, `espeak` on Linux/Raspberry Pi).
