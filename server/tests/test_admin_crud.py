"""Contract tests for admin create/update/delete flows."""

from fakes import make_project, make_todo, make_user
from src.core.config import settings
from src.models import AdminAuditLog, GardenGrowthStage, GardenSpecies, Todo, User
from src.models.user import PENDING_FIREBASE_UID_PREFIX, UserRoleEnum

ADMIN = make_user(user_id=1, role=UserRoleEnum.ADMIN)
OTHER = make_user(user_id=2)


def make_species(**overrides) -> GardenSpecies:
    values = {
        "asset_id": "growth.oak",
        "display_name": "Oak",
        "category": "tree",
        "rarity": "common",
        "model_path": "/garden/models/growth/growth_oak.glb",
        "unlock_level": 1,
        "cost_moments": 10,
        "cost_points": 0,
        "sell_value": 2,
        "is_enabled": True,
        "is_starter": True,
        "sort_order": 0,
    }
    values.update(overrides)
    return GardenSpecies(**values)


def added_of(session, model):
    return [row for row in session.added if isinstance(row, model)]


# Users


async def test_create_user_preprovisions_claimable_account(client, session, as_user):
    as_user(ADMIN)
    session.scalar_results = [None, None]

    response = await client.post(
        "/admin/users",
        json={
            "email": "New@Example.com",
            "username": "newbie",
            "role": "user",
            "is_active": True,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert body["role"] == "user"
    created = added_of(session, User)[0]
    assert created.firebase_uid.startswith(PENDING_FIREBASE_UID_PREFIX)
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "user.created"


async def test_create_user_rejects_duplicate_email(client, session, as_user):
    as_user(ADMIN)
    session.scalar_result = make_user()

    response = await client.post(
        "/admin/users", json={"email": "ada@example.com", "role": "user"}
    )

    assert response.status_code == 409


async def test_update_user_profile_fields(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER

    response = await client.patch(
        f"/admin/users/{OTHER.user_id}",
        json={"email": "grace@example.com", "username": "grace", "is_verified": True},
    )

    assert response.status_code == 200
    assert OTHER.email == "grace@example.com"
    assert OTHER.username == "grace"
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "user.profile_change"
    assert audit[0].detail["email"] == "grace@example.com"


async def test_update_user_blocks_self_role_change(client, session, as_user):
    as_user(ADMIN)

    response = await client.patch(f"/admin/users/{ADMIN.user_id}", json={"role": "user"})

    assert response.status_code == 409


async def test_delete_user_cascades_and_audits(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER

    response = await client.delete(f"/admin/users/{OTHER.user_id}")

    assert response.status_code == 204
    assert OTHER in session.deleted
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "user.deleted"
    assert audit[0].detail["email"] == OTHER.email


async def test_delete_user_blocks_self(client, session, as_user):
    as_user(ADMIN)

    response = await client.delete(f"/admin/users/{ADMIN.user_id}")

    assert response.status_code == 409
    assert session.deleted == []


async def test_delete_user_blocks_last_admin(client, session, as_user):
    as_user(ADMIN)
    session.get_result = make_user(user_id=2, role=UserRoleEnum.ADMIN)
    session.scalar_result = 0

    response = await client.delete("/admin/users/2")

    assert response.status_code == 409
    assert session.deleted == []


# Tasks


async def test_create_task_for_user(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER

    response = await client.post(
        "/admin/tasks",
        json={"user_id": OTHER.user_id, "title": "Escalate", "priority": 1},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == OTHER.email
    assert body["title"] == "Escalate"
    created = added_of(session, Todo)[0]
    assert created.user_id == OTHER.user_id
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "task.created"


async def test_create_task_rejects_project_from_another_user(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER

    async def get(model, primary_key):
        if model is User:
            return OTHER
        return make_project(project_id=3, user_id=99)

    session.get = get  # type: ignore[method-assign]

    response = await client.post(
        "/admin/tasks",
        json={"user_id": OTHER.user_id, "title": "Escalate", "project_id": 3},
    )

    assert response.status_code == 400


async def test_update_task_marks_complete(client, session, as_user):
    as_user(ADMIN)
    todo = make_todo()
    session.execute_result = [(todo, "ada@example.com")]

    response = await client.patch(
        f"/admin/tasks/{todo.todo_id}", json={"is_completed": True, "title": "Done"}
    )

    assert response.status_code == 200
    assert todo.is_completed is True
    assert todo.completed_at is not None
    assert response.json()["is_completed"] is True
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "task.updated"


async def test_update_task_not_found(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = []

    response = await client.patch("/admin/tasks/999", json={"title": "Done"})

    assert response.status_code == 404


# Garden catalog


async def test_create_garden_species(client, session, as_user):
    as_user(ADMIN)
    session.scalar_result = None

    response = await client.post(
        "/admin/garden/species",
        json={
            "asset_id": "tree.maple",
            "display_name": "Maple",
            "category": "tree",
            "rarity": "rare",
            "model_path": "/garden/models/growth/growth_maple.glb",
            "cost_moments": 20,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["asset_id"] == "tree.maple"
    assert body["owner_count"] == 0
    assert body["cost_points"] == 0
    created = added_of(session, GardenSpecies)[0]
    assert created.is_secret is False
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "garden.species_created"


async def test_create_secret_species_sets_secret_flag(client, session, as_user):
    as_user(ADMIN)
    session.scalar_result = None

    response = await client.post(
        "/admin/garden/species",
        json={
            "asset_id": "tree.relic",
            "display_name": "Relic",
            "category": "tree",
            "rarity": "secret",
            "model_path": "/garden/models/growth/growth_relic.glb",
        },
    )

    assert response.status_code == 201
    assert added_of(session, GardenSpecies)[0].is_secret is True


async def test_upload_garden_assets_stores_files_and_returns_manifest(
    client, session, as_user, tmp_path, monkeypatch
):
    as_user(ADMIN)
    monkeypatch.setattr(settings, "garden_assets_dir", str(tmp_path))

    response = await client.post(
        "/admin/garden/assets",
        data={"asset_id": "tree.maple"},
        files=[
            ("files", ("species.glb", b"glTF-species", "model/gltf-binary")),
            ("files", ("growth_maple_seed.glb", b"glTF-seed", "model/gltf-binary")),
            (
                "files",
                ("assets.json", b'{"asset_id": "tree.maple", "name": "Maple"}', "application/json"),
            ),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["model_path"] == "/garden-assets/tree.maple/species.glb"
    assert body["manifest"]["asset_id"] == "tree.maple"
    assert body["files"][2]["kind"] == "manifest"
    assert (tmp_path / "tree.maple" / "species.glb").read_bytes() == b"glTF-species"
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "garden.assets_uploaded"


async def test_upload_garden_assets_rejects_other_types(
    client, session, as_user, tmp_path, monkeypatch
):
    as_user(ADMIN)
    monkeypatch.setattr(settings, "garden_assets_dir", str(tmp_path))

    response = await client.post(
        "/admin/garden/assets",
        data={"asset_id": "tree.maple"},
        files=[("files", ("notes.txt", b"nope", "text/plain"))],
    )

    assert response.status_code == 400


async def test_create_garden_species_with_growth_stages(client, session, as_user):
    as_user(ADMIN)
    session.scalar_result = None

    response = await client.post(
        "/admin/garden/species",
        json={
            "asset_id": "tree.maple",
            "display_name": "Maple",
            "category": "tree",
            "rarity": "common",
            "model_path": "/garden-assets/tree.maple/species.glb",
            "growth_stages": [
                {
                    "stage_index": 1,
                    "display_name": "Seed",
                    "moment_threshold": 0,
                    "model_path": "/garden-assets/tree.maple/growth_seed.glb",
                },
                {
                    "stage_index": 2,
                    "display_name": "Sapling",
                    "moment_threshold": 4,
                    "model_path": "/garden-assets/tree.maple/growth_sapling.glb",
                },
            ],
        },
    )

    assert response.status_code == 201
    stages = added_of(session, GardenGrowthStage)
    assert [stage.stage_index for stage in stages] == [1, 2]
    assert all(stage.species_asset_id == "tree.maple" for stage in stages)


async def test_create_garden_species_rejects_duplicate(client, session, as_user):
    as_user(ADMIN)
    session.scalar_result = make_species()

    response = await client.post(
        "/admin/garden/species",
        json={
            "asset_id": "growth.oak",
            "display_name": "Oak",
            "category": "tree",
            "rarity": "common",
            "model_path": "/garden/models/growth/growth_oak.glb",
        },
    )

    assert response.status_code == 409


async def test_update_garden_species_economy_and_rarity(client, session, as_user):
    as_user(ADMIN)
    species = make_species()
    session.get_result = species
    session.scalar_result = 3

    response = await client.patch(
        "/admin/garden/species/growth.oak",
        json={
            "display_name": "Great Oak",
            "rarity": "rare",
            "cost_moments": 25,
            "cost_points": 2,
            "sell_value": 4,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert species.display_name == "Great Oak"
    assert species.rarity == "rare"
    assert species.is_secret is False
    assert body["cost_moments"] == 25
    assert body["owner_count"] == 3
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "garden.species_updated"


async def test_delete_garden_species_with_owners_conflicts(client, session, as_user):
    as_user(ADMIN)
    session.get_result = make_species()
    session.scalar_result = 2

    response = await client.delete("/admin/garden/species/growth.oak")

    assert response.status_code == 409
    assert session.deleted == []


async def test_delete_unowned_garden_species(client, session, as_user):
    as_user(ADMIN)
    species = make_species()
    session.get_result = species
    session.scalar_result = 0

    response = await client.delete("/admin/garden/species/growth.oak")

    assert response.status_code == 204
    assert species in session.deleted
    audit = added_of(session, AdminAuditLog)
    assert audit[0].action == "garden.species_deleted"


async def test_admin_crud_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.post(
        "/admin/users", json={"email": "nope@example.com", "role": "user"}
    )

    assert response.status_code == 403
