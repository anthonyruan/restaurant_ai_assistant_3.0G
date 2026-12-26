"""Shared-password login for the API.

The client exchanges APP_PASSWORD for a signed, expiring token and sends it as
`Authorization: Bearer <token>`. If APP_PASSWORD is not set the API stays closed.
"""
import hashlib
import hmac
import time

from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

auth_bp = Blueprint('auth', __name__)

MAX_FAILURES = 10
FAILURE_WINDOW_SECONDS = 300
_failures = {}  # client address -> timestamps of recent failed logins (per process)


def _serializer():
    # Signing with the password as well means changing it logs everyone out, and
    # tokens cannot be forged by someone who only knows the default SECRET_KEY.
    material = f"{current_app.config['SECRET_KEY']}\0{current_app.config['APP_PASSWORD']}"
    key = hashlib.sha256(material.encode()).hexdigest()
    return URLSafeTimedSerializer(key, salt='api-login')


def _not_configured():
    return jsonify({"error": "Login is not configured. Set APP_PASSWORD on the server."}), 503


def _too_many_failures(client):
    cutoff = time.time() - FAILURE_WINDOW_SECONDS
    for address in list(_failures):
        recent = [t for t in _failures[address] if t > cutoff]
        if recent:
            _failures[address] = recent
        else:
            del _failures[address]
    return len(_failures.get(client, [])) >= MAX_FAILURES


@auth_bp.route('/login', methods=['POST'])
def login():
    expected = current_app.config.get('APP_PASSWORD')
    if not expected:
        return _not_configured()

    client = request.remote_addr
    if _too_many_failures(client):
        return jsonify({"error": "Too many failed attempts. Try again in a few minutes."}), 429

    data = request.get_json(silent=True)
    password = data.get('password') if isinstance(data, dict) else None
    if not isinstance(password, str) or not hmac.compare_digest(password.encode(), expected.encode()):
        _failures.setdefault(client, []).append(time.time())
        return jsonify({"error": "Incorrect password"}), 401

    _failures.pop(client, None)
    return jsonify({"token": _serializer().dumps("user")})


def require_login():
    """before_request hook: reject any request without a valid token."""
    if request.method == 'OPTIONS':  # CORS preflight never carries credentials
        return None
    if not current_app.config.get('APP_PASSWORD'):
        return _not_configured()

    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() == 'bearer' and token:
        try:
            _serializer().loads(token, max_age=current_app.config['LOGIN_MAX_AGE_SECONDS'])
            return None
        except BadSignature:  # also covers expired tokens
            pass
    return jsonify({"error": "Please log in"}), 401
