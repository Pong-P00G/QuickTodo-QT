"""Contract tests for the /tags endpoints."""

from sqlalchemy.exc import IntegrityError

from fakes import make_tag


def compiled(statement) -> str:
    return str(statement.compile(compile_kwargs={"literal_binds": True}))


async def test_list_tags_returns_task_counts(client, session, as_user):
    as_user()
    session.execute_result = [
        (make_tag(tag_id=1, tag_name="Admin"), 3),
        (make_tag(tag_id=2, tag_name="Errand"), 0),
    ]

    response = await client.get("/tags")

    assert response.status_code == 200
    body = response.json()
    assert [(row["tag_id"], row["task_count"]) for row in body] == [(1, 3), (2, 0)]
    assert "tags.user_id = 7" in compiled(session.statements[0])


async def test_create_tag_sets_the_owner(client, session, as_user):
    as_user()

    response = await client.post("/tags", json={"tag_name": "Deep work"})

    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == 7
    assert body["tag_name"] == "Deep work"
    assert session.added[0].user_id == 7
    assert session.commits == 1


async def test_create_tag_rejects_duplicate_name(client, session, as_user):
    as_user()
    session.flush_error = IntegrityError("insert", {}, Exception("duplicate key"))

    response = await client.post("/tags", json={"tag_name": "Urgent"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Tag name already exists"
    assert session.rollbacks == 1
    assert session.commits == 0


async def test_update_tag(client, session, as_user):
    as_user()
    tag = make_tag()
    session.scalar_result = tag

    response = await client.patch("/tags/1", json={"tag_name": "Later", "description": "Someday"})

    assert response.status_code == 200
    assert tag.tag_name == "Later"
    assert tag.description == "Someday"
    assert session.commits == 1


async def test_update_tag_rejects_duplicate_name(client, session, as_user):
    as_user()
    session.scalar_result = make_tag()
    session.flush_error = IntegrityError("update", {}, Exception("duplicate key"))

    response = await client.patch("/tags/1", json={"tag_name": "Taken"})

    assert response.status_code == 409
    assert session.rollbacks == 1


async def test_update_tag_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.patch("/tags/99", json={"tag_name": "Nope"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Tag not found"


async def test_delete_tag_removes_the_row(client, session, as_user):
    as_user()
    tag = make_tag()
    session.scalar_result = tag

    response = await client.delete("/tags/1")

    assert response.status_code == 204
    assert session.deleted == [tag]
    assert session.commits == 1
