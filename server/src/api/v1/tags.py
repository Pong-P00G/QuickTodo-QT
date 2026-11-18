from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...models import Tag, TodoTag, User
from ...schemas import TagCreate, TagListItem, TagRead, TagUpdate
from .deps import get_current_user

router = APIRouter(prefix="/tags", tags=["tags"])


async def get_owned_tag(tag_id: int, user: User, session: AsyncSession) -> Tag:
    tag = await session.scalar(
        select(Tag).where(Tag.tag_id == tag_id, Tag.user_id == user.user_id)
    )
    if tag is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tag not found")
    return tag


@router.get("", response_model=list[TagListItem])
async def list_tags(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    rows = (
        await session.execute(
            select(Tag, func.count(TodoTag.todo_tag_id))
            .outerjoin(TodoTag, TodoTag.tag_id == Tag.tag_id)
            .where(Tag.user_id == user.user_id)
            .group_by(Tag.tag_id)
            .order_by(func.lower(Tag.tag_name))
        )
    ).all()

    return [
        TagListItem.model_validate(tag).model_copy(update={"task_count": count})
        for tag, count in rows
    ]


@router.post("", response_model=TagRead, status_code=status.HTTP_201_CREATED)
async def create_tag(
    payload: TagCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    tag = Tag(user_id=user.user_id, **payload.model_dump())
    session.add(tag)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tag name already exists")
    await session.commit()
    return tag


@router.patch("/{tag_id}", response_model=TagRead)
async def update_tag(
    tag_id: int,
    payload: TagUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    tag = await get_owned_tag(tag_id, user, session)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(tag, field, value)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tag name already exists")
    await session.commit()
    return tag


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(
    tag_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Delete only the tag; the join rows cascade and the todos survive."""
    tag = await get_owned_tag(tag_id, user, session)
    await session.delete(tag)
    await session.flush()
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
