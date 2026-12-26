import datetime

import requests
from flask import current_app

from app.errors import ServiceError
from app.utils import local_now, ttl_cache


def _national_holidays(country, year):
    """(date, name) for every national holiday in the year, earliest first."""
    response = requests.get(
        "https://calendarific.com/api/v2/holidays",
        params={"api_key": current_app.config["HOLIDAY_API_KEY"], "country": country, "year": year},
        timeout=15
    )
    response.raise_for_status()
    holidays = response.json()["response"]["holidays"]
    return sorted(
        (datetime.date.fromisoformat(h["date"]["iso"][:10]), h["name"])
        for h in holidays if 'National holiday' in h.get('type', [])
    )


@ttl_cache(ttl_seconds=600)
def get_holiday_info(country="US"):
    today = local_now().date()
    tomorrow = today + datetime.timedelta(days=1)

    try:
        upcoming = []
        # Late in December the next holiday is in the following year.
        for year in (tomorrow.year, tomorrow.year + 1):
            upcoming = [h for h in _national_holidays(country, year) if h[0] >= tomorrow]
            if upcoming:
                break
    except Exception as e:
        # Only the type: the exception text contains the URL, including the API key.
        print(f"❌ Error fetching holiday: {type(e).__name__}")
        raise ServiceError("Could not load holiday info.") from e

    if not upcoming:
        return {"is_holiday": False, "message": "No upcoming holidays found."}

    date, name = upcoming[0]
    if date == tomorrow:
        return {"is_holiday": True, "message": f"🎉 Tomorrow is {name}!"}

    days = (date - today).days
    return {
        "is_holiday": False,
        "next_holiday_in_days": days,
        "message": f"🗓️ Tomorrow is not a holiday. {days} days left until {name}."
    }
