from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional
from enum import Enum


class UserRole (str, Enum):
    ADMIN="admin"
    USER="user"
    


class UserBase (BaseModel):
    email: EmailStr
    username: Optional[str] = None
    photo_url: Optional[str] = None
    
    

# API receives on registration
class UserCreate(UserBase):
    """
    Used when your backend first creates the user record
    after Firebase signup. The firebase_uid comes from the
    decoded ID token, NOT from the client payload.
    """
    pass


# The client sends to update their profile
class UserUpdate(BaseModel):
    """
    All optional. Only send the field want to changes
    """
    username: Optional[str] = None
    photo_url: Optional[str] =None 
    
    

# API returns to normal clients
class UserRead(UserBase):
    """
    Safe public profile. NO firebase_uid.
    """
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    role: UserRole
    is_active: bool
    is_verified: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    

# Admin only
class UserAdminRead(UserRead):
    """
    Admin dashboard view. Includes the Firebase UID
    so support staff can cross-reference with Firebase Console.
    """
    firebase_uid: str


# Admin only — a pre-provisioned account. The firebase_uid stays pending until
# the owner signs in with that email for the first time.
class UserAdminCreate(BaseModel):
    email: EmailStr
    username: Optional[str] = Field(None, min_length=1, max_length=50)
    role: UserRole = UserRole.USER
    is_active: bool = True


# Admin only — fields an admin may change on another user
class UserAdminUpdate(BaseModel):
    """
    Profile, role and account-state management from the admin dashboard.
    All optional; only sent fields are applied.
    """
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=1, max_length=50)
    photo_url: Optional[str] = Field(None, max_length=500)
    is_verified: Optional[bool] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    
    

# Admin only — one user plus their workspace footprint
class AdminUserDetail(UserAdminRead):
    todo_count: int
    open_todo_count: int
    completed_todo_count: int
    overdue_todo_count: int
    project_count: int
    tag_count: int
    reminder_count: int


# Admin only — workspace totals for the dashboard overview
class AdminStats(BaseModel):
    total_users: int
    active_users: int
    disabled_users: int
    admin_users: int
    new_users_7d: int
    total_todos: int
    completed_todos: int
    overdue_todos: int
    active_reminders: int
    active_projects: int


# Internal / service use only
class UserInDB(UserBase):
    """
    Use this inside your dependency layer when you need
    the firebase_uid for token verification or internal logic.
    Never return this in an HTTP response.
    """
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    firebase_uid: str
    role: UserRole
    is_active: bool
    is_verified: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime