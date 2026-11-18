from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...models import Project, Todo, User
from ...schemas import (
    ProjectCreateRequest,
    ProjectListItem,
    ProjectRead,
    ProjectReorder,
    ProjectUpdate,
)
from .deps import get_current_user

router = APIRouter(prefix="/projects", tags=["projects"])


async def get_owned_project(project_id: int, user: User, session: AsyncSession) -> Project:
    project = await session.scalar(
        select(Project).where(
            Project.project_id == project_id, Project.user_id == user.user_id
        )
    )
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


@router.get("", response_model=list[ProjectListItem])
async def list_projects(
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(Project).where(Project.user_id == user.user_id)
    if not include_archived:
        stmt = stmt.where(Project.archived_at.is_(None))
    projects = list(
        (await session.scalars(stmt.order_by(Project.position, Project.project_id))).all()
    )

    counts = dict(
        (
            await session.execute(
                select(Todo.project_id, func.count(Todo.todo_id))
                .where(
                    Todo.user_id == user.user_id,
                    Todo.deleted_at.is_(None),
                    Todo.is_completed.is_(False),
                    Todo.project_id.is_not(None),
                )
                .group_by(Todo.project_id)
            )
        ).all()
    )

    return [
        ProjectListItem.model_validate(project).model_copy(
            update={"open_count": counts.get(project.project_id, 0)}
        )
        for project in projects
    ]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    data = payload.model_dump(exclude_none=True)
    data.setdefault("position", 0)
    project = Project(user_id=user.user_id, **data)
    session.add(project)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Project name already exists")
    await session.commit()
    return project


@router.patch("/reorder", response_model=list[ProjectRead])
async def reorder_projects(
    payload: ProjectReorder,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    ids = payload.project_ids
    if len(set(ids)) != len(ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Duplicate project ids")

    projects = list(
        (
            await session.scalars(
                select(Project).where(
                    Project.user_id == user.user_id, Project.project_id.in_(ids)
                )
            )
        ).all()
    )
    if len(projects) != len(ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown project")

    by_id = {project.project_id: project for project in projects}
    for position, project_id in enumerate(ids):
        by_id[project_id].position = position

    await session.flush()
    await session.commit()
    return [by_id[project_id] for project_id in ids]


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    project = await get_owned_project(project_id, user, session)
    data = payload.model_dump(exclude_unset=True)

    if "archived" in data:
        project.archived_at = utcnow() if data.pop("archived") else None

    for field, value in data.items():
        setattr(project, field, value)

    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Project name already exists")
    await session.commit()
    return project
