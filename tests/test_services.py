import base64
import copy
import datetime
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

import cloudinary.exceptions
import pytest

from app.services import (holiday_service, image_service, openai_service, settings_service,
                          square_service, weather_service)

NY = ZoneInfo("America/New_York")


class Response:
    status_code = 200

    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


def set_now(monkeypatch, module, *args):
    monkeypatch.setattr(module, "local_now", lambda: datetime.datetime(*args, tzinfo=NY))


# --- Square ---

def test_sales_use_local_day_and_all_pages(user, monkeypatch):
    # 9 pm in New York is already the next day in UTC
    set_now(monkeypatch, square_service, 2026, 12, 26, 21)
    pages = {
        None: {"orders": [{"line_items": [{"name": "Pho", "quantity": "2"}]}], "cursor": "p2"},
        "p2": {"orders": [{"line_items": [{"name": "Pho", "quantity": "1"}, {"name": "Tea", "quantity": "1"}]}]},
    }
    bodies = []

    def post(url, json, **kwargs):
        bodies.append(copy.deepcopy(json))
        return Response(pages[json.get("cursor")])
    monkeypatch.setattr(square_service.requests, "post", post)

    assert user.get("/api/sales/top-dishes").json == [{"name": "Pho", "sold": 3}, {"name": "Tea", "sold": 1}]
    assert bodies[0]["query"]["filter"]["date_time_filter"]["created_at"] == {
        "start_at": "2026-12-25T00:00:00.000-05:00", "end_at": "2026-12-25T23:59:59.999-05:00"}
    assert len(bodies) == 2


def test_failure_is_an_error_and_is_not_cached(user, monkeypatch):
    def down(*args, **kwargs):
        raise ConnectionError("down")
    monkeypatch.setattr(square_service.requests, "post", down)
    assert user.get("/api/sales/top-dishes").status_code == 502
    monkeypatch.setattr(square_service.requests, "post", lambda *a, **k: Response({"orders": []}))
    assert user.get("/api/sales/top-dishes").status_code == 200


# --- Holidays and weather ---

HOLIDAYS = {
    2026: [("2026-12-25", "Christmas Day"), ("2026-07-04", "Independence Day")],
    2027: [("2027-01-18", "Martin Luther King Jr. Day"), ("2027-01-01", "New Year's Day")],
}


@pytest.mark.parametrize("today, is_holiday, text", [
    ((2026, 12, 26, 12), False, "6 days left until New Year's Day"),
    ((2026, 12, 31, 12), True, "Tomorrow is New Year's Day"),
    ((2026, 12, 24, 22), True, "Tomorrow is Christmas Day"),
])
def test_holidays(user, monkeypatch, today, is_holiday, text):
    set_now(monkeypatch, holiday_service, *today)
    monkeypatch.setattr(holiday_service.requests, "get", lambda url, params, **k: Response(
        {"response": {"holidays": [{"name": n, "date": {"iso": d}, "type": ["National holiday"]}
                                   for d, n in HOLIDAYS[params["year"]]]}}))
    result = user.get("/api/holiday").json
    assert result["is_holiday"] is is_holiday
    assert text in result["message"]


def test_forecast_picks_local_noon_tomorrow(user, monkeypatch):
    set_now(monkeypatch, weather_service, 2026, 12, 26, 21)
    start = datetime.datetime(2026, 12, 27, 0, tzinfo=datetime.timezone.utc)
    entries = []
    for i in range(20):
        t = start + datetime.timedelta(hours=3 * i)
        entries.append({"dt": t.timestamp(), "main": {"temp": i}, "weather": [{"description": "clear"}]})
    monkeypatch.setattr(weather_service.requests, "get", lambda *a, **k: Response({"list": entries}))
    temp = user.get("/api/weather/forecast").json["temp"]
    picked = datetime.datetime.fromtimestamp(entries[temp]["dt"], NY)
    assert (picked.day, picked.hour) in {(27, 10), (27, 13)}


# --- OpenAI ---

