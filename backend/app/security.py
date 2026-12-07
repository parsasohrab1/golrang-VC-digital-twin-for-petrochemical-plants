"""Demo-session tokens. These accounts exist only for the prototype."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from app.catalog import DEMO_USERS
from app.config import secret


def authenticate(username: str, password: str) -> dict | None:
    user = DEMO_USERS.get(username)
    if user is None or not hmac.compare_digest(user["password"], password):
        return None
    return {"username": username, "name": user["name"], "role": user["role"]}


def issue(user: dict, hours: int = 12) -> str:
    payload = {
        "sub": user["username"],
        "name": user["name"],
        "role": user["role"],
        "exp": int(time.time()) + hours * 3600,
    }
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    signature = hmac.new(secret().encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{signature}"


def verify(token: str) -> dict | None:
    if "." not in token:
        return None
    body, signature = token.rsplit(".", 1)
    expected = hmac.new(secret().encode(), body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return None
    padded = body + "=" * (-len(body) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (json.JSONDecodeError, ValueError):
        return None
    if payload.get("exp", 0) < time.time():
        return None
    return {"username": payload["sub"], "name": payload["name"], "role": payload["role"]}
