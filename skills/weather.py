"""Skill for fetching current weather using the free Open-Meteo API."""

import logging
import re
from typing import Optional
import requests
from config import DEFAULT_CITY

logger = logging.getLogger("voice_assistant")

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Mapping of Open-Meteo WMO weather codes to spoken descriptions
WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "foggy",
    48: "icy fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    61: "slight rain",
    63: "moderate rain",
    65: "heavy rain",
    71: "slight snow",
    73: "moderate snow",
    75: "heavy snow",
    80: "rain showers",
    81: "moderate rain showers",
    82: "heavy rain showers",
    95: "thunderstorm",
}


def extract_city(user_text: str, default_city: str = DEFAULT_CITY) -> str:
    """Extract a city name from a weather query, or fall back to default_city.

    Examples:
        "what is the weather in paris" -> "paris"
        "weather report for new york" -> "new york"
        "how is the weather today" -> default_city
    """
    cleaned = re.sub(r"[^\w\s]", "", user_text.lower()).strip()
    # Look for "in <city>" or "for <city>"
    match = re.search(r"\b(?:in|for|at)\s+([a-z\s]+)$", cleaned)
    if match:
        candidate = match.group(1).strip()
        # Remove trailing time words like "today" or "right now"
        candidate = re.sub(
            r"\b(today|tomorrow|now|right now|please)\b", "", candidate
        ).strip()
        if candidate:
            return candidate
    return default_city


def _geocode_city(city: str) -> Optional[dict]:
    """Look up latitude and longitude for a city name via Open-Meteo."""
    response = requests.get(
        GEOCODE_URL,
        params={"name": city, "count": 1, "language": "en", "format": "json"},
        timeout=8,
    )
    response.raise_for_status()
    data = response.json()
    results = data.get("results")
    if not results:
        return None
    return results[0]


def get_weather(user_text: str) -> str:
    """Fetch current weather for the city in user_text (or default city).

    Args:
        user_text: The user's weather request.

    Returns:
        A short spoken weather summary or a friendly error message.
    """
    city = extract_city(user_text)

    try:
        location = _geocode_city(city)
        if location is None:
            return f"I could not find a city named {city}."

        lat = location["latitude"]
        lon = location["longitude"]
        resolved_name = location.get("name", city)

        forecast_resp = requests.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,wind_speed_10m,weather_code",
            },
            timeout=8,
        )
        forecast_resp.raise_for_status()
        current = forecast_resp.json().get("current", {})

        temp = current.get("temperature_2m")
        wind = current.get("wind_speed_10m")
        code = current.get("weather_code")
        condition = WEATHER_CODES.get(code, "varying conditions")

        return (
            f"The weather in {resolved_name} is {condition}, "
            f"with a temperature of {temp} degrees Celsius "
            f"and wind speed of {wind} kilometers per hour."
        )
    except requests.Timeout:
        logger.error("Weather API request timed out for city: %s", city)
        return "The weather service took too long to respond. Please try again."
    except requests.RequestException as exc:
        logger.error("Weather API error for city %s: %s", city, exc)
        return "I could not reach the weather service. Please check your internet connection."
