"""Fuzzy-matching intent classifier using rapidfuzz.

Why rapidfuzz instead of scikit-learn?
1. Simplicity: rapidfuzz compares strings directly using edit-distance and
   token-matching scores from 0 to 100, with no vectorization or training step.
2. Lightweight: rapidfuzz has zero heavy scientific dependencies (no numpy/scipy),
   making it fast and easy to install on Windows, macOS, Linux, and Raspberry Pi.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from rapidfuzz import fuzz, process
from config import CONFIDENCE_THRESHOLD

DEFAULT_INTENTS_PATH: Path = Path(__file__).resolve().parent / "intents.json"


def _normalize(text: str) -> str:
    """Lowercase text and strip extra punctuation for cleaner matching."""
    cleaned = re.sub(r"[^\w\s]", "", text.lower())
    return " ".join(cleaned.split())


class IntentMatcher:
    """Maps a user's spoken or typed sentence to an intent name and confidence score."""

    def __init__(
        self,
        intents_path: Path = DEFAULT_INTENTS_PATH,
        threshold: float = CONFIDENCE_THRESHOLD,
    ) -> None:
        """Load intents from JSON and store the minimum confidence threshold.

        Args:
            intents_path: Path to the intents.json file.
            threshold: Minimum similarity score (0-100) to accept a match.
        """
        self.threshold = threshold
        self.intents: Dict[str, List[str]] = self._load_intents(intents_path)

        # Build a flat lookup list of (normalized_example_phrase, intent_name)
        # so rapidfuzz can search all phrases in a single call.
        self._examples: List[str] = []
        self._example_to_intent: List[str] = []
        for intent_name, phrases in self.intents.items():
            for phrase in phrases:
                self._examples.append(_normalize(phrase))
                self._example_to_intent.append(intent_name)

    @staticmethod
    def _load_intents(intents_path: Path) -> Dict[str, List[str]]:
        """Read the JSON mapping of intent names to example phrases."""
        with open(intents_path, "r", encoding="utf-8") as file:
            data: Dict[str, List[str]] = json.load(file)
        return data

    def match(self, user_text: str) -> Tuple[Optional[str], float]:
        """Find the best matching intent for the user's text.

        Args:
            user_text: Raw text from speech recognition or typed input.

        Returns:
            A tuple of (intent_name, confidence_score).
            If the best score is below self.threshold, intent_name is None.
        """
        normalized = _normalize(user_text)
        if not normalized or not self._examples:
            return None, 0.0

        # fuzz.WRatio blends full-string, token-sort, and partial matching.
        best_match = process.extractOne(
            normalized,
            self._examples,
            scorer=fuzz.WRatio,
        )

        if best_match is None:
            return None, 0.0

        _matched_phrase, score, index = best_match
        intent_name = self._example_to_intent[index]

        if score < self.threshold:
            return None, float(score)

        return intent_name, float(score)
