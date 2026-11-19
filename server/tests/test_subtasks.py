"""Contract tests for the subtask endpoints (nested under a todo)."""

from fakes import make_subtask, make_todo


async def test_list_subtasks_requires_an_owned_todo(client, session, as_user):
    as_user()
    session.scalar_results = [make_todo()]
    session.scalars_result = [make_subtask(subtask_id=1), make_subtask(subtask_id=2, title="Second")]

    response = await client.get("/todos/1/subtasks")

    assert response.status_code == 200
    assert [row["subtask_id"] for row in response.json()] == [1, 2]


async def test_list_subtasks_404s_for_another_users_todo(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.get("/todos/99/subtasks")

    assert response.status_code == 404
    assert response.json()["detail"] == "Todo not found"


async def test_create_subtask_uses_the_path_todo(client, session, as_user):
    as_user()
    session.scalar_results = [make_todo(todo_id=5)]

    response = await client.post("/todos/5/subtasks", json={"title": "Write the intro"})

    assert response.status_code == 201
    body = response.json()
    assert body["todo_id"] == 5
    assert body["title"] == "Write the intro"
    assert body["is_completed"] is False
    assert session.added[0].todo_id == 5
    assert session.commits == 1


async def test_create_subtask_is_scoped_to_the_owner(client, session, as_user):
    as_user()
    session.scalar_result = None  # parent todo belongs to someone else

    response = await client.post("/todos/99/subtasks", json={"title": "Nope"})

    assert response.status_code == 404
    assert session.added == []
    assert session.commits == 0


async def test_update_subtask_can_complete_it(client, session, as_user):
    as_user()
    subtask = make_subtask()
    session.scalar_result = subtask

    response = await client.patch("/subtasks/1", json={"title": "Renamed", "is_completed": True})

    assert response.status_code == 200
    assert subtask.title == "Renamed"
    assert subtask.is_completed is True
    assert session.commits == 1


async def test_update_subtask_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.patch("/subtasks/99", json={"title": "Nope"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Subtask not found"


async def test_delete_subtask_removes_the_row(client, session, as_user):
    as_user()
    subtask = make_subtask()
    session.scalar_result = subtask

    response = await client.delete("/subtasks/1")

    assert response.status_code == 204
    assert session.deleted == [subtask]
    assert session.commits == 1
