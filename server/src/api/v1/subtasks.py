from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...models import Subtask, Todo, User
from ...schemas import SubtaskCreate, SubtaskRead, SubtaskUpdate
from .deps import get_current_user
from .todos import get_owned_todo

router = APIRouter(tags=["subtasks"])


async def _owned_subtask(subtask_id: int, user: User, session: AsyncSession) -> Subtask:
    subtask = await session.scalar(
        select(Subtask)
        .join(Todo, Subtask.todo_id == Todo.todo_id)
        .where(
            Subtask.subtask_id == subtask_id,
            Todo.user_id == user.user_id,
            Todo.deleted_at.is_(None),
        )
    )
    if subtask is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subtask not found")
    return subtask


@router.get("/todos/{todo_id}/subtasks", response_model=list[SubtaskRead])
async def list_subtasks(
    todo_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await get_owned_todo(todo_id, user, session)
    rows = await session.scalars(
        select(Subtask)
        .where(Subtask.todo_id == todo.todo_id)
        .order_by(Subtask.subtask_id)
    )
    return list(rows.all())


@router.post(
    "/todos/{todo_id}/subtasks",
    response_model=SubtaskRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_subtask(
    todo_id: int,
    payload: SubtaskCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await get_owned_todo(todo_id, user, session)
    subtask = Subtask(todo_id=todo.todo_id, **payload.model_dump())
    session.add(subtask)
    await session.flush()
    await session.commit()
    return subtask


@router.patch("/subtasks/{subtask_id}", response_model=SubtaskRead)
async def update_subtask(
    subtask_id: int,
    payload: SubtaskUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    subtask = await _owned_subtask(subtask_id, user, session)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(subtask, field, value)
    await session.flush()
    await session.commit()
    return subtask


@router.delete("/subtasks/{subtask_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subtask(
    subtask_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    subtask = await _owned_subtask(subtask_id, user, session)
    await session.delete(subtask)
    await session.flush()
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
