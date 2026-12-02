from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...core.garden import award_task_moment
from ...models import Project, Tag, Todo, TodoTag, User
from ...schemas import TodoCreateRequest, TodoRead, TodoTagRead, TodoUpdate
from .deps import get_current_user

router = APIRouter(prefix="/todos", tags=["todos"])

VALID_STATUS = {"todo", "completed", "pending"}


async def get_owned_todo(
    todo_id: int,
    user: User,
    session: AsyncSession,
    include_deleted: bool = False,
) -> Todo:
    stmt = select(Todo).where(Todo.todo_id == todo_id, Todo.user_id == user.user_id)
    if not include_deleted:
        stmt = stmt.where(Todo.deleted_at.is_(None))
    todo = await session.scalar(stmt)
    if todo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Todo not found")
    return todo


async def check_project(project_id: int | None, user: User, session: AsyncSession) -> None:
    if project_id is None:
        return
    owned = await session.scalar(
        select(Project.project_id).where(
            Project.project_id == project_id, Project.user_id == user.user_id
        )
    )
    if owned is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown project")


async def check_tag(tag_id: int, user: User, session: AsyncSession) -> None:
    owned = await session.scalar(
        select(Tag.tag_id).where(Tag.tag_id == tag_id, Tag.user_id == user.user_id)
    )
    if owned is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown tag")


def _status_filter(values: str):
    """Map the client's todo/completed/pending vocabulary onto the columns we have."""
    wanted = {value.strip() for value in values.split(",") if value.strip()}
    if not wanted:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "status cannot be empty")
    unknown = wanted - VALID_STATUS
    if unknown:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Unknown status: {', '.join(sorted(unknown))}",
        )

    now = utcnow()
    clauses = []
    if "completed" in wanted:
        clauses.append(Todo.is_completed.is_(True))
    if "todo" in wanted:
        clauses.append(Todo.is_completed.is_(False))
    if "pending" in wanted:
        clauses.append(
            and_(
                Todo.is_completed.is_(False),
                Todo.due_date.is_not(None),
                Todo.due_date < now,
            )
        )
    return or_(*clauses)


@router.get("", response_model=list[TodoRead])
async def list_todos(
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
    status_values: str | None = Query(None, alias="status"),
    q: str | None = None,
    tag_id: int | None = None,
    project_id: int | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(Todo).where(Todo.user_id == user.user_id, Todo.deleted_at.is_(None))

    if from_ is not None:
        stmt = stmt.where(Todo.due_date >= from_)
    if to is not None:
        stmt = stmt.where(Todo.due_date <= to)
    if status_values:
        stmt = stmt.where(_status_filter(status_values))
    if q:
        stmt = stmt.where(Todo.title.ilike(f"%{q}%"))
    if tag_id is not None:
        stmt = stmt.where(Todo.todo_tags.any(TodoTag.tag_id == tag_id))
    if project_id is not None:
        stmt = stmt.where(Todo.project_id == project_id)

    # Dated rows first, earliest due at the top; undated rows fall to the end.
    stmt = stmt.order_by(Todo.due_date.is_(None), Todo.due_date, Todo.created_at.desc())

    return list((await session.scalars(stmt)).all())


@router.post("", response_model=TodoRead, status_code=status.HTTP_201_CREATED)
async def create_todo(
    payload: TodoCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await check_project(payload.project_id, user, session)

    todo = Todo(user_id=user.user_id, **payload.model_dump(exclude={"tag_ids"}))
    if todo.is_completed:
        todo.completed_at = utcnow()
    session.add(todo)
    await session.flush()

    tag_ids = list(dict.fromkeys(payload.tag_ids))
    if tag_ids:
        owned = set(
            (
                await session.scalars(
                    select(Tag.tag_id).where(
                        Tag.user_id == user.user_id, Tag.tag_id.in_(tag_ids)
                    )
                )
            ).all()
        )
        missing = set(tag_ids) - owned
        if missing:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, f"Unknown tag: {sorted(missing)[0]}"
            )
        session.add_all(TodoTag(todo_id=todo.todo_id, tag_id=tag_id) for tag_id in tag_ids)
        await session.flush()

    await session.commit()
    return todo


@router.get("/{todo_id}", response_model=TodoRead)
async def get_todo(
    todo_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await get_owned_todo(todo_id, user, session)


@router.patch("/{todo_id}", response_model=TodoRead)
async def update_todo(
    todo_id: int,
    payload: TodoUpdate,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await get_owned_todo(todo_id, user, session)
    data = payload.model_dump(exclude_unset=True)
    was_completed = todo.is_completed

    if "project_id" in data:
        await check_project(data["project_id"], user, session)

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


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    todo_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Soft delete: the row stays as a tombstone so /sync can replay the delete."""
    todo = await get_owned_todo(todo_id, user, session)
    todo.deleted_at = utcnow()
    await session.flush()
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{todo_id}/tags/{tag_id}", response_model=TodoTagRead, status_code=status.HTTP_201_CREATED)
async def attach_tag(
    todo_id: int,
    tag_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await get_owned_todo(todo_id, user, session)
    await check_tag(tag_id, user, session)

    existing = await session.scalar(
        select(TodoTag).where(TodoTag.todo_id == todo.todo_id, TodoTag.tag_id == tag_id)
    )
    if existing is not None:
        return existing

    link = TodoTag(todo_id=todo.todo_id, tag_id=tag_id)
    session.add(link)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tag already attached")
    await session.commit()
    return link


@router.delete("/{todo_id}/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def detach_tag(
    todo_id: int,
    tag_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    todo = await get_owned_todo(todo_id, user, session)
    link = await session.scalar(
        select(TodoTag).where(TodoTag.todo_id == todo.todo_id, TodoTag.tag_id == tag_id)
    )
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tag not attached")
    await session.delete(link)
    await session.flush()
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
