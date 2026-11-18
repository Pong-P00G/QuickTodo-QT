from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

HEX_COLOR = r"^#[0-9A-Fa-f]{6}$"


class ProjectBase(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


# The client sends to create a project; user_id comes from the auth layer
class ProjectCreate(ProjectBase):
    pass


class ProjectCreateRequest(ProjectCreate):
    color: Optional[str] = Field(None, pattern=HEX_COLOR)
    icon: Optional[str] = Field(None, max_length=50)
    position: Optional[int] = Field(None, ge=0)


# All optional. Only send the fields to change.
class ProjectUpdate(BaseModel):
    project_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    color: Optional[str] = Field(None, pattern=HEX_COLOR)
    icon: Optional[str] = Field(None, max_length=50)
    position: Optional[int] = Field(None, ge=0)
    # Not a column: toggles archived_at.
    archived: Optional[bool] = None


# API returns to clients
class ProjectRead(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    project_id: int
    user_id: int
    color: str
    icon: Optional[str] = None
    position: int
    archived_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# List response carries the badge/ring count; one query, not N+1.
class ProjectListItem(ProjectRead):
    open_count: int = 0


class ProjectReorder(BaseModel):
    project_ids: list[int] = Field(..., min_length=1)
