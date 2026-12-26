"""App settings.

Hosts such as Render wipe the local disk on every deploy, so settings are kept in
Cloudinary when it is configured. The settings.json in the repo is the initial
value, and is used for storage only when Cloudinary is not configured.
"""
import io
import json
import os

import cloudinary.api
import cloudinary.exceptions
import cloudinary.uploader
import requests

from app.errors import ServiceError
from app.services import image_service

SETTINGS_PATH = "settings.json"
REMOTE_ID = "restaurant_assistant/settings.json"
DEFAULT_HASHTAGS = "#vietspot #vietspotNYC #vietnamese #vietfood"


def _read_local():
    try:
        with open(SETTINGS_PATH, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"hashtags": DEFAULT_HASHTAGS}


def get_settings():
    if not image_service.configure_cloudinary():
        return _read_local()
    try:
        # The URL includes the version, so the CDN cannot serve an old copy.
        resource = cloudinary.api.resource(REMOTE_ID, resource_type="raw")
        response = requests.get(resource["secure_url"], timeout=10)
        response.raise_for_status()
        return response.json()
    except cloudinary.exceptions.NotFound:
        return _read_local()  # nothing saved yet
    except Exception as e:
        print(f"❌ Error loading settings: {type(e).__name__}: {e}")
        raise ServiceError("Could not load settings.") from e


def save_settings(data):
    hashtags = data.get("hashtags") if isinstance(data, dict) else None
    if not isinstance(hashtags, str):
        raise ServiceError("hashtags must be text", status=400)
    content = json.dumps({"hashtags": hashtags.strip()}, indent=4, ensure_ascii=False)

    if not image_service.configure_cloudinary():
        with open(SETTINGS_PATH, "w") as f:
            f.write(content)
        return
    try:
        cloudinary.uploader.upload(
            io.BytesIO(content.encode()),
            public_id=REMOTE_ID, resource_type="raw", overwrite=True, invalidate=True
        )
    except Exception as e:
        print(f"❌ Error saving settings: {type(e).__name__}: {e}")
        raise ServiceError("Could not save settings.") from e


def get_hashtags():
    try:
        return get_settings().get("hashtags", DEFAULT_HASHTAGS)
    except ServiceError:
        return _read_local().get("hashtags", DEFAULT_HASHTAGS)
