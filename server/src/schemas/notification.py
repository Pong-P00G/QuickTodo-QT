from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class NotificationBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    message: Optional[str] = None
    remind_at: Optional[datetime] = None  # when it should fire
    todo_id: Optional[int] = None


# The client sends to schedule a notification; user_id comes from the auth layer
class NotificationCreate(NotificationBase):
    pass


# All optional. Only send the fields to change.
class NotificationUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    message: Optional[str] = None
    remind_at: Optional[datetime] = None
    is_read: Optional[bool] = None


# API returns to clients
class NotificationRead(NotificationBase):
    model_config = ConfigDict(from_attributes=True)

    notification_id: int
    user_id: int
    is_read: bool
    sent_at: Optional[datetime] = None  # null = not delivered yet
    created_at: datetime


# The badge count comes from this meta block, never from fetching everything.
class NotificationListMeta(BaseModel):
    unread_count: int


class NotificationListResponse(BaseModel):
    data: list[NotificationRead]
    meta: NotificationListMeta


# POST /devices registers a push target for the current install.
class DeviceCreate(BaseModel):
    device_identifier: str = Field(..., min_length=1, max_length=128)
    platform: Optional[str] = Field(None, max_length=20)
    push_token: Optional[str] = Field(None, max_length=512)


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    device_id: int
    user_id: int
    device_identifier: str
    platform: Optional[str] = None
    push_token: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
