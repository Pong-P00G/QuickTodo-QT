from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Response
from firebase_admin import auth as fb_auth
from pydantic import BaseModel

from ...core.config import settings
from ...models import User
from .deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])
SESSION_DAYS = 7


class SessionIn(BaseModel):
    id_token: str


@router.post("/session")
def create_session(body: SessionIn, response: Response):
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


@router.post("/logout")
def logout(response: Response, user: User = Depends(get_current_user)):
    fb_auth.revoke_refresh_tokens(user.firebase_uid)
    response.delete_cookie("session", path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {
        "user_id": user.user_id,
        "email": user.email,
        "username": user.username,
        "role": user.role.value,
        "is_verified": user.is_verified,
    }