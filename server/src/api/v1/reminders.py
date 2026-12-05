"""Reminders that fire when their time arrives.

Every reminder watches one task or one project. The client picks the target and
a time; ``GET /reminders/due`` returns the alerts that are now due and stamps
``sent_at`` so each one is delivered once.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...api.v1.deps import get_current_user
from ...core.database import get_db, utcnow
from ...models import Project, Reminder, Todo, User
from ...schemas import ReminderCreate, ReminderRead, ReminderUpdate

router = APIRouter(prefix="/reminders", tags=["reminders"])


async def owned_todo(todo_id: int, user: User, session: AsyncSession) -> Todo:
    todo = await session.scalar(
        select(Todo).where(Todo.todo_id == todo_id, Todo.user_id == user.user_id)
    )
    if todo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Todo not found")
    return todo


async def owned_project(project_id: int, user: User, session: AsyncSession) -> Project:
    project = await session.scalar(
        select(Project).where(
            Project.project_id == project_id, Project.user_id == user.user_id
        )
    )
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


def next_daily_occurrence(remind_at: datetime, now: datetime) -> datetime:
    """Daily routines always point at the next future run."""
    step = timedelta(days=1)
    while remind_at <= now:
        remind_at += step
    return remind_at


def default_title(todo: Todo | None, project: Project | None) -> str:
    """A reminder picked straight from a task or project needs no typed title."""
    label = todo.title if todo is not None else project.project_name
    return (label or "Reminder").strip()[:200]


@router.post("/", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
async def create_reminder(
    payload: ReminderCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = project = None
    if payload.todo_id is not None:
        todo = await owned_todo(payload.todo_id, current_user, session)
    else:
        project = await owned_project(payload.project_id, current_user, session)

    title = (payload.title or "").strip() or default_title(todo, project)

    remind_at = payload.remind_at
    if payload.is_daily:
        # A routine set for a time that already passed starts tomorrow.
        remind_at = next_daily_occurrence(remind_at, utcnow())

    reminder = Reminder(
        todo_id=payload.todo_id,
        project_id=payload.project_id,
        user_id=current_user.user_id,
        title=title,
        message=payload.message,
        remind_at=remind_at,
        is_active=True,
        is_daily=payload.is_daily,
    )
    session.add(reminder)
    await session.commit()
    await session.refresh(reminder)
    return reminder


@router.get("/", response_model=list[ReminderRead])
async def list_reminders(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Every reminder, including dismissed ones so they can be restored."""
    result = await session.scalars(
        select(Reminder)
        .where(Reminder.user_id == current_user.user_id)
        .order_by(Reminder.remind_at)
    )
    return list(result.all())


@router.get("/due", response_model=list[ReminderRead])
async def list_due_reminders(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Alerts whose time has come.

    One-shot reminders are stamped ``sent_at`` so they fire once. Daily routines
    roll ``remind_at`` forward to the next future run instead, which also covers
    days the app was closed.
    """
    now = utcnow()
    rows = list(
        (
            await session.scalars(
                select(Reminder)
                .where(
                    Reminder.user_id == current_user.user_id,
                    Reminder.is_active.is_(True),
                    Reminder.remind_at <= now,
                    or_(Reminder.is_daily.is_(True), Reminder.sent_at.is_(None)),
                )
                .order_by(Reminder.remind_at)
            )
        ).all()
    )
    for reminder in rows:
        reminder.sent_at = now
        if reminder.is_daily:
            reminder.remind_at = next_daily_occurrence(reminder.remind_at, now)
    if rows:
        await session.commit()
    return rows


@router.get("/{reminder_id}", response_model=ReminderRead)
async def get_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    reminder = await session.scalar(
        select(Reminder).where(
            Reminder.reminder_id == reminder_id,
            Reminder.user_id == current_user.user_id,
            Reminder.is_active.is_(True),
        )
    )
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return reminder


@router.patch("/{reminder_id}", response_model=ReminderRead)
async def update_reminder(
    reminder_id: int,
    payload: ReminderUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    # Dismissed rows stay addressable so the client can restore one.
    reminder = await session.scalar(
        select(Reminder).where(
            Reminder.reminder_id == reminder_id,
            Reminder.user_id == current_user.user_id,
        )
    )
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found")

    data = payload.model_dump(exclude_unset=True)
    was_dismissed = not reminder.is_active

    # Switching target clears the other one, so a reminder always has exactly one.
    # Clients send the full pair (one of them null) when editing, so the null is
    # not a target of its own — exactly one non-null id is what matters.
    if "todo_id" in data or "project_id" in data:
        todo_id = data.pop("todo_id", None)
        project_id = data.pop("project_id", None)
        if (todo_id is None) == (project_id is None):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Pick a task or a project")
        if todo_id is not None:
            todo = await owned_todo(todo_id, current_user, session)
            reminder.todo_id = todo.todo_id
            reminder.project_id = None
        else:
            project = await owned_project(project_id, current_user, session)
            reminder.project_id = project.project_id
            reminder.todo_id = None

    for field, value in data.items():
        setattr(reminder, field, value)

    # Moving the time re-arms the alert: it should fire again at the new time.
    if "remind_at" in data:
        reminder.sent_at = None

    # A routine edited after its time has passed waits for tomorrow instead of
    # firing the moment the page refreshes.
    if reminder.is_daily:
        now = utcnow()
        reminder.remind_at = next_daily_occurrence(reminder.remind_at, now)

    # Restoring a dismissed reminder re-arms it, even if its alert already fired.
    if was_dismissed and reminder.is_active:
        reminder.sent_at = None

    await session.commit()
    await session.refresh(reminder)
    return reminder


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    reminder = await session.scalar(
        select(Reminder).where(
            Reminder.reminder_id == reminder_id,
            Reminder.user_id == current_user.user_id,
            Reminder.is_active.is_(True),
        )
    )
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found")

    reminder.is_active = False
    await session.commit()
