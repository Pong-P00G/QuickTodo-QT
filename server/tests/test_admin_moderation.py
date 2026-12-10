"""Contract tests for admin project/tag/reminder moderation."""

from fakes import make_project, make_reminder, make_tag, make_user
from src.models import AdminAuditLog
from src.models.user import UserRoleEnum

ADMIN = make_user(user_id=1, role=UserRoleEnum.ADMIN)
OTHER = make_user(user_id=2)


def audit_actions(session):
    return [row.action for row in session.added if isinstance(row, AdminAuditLog)]


async def test_list_projects_with_owner_and_task_count(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [(make_project(), "ada@example.com", 3)]

    response = await client.get("/admin/projects", params={"q": "work"})

    assert response.status_code == 200
    row = response.json()[0]
    assert row["project_name"] == "Workload"
    assert row["task_count"] == 3
    statement = str(session.statements[-1]).lower()
    assert "projects.project_name" in statement
    assert "todos.deleted_at is null" in statement


async def test_delete_project_audits(client, session, as_user):
    as_user(ADMIN)
    project = make_project()
    session.get_result = project

    response = await client.delete(f"/admin/projects/{project.project_id}")

    assert response.status_code == 204
    assert project in session.deleted
    assert audit_actions(session) == ["project.deleted"]


async def test_list_tags_with_owner_and_task_count(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [(make_tag(), "ada@example.com", 2)]

    response = await client.get("/admin/tags")

    assert response.status_code == 200
    assert response.json()[0]["tag_name"] == "Urgent"
    assert response.json()[0]["task_count"] == 2


async def test_delete_tag_audits(client, session, as_user):
    as_user(ADMIN)
    tag = make_tag()
    session.get_result = tag

    response = await client.delete(f"/admin/tags/{tag.tag_id}")

    assert response.status_code == 204
    assert tag in session.deleted
    assert audit_actions(session) == ["tag.deleted"]


async def test_list_reminders_with_owner(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [(make_reminder(), "ada@example.com")]

    response = await client.get("/admin/reminders")

    assert response.status_code == 200
    assert response.json()[0]["title"] == "Take the trash out"
    assert response.json()[0]["email"] == "ada@example.com"


async def test_delete_reminder_audits(client, session, as_user):
    as_user(ADMIN)
    reminder = make_reminder()
    session.get_result = reminder

    response = await client.delete(f"/admin/reminders/{reminder.reminder_id}")

    assert response.status_code == 204
    assert reminder in session.deleted
    assert audit_actions(session) == ["reminder.deleted"]


async def test_moderation_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.get("/admin/projects")

    assert response.status_code == 403
