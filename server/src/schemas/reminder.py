from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReminderBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    message: Optional[str] = None
    remind_at: datetime
    is_active: bool = True
    is_daily: bool = False


class ReminderCreate(BaseModel):
    # Exactly one target: a task or a project.
    todo_id: Optional[int] = None
    project_id: Optional[int] = None
    # Optional; the server names the reminder after the task or project.
    title: Optional[str] = Field(None, max_length=200)
    message: Optional[str] = None
    remind_at: datetime
    # True turns the reminder into a daily routine at the same time.
    is_daily: bool = False

    @model_validator(mode="after")
    def _exactly_one_target(self) -> "ReminderCreate":
        if (self.todo_id is None) == (self.project_id is None):
            raise ValueError("Pick exactly one task or project")
        return self


class ReminderUpdate(BaseModel):
    # Switching target is allowed; send one of them and the other is cleared.
    todo_id: Optional[int] = None
    project_id: Optional[int] = None
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    message: Optional[str] = None
    remind_at: Optional[datetime] = None
    is_active: Optional[bool] = None
    is_daily: Optional[bool] = None


class ReminderRead(ReminderBase):
    model_config = ConfigDict(from_attributes=True)

    reminder_id: int
    todo_id: Optional[int] = None
    project_id: Optional[int] = None
    user_id: int
    sent_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
