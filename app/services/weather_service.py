import datetime

import requests
from flask import current_app

from app.errors import ServiceError
from app.utils import local_now, local_timezone, ttl_cache

BASE_URL = "https://api.openweathermap.org/data/2.5"


def _fetch(endpoint, city):
    params = {"q": city, "appid": current_app.config["WEATHER_API_KEY"], "units": "imperial"}
    response = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=15)
    response.raise_for_status()
    return response.json()


@ttl_cache(ttl_seconds=600)
def get_current_weather(city="New York"):
    try:
        data = _fetch("weather", city)
        return {
            "condition": data["weather"][0]["main"],
            "description": data["weather"][0]["description"],
            "temp": data["main"]["temp"]
        }
    except Exception as e:
        # Only the type: the exception text contains the URL, including the API key.
        print(f"❌ Error fetching weather: {type(e).__name__}")
        raise ServiceError("Could not load the current weather.") from e


def get_tomorrow_forecast(city="New York"):
    """Tomorrow's forecast around noon, or None if unavailable (it is optional in the UI)."""
    try:
        data = _fetch("forecast", city)
        tz = local_timezone()
        tomorrow = local_now().date() + datetime.timedelta(days=1)
        noon = datetime.datetime.combine(tomorrow, datetime.time(12), tz).timestamp()
        entries = [
            entry for entry in data["list"]
            if datetime.datetime.fromtimestamp(entry["dt"], tz).date() == tomorrow
        ]
        if not entries:
            return None
        entry = min(entries, key=lambda e: abs(e["dt"] - noon))
        return {
            "description": entry['weather'][0]['description'].capitalize(),
            "temp": entry['main']['temp']
        }
    except Exception as e:
        print(f"❌ Error fetching forecast: {type(e).__name__}")
        return None
