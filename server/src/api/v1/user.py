from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...models import User
from ...schemas import UserAdminRead, UserRead, UserUpdate
from .deps import get_current_user, require_admin

router = APIRouter(prefix="/users", tags=["users"])
admin_router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/me", response_model=UserRead)
async def read_me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserRead)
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
        # username is UNIQUE in the users table
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")
    await session.commit()
    return user


@admin_router.get("/users", response_model=list[UserAdminRead])
async def list_users(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    result = await session.scalars(select(User).order_by(User.created_at.desc()))
    return list(result.all())
