"""Contract tests for GET /insights/summary."""

from datetime import timedelta

import pytest

from fakes import make_todo
from src.core.database import utcnow

DAY = timedelta(days=1)


def empty_summary(session):
    session.scalars_results = [[], [], []]  # created, completed, open


async def test_summary_aggregates_the_window(client, session, as_user):
    as_user()
    now = utcnow()

    on_time = make_todo(
        todo_id=1,
        is_completed=True,
        completed_at=now,
        due_date=now + DAY,
    )
    overdue = make_todo(
        todo_id=2,
        is_completed=False,
        completed_at=None,
        due_date=now - 2 * DAY,
    )
    late = make_todo(
        todo_id=3,
        is_completed=True,
        completed_at=now,
        due_date=now - DAY,
    )
    # Third query is "open todos" only, so it must not include the completed rows.
    session.scalars_results = [[on_time, overdue, late], [on_time, late], [overdue]]

    response = await client.get("/insights/summary")

    assert response.status_code == 200
    body = response.json()
    assert body["range"] == "7d"
    assert body["period_days"] == 7
    assert body["total"] == 3
    assert body["completed"] == 2
    assert body["completion_rate"] == 66.7
    assert body["overdue"] == 1
    assert body["on_time"] == 1  # only `on_time` was completed before its due date
    assert body["tasks_per_day"] == 0.3
    assert body["current_streak"] == 1

    assert len(body["days"]) == 7
    today = body["days"][-1]
    assert today["completed"] == 2
    assert today["date"] == now.date().isoformat()


async def test_summary_is_zeroed_without_data(client, session, as_user):
    as_user()
    empty_summary(session)

    response = await client.get("/insights/summary", params={"range": "30d"})

    assert response.status_code == 200
    body = response.json()
    assert body["period_days"] == 30
    assert body["total"] == 0
    assert body["completed"] == 0
    assert body["completion_rate"] == 0.0
    assert body["current_streak"] == 0
    assert len(body["days"]) == 30


async def test_streak_counts_consecutive_days(client, session, as_user):
    as_user()
    now = utcnow()

    completed_days = [
        make_todo(
            todo_id=index + 1,
            is_completed=True,
            completed_at=now - index * DAY,
            due_date=now + DAY,
        )
        for index in range(3)
    ]
    # Three consecutive completion days; the day before that is empty.
    session.scalars_results = [completed_days, completed_days, []]

    response = await client.get("/insights/summary")

    assert response.status_code == 200
    assert response.json()["current_streak"] == 3


@pytest.mark.parametrize(
    ("value", "detail"),
    [
        ("week", "range must look like 7d or 30d"),
        ("7days", "range must look like 7d or 30d"),
        ("0d", "range must be between 1 and 365 days"),
        ("366d", "range must be between 1 and 365 days"),
    ],
)
async def test_summary_rejects_bad_ranges(client, as_user, value, detail):
    as_user()

    response = await client.get("/insights/summary", params={"range": value})

    assert response.status_code == 400
    assert response.json()["detail"] == detail
