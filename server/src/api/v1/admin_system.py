"""Operational admin tooling: system health and live sessions."""

import time

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import settings
from ...core.database import get_db, utcnow
from ...models import RefreshToken, User
from ...schemas import AdminSessionRead, AdminSystemStatus
from .admin_audit import record
from .deps import require_admin

admin_router = APIRouter(prefix="/admin", tags=["admin"])

# Process start, for the uptime counter.
STARTED_AT = time.monotonic()


def _database_target() -> str | None:
    """Driver/host/database only: the URL itself contains the password."""
    try:
        url = make_url(settings.database_url)
    except Exception:
        return None
    return f"{url.drivername}://{url.host}:{url.port}/{url.database}"


@admin_router.get("/system", response_model=AdminSystemStatus)
async def read_system_status(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    database_ok = True
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        database_ok = False
        await session.rollback()

    revision = None
    active_sessions = 0
    if database_ok:
        try:
            revision = await session.scalar(
                text("SELECT version_num FROM alembic_version")
            )
        except Exception:
            # No alembic_version table: the schema was created by create_all.
            await session.rollback()

        try:
            active_sessions = int(
                await session.scalar(
                    select(func.count())
                    .select_from(RefreshToken)
                    .where(
                        RefreshToken.revoked_at.is_(None),
                        RefreshToken.expires_at.is_not(None),
                        RefreshToken.expires_at > utcnow(),
                    )
                )
                or 0
            )
        except Exception:
            await session.rollback()

    return AdminSystemStatus(
        status="ok" if database_ok else "degraded",
        database_ok=database_ok,
        database_target=_database_target(),
        schema_revision=revision,
        firebase_configured=bool(
            settings.firebase_credentials or settings.firebase_credentials_json
        ),
        active_sessions=active_sessions,
        uptime_seconds=int(time.monotonic() - STARTED_AT),
        server_time=utcnow(),
        auto_create_schema=settings.auto_create_schema,
        debug=settings.debug,
        cookie_secure=settings.cookie_secure,
        cors_origins=list(settings.cors_origins),
    )


@admin_router.get("/sessions", response_model=list[AdminSessionRead])
async def list_sessions(
    q: str | None = Query(None, max_length=100, description="Match email or username"),
    user_id: int | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    """Every refresh token that can still mint an access token."""
    statement = (
        select(RefreshToken, User.email)
        .join(User, User.user_id == RefreshToken.user_id)
        .where(
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at.is_not(None),
            RefreshToken.expires_at > utcnow(),
        )
    )
    if user_id is not None:
        statement = statement.where(RefreshToken.user_id == user_id)
    if q and q.strip():
        needle = f"%{q.strip()}%"
        statement = statement.where(
            User.email.ilike(needle) | User.username.ilike(needle)
        )

    rows = await session.execute(
        statement.order_by(RefreshToken.created_at.desc()).limit(200)
    )
    return [
        AdminSessionRead(
            refresh_token_id=token.refresh_token_id,
            user_id=token.user_id,
            email=email,
            device_id=token.device_id,
            user_agent=token.user_agent,
            created_at=token.created_at,
            expires_at=token.expires_at,
        )
        for token, email in rows.all()
    ]


@admin_router.delete(
    "/sessions/{refresh_token_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def revoke_session(
    refresh_token_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
):
    row = await session.get(RefreshToken, refresh_token_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")

    if row.revoked_at is None:
        row.revoked_at = utcnow()
        record(
            session,
            admin.user_id,
            "session.revoked",
            target_user_id=row.user_id,
            target_type="refresh_token",
            target_id=str(row.refresh_token_id),
        )
        await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
