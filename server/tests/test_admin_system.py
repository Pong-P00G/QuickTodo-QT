"""Contract tests for /admin/system and /admin/sessions."""

from fakes import make_refresh_row, make_user
from src.models.user import UserRoleEnum

ADMIN = make_user(user_id=1, role=UserRoleEnum.ADMIN)
OTHER = make_user(user_id=2)


async def test_system_status_for_admin(client, session, as_user):
    as_user(ADMIN)
    # Alembic revision, then the active-session count.
    session.scalar_results = ["f4b8d2c6a1e9", 3]

    response = await client.get("/admin/system")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database_ok"] is True
    assert body["schema_revision"] == "f4b8d2c6a1e9"
    assert body["active_sessions"] == 3
    assert isinstance(body["firebase_configured"], bool)
    assert body["uptime_seconds"] >= 0
    # The connection target is reported without credentials.
    assert body["database_target"].startswith("postgresql+asyncpg://")


async def test_system_status_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.get("/admin/system")

    assert response.status_code == 403


async def test_list_sessions_for_admin(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [(make_refresh_row(), "ada@example.com")]

    response = await client.get("/admin/sessions")

    assert response.status_code == 200
    rows = response.json()
    assert rows[0]["email"] == "ada@example.com"
    assert rows[0]["refresh_token_id"] == 42
    assert rows[0]["device_id"] == "device-1"


async def test_list_sessions_filters_by_search(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = []

    response = await client.get("/admin/sessions", params={"q": "ada"})

    assert response.status_code == 200
    statement = str(session.statements[-1]).lower()
    assert "users.email" in statement and "users.username" in statement
    # Only tokens that can still mint an access token.
    assert "revoked_at is null" in statement


async def test_revoke_session_for_admin(client, session, as_user):
    as_user(ADMIN)
    row = make_refresh_row()
    session.get_result = row

    response = await client.delete(f"/admin/sessions/{row.refresh_token_id}")

    assert response.status_code == 204
    assert row.revoked_at is not None
    assert session.commits == 1


async def test_revoke_session_not_found(client, session, as_user):
    as_user(ADMIN)
    session.get_result = None

    response = await client.delete("/admin/sessions/999")

    assert response.status_code == 404


async def test_revoke_session_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.delete("/admin/sessions/42")

    assert response.status_code == 403
