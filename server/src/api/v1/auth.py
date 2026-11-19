from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from firebase_admin import auth as fb_auth
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import settings
from ...core.database import get_db, utcnow
from ...core.security import create_access_token, hash_refresh_token, new_refresh_token
from ...models import RefreshToken, User
from ...schemas import (
    FirebaseLogin,
    RefreshRequest,
    SessionRead,
    TokenPair,
    UserRead,
)
from .deps import ensure_user, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])
SESSION_DAYS = 7


class SessionIn(BaseModel):
    id_token: str


def _expired(moment) -> bool:
    """Compare against utcnow even if a driver hands back a naive datetime."""
    if moment is None:
        return False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment < utcnow()


def _issue_refresh(user_id: int, device_id: str | None, user_agent: str | None) -> tuple[RefreshToken, str]:
    raw, hashed = new_refresh_token()
    row = RefreshToken(
        user_id=user_id,
        token=hashed,
        device_id=device_id,
        user_agent=user_agent,
        expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
    )
    return row, raw


def _pair_for(user_id: int, raw_refresh: str) -> TokenPair:
    return TokenPair(
        access_token=create_access_token(user_id),
        refresh_token=raw_refresh,
        expires_in=settings.access_token_minutes * 60,
    )


@router.post("/session")
def create_session(body: SessionIn, response: Response):
    """Web clients keep the Firebase session cookie; mobile uses /auth/firebase."""
    try:
        cookie = fb_auth.create_session_cookie(
            body.id_token, expires_in=timedelta(days=SESSION_DAYS)
        )
    except Exception:
        raise HTTPException(401, "Invalid ID token")

    response.set_cookie(
        "session", cookie,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=60 * 60 * 24 * SESSION_DAYS,
        path="/",
    )
    return {"ok": True}


@router.post("/firebase", response_model=TokenPair)
async def login_with_firebase(
    body: FirebaseLogin,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Exchange a Firebase ID token for our own token pair — once, per device."""
    try:
        claims = fb_auth.verify_id_token(
            body.id_token,
            check_revoked=True,
            clock_skew_seconds=settings.token_clock_skew_seconds,
        )
    except fb_auth.ExpiredIdTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token expired")
    except fb_auth.RevokedIdTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token revoked")
    except fb_auth.InvalidIdTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid ID token")
    except fb_auth.UserDisabledError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account disabled")
    except fb_auth.UserNotFoundError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token revoked")
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid ID token")

    user = await ensure_user(claims, session)

    row, raw = _issue_refresh(
        user.user_id,
        body.device_id,
        request.headers.get("user-agent", "")[:256] or None,
    )
    session.add(row)
    await session.commit()

    return _pair_for(user.user_id, raw)


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(body: RefreshRequest, session: AsyncSession = Depends(get_db)):
    """Rotate the refresh token. A reused token revokes the whole device family."""
    row = await session.scalar(
        select(RefreshToken).where(RefreshToken.token == hash_refresh_token(body.refresh_token))
    )
    if row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token unknown")

    if row.revoked_at is not None:
        # A rotated token came back: treat it as theft.
        family = await session.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == row.user_id,
                RefreshToken.device_id == row.device_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        for sibling in family.all():
            sibling.revoked_at = utcnow()
        await session.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token reused")

    if _expired(row.expires_at):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token expired")

    user = await session.get(User, row.user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token unknown")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account disabled")

    replacement, raw = _issue_refresh(
        row.user_id, body.device_id or row.device_id, row.user_agent
    )
    session.add(replacement)
    await session.flush()

    row.revoked_at = utcnow()
    row.replaced_by = replacement.refresh_token_id
    await session.commit()

    return _pair_for(row.user_id, raw)


@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    rows = await session.scalars(
        select(RefreshToken)
        .where(RefreshToken.user_id == user.user_id, RefreshToken.revoked_at.is_(None))
        .order_by(RefreshToken.created_at.desc())
    )
    return [row for row in rows.all() if not _expired(row.expires_at)]


@router.delete("/sessions/{refresh_token_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_session(
    refresh_token_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    row = await session.scalar(
        select(RefreshToken).where(
            RefreshToken.refresh_token_id == refresh_token_id,
            RefreshToken.user_id == user.user_id,
        )
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    row.revoked_at = utcnow()
    await session.flush()
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/logout")
async def logout(
    response: Response,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    try:
        fb_auth.revoke_refresh_tokens(user.firebase_uid)
    except Exception:
        # Firebase may be unreachable; the local sessions are still revoked.
        pass

    rows = await session.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user.user_id, RefreshToken.revoked_at.is_(None)
        )
    )
    for row in rows.all():
        row.revoked_at = utcnow()
    await session.commit()

    response.delete_cookie("session", path="/")
    return {"ok": True}


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user
