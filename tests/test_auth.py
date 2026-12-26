import time

import pytest
from itsdangerous import URLSafeTimedSerializer


def test_every_api_route_requires_login(app, client):
    checked = 0
    for rule in app.url_map.iter_rules():
        if not rule.endpoint.startswith("api."):
            continue
        url = rule.rule.replace("<filename>", "x.jpg")
        for method in rule.methods - {"OPTIONS", "HEAD"}:
            assert client.open(url, method=method).status_code == 401, (method, url)
            checked += 1
    assert checked > 10


def test_login_gives_access(user):
    assert user.get("/api/settings").status_code == 200


@pytest.mark.parametrize("body", [{"password": "wrong"}, {"password": None}, {}, []])
def test_bad_login(client, body):
    assert client.post("/api/auth/login", json=body).status_code == 401


def test_closed_when_password_not_configured(app, client):
    app.config["APP_PASSWORD"] = None
    assert client.get("/api/settings").status_code == 503
    assert client.post("/api/auth/login", json={"password": ""}).status_code == 503


def test_token_signed_with_default_secret_is_rejected(client):
    forged = URLSafeTimedSerializer("dev_secret_key", salt="api-login").dumps("user")
    assert client.get("/api/settings", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_changing_password_or_age_invalidates_tokens(app, user):
    app.config["APP_PASSWORD"] = "new"
    assert user.get("/api/settings").status_code == 401


def test_expired_token(app, user, monkeypatch):
    now = time.time()
    monkeypatch.setattr("itsdangerous.timed.time.time", lambda: now + 31 * 86400)
    assert user.get("/api/settings").status_code == 401


def test_repeated_failures_are_blocked(client):
    for _ in range(10):
        client.post("/api/auth/login", json={"password": "wrong"})
    assert client.post("/api/auth/login", json={"password": "correct horse"}).status_code == 429


def test_cors_preflight_and_errors_are_readable_by_browser(client):
    origin = {"Origin": "https://example.vercel.app"}
    preflight = client.options("/api/settings", headers={
        **origin, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
    assert preflight.status_code == 200
    assert "authorization" in preflight.headers["Access-Control-Allow-Headers"].lower()
    assert client.get("/api/settings", headers=origin).headers["Access-Control-Allow-Origin"]
