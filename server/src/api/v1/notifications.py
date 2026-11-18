from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...models import Device, Notification, User
from ...schemas import (
    DeviceCreate,
    DeviceRead,
    NotificationListMeta,
    NotificationListResponse,
    NotificationRead,
)
from .deps import get_current_user

router = APIRouter(tags=["notifications"])


async def _owned_notification(
    notification_id: int, user: User, session: AsyncSession
) -> Notification:
    notification = await session.scalar(
        select(Notification).where(
            Notification.notification_id == notification_id,
            Notification.user_id == user.user_id,
        )
    )
    if notification is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    return notification


@router.get("/notifications", response_model=NotificationListResponse)
async def list_notifications(
    unread_only: bool = False,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(Notification).where(Notification.user_id == user.user_id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    rows = list(
        (await session.scalars(stmt.order_by(Notification.created_at.desc()))).all()
    )

    unread_count = await session.scalar(
        select(func.count(Notification.notification_id)).where(
            Notification.user_id == user.user_id, Notification.is_read.is_(False)
        )
    )

    return NotificationListResponse(
        data=rows, meta=NotificationListMeta(unread_count=unread_count or 0)
    )


@router.patch("/notifications/{notification_id}/read", response_model=NotificationRead)
async def mark_notification_read(
    notification_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    notification = await _owned_notification(notification_id, user, session)
    notification.is_read = True
    await session.flush()
    await session.commit()
    return notification


@router.post("/notifications/read-all")
async def mark_all_read(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        update(Notification)
        .where(Notification.user_id == user.user_id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    await session.commit()
    return {"updated": result.rowcount or 0}


@router.post("/devices", response_model=DeviceRead, status_code=status.HTTP_201_CREATED)
async def register_device(
    payload: DeviceCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    device = await session.scalar(
        select(Device).where(
            Device.user_id == user.user_id,
            Device.device_identifier == payload.device_identifier,
        )
    )
    if device is None:
        device = Device(user_id=user.user_id, **payload.model_dump())
        session.add(device)
    else:
        device.platform = payload.platform
        device.push_token = payload.push_token
        device.updated_at = utcnow()

    await session.flush()
    await session.commit()
    return device

