from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...core.garden import award_task_moment
from ...models import Project, Todo, User
from ...schemas import TodoCreate, TodoRead, TodoUpdate
from .deps import get_current_user

router = APIRouter(prefix="/todo", tags=["todo"])


async def _get_owned_todo(todo_id: int, user: User, session: AsyncSession) -> Todo:
    """Fetch a todo that belongs to the current user, or 404."""
    todo = await session.scalar(
        select(Todo).where(Todo.todo_id == todo_id, Todo.user_id == user.user_id)
    )
    if todo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Todo not found")
    return todo


async def _check_project(project_id: int | None, user: User, session: AsyncSession) -> None:
    """Reject a project_id the current user does not own."""
    if project_id is None:
        return
    owned = await session.scalar(
        select(Project.project_id).where(
            Project.project_id == project_id, Project.user_id == user.user_id
        )
    )
    if owned is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown project")


@router.get("/todos", response_model=list[TodoRead])
async def get_todos(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    result = await session.scalars(
        select(Todo).where(Todo.user_id == user.user_id).order_by(Todo.created_at.desc())
    )
    return list(result.all())


@router.post("/todos", response_model=TodoRead, status_code=status.HTTP_201_CREATED)
async def create_todo(
    payload: TodoCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await _check_project(payload.project_id, user, session)
    todo = Todo(user_id=user.user_id, **payload.model_dump())
    if todo.is_completed:
        todo.completed_at = utcnow()
    session.add(todo)
    await session.flush()
    await session.commit()
    return todo


@router.get("/todos/{todo_id}", response_model=TodoRead)
async def get_todo(
    todo_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await _get_owned_todo(todo_id, user, session)


@router.patch("/todos/{todo_id}", response_model=TodoRead)
async def update_todo(
    todo_id: int,
    payload: TodoUpdate,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await _get_owned_todo(todo_id, user, session)
    data = payload.model_dump(exclude_unset=True)
    was_completed = todo.is_completed

    if "project_id" in data:
        await _check_project(data["project_id"], user, session)

    for field, value in data.items():
        setattr(todo, field, value)

    # keep completed_at in step with is_completed
    if "is_completed" in data:
        todo.completed_at = utcnow() if data["is_completed"] else None

    await session.flush()
    await session.commit()

    # Garden grows from finished work, off the request's critical path.
    if todo.is_completed and not was_completed:
        background.add_task(award_task_moment, user.user_id, todo.title)

    return todo


@router.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    todo_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await _get_owned_todo(todo_id, user, session)
    await session.delete(todo)
    await session.flush()
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
