# models/subtask.py
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import relationship

from ..core.database import Base, utcnow


class Subtask(Base):
    __tablename__ = "subtasks"

    subtask_id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    todo_id = Column(Integer, ForeignKey("todos.todo_id", ondelete="CASCADE"), nullable=False)
    todo = relationship("Todo", back_populates="subtasks", foreign_keys=[todo_id])
