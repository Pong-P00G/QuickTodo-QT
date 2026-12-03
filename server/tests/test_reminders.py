"""Contract tests for /reminders."""

from fakes import make_reminder, make_todo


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


async def test_list_reminders_returns_active_only(client, session, as_user):
    as_user()
    session.scalars_result = [
        make_reminder(reminder_id=1, title="Morning"),
        make_reminder(reminder_id=2, title="Evening"),
        make_reminder(reminder_id=3, title="Archived", is_active=False),
    ]

    response = await client.get("/reminders/")

    assert response.status_code == 200
    body = response.json()
    assert [row["reminder_id"] for row in body] == [1, 2]
    assert "reminders.user_id = 7" in str(session.statements[0])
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


async def test_update_reminder_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.patch("/reminders/99", json={"title": "X"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Reminder not found"
    assert session.commits == 0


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
