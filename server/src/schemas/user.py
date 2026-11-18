from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, HttpUrl
from typing import List, Optional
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