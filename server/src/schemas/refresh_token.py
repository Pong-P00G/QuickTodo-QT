from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# Internal / service use only: the raw token is stored, never returned
class RefreshTokenCreate(BaseModel):
    token: str = Field(..., min_length=1, max_length=255)


# Safe view of a stored token (no token value). For internal bookkeeping only.
class RefreshTokenRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    refresh_token_id: int
    user_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
