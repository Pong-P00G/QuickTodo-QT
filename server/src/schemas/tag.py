from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TagBase(BaseModel):
    tag_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


# The client sends to create a tag; user_id comes from the auth layer
class TagCreate(TagBase):
    pass


# All optional. Only send the fields to change.
class TagUpdate(BaseModel):
    tag_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None


# API returns to clients
class TagRead(TagBase):
    model_config = ConfigDict(from_attributes=True)

    tag_id: int
    user_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# The Tags page count is a LEFT JOIN, never a stored number.
class TagListItem(TagRead):
    task_count: int = 0


# Payload for attaching an existing tag to a todo
class TodoTagCreate(BaseModel):
    tag_id: int


# API returns when listing a todo's tags
class TodoTagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    todo_tag_id: int
    todo_id: int
    tag_id: int
    created_at: Optional[datetime] = None
