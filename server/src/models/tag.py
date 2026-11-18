# models/tag.py
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from ..core.database import Base, utcnow
from .user import User


class Tag(Base):
    __tablename__ = "tags"

    tag_id = Column(Integer, primary_key=True, autoincrement=True)
    tag_name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    user = relationship(User, back_populates="tags", foreign_keys=[user_id])
    todo_tags = relationship("TodoTag", back_populates="tag", cascade="all, delete-orphan", passive_deletes=True)


class TodoTag(Base):
    __tablename__ = "todo_tags"

    todo_tag_id = Column(Integer, primary_key=True, autoincrement=True)
    todo_id = Column(Integer, ForeignKey("todos.todo_id", ondelete="CASCADE"), nullable=False)
    tag_id = Column(Integer, ForeignKey("tags.tag_id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    # Relationships
    todo = relationship("Todo", back_populates="todo_tags", foreign_keys=[todo_id])
    tag = relationship("Tag", back_populates="todo_tags", foreign_keys=[tag_id])
