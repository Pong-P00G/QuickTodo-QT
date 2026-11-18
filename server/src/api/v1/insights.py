import re
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...models import Todo, User
from ...schemas import InsightDay, InsightsSummary
from .deps import get_current_user

router = APIRouter(prefix="/insights", tags=["insights"])

RANGE_PATTERN = re.compile(r"^(\d{1,3})d$")


def _parse_range(value: str) -> int:
    match = RANGE_PATTERN.match(value.strip())
    if match is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "range must look like 7d or 30d")
    days = int(match.group(1))
    if not 1 <= days <= 365:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "range must be between 1 and 365 days")
    return days


@router.get("/summary", response_model=InsightsSummary)
async def insights_summary(
    range_: str = Query("7d", alias="range"),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """One pre-aggregated payload; the client never downloads rows to count them."""
    days = _parse_range(range_)
    now = utcnow()
    start = now - timedelta(days=days - 1)
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)

    created = list(
        (
            await session.scalars(
                select(Todo).where(
                    Todo.user_id == user.user_id,
                    Todo.deleted_at.is_(None),
                    Todo.created_at >= start,
                )
            )
        ).all()
    )

    completed_rows = list(
        (
            await session.scalars(
                select(Todo).where(
                    Todo.user_id == user.user_id,
                    Todo.deleted_at.is_(None),
                    Todo.is_completed.is_(True),
                    Todo.completed_at.is_not(None),
                    Todo.completed_at >= start,
                )
            )
        ).all()
    )

    open_rows = list(
        (
            await session.scalars(
                select(Todo).where(
                    Todo.user_id == user.user_id,
                    Todo.deleted_at.is_(None),
                    Todo.is_completed.is_(False),
                )
            )
        ).all()
    )

    completed_days = {todo.completed_at.date(): 0 for todo in completed_rows if todo.completed_at}
    for todo in completed_rows:
        if todo.completed_at:
            completed_days[todo.completed_at.date()] += 1

    total = len(created)
    completed = sum(1 for todo in created if todo.is_completed)
    overdue = sum(
        1
        for todo in open_rows
        if todo.due_date is not None
        and (
            todo.due_date.replace(tzinfo=now.tzinfo)
            if todo.due_date.tzinfo is None
            else todo.due_date
        )
        < now
    )
    on_time = sum(
        1
        for todo in created
        if todo.is_completed
        and todo.due_date is not None
        and todo.completed_at is not None
        and (
            (todo.completed_at.replace(tzinfo=now.tzinfo) if todo.completed_at.tzinfo is None else todo.completed_at)
            <= (todo.due_date.replace(tzinfo=now.tzinfo) if todo.due_date.tzinfo is None else todo.due_date)
        )
    )

    # A streak counts consecutive days with at least one completion; today is
    # allowed to be empty until the day is over.
    cursor = now.date()
    if cursor not in completed_days:
        cursor -= timedelta(days=1)
    streak = 0
    while cursor in completed_days:
        streak += 1
        cursor -= timedelta(days=1)

    buckets = [
        InsightDay(
            date=(now - timedelta(days=offset)).date(),
            completed=completed_days.get((now - timedelta(days=offset)).date(), 0),
        )
        for offset in range(days - 1, -1, -1)
    ]

    return InsightsSummary(
        range=f"{days}d",
        period_days=days,
        total=total,
        completed=completed,
        completion_rate=round(completed / total * 100, 1) if total else 0.0,
        current_streak=streak,
        tasks_per_day=round(completed / days, 1),
        overdue=overdue,
        on_time=on_time,
        days=buckets,
    )
