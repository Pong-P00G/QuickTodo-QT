"""Contract tests for /notifications and /devices."""

from fakes import make_device, make_notification


def compiled(statement) -> str:
    return str(statement.compile(compile_kwargs={"literal_binds": True}))


async def test_list_notifications_returns_meta_unread_count(client, session, as_user):
    as_user()
    session.scalars_result = [
        make_notification(notification_id=1, title="Due soon"),
        make_notification(notification_id=2, title="Overdue", is_read=True),
    ]
    session.scalar_result = 1

    response = await client.get("/notifications")

    assert response.status_code == 200
    body = response.json()
    assert [row["notification_id"] for row in body["data"]] == [1, 2]
    assert body["meta"]["unread_count"] == 1
    assert "notifications.user_id = 7" in compiled(session.statements[0])


async def test_list_notifications_unread_only_filters(client, session, as_user):
    as_user()
    session.scalars_result = [make_notification()]
    session.scalar_result = 0

    response = await client.get("/notifications", params={"unread_only": True})

    assert response.status_code == 200
    assert "is_read" in compiled(session.statements[0])


async def test_list_notifications_defaults_unread_count_to_zero(client, session, as_user):
    as_user()
    session.scalars_result = []
    session.scalar_result = None  # COUNT returns no row in the fake

    response = await client.get("/notifications")

    assert response.status_code == 200
    assert response.json()["meta"]["unread_count"] == 0


async def test_mark_notification_read(client, session, as_user):
    as_user()
    notification = make_notification()
    session.scalar_result = notification

    response = await client.patch("/notifications/1/read")

    assert response.status_code == 200
    assert notification.is_read is True
    assert response.json()["is_read"] is True
    assert session.commits == 1


async def test_mark_notification_read_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.patch("/notifications/99/read")

    assert response.status_code == 404
    assert response.json()["detail"] == "Notification not found"


async def test_mark_all_read_reports_rowcount(client, session, as_user):
    as_user()
    session.execute_result = [1, 2, 3]

    response = await client.post("/notifications/read-all")

    assert response.status_code == 200
    assert response.json() == {"updated": 3}
    assert session.commits == 1


async def test_register_device_creates_a_row(client, session, as_user):
    as_user()
    session.scalar_result = None  # no existing device for this identifier

    response = await client.post(
        "/devices",
        json={"device_identifier": "install-abc", "platform": "ios", "push_token": "token-1"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == 7
    assert body["device_identifier"] == "install-abc"
    assert session.added[0].device_identifier == "install-abc"
    assert session.commits == 1


async def test_register_device_updates_an_existing_install(client, session, as_user):
    as_user()
    device = make_device()
    session.scalar_result = device

    response = await client.post(
        "/devices",
        json={"device_identifier": "install-abc", "platform": "android", "push_token": "new-token"},
    )

    assert response.status_code == 201
    assert device.platform == "android"
    assert device.push_token == "new-token"
    assert device.updated_at is not None
    # Re-registering must not insert a duplicate device row.
    assert session.added == []
    assert session.commits == 1
