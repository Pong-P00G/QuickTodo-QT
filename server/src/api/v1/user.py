import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...models import Project, RefreshToken, Reminder, Tag, Todo, User
from ...models.user import PENDING_FIREBASE_UID_PREFIX, UserRoleEnum
from ...schemas import (
    AdminStats,
    AdminUserDetail,
    UserAdminCreate,
    UserAdminRead,
    UserAdminUpdate,
    UserRead,
    UserRole,
    UserUpdate,
)
from .admin_audit import record
from .deps import get_current_user, require_admin

router = APIRouter(prefix="/users", tags=["users"])
admin_router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/me", response_model=UserRead)
async def read_me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserRead)
async def update_me(
    payload: UserUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    try:
        await session.flush()
    except IntegrityError:
        # username is UNIQUE in the users table
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")
    await session.commit()
    return user


async def _count(session: AsyncSession, statement) -> int:
    return int(await session.scalar(statement) or 0)


@admin_router.get("/stats", response_model=AdminStats)
async def read_stats(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Workspace-wide totals for the overview cards."""
    week_ago = utcnow() - timedelta(days=7)

    total_users = await _count(session, select(func.count()).select_from(User))
    active_users = await _count(
        session,
        select(func.count()).select_from(User).where(User.is_active.is_(True)),
    )
    admin_users = await _count(
        session,
        select(func.count()).select_from(User).where(User.role == UserRole.ADMIN),
    )
    new_users_7d = await _count(
        session,
        select(func.count()).select_from(User).where(User.created_at >= week_ago),
    )

    live_todos = Todo.deleted_at.is_(None)
    total_todos = await _count(
        session, select(func.count()).select_from(Todo).where(live_todos)
    )
    completed_todos = await _count(
        session,
        select(func.count())
        .select_from(Todo)
        .where(live_todos, Todo.is_completed.is_(True)),
    )
    overdue_todos = await _count(
        session,
        select(func.count())
        .select_from(Todo)
        .where(
            live_todos,
            Todo.is_completed.is_(False),
            Todo.due_date.is_not(None),
            Todo.due_date < utcnow(),
        ),
    )
    active_reminders = await _count(
        session,
        select(func.count())
        .select_from(Reminder)
        .where(Reminder.is_active.is_(True)),
    )
    active_projects = await _count(
        session,
        select(func.count())
        .select_from(Project)
        .where(Project.archived_at.is_(None)),
    )

    return AdminStats(
        total_users=total_users,
        active_users=active_users,
        disabled_users=total_users - active_users,
        admin_users=admin_users,
        new_users_7d=new_users_7d,
        total_todos=total_todos,
        completed_todos=completed_todos,
        overdue_todos=overdue_todos,
        active_reminders=active_reminders,
        active_projects=active_projects,
    )


@admin_router.post(
    "/users", response_model=UserAdminRead, status_code=status.HTTP_201_CREATED
)
async def create_user(
    payload: UserAdminCreate,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Pre-provision an account. It is claimable once the owner signs in."""
    email = str(payload.email).lower()
    existing = await session.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    if payload.username:
        existing = await session.scalar(
            select(User).where(User.username == payload.username)
        )
        if existing is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")

    target = User(
        firebase_uid=f"{PENDING_FIREBASE_UID_PREFIX}{uuid.uuid4().hex}",
        email=email,
        username=payload.username,
        role=UserRoleEnum(payload.role.value),
        is_active=payload.is_active,
        is_verified=False,
    )
    session.add(target)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email or username already in use")

    record(
        session,
        admin.user_id,
        "user.created",
        target_user_id=target.user_id,
        target_type="user",
        target_id=str(target.user_id),
        detail={"email": email, "role": getattr(payload.role, "value", payload.role)},
    )
    await session.commit()
    return target


@admin_router.get("/users", response_model=list[UserAdminRead])
async def list_users(
    q: str | None = Query(None, max_length=100, description="Match email or username"),
    role: UserRole | None = None,
    is_active: bool | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = select(User)

    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            or_(User.email.ilike(needle), User.username.ilike(needle))
        )
    if role is not None:
        statement = statement.where(User.role == role)
    if is_active is not None:
        statement = statement.where(User.is_active.is_(is_active))

    result = await session.scalars(statement.order_by(User.created_at.desc()))
    return list(result.all())


@admin_router.get("/users/{user_id}", response_model=AdminUserDetail)
async def read_user(
    user_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """One account plus the rows it owns, for the support detail page."""
    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    live = Todo.user_id == user_id, Todo.deleted_at.is_(None)
    todo_count = await _count(
        session, select(func.count()).select_from(Todo).where(*live)
    )
    open_todo_count = await _count(
        session,
        select(func.count())
        .select_from(Todo)
        .where(*live, Todo.is_completed.is_(False)),
    )
    overdue_todo_count = await _count(
        session,
        select(func.count())
        .select_from(Todo)
        .where(
            *live,
            Todo.is_completed.is_(False),
            Todo.due_date.is_not(None),
            Todo.due_date < utcnow(),
        ),
    )
    project_count = await _count(
        session,
        select(func.count())
        .select_from(Project)
        .where(Project.user_id == user_id, Project.archived_at.is_(None)),
    )
    tag_count = await _count(
        session,
        select(func.count()).select_from(Tag).where(Tag.user_id == user_id),
    )
    reminder_count = await _count(
        session,
        select(func.count())
        .select_from(Reminder)
        .where(Reminder.user_id == user_id, Reminder.is_active.is_(True)),
    )

    return AdminUserDetail(
        **UserAdminRead.model_validate(target).model_dump(),
        todo_count=todo_count,
        open_todo_count=open_todo_count,
        completed_todo_count=todo_count - open_todo_count,
        overdue_todo_count=overdue_todo_count,
        project_count=project_count,
        tag_count=tag_count,
        reminder_count=reminder_count,
    )


@admin_router.patch("/users/{user_id}", response_model=UserAdminRead)
async def update_user(
    user_id: int,
    payload: UserAdminUpdate,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    changes = payload.model_dump(exclude_unset=True)
    if user_id == admin.user_id and ("role" in changes or changes.get("is_active") is False):
        # An admin must not lock themselves out of the dashboard.
        raise HTTPException(status.HTTP_409_CONFLICT, "Admins cannot change their own role or state")

    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    if "email" in changes:
        changes["email"] = str(changes["email"]).lower()
    profile_fields = {"email", "username", "photo_url", "is_verified"} & changes.keys()
    for field, value in changes.items():
        setattr(target, field, value)
    if profile_fields:
        record(
            session,
            admin.user_id,
            "user.profile_change",
            target_user_id=user_id,
            target_type="user",
            target_id=str(user_id),
            detail={field: changes[field] for field in profile_fields},
        )
    if "role" in changes:
        role = getattr(changes["role"], "value", changes["role"])
        record(
            session,
            admin.user_id,
            "user.role_change",
            target_user_id=user_id,
            target_type="user",
            target_id=str(user_id),
            detail={"role": role},
        )
    if "is_active" in changes:
        record(
            session,
            admin.user_id,
            "user.status_change",
            target_user_id=user_id,
            target_type="user",
            target_id=str(user_id),
            detail={"is_active": bool(changes["is_active"])},
        )
    try:
        await session.flush()
    except IntegrityError:
        # email and username are UNIQUE in the users table
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email or username already in use")
    await session.commit()
    return target


@admin_router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Delete an account and everything it owns (the FKs cascade)."""
    if user_id == admin.user_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Admins cannot delete their own account")

    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    if target.role == UserRole.ADMIN:
        other_admins = await _count(
            session,
            select(func.count())
            .select_from(User)
            .where(User.role == UserRoleEnum.ADMIN, User.user_id != user_id),
        )
        if other_admins == 0:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Cannot delete the last admin account"
            )

    email = target.email
    await session.delete(target)
    record(
        session,
        admin.user_id,
        "user.deleted",
        target_type="user",
        target_id=str(user_id),
        detail={"email": email},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.post("/users/{user_id}/revoke-sessions", response_model=dict[str, int])
async def revoke_user_sessions(
    user_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Sign a user out of every device by revoking their refresh tokens."""
    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    result = await session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=utcnow())
    )
    revoked = int(result.rowcount or 0)
    record(
        session,
        admin.user_id,
        "user.sessions_revoked",
        target_user_id=user_id,
        target_type="user",
        target_id=str(user_id),
        detail={"revoked": revoked},
    )
    await session.commit()
    return {"revoked": revoked}
