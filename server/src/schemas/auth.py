from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class FirebaseLogin(BaseModel):
    id_token: str = Field(..., min_length=1)
    # Stable per install; binds the refresh token to a device.
    device_id: Optional[str] = Field(None, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)
    device_id: Optional[str] = Field(None, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    refresh_token_id: int
    device_id: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
