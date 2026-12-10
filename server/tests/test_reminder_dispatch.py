"""Contract tests for the background reminder push dispatcher."""

from datetime import timedelta

from fakes import FakeSession, make_device, make_reminder
from src.core import reminder_dispatch
from src.core.database import utcnow


def _enable_push(monkeypatch, sender):
    monkeypatch.setattr(reminder_dispatch, "push_available", lambda: True)
    monkeypatch.setattr(reminder_dispatch, "send_push_to_tokens", sender)


async def test_dispatch_pushes_due_reminder_and_consumes_it(monkeypatch):
    now = utcnow()
    reminder = make_reminder(remind_at=now - timedelta(minutes=1))
    session = FakeSession()
    session.scalars_results = [[reminder], [make_device()]]
    calls = []

    def sender(tokens, title, body, data):
        calls.append((tokens, title, body, data))
        return 1, set()

    _enable_push(monkeypatch, sender)

    delivered = await reminder_dispatch.dispatch_due_reminders(session, now)

    assert delivered == 1
    assert reminder.sent_at == now
    assert calls[0][0] == ["old-token"]
    assert calls[0][1] == reminder.title
    assert calls[0][3]["reminder_id"] == str(reminder.reminder_id)
    assert session.commits == 1


async def test_dispatch_rolls_daily_reminder_forward(monkeypatch):
    now = utcnow()
    reminder = make_reminder(
        is_daily=True,
        remind_at=now - timedelta(days=3),
    )
    session = FakeSession()
    session.scalars_results = [[reminder], [make_device()]]

    _enable_push(monkeypatch, lambda *args: (1, set()))

    delivered = await reminder_dispatch.dispatch_due_reminders(session, now)

    assert delivered == 1
    assert reminder.sent_at == now
    assert reminder.remind_at > now
    assert reminder.remind_at <= now + timedelta(days=1)


async def test_dispatch_leaves_reminder_due_when_no_device_can_receive(monkeypatch):
    now = utcnow()
    reminder = make_reminder(remind_at=now - timedelta(minutes=5))
    session = FakeSession()
    session.scalars_results = [[reminder], []]
    calls = []

    _enable_push(monkeypatch, lambda *args: calls.append(args) or (0, set()))

    delivered = await reminder_dispatch.dispatch_due_reminders(session, now)

    assert delivered == 0
    assert reminder.sent_at is None
    assert calls == []


async def test_dispatch_clears_dead_push_tokens(monkeypatch):
    now = utcnow()
    reminder = make_reminder(
        is_daily=True,
        remind_at=now - timedelta(hours=1),
    )
    session = FakeSession()
    session.scalars_results = [[reminder], [make_device(push_token="dead-token")]]

    _enable_push(monkeypatch, lambda *args: (0, {"dead-token"}))

    delivered = await reminder_dispatch.dispatch_due_reminders(session, now)

    assert delivered == 0
    assert reminder.sent_at is None
    assert "UPDATE devices" in str(session.statements[-1])
