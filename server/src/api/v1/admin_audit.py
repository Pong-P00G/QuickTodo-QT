"""Admin audit trail: who changed what, for support and accountability."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...models import AdminAuditLog, User
from ...schemas import AdminAuditRead
from .deps import require_admin

admin_router = APIRouter(prefix="/admin", tags=["admin"])


def record(
    session: AsyncSession,
    actor_user_id: int | None,
    action: str,
    *,
    target_user_id: int | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    detail: dict | None = None,
) -> None:
    """Queue one audit row in the same transaction as the action it describes."""
    session.add(
        AdminAuditLog(
            actor_user_id=actor_user_id,
            action=action,
            target_user_id=target_user_id,
            target_type=target_type,
            target_id=target_id,
            detail=detail or {},
        )
    )


@admin_router.get("/audit", response_model=list[AdminAuditRead])
async def list_audit(
    action: str | None = Query(None, max_length=60),
    actor_id: int | None = None,
    limit: int = Query(50, ge=1, le=200),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    statement = select(AdminAuditLog, User.email).outerjoin(
        User, User.user_id == AdminAuditLog.actor_user_id
    )
    if action:
        statement = statement.where(AdminAuditLog.action == action)
    if actor_id is not None:
        statement = statement.where(AdminAuditLog.actor_user_id == actor_id)

    rows = await session.execute(
        statement.order_by(AdminAuditLog.created_at.desc()).limit(limit)
    )
    return [
        AdminAuditRead(
            audit_id=entry.audit_id,
            actor_user_id=entry.actor_user_id,
            actor_email=email,
            action=entry.action,
            target_user_id=entry.target_user_id,
            target_type=entry.target_type,
            target_id=entry.target_id,
            detail=entry.detail or {},
            created_at=entry.created_at,
        )
        for entry, email in rows.all()
    ]
