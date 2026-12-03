# models/todo.py
from sqlalchemy import (Column, Integer, String, Text, Boolean, DateTime, ForeignKey, CheckConstraint, Index)
from sqlalchemy.orm import relationship
from ..core.database import Base, utcnow

class Todo(Base):
    __tablename__ = "todos"
    __table_args__ = (
        CheckConstraint("priority BETWEEN 1 AND 3", name="ck_todo_priority"),
        Index("ix_todos_user_completed", "user_id", "is_completed"),
        Index("ix_todos_user_updated", "user_id", "updated_at"),
        Index("ix_todos_user_deleted", "user_id", "deleted_at"),
    )

    todo_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.project_id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    is_completed = Column(Boolean, default=False, nullable=False)
    priority = Column(Integer, default=2, nullable=False)
    due_date = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    # Soft delete: tombstones have to reach other devices through /sync.
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="todos")
    project = relationship("Project", back_populates="todos")
    tags = relationship("Tag", secondary="todo_tags", viewonly=True)
    todo_tags = relationship("TodoTag", back_populates="todo", cascade="all, delete-orphan", passive_deletes=True)
    subtasks = relationship("Subtask", back_populates="todo", cascade="all, delete-orphan", passive_deletes=True)
    notifications = relationship("Notification", back_populates="todo", cascade="all, delete-orphan", passive_deletes=True)
    reminders = relationship("Reminder", back_populates="todo", cascade="all, delete-orphan", passive_deletes=True)
