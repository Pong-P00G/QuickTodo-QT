from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    is_completed: bool = False
    # Matches the model's CheckConstraint("priority BETWEEN 1 AND 3")
    priority: int = Field(2, ge=1, le=3, description="1 = highest, 3 = lowest")
    due_date: Optional[datetime] = None
    project_id: Optional[int] = None


# The client sends to create a todo; user_id comes from the auth layer
class TodoCreate(TodoBase):
    pass


# POST /todos accepts tags inline so the sheet is one write, not one call per tag.
class TodoCreateRequest(TodoCreate):
    tag_ids: list[int] = Field(default_factory=list)


# All optional. Only send the fields to change.
class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    is_completed: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=1, le=3)
    due_date: Optional[datetime] = None
    project_id: Optional[int] = None


# API returns to clients
class TodoRead(TodoBase):
    model_config = ConfigDict(from_attributes=True)

    todo_id: int
    user_id: int
    completed_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

