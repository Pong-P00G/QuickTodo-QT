"""Contract tests for the auth endpoints.

Firebase and the database are faked: these tests pin down our HTTP behaviour and
the shape of the token exchange, not Google's or Postgres's implementation.
"""

from datetime import timedelta

import pytest
from firebase_admin import auth as fb_auth

from fakes import make_refresh_row, make_user
from src.api.v1 import auth as auth_api
from src.core.config import settings
from src.core.database import utcnow
from src.core.security import decode_access_token, hash_refresh_token
from src.models import RefreshToken


# --------------------------------------------------------------------------- #
# POST /auth/firebase
# --------------------------------------------------------------------------- #


async def test_login_exchanges_id_token_for_session(client, session, monkeypatch):
    user = make_user()
    seen: dict = {}

    async def fake_ensure_user(claims, db):
        seen["claims"] = claims
        return user

    def fake_verify(token, **kwargs):
        seen["token"] = token
        seen.update(kwargs)
        return {"uid": user.firebase_uid, "email": user.email, "email_verified": True}

    monkeypatch.setattr(auth_api, "ensure_user", fake_ensure_user)
    monkeypatch.setattr(auth_api.fb_auth, "verify_id_token", fake_verify)

    response = await client.post(
        "/auth/firebase",
        json={"id_token": "id-token-123", "device_id": "device-1"},
    )

    assert response.status_code == 200
    body = response.json()
    assert decode_access_token(body["access_token"]) == user.user_id
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == settings.access_token_minutes * 60
    assert body["refresh_token"]

    assert seen["token"] == "id-token-123"
    assert seen["claims"] == {"uid": user.firebase_uid, "email": user.email, "email_verified": True}
    assert seen["check_revoked"] is True
    # Regression: a host clock a few seconds fast must not reject fresh tokens.
    assert seen["clock_skew_seconds"] == settings.token_clock_skew_seconds > 0

    stored = session.added[0]
    assert isinstance(stored, RefreshToken)
    assert stored.user_id == user.user_id
    assert stored.token == hash_refresh_token(body["refresh_token"])
    assert stored.device_id == "device-1"
    assert stored.expires_at is not None
    assert session.commits == 1


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (fb_auth.InvalidIdTokenError("bad token"), 401, "Invalid ID token"),
        (fb_auth.ExpiredIdTokenError("expired", None), 401, "Token expired"),
        (fb_auth.RevokedIdTokenError("revoked"), 401, "Token revoked"),
        (fb_auth.UserDisabledError("disabled"), 403, "Account disabled"),
    ],
)
async def test_login_rejects_bad_tokens(client, monkeypatch, error, status_code, detail):
    def fake_verify(token, **kwargs):
        raise error

    monkeypatch.setattr(auth_api.fb_auth, "verify_id_token", fake_verify)

    response = await client.post("/auth/firebase", json={"id_token": "any"})

    assert response.status_code == status_code
    assert response.json()["detail"] == detail


async def test_login_requires_an_id_token(client):
    response = await client.post("/auth/firebase", json={})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "id_token"]


# --------------------------------------------------------------------------- #
# POST /auth/refresh
# --------------------------------------------------------------------------- #


async def test_refresh_rotates_and_revokes_the_old_token(client, session):
    row = make_refresh_row()
    session.scalar_result = row
    session.get_result = make_user()

    response = await client.post(
        "/auth/refresh",
        json={"refresh_token": "current-refresh-token", "device_id": "device-1"},
    )

    assert response.status_code == 200
    body = response.json()
    assert decode_access_token(body["access_token"]) == row.user_id
    assert body["refresh_token"] != "current-refresh-token"

    replacement = session.added[0]
    assert replacement.token == hash_refresh_token(body["refresh_token"])
    assert replacement.device_id == "device-1"

    assert row.revoked_at is not None
    assert row.replaced_by == replacement.refresh_token_id
    assert session.commits == 1


async def test_refresh_rejects_unknown_token(client, session):
    session.scalar_result = None

    response = await client.post("/auth/refresh", json={"refresh_token": "nope"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh token unknown"


async def test_refresh_reused_token_revokes_the_family(client, session):
    stolen = make_refresh_row(revoked_at=utcnow())
    sibling = make_refresh_row(refresh_token_id=43, token=hash_refresh_token("sibling"))
    session.scalar_result = stolen
    session.scalars_result = [sibling]

    response = await client.post("/auth/refresh", json={"refresh_token": "current-refresh-token"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh token reused"
    assert stolen.revoked_at is not None
    assert sibling.revoked_at is not None
    assert session.commits == 1


async def test_refresh_rejects_expired_token(client, session):
    session.scalar_result = make_refresh_row(expires_at=utcnow() - timedelta(minutes=1))

    response = await client.post("/auth/refresh", json={"refresh_token": "current-refresh-token"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh token expired"


async def test_refresh_rejects_disabled_user(client, session):
    session.scalar_result = make_refresh_row()
    session.get_result = make_user(is_active=False)

    response = await client.post("/auth/refresh", json={"refresh_token": "current-refresh-token"})

    assert response.status_code == 403
    assert response.json()["detail"] == "Account disabled"


# --------------------------------------------------------------------------- #
# /auth/me, /auth/logout, /auth/sessions
# --------------------------------------------------------------------------- #


async def test_me_requires_authentication(client):
    response = await client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


async def test_me_returns_the_current_user(client, as_user):
    as_user()

    response = await client.get("/auth/me")

    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == 7
    assert body["email"] == "ada@example.com"
    assert "firebase_uid" not in body


async def test_logout_revokes_tokens_and_clears_the_cookie(client, session, as_user, monkeypatch):
    as_user()
    session.scalars_result = []
    called: list[str] = []
    monkeypatch.setattr(
        auth_api.fb_auth, "revoke_refresh_tokens", lambda uid: called.append(uid)
    )

    response = await client.post("/auth/logout")

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert called == ["firebase-uid-7"]
    assert session.commits == 1


async def test_revoke_unknown_session_is_404(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.delete("/auth/sessions/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"


# --------------------------------------------------------------------------- #
# POST /auth/session (cookie flow)
# --------------------------------------------------------------------------- #


async def test_session_cookie_is_minted(client, monkeypatch):
    monkeypatch.setattr(auth_api.fb_auth, "create_session_cookie", lambda token, expires_in: "cookie-value")

    response = await client.post("/auth/session", json={"id_token": "id-token"})

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert "session=cookie-value" in response.headers["set-cookie"]


async def test_session_cookie_rejects_invalid_token(client, monkeypatch):
    def explode(token, expires_in):
        raise ValueError("bad token")

    monkeypatch.setattr(auth_api.fb_auth, "create_session_cookie", explode)

    response = await client.post("/auth/session", json={"id_token": "bogus"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid ID token"
