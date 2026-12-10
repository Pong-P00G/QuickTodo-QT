import enum
from sqlalchemy import Column, Enum, String, Boolean, DateTime, Integer
from sqlalchemy.orm import relationship
from ..core.database import Base, utcnow


class UserRoleEnum(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


# Pre-provisioned accounts get a placeholder uid; the first Firebase sign-in
# with that email adopts the row and swaps in the real uid.
PENDING_FIREBASE_UID_PREFIX = "pending:"

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    firebase_uid = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    username = Column(String(50), unique=True, nullable=True)
    photo_url = Column(String(500), nullable=True)
    role = Column(
        Enum(UserRoleEnum, name="user_role",
            values_callable=lambda e: [m.value for m in e]),
        default=UserRoleEnum.USER,
        nullable=False,
    )
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # garden = relationship("Garde", back_populates="garden", cascade="all, dele")
    todos = relationship("Todo", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    tags = relationship("Tag", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    reminders = relationship("Reminder", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)