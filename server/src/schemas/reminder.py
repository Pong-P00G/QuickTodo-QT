from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ReminderBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    message: Optional[str] = None
    remind_at: datetime
    is_active: bool = True


class ReminderCreate(ReminderBase):
    todo_id: int


class ReminderUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    message: Optional[str] = None
    remind_at: Optional[datetime] = None
    is_active: Optional[bool] = None


class ReminderRead(ReminderBase):
    model_config = ConfigDict(from_attributes=True)

    reminder_id: int
    todo_id: int
    user_id: int
    sent_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
