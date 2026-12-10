"""Admin content controls for QuickTodo tasks and the Garden catalog."""

import json
import re
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ...core.config import settings
from ...core.database import get_db, utcnow
from ...core.garden import grant_species, moment_balance
from ...models import (
    GardenBiome,
    GardenCharacter,
    GardenChronicleChapter,
    GardenGrowthStage,
    GardenMomentTransaction,
    GardenSpecies,
    GardenSpeciesProgress,
    GardenUserProfile,
    GardenUserSpecies,
    GardenWorldPlacement,
    Notification,
    Project,
    Todo,
    User,
)
from ...schemas import (
    AdminBroadcastRequest,
    AdminBroadcastResult,
    AdminGardenAssetUploadResult,
    AdminGardenGrant,
    AdminGardenOverview,
    AdminGardenOwnedSpecies,
    AdminGardenSpeciesCreate,
    AdminGardenSpeciesRead,
    AdminGardenSpeciesUpdate,
    AdminGardenTopSpecies,
    AdminGardenTransactionRead,
    AdminGardenUploadedFile,
    AdminMomentAdjustment,
    AdminMomentAdjustmentResult,
    AdminTaskCreate,
    AdminTaskRead,
    AdminTaskUpdate,
    AdminUserGarden,
)
from .admin_audit import record
from .deps import require_admin

admin_router = APIRouter(prefix="/admin", tags=["admin"])

TaskStatus = Literal["all", "open", "completed", "overdue"]


async def _count(session: AsyncSession, statement) -> int:
    return int(await session.scalar(statement) or 0)


def _task_read(todo: Todo, email: str, project_name: str | None) -> AdminTaskRead:
    return AdminTaskRead(
        todo_id=todo.todo_id,
        user_id=todo.user_id,
        email=email,
        title=todo.title,
        description=todo.description,
        is_completed=todo.is_completed,
        priority=todo.priority,
        due_date=todo.due_date,
        completed_at=todo.completed_at,
        project_id=todo.project_id,
        project_name=project_name,
        created_at=todo.created_at,
    )


def _species_read(species: GardenSpecies, owner_count: int) -> AdminGardenSpeciesRead:
    return AdminGardenSpeciesRead(
        asset_id=species.asset_id,
        display_name=species.display_name,
        category=species.category,
        rarity=species.rarity,
        short_description=species.short_description,
        lore=species.lore,
        model_path=species.model_path,
        unlock_level=species.unlock_level,
        cost_moments=species.cost_moments,
        cost_points=int(species.cost_points or 0),
        sell_value=species.sell_value,
        is_enabled=species.is_enabled,
        is_starter=species.is_starter,
        sort_order=int(species.sort_order or 0),
        owner_count=owner_count,
    )


async def _project_name_for(
    session: AsyncSession, project_id: int, user_id: int
) -> str:
    project = await session.get(Project, project_id)
    if project is None or project.user_id != user_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Project does not belong to this user"
        )
    return project.project_name


# QuickTodo tasks


@admin_router.get("/tasks", response_model=list[AdminTaskRead])
async def list_tasks(
    q: str | None = Query(None, max_length=200, description="Match the task title"),
    status_filter: TaskStatus = Query("all", alias="status"),
    user_id: int | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = (
        select(Todo, User.email, Project.project_name)
        .join(User, User.user_id == Todo.user_id)
        .outerjoin(Project, Project.project_id == Todo.project_id)
        .where(Todo.deleted_at.is_(None))
    )

    if q and q.strip():
        statement = statement.where(Todo.title.ilike(f"%{q.strip()}%"))
    if user_id is not None:
        statement = statement.where(Todo.user_id == user_id)
    if status_filter == "open":
        statement = statement.where(Todo.is_completed.is_(False))
    elif status_filter == "completed":
        statement = statement.where(Todo.is_completed.is_(True))
    elif status_filter == "overdue":
        statement = statement.where(
            Todo.is_completed.is_(False),
            Todo.due_date.is_not(None),
            Todo.due_date < utcnow(),
        )

    rows = await session.execute(
        statement.order_by(Todo.updated_at.desc()).limit(100)
    )
    return [
        _task_read(todo, email, project_name)
        for todo, email, project_name in rows.all()
    ]


@admin_router.post(
    "/tasks", response_model=AdminTaskRead, status_code=status.HTTP_201_CREATED
)
async def create_task(
    payload: AdminTaskCreate,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """File a task into a user's workspace on their behalf."""
    target = await session.get(User, payload.user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    project_name = None
    if payload.project_id is not None:
        project_name = await _project_name_for(
            session, payload.project_id, payload.user_id
        )

    todo = Todo(
        user_id=payload.user_id,
        title=payload.title,
        description=payload.description,
        is_completed=False,
        priority=payload.priority,
        due_date=payload.due_date,
        project_id=payload.project_id,
    )
    session.add(todo)
    await session.flush()
    record(
        session,
        admin.user_id,
        "task.created",
        target_user_id=payload.user_id,
        target_type="todo",
        target_id=str(todo.todo_id),
        detail={"title": todo.title},
    )
    await session.commit()
    return _task_read(todo, target.email, project_name)


@admin_router.patch("/tasks/{todo_id}", response_model=AdminTaskRead)
async def update_task(
    todo_id: int,
    payload: AdminTaskUpdate,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    rows = await session.execute(
        select(Todo, User.email)
        .join(User, User.user_id == Todo.user_id)
        .where(Todo.todo_id == todo_id, Todo.deleted_at.is_(None))
    )
    found = rows.all()
    if not found:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    todo, email = found[0]

    changes = payload.model_dump(exclude_unset=True)
    project_name = None
    if "project_id" in changes and changes["project_id"] is not None:
        project_name = await _project_name_for(
            session, changes["project_id"], todo.user_id
        )
    elif todo.project_id is not None:
        project = await session.get(Project, todo.project_id)
        project_name = project.project_name if project is not None else None

    if "is_completed" in changes:
        todo.completed_at = utcnow() if changes["is_completed"] else None
    for field, value in changes.items():
        setattr(todo, field, value)

    record(
        session,
        admin.user_id,
        "task.updated",
        target_user_id=todo.user_id,
        target_type="todo",
        target_id=str(todo.todo_id),
        detail={field: str(value) for field, value in changes.items()},
    )
    await session.commit()
    return _task_read(todo, email, project_name)


@admin_router.delete("/tasks/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_task(
    todo_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Soft delete: the owner's client syncs the tombstone like any other delete."""
    todo = await session.get(Todo, todo_id)
    if todo is None or todo.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")

    todo.deleted_at = utcnow()
    record(
        session,
        admin.user_id,
        "task.removed",
        target_user_id=todo.user_id,
        target_type="todo",
        target_id=str(todo.todo_id),
        detail={"title": todo.title},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Garden


UPLOAD_SUFFIXES = {".glb", ".json"}


def _safe_upload_name(name: str) -> str:
    """A flat, traversal-free filename for an uploaded asset."""
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).name).strip("._")
    return (stem or "asset")[-120:]


@admin_router.post("/garden/assets", response_model=AdminGardenAssetUploadResult)
async def upload_garden_assets(
    asset_id: str = Form(..., min_length=1, max_length=100),
    files: list[UploadFile] = File(...),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Store a dropped model package: one or more GLBs plus an optional manifest.

    Files are placed under ``/garden-assets/<asset>/`` and the returned paths are
    what the draft species should store.
    """
    if not files:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No files uploaded")

    folder = re.sub(r"[^A-Za-z0-9._-]+", "_", asset_id).strip("._")[:80]
    if not folder:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid asset id")

    target_dir = Path(settings.garden_assets_dir) / folder
    await run_in_threadpool(target_dir.mkdir, parents=True, exist_ok=True)
    max_bytes = max(settings.garden_upload_max_mb, 1) * 1024 * 1024

    uploaded: list[AdminGardenUploadedFile] = []
    models: list[AdminGardenUploadedFile] = []
    manifest = None
    for upload in files:
        name = _safe_upload_name(upload.filename or "")
        suffix = Path(name).suffix.lower()
        if suffix not in UPLOAD_SUFFIXES:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, f"{name}: only .glb and .json are allowed"
            )

        data = await upload.read(max_bytes + 1)
        if not data:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{name}: empty file")
        if len(data) > max_bytes:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                f"{name}: larger than {settings.garden_upload_max_mb} MB",
            )

        await run_in_threadpool((target_dir / name).write_bytes, data)
        kind = "manifest" if suffix == ".json" else "model"
        entry = AdminGardenUploadedFile(
            filename=name,
            path=f"/garden-assets/{folder}/{name}",
            kind=kind,
            size=len(data),
        )
        uploaded.append(entry)

        if kind == "model":
            models.append(entry)
        elif manifest is None:
            try:
                parsed = json.loads(data)
            except (ValueError, UnicodeDecodeError):
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, f"{name}: invalid JSON"
                )
            manifest = parsed if isinstance(parsed, dict) else {"items": parsed}

    # Prefer a plainly named model for the species itself; growth files carry
    # "growth" or a stage number in their filenames.
    main = next(
        (
            entry
            for entry in models
            if "growth" not in entry.filename.lower()
            and "stage" not in entry.filename.lower()
        ),
        models[0] if models else None,
    )

    record(
        session,
        admin.user_id,
        "garden.assets_uploaded",
        target_type="garden_asset",
        target_id=asset_id,
        detail={"files": len(uploaded)},
    )
    await session.commit()
    return AdminGardenAssetUploadResult(
        asset_id=asset_id,
        model_path=main.path if main is not None else None,
        files=uploaded,
        manifest=manifest,
    )


@admin_router.get("/garden/overview", response_model=AdminGardenOverview)
async def read_garden_overview(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    species_total = await _count(
        session, select(func.count()).select_from(GardenSpecies)
    )
    species_enabled = await _count(
        session,
        select(func.count())
        .select_from(GardenSpecies)
        .where(GardenSpecies.is_enabled.is_(True)),
    )
    biome_count = await _count(
        session, select(func.count()).select_from(GardenBiome)
    )
    character_count = await _count(
        session, select(func.count()).select_from(GardenCharacter)
    )
    chapter_count = await _count(
        session, select(func.count()).select_from(GardenChronicleChapter)
    )
    user_profiles = await _count(
        session, select(func.count()).select_from(GardenUserProfile)
    )
    owned_species = await _count(
        session, select(func.count()).select_from(GardenUserSpecies)
    )
    placements = await _count(
        session, select(func.count()).select_from(GardenWorldPlacement)
    )
    transactions = await _count(
        session, select(func.count()).select_from(GardenMomentTransaction)
    )

    moments = await session.scalar(select(func.sum(GardenUserProfile.moments_total)))
    moments_total = int(moments or 0)

    owners = func.count(GardenUserSpecies.user_id).label("owners")
    top_rows = await session.execute(
        select(GardenSpecies.asset_id, GardenSpecies.display_name, owners)
        .join(
            GardenUserSpecies,
            GardenUserSpecies.species_asset_id == GardenSpecies.asset_id,
        )
        .group_by(GardenSpecies.asset_id, GardenSpecies.display_name)
        .order_by(owners.desc())
        .limit(5)
    )

    transaction_rows = await session.execute(
        select(GardenMomentTransaction, User.email)
        .join(User, User.user_id == GardenMomentTransaction.user_id)
        .order_by(GardenMomentTransaction.created_at.desc())
        .limit(5)
    )

    return AdminGardenOverview(
        species_total=species_total,
        species_enabled=species_enabled,
        biome_count=biome_count,
        character_count=character_count,
        chapter_count=chapter_count,
        user_profiles=user_profiles,
        owned_species=owned_species,
        placements=placements,
        moments_total=moments_total,
        transactions=transactions,
        top_species=[
            AdminGardenTopSpecies(
                asset_id=asset_id,
                display_name=display_name,
                owner_count=int(count),
            )
            for asset_id, display_name, count in top_rows.all()
        ],
        recent_transactions=[
            AdminGardenTransactionRead(
                moment_transaction_id=row.moment_transaction_id,
                email=email,
                amount=row.amount,
                source_type=row.source_type,
                description=row.description,
                created_at=row.created_at,
            )
            for row, email in transaction_rows.all()
        ],
    )


@admin_router.get("/garden/species", response_model=list[AdminGardenSpeciesRead])
async def list_garden_species(
    q: str | None = Query(None, max_length=120, description="Match the display name"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    owners = func.count(GardenUserSpecies.user_id).label("owners")
    statement = (
        select(GardenSpecies, owners)
        .outerjoin(
            GardenUserSpecies,
            GardenUserSpecies.species_asset_id == GardenSpecies.asset_id,
        )
        .group_by(GardenSpecies.asset_id)
    )
    if q and q.strip():
        statement = statement.where(GardenSpecies.display_name.ilike(f"%{q.strip()}%"))

    rows = await session.execute(
        statement.order_by(GardenSpecies.sort_order, GardenSpecies.asset_id)
    )
    return [
        _species_read(species, int(count)) for species, count in rows.all()
    ]


@admin_router.post(
    "/garden/species",
    response_model=AdminGardenSpeciesRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_garden_species(
    payload: AdminGardenSpeciesCreate,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Add a catalog row. Visibility defaults to on, like the seeder."""
    existing = await session.scalar(
        select(GardenSpecies).where(GardenSpecies.asset_id == payload.asset_id)
    )
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Species already exists")

    indexes = [stage.stage_index for stage in payload.growth_stages]
    if len(indexes) != len(set(indexes)):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Growth stage indexes must be unique"
        )

    species = GardenSpecies(
        asset_id=payload.asset_id,
        display_name=payload.display_name,
        category=payload.category,
        rarity=payload.rarity,
        is_secret=payload.rarity == "secret",
        is_starter=payload.is_starter,
        short_description=payload.short_description,
        lore=payload.lore,
        model_path=payload.model_path,
        unlock_level=payload.unlock_level,
        cost_moments=payload.cost_moments,
        cost_points=payload.cost_points,
        sell_value=payload.sell_value,
        is_enabled=payload.is_enabled,
        sort_order=payload.sort_order,
    )
    session.add(species)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Species already exists")

    for stage in payload.growth_stages:
        session.add(
            GardenGrowthStage(
                asset_id=f"{payload.asset_id}.stage{stage.stage_index}"[:140],
                species_asset_id=payload.asset_id,
                stage_index=stage.stage_index,
                stage_key=f"stage{stage.stage_index}"[:80],
                display_name=stage.display_name,
                moment_threshold=stage.moment_threshold,
                model_path=stage.model_path,
                short_description=stage.short_description,
                lore=stage.lore,
            )
        )

    record(
        session,
        admin.user_id,
        "garden.species_created",
        target_type="garden_species",
        target_id=species.asset_id,
        detail={
            "display_name": species.display_name,
            "growth_stages": len(payload.growth_stages),
        },
    )
    await session.commit()
    return _species_read(species, 0)


@admin_router.patch(
    "/garden/species/{asset_id}", response_model=AdminGardenSpeciesRead
)
async def update_garden_species(
    asset_id: str,
    payload: AdminGardenSpeciesUpdate,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    species = await session.get(GardenSpecies, asset_id)
    if species is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Species not found")

    changes = payload.model_dump(exclude_unset=True)
    if "rarity" in changes:
        # The database checks that is_secret matches the secret rarity.
        species.is_secret = changes["rarity"] == "secret"
    for field, value in changes.items():
        setattr(species, field, value)
    if changes:
        record(
            session,
            admin.user_id,
            "garden.species_updated",
            target_type="garden_species",
            target_id=asset_id,
            detail={field: str(value) for field, value in changes.items()},
        )
    await session.commit()

    owner_count = await _count(
        session,
        select(func.count())
        .select_from(GardenUserSpecies)
        .where(GardenUserSpecies.species_asset_id == asset_id),
    )
    return _species_read(species, owner_count)


@admin_router.delete(
    "/garden/species/{asset_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_garden_species(
    asset_id: str,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Delete an unowned catalog row. Owned species may only be disabled."""
    species = await session.get(GardenSpecies, asset_id)
    if species is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Species not found")

    owner_count = await _count(
        session,
        select(func.count())
        .select_from(GardenUserSpecies)
        .where(GardenUserSpecies.species_asset_id == asset_id),
    )
    if owner_count:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{owner_count} player{'s' if owner_count != 1 else ''} own this species; disable it instead",
        )

    await session.delete(species)
    record(
        session,
        admin.user_id,
        "garden.species_deleted",
        target_type="garden_species",
        target_id=asset_id,
        detail={"display_name": species.display_name},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Per-user garden collections


@admin_router.get("/users/{user_id}/garden", response_model=AdminUserGarden)
async def read_user_garden(
    user_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    profile = await session.scalar(
        select(GardenUserProfile).where(GardenUserProfile.user_id == user_id)
    )
    balance = await moment_balance(session, user_id)
    rows = await session.execute(
        select(
            GardenUserSpecies,
            GardenSpecies,
            GardenSpeciesProgress.growth_moments,
        )
        .join(
            GardenSpecies,
            GardenSpecies.asset_id == GardenUserSpecies.species_asset_id,
        )
        .outerjoin(
            GardenSpeciesProgress,
            and_(
                GardenSpeciesProgress.user_id == GardenUserSpecies.user_id,
                GardenSpeciesProgress.species_asset_id
                == GardenUserSpecies.species_asset_id,
            ),
        )
        .where(GardenUserSpecies.user_id == user_id)
        .order_by(GardenUserSpecies.acquired_at.desc())
    )

    return AdminUserGarden(
        user_id=target.user_id,
        email=target.email,
        has_profile=profile is not None,
        moments_total=profile.moments_total if profile else 0,
        balance=balance,
        streak_days=profile.streak_days if profile else 0,
        owned=[
            AdminGardenOwnedSpecies(
                asset_id=species.asset_id,
                display_name=species.display_name,
                category=species.category,
                rarity=species.rarity,
                acquisition_type=owned.acquisition_type,
                acquired_at=owned.acquired_at,
                is_favorite=owned.is_favorite,
                growth_moments=int(growth or 0),
            )
            for owned, species, growth in rows.all()
        ],
    )


@admin_router.post(
    "/users/{user_id}/garden/moments",
    response_model=AdminMomentAdjustmentResult,
)
async def adjust_user_moments(
    user_id: int,
    payload: AdminMomentAdjustment,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Write a signed ledger correction. Refuses to push a balance below zero."""
    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    profile = await session.get(GardenUserProfile, user_id)
    if profile is None:
        profile = GardenUserProfile(user_id=user_id, current_biome_key="rootbound")
        session.add(profile)
        await session.flush()

    balance = await moment_balance(session, user_id)
    if payload.amount < 0 and balance + payload.amount < 0:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"The player only has {balance} Moments",
        )

    session.add(
        GardenMomentTransaction(
            user_id=user_id,
            amount=payload.amount,
            source_type="admin_adjustment",
            idempotency_key=f"admin:{admin.user_id}:{uuid.uuid4().hex}",
            description=payload.reason or "Admin adjustment",
            metadata_json={"actor_user_id": admin.user_id},
        )
    )
    await session.flush()
    balance += payload.amount
    record(
        session,
        admin.user_id,
        "garden.moments_adjusted",
        target_user_id=user_id,
        target_type="garden_moments",
        target_id=str(user_id),
        detail={
            "amount": payload.amount,
            "balance": balance,
            "reason": payload.reason,
        },
    )
    await session.commit()
    return AdminMomentAdjustmentResult(
        user_id=user_id, applied=payload.amount, balance=balance
    )


@admin_router.post(
    "/users/{user_id}/garden/species", response_model=AdminGardenOwnedSpecies
)
async def grant_user_species(
    user_id: int,
    payload: AdminGardenGrant,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Give one species to a player, recorded as an admin acquisition."""
    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    species = await session.scalar(
        select(GardenSpecies).where(
            GardenSpecies.asset_id == payload.species_asset_id
        )
    )
    if species is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Species not found")

    already = await session.scalar(
        select(GardenUserSpecies).where(
            GardenUserSpecies.user_id == user_id,
            GardenUserSpecies.species_asset_id == species.asset_id,
        )
    )
    if already is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "The player already owns this species")

    owned = await grant_species(
        session,
        user_id,
        species,
        "admin",
        {"source": "admin_dashboard", "actor_user_id": admin.user_id},
    )
    record(
        session,
        admin.user_id,
        "garden.species_granted",
        target_user_id=user_id,
        target_type="garden_species",
        target_id=species.asset_id,
        detail={"display_name": species.display_name},
    )
    await session.commit()

    return AdminGardenOwnedSpecies(
        asset_id=species.asset_id,
        display_name=species.display_name,
        category=species.category,
        rarity=species.rarity,
        acquisition_type="admin",
        acquired_at=owned.acquired_at,
        is_favorite=bool(owned.is_favorite),
        growth_moments=0,
    )


@admin_router.delete(
    "/users/{user_id}/garden/species/{asset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_user_species(
    user_id: int,
    asset_id: str,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Revoke one species; progress, placements and equipment cascade away."""
    owned = await session.scalar(
        select(GardenUserSpecies).where(
            GardenUserSpecies.user_id == user_id,
            GardenUserSpecies.species_asset_id == asset_id,
        )
    )
    if owned is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Species not owned by this user")

    await session.delete(owned)
    record(
        session,
        admin.user_id,
        "garden.species_removed",
        target_user_id=user_id,
        target_type="garden_species",
        target_id=asset_id,
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Broadcast


@admin_router.post("/broadcast", response_model=AdminBroadcastResult)
async def send_broadcast(
    payload: AdminBroadcastRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Send one notice to every active account's notification inbox."""
    user_ids = list(
        (
            await session.scalars(
                select(User.user_id).where(User.is_active.is_(True))
            )
        ).all()
    )
    now = utcnow()
    for user_id in user_ids:
        session.add(
            Notification(
                user_id=user_id,
                title=payload.title,
                message=payload.message,
                sent_at=now,
            )
        )
    record(
        session,
        admin.user_id,
        "broadcast.sent",
        target_type="broadcast",
        detail={"title": payload.title, "recipients": len(user_ids)},
    )
    await session.commit()
    return AdminBroadcastResult(created=len(user_ids))
