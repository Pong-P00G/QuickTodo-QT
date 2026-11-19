"""Contract tests for the /projects endpoints."""

from sqlalchemy.exc import IntegrityError

from fakes import make_project


async def test_list_projects_returns_open_counts(client, session, as_user):
    as_user()
    session.scalars_result = [
        make_project(project_id=1, project_name="Workload", position=0),
        make_project(project_id=2, project_name="Morning", position=1),
    ]
    session.execute_result = [(1, 3)]  # project 1 has three open todos

    response = await client.get("/projects")

    assert response.status_code == 200
    body = response.json()
    assert [row["project_name"] for row in body] == ["Workload", "Morning"]
    assert [row["open_count"] for row in body] == [3, 0]


async def test_create_project_defaults_position_and_owner(client, session, as_user):
    as_user()

    response = await client.post("/projects", json={"project_name": "Errands"})

    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == 7
    assert body["position"] == 0
    assert body["color"] == "#D9F45C"
    assert body["archived_at"] is None

    stored = session.added[0]
    assert stored.user_id == 7
    assert session.commits == 1


async def test_create_project_rejects_duplicate_name(client, session, as_user):
    as_user()
    session.flush_error = IntegrityError("insert", {}, Exception("duplicate key"))

    response = await client.post("/projects", json={"project_name": "Workload"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Project name already exists"
    assert session.rollbacks == 1
    assert session.commits == 0


async def test_update_project_archives_and_restores(client, session, as_user):
    as_user()
    project = make_project()
    session.scalar_result = project

    response = await client.patch("/projects/1", json={"archived": True})

    assert response.status_code == 200
    assert project.archived_at is not None
    assert response.json()["archived_at"] is not None

    response = await client.patch("/projects/1", json={"archived": False})

    assert response.status_code == 200
    assert project.archived_at is None


async def test_update_project_404s_when_not_owned(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.patch("/projects/99", json={"project_name": "Nope"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


async def test_update_project_rejects_duplicate_name(client, session, as_user):
    as_user()
    session.scalar_result = make_project()
    session.flush_error = IntegrityError("update", {}, Exception("duplicate key"))

    response = await client.patch("/projects/1", json={"project_name": "Taken"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Project name already exists"
    assert session.rollbacks == 1


async def test_reorder_projects_assigns_positions(client, session, as_user):
    as_user()
    first = make_project(project_id=1, project_name="One", position=0)
    second = make_project(project_id=2, project_name="Two", position=1)
    session.scalars_result = [first, second]

    response = await client.patch("/projects/reorder", json={"project_ids": [2, 1]})

    assert response.status_code == 200
    assert [row["project_id"] for row in response.json()] == [2, 1]
    assert second.position == 0
    assert first.position == 1
    assert session.commits == 1


async def test_reorder_rejects_duplicate_ids(client, as_user):
    as_user()

    response = await client.patch("/projects/reorder", json={"project_ids": [1, 1]})

    assert response.status_code == 400
    assert response.json()["detail"] == "Duplicate project ids"


async def test_reorder_rejects_unknown_ids(client, session, as_user):
    as_user()
    session.scalars_result = [make_project(project_id=1)]

    response = await client.patch("/projects/reorder", json={"project_ids": [1, 2]})

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown project"
    assert session.commits == 0
