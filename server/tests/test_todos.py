"""Contract tests for the /todos endpoints."""

from datetime import timedelta

from fakes import make_todo
from src.core.database import utcnow


def compiled(statement) -> str:
    return str(statement.compile(compile_kwargs={"literal_binds": True}))


async def test_list_todos_scopes_to_the_user_and_hides_deleted(client, session, as_user):
    as_user()
    session.scalars_result = [make_todo(todo_id=1), make_todo(todo_id=2, title="Second")]

    response = await client.get("/todos")

    assert response.status_code == 200
    assert [row["todo_id"] for row in response.json()] == [1, 2]
    query = compiled(session.statements[0])
    assert "todos.user_id = 7" in query
    assert "todos.deleted_at IS NULL" in query


async def test_list_todos_requires_authentication(client):
    response = await client.get("/todos")

    assert response.status_code == 401


async def test_list_todos_rejects_unknown_status(client, as_user):
    as_user()

    response = await client.get("/todos", params={"status": "todo,nope"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown status: nope"


async def test_get_todo_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.get("/todos/99")

    assert response.status_code == 404
    assert response.json()["detail"] == "Todo not found"


async def test_create_todo_uses_the_authenticated_user(client, session, as_user):
    as_user()

    response = await client.post("/todos", json={"title": "Buy milk"})

    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == 7
    assert body["title"] == "Buy milk"
    assert body["priority"] == 2
    assert body["is_completed"] is False
    assert body["completed_at"] is None

    stored = session.added[0]
    assert stored.user_id == 7
    assert session.commits == 1


async def test_create_completed_todo_sets_completed_at(client, as_user):
    as_user()

    response = await client.post("/todos", json={"title": "Done already", "is_completed": True})

    assert response.status_code == 201
    assert response.json()["completed_at"] is not None


async def test_create_todo_rejects_unknown_project(client, session, as_user):
    as_user()
    session.scalar_result = None  # project ownership lookup finds nothing

    response = await client.post("/todos", json={"title": "Orphan", "project_id": 99})

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown project"
    assert session.commits == 0


async def test_create_todo_rejects_unknown_tag(client, session, as_user):
    as_user()
    session.scalars_result = [1]  # only tag 1 is owned

    response = await client.post("/todos", json={"title": "Tagged", "tag_ids": [1, 99]})

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown tag: 99"
    assert session.commits == 0


async def test_create_todo_attaches_owned_tags(client, session, as_user):
    as_user()
    session.scalars_result = [1, 2]

    response = await client.post("/todos", json={"title": "Tagged", "tag_ids": [1, 1, 2]})

    assert response.status_code == 201
    links = [row for row in session.added if row.__tablename__ == "todo_tags"]
    assert sorted(link.tag_id for link in links) == [1, 2]
    assert len(links) == 2  # duplicate tag ids are collapsed


async def test_update_todo_sets_and_clears_completed_at(client, session, as_user):
    as_user()
    todo = make_todo()
    session.scalar_result = todo

    response = await client.patch("/todos/1", json={"title": "Renamed", "is_completed": True})

    assert response.status_code == 200
    assert todo.title == "Renamed"
    assert todo.completed_at is not None

    session.scalar_result = todo
    response = await client.patch("/todos/1", json={"is_completed": False})

    assert response.status_code == 200
    assert todo.completed_at is None


async def test_update_todo_rejects_unknown_project(client, session, as_user):
    as_user()
    session.scalar_results = [make_todo(), None]

    response = await client.patch("/todos/1", json={"project_id": 99})

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown project"


async def test_delete_todo_is_a_soft_delete(client, session, as_user):
    as_user()
    todo = make_todo()
    session.scalar_result = todo

    response = await client.delete("/todos/1")

    assert response.status_code == 204
    assert todo.deleted_at is not None
    assert utcnow() - todo.deleted_at < timedelta(seconds=5)
    # Tombstones must survive so /sync can replay the delete.
    assert session.deleted == []
    assert session.commits == 1


async def test_attach_tag_creates_the_link(client, session, as_user):
    as_user()
    todo = make_todo()
    session.scalar_results = [todo, 5, None]  # todo, owned tag, no existing link

    response = await client.post("/todos/1/tags/5")

    assert response.status_code == 201
    link = session.added[0]
    assert link.todo_id == todo.todo_id
    assert link.tag_id == 5


async def test_detach_tag_404s_when_not_attached(client, session, as_user):
    as_user()
    session.scalar_results = [make_todo(), None]

    response = await client.delete("/todos/1/tags/5")

    assert response.status_code == 404
    assert response.json()["detail"] == "Tag not attached"
