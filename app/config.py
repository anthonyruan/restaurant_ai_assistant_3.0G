import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret_key")
    # Password for logging in to the app. The API refuses all requests until it is set.
    APP_PASSWORD = os.getenv("APP_PASSWORD")
    LOGIN_MAX_AGE_SECONDS = 30 * 24 * 60 * 60
    # "Yesterday" and "tomorrow" are worked out in this time zone.
    RESTAURANT_TIMEZONE = os.getenv("RESTAURANT_TIMEZONE", "America/New_York")
    OPENAI_TEXT_MODEL = os.getenv("OPENAI_TEXT_MODEL", "gpt-6-luna")
    OPENAI_IMAGE_MODEL = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    SQUARE_ACCESS_TOKEN = os.getenv("SQUARE_ACCESS_TOKEN")
    SQUARE_LOCATION_ID = os.getenv("SQUARE_LOCATION_ID")
    WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
    HOLIDAY_API_KEY = os.getenv("HOLIDAY_API_KEY")
    IG_USER_ID = os.getenv("IG_USER_ID")
    IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN")
    CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
    CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
    CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static/images/dishes')
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif'}
