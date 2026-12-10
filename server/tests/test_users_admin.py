"""Contract tests for the /admin/users endpoints."""

from fakes import make_user
from src.models.user import UserRoleEnum

ADMIN = make_user(user_id=1, role=UserRoleEnum.ADMIN)
OTHER = make_user(user_id=2)


async def test_list_users_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.get("/admin/users")

    assert response.status_code == 403


async def test_list_users_returns_all_for_admin(client, session, as_user):
    as_user(ADMIN)
    session.scalars_result = [OTHER, ADMIN]

    response = await client.get("/admin/users")

    assert response.status_code == 200
    assert [row["user_id"] for row in response.json()] == [2, 1]
    # Admin view includes the Firebase UID.
    assert response.json()[0]["firebase_uid"] == "firebase-uid-7"


async def test_update_user_role_and_state(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER

    response = await client.patch(
        "/admin/users/2", json={"role": "admin", "is_active": False}
    )

    assert response.status_code == 200
    assert OTHER.role == UserRoleEnum.ADMIN
    assert OTHER.is_active is False
    assert session.commits == 1


async def test_update_user_not_found(client, session, as_user):
    as_user(ADMIN)
    session.get_result = None

    response = await client.patch("/admin/users/999", json={"role": "admin"})

    assert response.status_code == 404


async def test_admin_cannot_change_own_role_or_state(client, session, as_user):
    as_user(ADMIN)

    for payload in ({"role": "user"}, {"is_active": False}):
        response = await client.patch(f"/admin/users/{ADMIN.user_id}", json=payload)
        assert response.status_code == 409


async def test_stats_aggregates_workspace_totals(client, session, as_user):
    as_user(ADMIN)
    # total users, active, admins, new in 7d, tasks, completed, overdue,
    # active reminders, active projects
    session.scalar_results = [10, 8, 2, 3, 100, 40, 5, 6, 7]

    response = await client.get("/admin/stats")

    assert response.status_code == 200
    assert response.json() == {
        "total_users": 10,
        "active_users": 8,
        "disabled_users": 2,
        "admin_users": 2,
        "new_users_7d": 3,
        "total_todos": 100,
        "completed_todos": 40,
        "overdue_todos": 5,
        "active_reminders": 6,
        "active_projects": 7,
    }


async def test_stats_forbidden_for_non_admin(client, session, as_user):
    # A fresh user: another test promotes OTHER, and model instances are shared.
    as_user(make_user(user_id=9))

    response = await client.get("/admin/stats")

    assert response.status_code == 403


async def test_list_users_filters_by_search_role_and_status(client, session, as_user):
    as_user(ADMIN)
    session.scalars_result = [OTHER]

    response = await client.get(
        "/admin/users", params={"q": "ada", "role": "admin", "is_active": "true"}
    )

    assert response.status_code == 200
    assert [row["user_id"] for row in response.json()] == [2]
    statement = str(session.statements[0]).lower()
    # Search hits email or username; role and active state narrow the list.
    assert "users.email" in statement and "users.username" in statement
    assert "users.role" in statement
    assert "users.is_active" in statement


async def test_user_detail_includes_footprint_counts(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    # tasks, open, overdue, projects, tags, active reminders
    session.scalar_results = [12, 5, 2, 3, 4, 6]

    response = await client.get(f"/admin/users/{OTHER.user_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["todo_count"] == 12
    assert body["open_todo_count"] == 5
    # Completed is derived from total minus open.
    assert body["completed_todo_count"] == 7
    assert body["overdue_todo_count"] == 2
    assert body["project_count"] == 3
    assert body["tag_count"] == 4
    assert body["reminder_count"] == 6
    assert body["firebase_uid"] == "firebase-uid-7"


async def test_user_detail_not_found(client, session, as_user):
    as_user(ADMIN)
    session.get_result = None

    response = await client.get("/admin/users/999")

    assert response.status_code == 404


async def test_user_detail_forbidden_for_non_admin(client, session, as_user):
    as_user(make_user(user_id=9))

    response = await client.get(f"/admin/users/{OTHER.user_id}")

    assert response.status_code == 403


async def test_revoke_sessions_marks_refresh_tokens(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    session.execute_result = ["token-a", "token-b"]

    response = await client.post(f"/admin/users/{OTHER.user_id}/revoke-sessions")

    assert response.status_code == 200
    assert response.json() == {"revoked": 2}
    assert session.commits == 1
    assert "update refresh_tokens" in str(session.statements[-1]).lower()


async def test_revoke_sessions_requires_existing_user(client, session, as_user):
    as_user(ADMIN)
    session.get_result = None

    response = await client.post("/admin/users/999/revoke-sessions")

    assert response.status_code == 404


async def test_revoke_sessions_forbidden_for_non_admin(client, session, as_user):
    as_user(make_user(user_id=9))

    response = await client.post(f"/admin/users/{ADMIN.user_id}/revoke-sessions")

    assert response.status_code == 403
