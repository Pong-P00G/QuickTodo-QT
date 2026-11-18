from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SubtaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    is_completed: bool = False


# The client sends to create a subtask; todo_id is taken from the path
class SubtaskCreate(SubtaskBase):
    pass


# All optional. Only send the fields to change.
class SubtaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    is_completed: Optional[bool] = None


# API returns to clients
class SubtaskRead(SubtaskBase):
    model_config = ConfigDict(from_attributes=True)

    subtask_id: int
    todo_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
