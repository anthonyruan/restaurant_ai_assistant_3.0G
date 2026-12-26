import pytest

from app import create_app
from app import auth, utils
from app.config import Config


class TestConfig(Config):
    APP_PASSWORD = "correct horse"
    SECRET_KEY = "dev_secret_key"
    RESTAURANT_TIMEZONE = "America/New_York"
    CLOUDINARY_CLOUD_NAME = CLOUDINARY_API_KEY = CLOUDINARY_API_SECRET = None
    IG_USER_ID = IG_ACCESS_TOKEN = None
    OPENAI_API_KEY = "test"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("test tried to use the network")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)


@pytest.fixture
def app():
    auth._failures.clear()
    utils.clear_caches()
    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(client):
    token = client.post("/api/auth/login", json={"password": "correct horse"}).json["token"]
    client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    return client
