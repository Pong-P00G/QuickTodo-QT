import logging

from fastapi import Depends, HTTPException, Request, status
from firebase_admin import auth as fb_auth
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import settings
from ...core.database import get_db, utcnow
from ...core.security import decode_access_token
from ...models import User
from ...models.user import PENDING_FIREBASE_UID_PREFIX

logger = logging.getLogger(__name__)


def _verify(request: Request) -> tuple[str, object]:
    """Identify the caller as ``("local", user_id)`` or ``("firebase", claims)``.

    Firebase ID tokens carry their own string ``user_id`` claim, so the presence of
    a ``user_id`` key can never be used to detect our access tokens.
    """

    cookie = request.cookies.get("session")

    # Web client: Firebase session cookie
    if cookie:
        try:
            return "firebase", fb_auth.verify_session_cookie(
                cookie,
                check_revoked=True,
                clock_skew_seconds=settings.token_clock_skew_seconds,
            )
        except fb_auth.RevokedSessionCookieError:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session revoked. Sign in again.")
        except fb_auth.ExpiredSessionCookieError:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired. Sign in again.")
        except fb_auth.InvalidSessionCookieError:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session cookie")
        except fb_auth.UserDisabledError:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Account disabled")
        except fb_auth.UserNotFoundError:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session revoked. Sign in again.")

    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        token = header[7:]

        # Mobile client: the API's own access token needs no Firebase hop.
        user_id = decode_access_token(token)
        if user_id is not None:
            return "local", user_id

        try:
            return "firebase", fb_auth.verify_id_token(
                token,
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

    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")


async def ensure_user(claims: dict, session: AsyncSession) -> User:
    """Upsert the local user row for verified Firebase claims."""
    uid = claims["uid"]

    user = await session.scalar(select(User).where(User.firebase_uid == uid))

    if user is None:
        email = claims.get("email")
        if not email:
            raise HTTPException(400, "Account has no email address")

        # An admin may have pre-provisioned this email; the first verified
        # sign-in claims the row instead of colliding with its unique email.
        pending = await session.scalar(select(User).where(User.email == email))
        if pending is not None and pending.firebase_uid.startswith(
            PENDING_FIREBASE_UID_PREFIX
        ):
            pending.firebase_uid = uid
            pending.is_verified = bool(claims.get("email_verified"))
            picture = claims.get("picture")
            if picture:
                pending.photo_url = picture
            pending.last_login = utcnow()
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                raise HTTPException(409, "Email already registered to another account")
            user = pending
        else:
            if pending is not None:
                raise HTTPException(409, "Email already registered to another account")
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
                    raise HTTPException(
                        409, "Email already registered to another account"
                    )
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


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> User:
    kind, payload = _verify(request)

    # Access-token path: the user id is already local, no Firebase lookup.
    if kind == "local":
        user = await session.get(User, int(payload))
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
        if not user.is_active:
            raise HTTPException(403, "Account disabled")
        return user

    return await ensure_user(payload, session)


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role.value != "admin":
        raise HTTPException(403, "Admin only")
    return user
