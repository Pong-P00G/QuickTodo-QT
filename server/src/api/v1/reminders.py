from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ...core.database import get_db
from ...api.v1.deps import get_current_user
from ...models import Reminder, Todo, User
from ...schemas import ReminderCreate, ReminderRead, ReminderUpdate


router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.post("/", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
async def create_reminder(
    payload: ReminderCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    # Verify todo belongs to user
    todo = await session.scalar(
        select(Todo).where(Todo.todo_id == payload.todo_id, Todo.user_id == current_user.user_id)
    )
    if todo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )

    # Create reminder
    reminder = Reminder(
        todo_id=payload.todo_id,
        user_id=current_user.user_id,
        title=payload.title,
        message=payload.message,
        remind_at=payload.remind_at,
        is_active=True
    )
    session.add(reminder)
    await session.commit()
    await session.refresh(reminder)
    return reminder


@router.get("/", response_model=list[ReminderRead])
async def list_reminders(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    result = await session.scalars(
        select(Reminder).where(
            Reminder.user_id == current_user.user_id,
            Reminder.is_active == True
        )
    )
    return list(result.all())


@router.get("/{reminder_id}", response_model=ReminderRead)
async def get_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    reminder = await session.scalar(
        select(Reminder).where(
            Reminder.reminder_id == reminder_id,
            Reminder.user_id == current_user.user_id,
            Reminder.is_active == True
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
    session: AsyncSession = Depends(get_db)
):
    reminder = await session.scalar(
        select(Reminder).where(
            Reminder.reminder_id == reminder_id,
            Reminder.user_id == current_user.user_id,
            Reminder.is_active == True
        )
    )
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(reminder, field, value)

    await session.commit()
    await session.refresh(reminder)
    return reminder


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    reminder = await session.scalar(
        select(Reminder).where(
            Reminder.reminder_id == reminder_id,
            Reminder.user_id == current_user.user_id,
            Reminder.is_active == True
        )
    )
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found")

    reminder.is_active = False
    await session.commit()