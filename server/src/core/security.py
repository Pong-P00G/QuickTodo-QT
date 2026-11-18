"""Access tokens and refresh-token helpers.

Firebase only answers "who is this" once, at ``POST /auth/firebase``. After
that the API issues its own short-lived access token and an opaque refresh
token that is stored as a SHA-256 hash — there is exactly one renewal path.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time

from .config import settings

ACCESS_PREFIX = "qt1"


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _signature(payload: str) -> str:
    key = settings.secret_key.encode("utf-8")
    return hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def create_access_token(user_id: int, now: float | None = None) -> str:
    """Mint ``qt1.<payload>.<hmac>`` valid for ``ACCESS_TOKEN_MINUTES``."""
    issued = int(now if now is not None else time.time())
    claims = {
        "sub": user_id,
        "iat": issued,
        "exp": issued + settings.access_token_minutes * 60,
    }
    payload = _b64encode(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    return f"{ACCESS_PREFIX}.{payload}.{_signature(payload)}"


def decode_access_token(token: str) -> int | None:
    """Return the user id for a valid, unexpired token, otherwise ``None``."""
    try:
        prefix, payload, signature = token.split(".")
    except ValueError:
        return None
    if prefix != ACCESS_PREFIX or not hmac.compare_digest(_signature(payload), signature):
        return None
    try:
        claims = json.loads(_b64decode(payload))
        if int(claims["exp"]) <= time.time():
            return None
        return int(claims["sub"])
    except (KeyError, TypeError, ValueError):
        return None


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def new_refresh_token() -> tuple[str, str]:
    """Return ``(raw token for the client, hash for the database)``."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_refresh_token(raw)
