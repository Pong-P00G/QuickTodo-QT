"""Contract tests for GET /sync."""

from datetime import datetime, timedelta, timezone

from fakes import make_subtask, make_todo
from src.api.v1.sync import LIMIT, _decode_cursor, _encode_cursor
from src.core.database import utcnow
from src.models import TodoTag


def compiled(statement) -> str:
    return str(statement.compile(compile_kwargs={"literal_binds": True}))


async def test_empty_sync_returns_an_empty_page(client, session, as_user):
    as_user()
    session.scalars_result = []

    response = await client.get("/sync")

    assert response.status_code == 200
    body = response.json()
    assert body["todos"] == []
    assert body["subtasks"] == []
    assert body["todo_tags"] == []
    assert body["meta"]["has_more"] is False

    cursor = _decode_cursor(body["meta"]["next_cursor"])
    assert cursor.tzinfo is not None
    assert cursor > datetime(2020, 1, 1, tzinfo=timezone.utc)


async def test_sync_includes_tombstones_and_children(client, session, as_user):
    as_user()
    now = utcnow()
    todo = make_todo(todo_id=1, deleted_at=now)
    subtask = make_subtask(subtask_id=9, todo_id=1)
    link = TodoTag(todo_tag_id=4, todo_id=1, tag_id=2, created_at=now)
    session.scalars_results = [[todo], [subtask], [link]]

    response = await client.get("/sync")

    assert response.status_code == 200
    body = response.json()
    assert body["todos"][0]["todo_id"] == 1
    assert body["todos"][0]["deleted_at"] is not None
    assert body["subtasks"][0]["subtask_id"] == 9
    assert body["todo_tags"][0]["tag_id"] == 2
    # Deletes are replayed, so the query must not filter tombstones out.
    assert "deleted_at IS NULL" not in compiled(session.statements[0])


async def test_sync_pages_at_the_limit_with_a_row_cursor(client, session, as_user):
    as_user()
    base = utcnow() - timedelta(hours=2)
    todos = [
        make_todo(
            todo_id=index,
            title=f"Task {index}",
            created_at=base + timedelta(seconds=index),
            updated_at=base + timedelta(seconds=index),
        )
        for index in range(1, LIMIT + 2)  # one more than the page size
    ]
    session.scalars_results = [todos]

    response = await client.get("/sync")

    assert response.status_code == 200
    body = response.json()
    assert len(body["todos"]) == LIMIT
    assert body["meta"]["has_more"] is True

    last_delivered = todos[LIMIT - 1]
    assert _decode_cursor(body["meta"]["next_cursor"]) == last_delivered.updated_at


async def test_sync_since_and_cursor_lower_bound_the_query(client, session, as_user):
    as_user()
    session.scalars_result = []
    since = datetime(2026, 1, 1, tzinfo=timezone.utc)
    cursor = _encode_cursor(datetime(2026, 6, 1, tzinfo=timezone.utc))

    response = await client.get(
        "/sync",
        params={"since": since.isoformat(), "cursor": cursor},
    )

    assert response.status_code == 200
    query = compiled(session.statements[0])
    assert "todos.updated_at >" in query
    # The cursor is later than `since`, so it becomes the threshold.
    assert "2026-06-01" in query


async def test_sync_rejects_an_invalid_cursor(client, as_user):
    as_user()

    response = await client.get("/sync", params={"cursor": "!!!"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid cursor"


def test_cursor_round_trips_and_assumes_utc_when_naive():
    aware = datetime(2026, 3, 4, 5, 6, 7, tzinfo=timezone.utc)

    assert _decode_cursor(_encode_cursor(aware)) == aware

    naive = datetime(2026, 3, 4, 5, 6, 7)
    assert _decode_cursor(_encode_cursor(naive)) == naive.replace(tzinfo=timezone.utc)
