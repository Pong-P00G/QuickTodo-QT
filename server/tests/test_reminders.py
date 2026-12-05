"""Contract tests for /reminders."""

from datetime import timedelta

from src.core.database import utcnow

from fakes import make_project, make_reminder, make_todo


async def test_create_reminder(client, session, as_user):
    as_user()
    session.scalar_result = make_todo()

    response = await client.post(
        "/reminders/",
        json={
            "todo_id": 1,
            "title": "Take the trash out",
            "message": "Bin goes to the curb tonight.",
            "remind_at": "2026-12-03T20:00:00+07:00",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Take the trash out"
    assert body["message"] == "Bin goes to the curb tonight."
    assert body["is_active"] is True
    assert session.added[0].user_id == 7
    assert session.commits == 1


async def test_create_daily_routine(client, session, as_user):
    as_user()
    session.scalar_result = make_todo()

    response = await client.post(
        "/reminders/",
        json={
            "todo_id": 1,
            "remind_at": "2026-12-10T08:00:00+07:00",
            "is_daily": True,
        },
    )

    assert response.status_code == 201
    assert response.json()["is_daily"] is True
    assert session.added[0].is_daily is True


async def test_create_daily_routine_in_the_past_starts_tomorrow(client, session, as_user):
    as_user()
    session.scalar_result = make_todo()

    response = await client.post(
        "/reminders/",
        json={
            "todo_id": 1,
            "remind_at": (utcnow() - timedelta(hours=1)).isoformat(),
            "is_daily": True,
        },
    )

    assert response.status_code == 201
    assert session.added[0].remind_at > utcnow()


async def test_create_project_reminder_derives_title(client, session, as_user):
    as_user()
    session.scalar_result = make_project(project_name="Workload")

    response = await client.post(
        "/reminders/",
        json={"project_id": 1, "remind_at": "2026-12-03T20:00:00+07:00"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Workload"
    assert body["project_id"] == 1
    assert body["todo_id"] is None
    assert session.added[0].user_id == 7


async def test_create_reminder_requires_exactly_one_target(client, session, as_user):
    as_user()

    empty = await client.post(
        "/reminders/", json={"remind_at": "2026-12-03T20:00:00+07:00"}
    )
    both = await client.post(
        "/reminders/",
        json={
            "todo_id": 1,
            "project_id": 1,
            "remind_at": "2026-12-03T20:00:00+07:00",
        },
    )

    assert empty.status_code == 422
    assert both.status_code == 422
    assert session.added == []


async def test_create_reminder_404s_when_project_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.post(
        "/reminders/",
        json={"project_id": 99, "remind_at": "2026-12-03T20:00:00+07:00"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"
    assert session.commits == 0


async def test_create_reminder_404s_when_todo_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.post(
        "/reminders/",
        json={
            "todo_id": 99,
            "title": "Orphaned reminder",
            "remind_at": "2026-12-03T20:00:00+07:00",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Todo not found"
    assert session.commits == 0


async def test_list_reminders_includes_dismissed(client, session, as_user):
    as_user()
    # Dismissed rows come back too, so the archive survives a reload.
    session.scalars_result = [
        make_reminder(reminder_id=1, title="Morning"),
        make_reminder(reminder_id=2, title="Evening", is_active=False),
    ]

    response = await client.get("/reminders/")

    assert response.status_code == 200
    body = response.json()
    assert [(row["reminder_id"], row["is_active"]) for row in body] == [
        (1, True),
        (2, False),
    ]
    assert "reminders.is_active IS true" not in str(session.statements[0])
    assert session.commits == 0


async def test_list_reminders_empty(client, session, as_user):
    as_user()
    session.scalars_result = []

    response = await client.get("/reminders/")

    assert response.status_code == 200
    assert response.json() == []


async def test_get_reminder(client, session, as_user):
    as_user()
    session.scalar_result = make_reminder(reminder_id=1)

    response = await client.get("/reminders/1")

    assert response.status_code == 200
    body = response.json()
    assert body["reminder_id"] == 1
    assert body["title"] == "Take the trash out"


async def test_get_reminder_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.get("/reminders/99")

    assert response.status_code == 404
    assert response.json()["detail"] == "Reminder not found"


async def test_update_reminder(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1)
    session.scalar_result = reminder

    response = await client.patch(
        "/reminders/1",
        json={"title": "Take the recycling out", "is_active": False},
    )

    assert response.status_code == 200
    assert reminder.title == "Take the recycling out"
    assert reminder.is_active is False
    assert session.commits == 1


async def test_update_reminder_accepts_full_target_pair(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1, todo_id=1, project_id=None)
    session.scalar_results = [reminder, make_todo(todo_id=2)]

    response = await client.patch(
        "/reminders/1",
        json={
            "todo_id": 2,
            "project_id": None,
            "remind_at": "2026-12-04T09:00:00+07:00",
        },
    )

    assert response.status_code == 200
    assert reminder.todo_id == 2
    assert reminder.project_id is None


async def test_update_reminder_switches_to_project(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1, todo_id=1, project_id=None)
    session.scalar_results = [reminder, make_project(project_id=9)]

    response = await client.patch(
        "/reminders/1", json={"todo_id": None, "project_id": 9}
    )

    assert response.status_code == 200
    assert reminder.project_id == 9
    assert reminder.todo_id is None


async def test_update_reminder_rejects_two_targets(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1)
    session.scalar_result = reminder

    response = await client.patch(
        "/reminders/1", json={"todo_id": 1, "project_id": 2}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Pick a task or a project"


async def test_update_reminder_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.patch("/reminders/99", json={"title": "X"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Reminder not found"
    assert session.commits == 0


async def test_due_reminders_fire_once(client, session, as_user):
    as_user()
    reminder = make_reminder(remind_at=utcnow(), sent_at=None)
    session.scalars_result = [reminder]

    response = await client.get("/reminders/due")

    assert response.status_code == 200
    assert [row["reminder_id"] for row in response.json()] == [1]
    assert reminder.sent_at is not None
    assert session.commits == 1


async def test_daily_routine_rolls_forward_after_firing(client, session, as_user):
    as_user()
    two_days_ago = utcnow() - timedelta(days=2)
    reminder = make_reminder(remind_at=two_days_ago, is_daily=True)
    session.scalars_result = [reminder]

    response = await client.get("/reminders/due")

    assert response.status_code == 200
    assert [row["reminder_id"] for row in response.json()] == [1]
    # The missed days are skipped and the next future run is armed.
    assert reminder.remind_at > utcnow()
    assert reminder.remind_at - two_days_ago >= timedelta(days=3)
    assert reminder.sent_at is not None

    session.scalars_result = []
    again = await client.get("/reminders/due")

    assert again.status_code == 200
    assert again.json() == []


async def test_due_reminders_empty_does_not_commit(client, session, as_user):
    as_user()
    session.scalars_result = []

    response = await client.get("/reminders/due")

    assert response.status_code == 200
    assert response.json() == []
    assert session.commits == 0


async def test_update_remind_at_rearms_the_alert(client, session, as_user):
    as_user()
    reminder = make_reminder(sent_at=utcnow())
    session.scalar_result = reminder

    response = await client.patch(
        "/reminders/1", json={"remind_at": "2026-12-04T09:00:00+07:00"}
    )

    assert response.status_code == 200
    assert reminder.sent_at is None
    assert session.commits == 1


async def test_update_reminder_restores_dismissed_row(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1, is_active=False)
    session.scalar_result = reminder

    response = await client.patch("/reminders/1", json={"is_active": True})

    assert response.status_code == 200
    assert reminder.is_active is True
    assert "reminders.is_active IS true" not in str(session.statements[0])
    assert session.commits == 1


async def test_update_reminder_restore_rearms_alert(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1, is_active=False, sent_at=utcnow())
    session.scalar_result = reminder

    response = await client.patch("/reminders/1", json={"is_active": True})

    assert response.status_code == 200
    assert reminder.sent_at is None


async def test_delete_reminder_deactivates(client, session, as_user):
    as_user()
    reminder = make_reminder(reminder_id=1)
    session.scalar_result = reminder

    response = await client.delete("/reminders/1")

    assert response.status_code == 204
    assert reminder.is_active is False
    assert session.commits == 1


async def test_delete_reminder_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.delete("/reminders/99")

    assert response.status_code == 404
    assert response.json()["detail"] == "Reminder not found"
    assert session.commits == 0
