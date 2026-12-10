# models/reminder.py
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from ..core.database import Base, utcnow


class Reminder(Base):
    __tablename__ = "reminders"
    # Backs the client's /reminders/due poll; created by migration e3a1c7d9f4b2.
    __table_args__ = (Index("ix_reminders_user_due", "user_id", "remind_at"),)

    reminder_id = Column(Integer, primary_key=True, autoincrement=True)
    # A reminder watches exactly one thing: a task or a whole project.
    todo_id = Column(
        Integer, ForeignKey("todos.todo_id", ondelete="CASCADE"), nullable=True
    )
    project_id = Column(
        Integer, ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=True
    )
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=True)
    remind_at = Column(DateTime(timezone=True), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    # A daily routine keeps firing at the same time every day.
    is_daily = Column(Boolean, default=False, nullable=False)
    # Set when the alert has been handed to the client, so it fires only once.
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    todo = relationship("Todo", back_populates="reminders")
    project = relationship("Project")
    user = relationship("User", back_populates="reminders")
