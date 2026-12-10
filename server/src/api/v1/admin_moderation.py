"""Admin moderation for projects, tags and reminders."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...models import Project, Reminder, Tag, Todo, TodoTag, User
from ...schemas import AdminProjectRead, AdminReminderRead, AdminTagRead
from .admin_audit import record
from .deps import require_admin

admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/projects", response_model=list[AdminProjectRead])
async def list_projects(
    q: str | None = Query(None, max_length=200, description="Match name or owner email"),
    user_id: int | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    task_count = func.count(Todo.todo_id).label("task_count")
    statement = (
        select(Project, User.email, task_count)
        .join(User, User.user_id == Project.user_id)
        .outerjoin(
            Todo,
            and_(Todo.project_id == Project.project_id, Todo.deleted_at.is_(None)),
        )
        .group_by(Project.project_id, User.email)
    )
    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            or_(Project.project_name.ilike(needle), User.email.ilike(needle))
        )
    if user_id is not None:
        statement = statement.where(Project.user_id == user_id)

    rows = await session.execute(
        statement.order_by(Project.updated_at.desc()).limit(200)
    )
    return [
        AdminProjectRead(
            project_id=project.project_id,
            user_id=project.user_id,
            email=email,
            project_name=project.project_name,
            description=project.description,
            color=project.color,
            icon=project.icon,
            position=project.position,
            archived_at=project.archived_at,
            task_count=int(count or 0),
            created_at=project.created_at,
            updated_at=project.updated_at,
        )
        for project, email, count in rows.all()
    ]


@admin_router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_project(
    project_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")

    await session.delete(project)
    record(
        session,
        admin.user_id,
        "project.deleted",
        target_user_id=project.user_id,
        target_type="project",
        target_id=str(project.project_id),
        detail={"name": project.project_name},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.get("/tags", response_model=list[AdminTagRead])
async def list_tags(
    q: str | None = Query(None, max_length=200, description="Match name or owner email"),
    user_id: int | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = (
        select(Tag, User.email, func.count(Todo.todo_id))
        .join(User, User.user_id == Tag.user_id)
        .outerjoin(TodoTag, TodoTag.tag_id == Tag.tag_id)
        .outerjoin(
            Todo,
            and_(Todo.todo_id == TodoTag.todo_id, Todo.deleted_at.is_(None)),
        )
        .group_by(Tag.tag_id, User.email)
    )
    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            or_(Tag.tag_name.ilike(needle), User.email.ilike(needle))
        )
    if user_id is not None:
        statement = statement.where(Tag.user_id == user_id)

    rows = await session.execute(statement.order_by(Tag.updated_at.desc()).limit(200))
    return [
        AdminTagRead(
            tag_id=tag.tag_id,
            user_id=tag.user_id,
            email=email,
            tag_name=tag.tag_name,
            description=tag.description,
            task_count=int(count or 0),
            created_at=tag.created_at,
            updated_at=tag.updated_at,
        )
        for tag, email, count in rows.all()
    ]


@admin_router.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_tag(
    tag_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    tag = await session.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tag not found")

    await session.delete(tag)
    record(
        session,
        admin.user_id,
        "tag.deleted",
        target_user_id=tag.user_id,
        target_type="tag",
        target_id=str(tag.tag_id),
        detail={"name": tag.tag_name},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.get("/reminders", response_model=list[AdminReminderRead])
async def list_reminders(
    q: str | None = Query(None, max_length=200, description="Match title or owner email"),
    user_id: int | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = select(Reminder, User.email).join(
        User, User.user_id == Reminder.user_id
    )
    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            or_(Reminder.title.ilike(needle), User.email.ilike(needle))
        )
    if user_id is not None:
        statement = statement.where(Reminder.user_id == user_id)

    rows = await session.execute(
        statement.order_by(Reminder.remind_at.desc()).limit(200)
    )
    return [
        AdminReminderRead(
            reminder_id=reminder.reminder_id,
            user_id=reminder.user_id,
            email=email,
            todo_id=reminder.todo_id,
            project_id=reminder.project_id,
            title=reminder.title,
            message=reminder.message,
            remind_at=reminder.remind_at,
            is_active=reminder.is_active,
            is_daily=reminder.is_daily,
            sent_at=reminder.sent_at,
            created_at=reminder.created_at,
        )
        for reminder, email in rows.all()
    ]


@admin_router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_reminder(
    reminder_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    reminder = await session.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Reminder not found")

    await session.delete(reminder)
    record(
        session,
        admin.user_id,
        "reminder.deleted",
        target_user_id=reminder.user_id,
        target_type="reminder",
        target_id=str(reminder.reminder_id),
        detail={"title": reminder.title},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
