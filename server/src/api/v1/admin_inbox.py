"""Admin controls for the notification inbox and registered devices."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...models import Device, Notification, User
from ...schemas import AdminDeviceRead, AdminNotificationRead
from .admin_audit import record
from .deps import require_admin

admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/notifications", response_model=list[AdminNotificationRead])
async def list_notifications(
    q: str | None = Query(None, max_length=200, description="Match title, message or email"),
    user_id: int | None = None,
    unread_only: bool = False,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = select(Notification, User.email).join(
        User, User.user_id == Notification.user_id
    )
    if user_id is not None:
        statement = statement.where(Notification.user_id == user_id)
    if unread_only:
        statement = statement.where(Notification.is_read.is_(False))
    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Notification.title.ilike(needle),
                Notification.message.ilike(needle),
                User.email.ilike(needle),
            )
        )

    rows = await session.execute(
        statement.order_by(Notification.created_at.desc()).limit(200)
    )
    return [
        AdminNotificationRead(
            notification_id=notification.notification_id,
            user_id=notification.user_id,
            email=email,
            todo_id=notification.todo_id,
            title=notification.title,
            message=notification.message,
            is_read=notification.is_read,
            remind_at=notification.remind_at,
            sent_at=notification.sent_at,
            created_at=notification.created_at,
        )
        for notification, email in rows.all()
    ]


@admin_router.delete(
    "/notifications/{notification_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_notification(
    notification_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    notification = await session.get(Notification, notification_id)
    if notification is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")

    await session.delete(notification)
    record(
        session,
        admin.user_id,
        "notification.deleted",
        target_user_id=notification.user_id,
        target_type="notification",
        target_id=str(notification.notification_id),
        detail={"title": notification.title},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.get("/devices", response_model=list[AdminDeviceRead])
async def list_devices(
    q: str | None = Query(None, max_length=200, description="Match email, identifier or platform"),
    user_id: int | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = select(Device, User.email).join(User, User.user_id == Device.user_id)
    if user_id is not None:
        statement = statement.where(Device.user_id == user_id)
    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                User.email.ilike(needle),
                User.username.ilike(needle),
                Device.device_identifier.ilike(needle),
                Device.platform.ilike(needle),
            )
        )

    rows = await session.execute(
        statement.order_by(Device.updated_at.desc()).limit(200)
    )
    return [
        AdminDeviceRead(
            device_id=device.device_id,
            user_id=device.user_id,
            email=email,
            device_identifier=device.device_identifier,
            platform=device.platform,
            push_token=device.push_token,
            created_at=device.created_at,
            updated_at=device.updated_at,
        )
        for device, email in rows.all()
    ]


@admin_router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_device(
    device_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Unregister one install; it re-registers itself the next time it signs in."""
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")

    await session.delete(device)
    record(
        session,
        admin.user_id,
        "device.deleted",
        target_user_id=device.user_id,
        target_type="device",
        target_id=str(device.device_id),
        detail={"device_identifier": device.device_identifier},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
