from fastapi import Depends, HTTPException, Request
from firebase_admin import auth as fb_auth
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db, utcnow
from ..models import User


def _verify(request: Request) -> dict:
    """Accept the httpOnly session cookie, or a Bearer ID token."""
    cookie = request.cookies.get("session")
    try:
        if cookie:
            return fb_auth.verify_session_cookie(cookie, check_revoked=True)

        header = request.headers.get("Authorization", "")
        if header.startswith("Bearer "):
            return fb_auth.verify_id_token(header[7:], check_revoked=True)
    except Exception:
        raise HTTPException(401, "Invalid or expired credentials")

    raise HTTPException(401, "Not authenticated")


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> User:
    claims = _verify(request)
    uid = claims["uid"]

    user = await session.scalar(select(User).where(User.firebase_uid == uid))

    if user is None:
        email = claims.get("email")
        if not email:
            raise HTTPException(400, "Account has no email address")

        user = User(
            firebase_uid=uid,
            email=email,
            username=None,
            photo_url=claims.get("picture"),
            is_verified=bool(claims.get("email_verified")),
        )
        session.add(user)
        try:
            await session.commit()
        except IntegrityError:
            # two parallel first requests, or the email already exists
            await session.rollback()
            user = await session.scalar(select(User).where(User.firebase_uid == uid))
            if user is None:
                raise HTTPException(409, "Email already registered to another account")
    else:
        # keep profile state in sync and record login
        user.is_verified = bool(claims.get("email_verified"))
        # only overwrite when Firebase supplies one: the claim is absent for
        # accounts without a profile photo, and absent must not erase the stored URL
        picture = claims.get("picture")
        if picture:
            user.photo_url = picture
        user.last_login = utcnow()
        await session.commit()

    if not user.is_active:
        raise HTTPException(403, "Account disabled")

    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role.value != "admin":
        raise HTTPException(403, "Admin only")
    return user
