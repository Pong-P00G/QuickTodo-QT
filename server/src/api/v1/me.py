import logging

from fastapi import APIRouter, Depends, HTTPException, status
from firebase_admin import auth as fb_auth
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...models import Notification, Project, Subtask, Tag, Todo, TodoTag, User
from ...schemas import (
    NotificationRead,
    ProjectRead,
    SubtaskRead,
    TagRead,
    TodoRead,
    TodoTagRead,
    UserRead,
    UserUpdate,
)
from .deps import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserRead)
async def read_me(user: User = Depends(get_current_user)):
    return user


@router.patch("", response_model=UserRead)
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
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")
    await session.commit()
    return user


@router.post("/export")
async def export_my_data(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Everything the account owns, in one JSON document."""
    todos = list(
        (
            await session.scalars(
                select(Todo).where(Todo.user_id == user.user_id).order_by(Todo.todo_id)
            )
        ).all()
    )
    todo_ids = [todo.todo_id for todo in todos]

    projects = list(
        (await session.scalars(select(Project).where(Project.user_id == user.user_id))).all()
    )
    tags = list((await session.scalars(select(Tag).where(Tag.user_id == user.user_id))).all())
    notifications = list(
        (
            await session.scalars(
                select(Notification).where(Notification.user_id == user.user_id)
            )
        ).all()
    )
    subtasks = []
    todo_tags = []
    if todo_ids:
        subtasks = list(
            (await session.scalars(select(Subtask).where(Subtask.todo_id.in_(todo_ids)))).all()
        )
        todo_tags = list(
            (await session.scalars(select(TodoTag).where(TodoTag.todo_id.in_(todo_ids)))).all()
        )

    def dump(schema, rows):
        return [schema.model_validate(row).model_dump(mode="json") for row in rows]

    return {
        "exported_at": utcnow().isoformat(),
        "user": UserRead.model_validate(user).model_dump(mode="json"),
        "todos": dump(TodoRead, todos),
        "projects": dump(ProjectRead, projects),
        "tags": dump(TagRead, tags),
        "subtasks": dump(SubtaskRead, subtasks),
        "todo_tags": dump(TodoTagRead, todo_tags),
        "notifications": dump(NotificationRead, notifications),
    }


@router.delete("", status_code=status.HTTP_202_ACCEPTED)
async def delete_my_account(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Revoke every credential, then delete the row; children cascade."""
    try:
        fb_auth.revoke_refresh_tokens(user.firebase_uid)
    except Exception:
        logger.warning("could not revoke Firebase refresh tokens for user %s", user.user_id)

    await session.delete(user)
    await session.flush()
    await session.commit()
    return {
        "detail": "Account deleted. A confirmation email will follow.",
        "accepted": True,
    }
