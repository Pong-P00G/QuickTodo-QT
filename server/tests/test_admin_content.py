"""Contract tests for /admin/tasks and /admin/garden."""

from types import SimpleNamespace

from fakes import make_todo, make_user
from src.core.database import utcnow
from src.models import AdminAuditLog, GardenMomentTransaction, Notification
from src.models.garden import GardenSpecies
from src.models.user import User, UserRoleEnum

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
        "sell_value": 2,
        "is_enabled": True,
        "is_starter": True,
    }
    values.update(overrides)
    return GardenSpecies(**values)


# QuickTodo tasks


async def test_list_tasks_includes_owner_and_project(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [(make_todo(is_completed=True), "ada@example.com", "Workload")]

    response = await client.get("/admin/tasks")

    assert response.status_code == 200
    row = response.json()[0]
    assert row["email"] == "ada@example.com"
    assert row["project_name"] == "Workload"
    assert row["is_completed"] is True
    # Soft-deleted tasks never appear in moderation.
    assert "deleted_at is null" in str(session.statements[-1]).lower()


async def test_list_tasks_filters(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = []

    response = await client.get(
        "/admin/tasks", params={"q": "ship", "status": "overdue", "user_id": 7}
    )

    assert response.status_code == 200
    statement = str(session.statements[-1]).lower()
    assert "todos.title" in statement
    assert "todos.is_completed is false" in statement
    assert "todos.due_date" in statement
    assert "todos.user_id" in statement


async def test_remove_task_soft_deletes(client, session, as_user):
    as_user(ADMIN)
    todo = make_todo()
    session.get_result = todo

    response = await client.delete(f"/admin/tasks/{todo.todo_id}")

    assert response.status_code == 204
    assert todo.deleted_at is not None
    assert session.commits == 1


async def test_remove_task_not_found(client, session, as_user):
    as_user(ADMIN)
    session.get_result = None

    response = await client.delete("/admin/tasks/999")

    assert response.status_code == 404


async def test_remove_task_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.delete("/admin/tasks/1")

    assert response.status_code == 403


# Garden


async def test_garden_overview(client, session, as_user):
    as_user(ADMIN)
    # species total/enabled, biomes, characters, chapters, profiles,
    # owned species, placements, transactions, then the moments sum.
    session.scalar_results = [34, 30, 6, 4, 12, 5, 22, 18, 40, 1234]
    session.execute_results = [
        [("growth.oak", "Oak", 7)],
        [
            (
                SimpleNamespace(
                    moment_transaction_id=9,
                    amount=-15,
                    source_type="spend",
                    description="Bought water",
                    created_at=None,
                ),
                "ada@example.com",
            )
        ],
    ]

    response = await client.get("/admin/garden/overview")

    assert response.status_code == 200
    body = response.json()
    assert body["species_total"] == 34
    assert body["species_enabled"] == 30
    assert body["moments_total"] == 1234
    assert body["top_species"] == [
        {"asset_id": "growth.oak", "display_name": "Oak", "owner_count": 7}
    ]
    assert body["recent_transactions"][0]["email"] == "ada@example.com"
    assert body["recent_transactions"][0]["amount"] == -15


async def test_garden_overview_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.get("/admin/garden/overview")

    assert response.status_code == 403


async def test_list_garden_species_with_owner_counts(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [(make_species(), 4)]

    response = await client.get("/admin/garden/species")

    assert response.status_code == 200
    assert response.json()[0]["asset_id"] == "growth.oak"
    assert response.json()[0]["owner_count"] == 4


async def test_update_garden_species_toggles_visibility(client, session, as_user):
    as_user(ADMIN)
    species = make_species()
    session.get_result = species
    session.scalar_results = [4]

    response = await client.patch(
        "/admin/garden/species/growth.oak", json={"is_enabled": False}
    )

    assert response.status_code == 200
    assert species.is_enabled is False
    assert response.json()["is_enabled"] is False
    assert response.json()["owner_count"] == 4
    assert session.commits == 1


async def test_update_garden_species_not_found(client, session, as_user):
    as_user(ADMIN)
    session.get_result = None

    response = await client.patch(
        "/admin/garden/species/missing", json={"is_enabled": False}
    )

    assert response.status_code == 404


# Per-user garden collections


def owned_row(**overrides):
    values = {
        "acquisition_type": "purchase",
        "acquired_at": utcnow(),
        "is_favorite": False,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


async def test_read_user_garden(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    session.scalar_results = [SimpleNamespace(moments_total=31, streak_days=4), 27]
    session.execute_result = [(owned_row(), make_species(), 12)]

    response = await client.get(f"/admin/users/{OTHER.user_id}/garden")

    assert response.status_code == 200
    body = response.json()
    assert body["moments_total"] == 31
    assert body["balance"] == 27
    assert body["has_profile"] is True
    assert body["owned"][0]["asset_id"] == "growth.oak"
    assert body["owned"][0]["growth_moments"] == 12


async def test_read_user_garden_without_profile(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    session.scalar_results = [None, 0]
    session.execute_result = []

    response = await client.get(f"/admin/users/{OTHER.user_id}/garden")

    assert response.status_code == 200
    assert response.json()["has_profile"] is False
    assert response.json()["balance"] == 0
    assert response.json()["owned"] == []


async def test_adjust_user_moments_writes_ledger_row(client, session, as_user):
    as_user(ADMIN)
    profile = SimpleNamespace(user_id=OTHER.user_id)

    async def get(model, primary_key):
        return OTHER if model is User else profile

    session.get = get  # type: ignore[method-assign]
    session.scalar_result = 10

    response = await client.post(
        f"/admin/users/{OTHER.user_id}/garden/moments",
        json={"amount": 15, "reason": "Support goodwill"},
    )

    assert response.status_code == 200
    assert response.json() == {"user_id": OTHER.user_id, "applied": 15, "balance": 25}
    ledger = [row for row in session.added if isinstance(row, GardenMomentTransaction)]
    assert ledger[0].amount == 15
    audit = [row for row in session.added if isinstance(row, AdminAuditLog)]
    assert audit[0].action == "garden.moments_adjusted"


async def test_adjust_user_moments_cannot_go_negative(client, session, as_user):
    as_user(ADMIN)
    profile = SimpleNamespace(user_id=OTHER.user_id)

    async def get(model, primary_key):
        return OTHER if model is User else profile

    session.get = get  # type: ignore[method-assign]
    session.scalar_result = 10

    response = await client.post(
        f"/admin/users/{OTHER.user_id}/garden/moments",
        json={"amount": -20},
    )

    assert response.status_code == 409


async def test_grant_species_to_user(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    # species, existing ownership, then grant_species' own existence check
    session.scalar_results = [make_species(), None, None]

    response = await client.post(
        f"/admin/users/{OTHER.user_id}/garden/species",
        json={"species_asset_id": "growth.oak"},
    )

    assert response.status_code == 200
    assert response.json()["asset_id"] == "growth.oak"
    assert response.json()["acquisition_type"] == "admin"
    assert session.commits == 1
    audit = [row for row in session.added if isinstance(row, AdminAuditLog)]
    assert audit[0].action == "garden.species_granted"
    # Ownership row plus its progress row.
    assert len([row for row in session.added if not isinstance(row, AdminAuditLog)]) == 2


async def test_grant_species_rejects_duplicate(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    session.scalar_results = [make_species(), owned_row()]

    response = await client.post(
        f"/admin/users/{OTHER.user_id}/garden/species",
        json={"species_asset_id": "growth.oak"},
    )

    assert response.status_code == 409


async def test_grant_species_unknown_species(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER
    session.scalar_result = None

    response = await client.post(
        f"/admin/users/{OTHER.user_id}/garden/species",
        json={"species_asset_id": "missing"},
    )

    assert response.status_code == 404


async def test_remove_species_from_user(client, session, as_user):
    as_user(ADMIN)
    owned = owned_row()
    session.scalar_result = owned

    response = await client.delete(
        f"/admin/users/{OTHER.user_id}/garden/species/growth.oak"
    )

    assert response.status_code == 204
    assert owned in session.deleted
    audit = [row for row in session.added if isinstance(row, AdminAuditLog)]
    assert audit[0].action == "garden.species_removed"


async def test_remove_species_not_owned(client, session, as_user):
    as_user(ADMIN)
    session.scalar_result = None

    response = await client.delete(
        f"/admin/users/{OTHER.user_id}/garden/species/growth.oak"
    )

    assert response.status_code == 404


async def test_garden_actions_forbidden_for_non_admin(client, session, as_user):
    as_user(OTHER)

    response = await client.post(
        f"/admin/users/{ADMIN.user_id}/garden/species",
        json={"species_asset_id": "growth.oak"},
    )

    assert response.status_code == 403


# Broadcast and audit


async def test_broadcast_creates_one_notification_per_active_user(
    client, session, as_user
):
    as_user(ADMIN)
    session.scalars_result = [1, 2, 3]

    response = await client.post(
        "/admin/broadcast",
        json={"title": "Maintenance tonight", "message": "Read-only 22:00-22:30 UTC"},
    )

    assert response.status_code == 200
    assert response.json() == {"created": 3}
    notes = [row for row in session.added if isinstance(row, Notification)]
    assert {note.user_id for note in notes} == {1, 2, 3}
    assert all(note.sent_at is not None for note in notes)
    audit = [row for row in session.added if isinstance(row, AdminAuditLog)]
    assert audit[0].action == "broadcast.sent"
    assert audit[0].detail["recipients"] == 3


async def test_role_change_is_audited(client, session, as_user):
    as_user(ADMIN)
    session.get_result = OTHER

    response = await client.patch(
        f"/admin/users/{OTHER.user_id}", json={"role": "admin", "is_active": False}
    )

    assert response.status_code == 200
    actions = [
        row.action for row in session.added if isinstance(row, AdminAuditLog)
    ]
    assert actions == ["user.role_change", "user.status_change"]


async def test_list_audit_entries(client, session, as_user):
    as_user(ADMIN)
    session.execute_result = [
        (
            SimpleNamespace(
                audit_id=4,
                actor_user_id=1,
                action="task.removed",
                target_user_id=2,
                target_type="todo",
                target_id="9",
                detail={"title": "Ship it"},
                created_at=utcnow(),
            ),
            "admin@example.com",
        )
    ]

    response = await client.get("/admin/audit", params={"action": "task.removed"})

    assert response.status_code == 200
    entry = response.json()[0]
    assert entry["action"] == "task.removed"
    assert entry["actor_email"] == "admin@example.com"
    assert entry["detail"] == {"title": "Ship it"}
    assert "admin_audit_logs.action" in str(session.statements[-1])


async def test_audit_forbidden_for_non_admin(client, session, as_user):
    # A fresh user: another test promotes the shared OTHER instance.
    as_user(make_user(user_id=9))

    response = await client.get("/admin/audit")

    assert response.status_code == 403