def fake_openai(monkeypatch, text=None, error=None, image=None):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if error:
            raise error
        if image:
            return NS(data=[NS(b64_json=base64.b64encode(image).decode())])
        return NS(choices=[NS(message=NS(content=text))])
    client = NS(chat=NS(completions=NS(create=create)), images=NS(generate=create))
    client.with_options = lambda **k: client
    monkeypatch.setattr(openai_service, "get_client", lambda: client)
    return calls


def test_caption(user, monkeypatch):
    calls = fake_openai(monkeypatch, "Yum")
    body = {"mode": "sales", "dish_name": "Pho"}
    res = user.post("/api/generate/caption", json=body)
    assert res.json["caption"].startswith("Yum\n\n#vietspot")
    user.post("/api/generate/caption", json=body)
    assert len(calls) == 2  # regenerating asks for a new caption


@pytest.mark.parametrize("fake", [{"error": RuntimeError("secret detail")}, {"text": ""}])
@pytest.mark.parametrize("body", [
    {"mode": "sales", "dish_name": "Pho"},
    {"mode": "weather", "weather_data": {"description": "clear", "temp": 40}},
    {"mode": "holiday", "holiday_message": "x"},
])
def test_caption_failure_is_not_returned_as_caption(user, monkeypatch, fake, body):
    fake_openai(monkeypatch, **fake)
    res = user.post("/api/generate/caption", json=body)
    assert res.status_code == 502
    assert "caption" not in res.json
    assert "secret detail" not in res.json["error"]


def test_generated_image_is_hosted(user, monkeypatch):
    fake_openai(monkeypatch, image=b"jpeg bytes")
    monkeypatch.setattr(image_service, "configure_cloudinary", lambda: True)
    uploads = []

    def upload(file, **kwargs):
        uploads.append(file.read())
        return {"secure_url": "https://res.cloudinary.com/x.jpg"}
    monkeypatch.setattr(image_service.cloudinary.uploader, "upload", upload)
    res = user.post("/api/generate/image", json={"mode": "holiday", "caption": "c"})
    assert res.json == {"image_url": "https://res.cloudinary.com/x.jpg"}
    assert uploads == [b"jpeg bytes"]


def test_missing_library_photo_is_an_error_not_a_placeholder(user, monkeypatch):
    monkeypatch.setattr(image_service, "get_random_image_for_dish", lambda name: None)
    res = user.post("/api/generate/image", json={"mode": "sales", "dish_name": "Pho"})
    assert res.status_code == 404
    assert "image_url" not in res.json


# --- Settings ---

def test_settings_survive_in_cloudinary(user, monkeypatch, tmp_path):
    monkeypatch.setattr(settings_service, "SETTINGS_PATH", str(tmp_path / "none.json"))
    monkeypatch.setattr(image_service, "configure_cloudinary", lambda: True)
    stored = {}

    def upload(file, public_id, **kwargs):
        stored[public_id] = file.read()

    def resource(public_id, **kwargs):
        if public_id not in stored:
            raise cloudinary.exceptions.NotFound()
        return {"secure_url": public_id}
    monkeypatch.setattr(settings_service.cloudinary.uploader, "upload", upload)
    monkeypatch.setattr(settings_service.cloudinary.api, "resource", resource)
    import json
    monkeypatch.setattr(settings_service.requests, "get", lambda url, **k: Response(json.loads(stored[url])))

    assert user.get("/api/settings").json == {"hashtags": settings_service.DEFAULT_HASHTAGS}
    assert user.post("/api/settings", json={"hashtags": "#phở"}).status_code == 200
    assert user.get("/api/settings").json == {"hashtags": "#phở"}
    assert not (tmp_path / "none.json").exists()


def test_settings_local_without_cloudinary(user, monkeypatch, tmp_path):
    monkeypatch.setattr(settings_service, "SETTINGS_PATH", str(tmp_path / "s.json"))
    assert user.post("/api/settings", json={"hashtags": "#a"}).status_code == 200
    assert user.get("/api/settings").json == {"hashtags": "#a"}
    assert user.post("/api/settings", json={"hashtags": 5}).status_code == 400
