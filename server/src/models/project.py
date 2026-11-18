# models/project.py
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from ..core.database import Base, utcnow
from .user import User


class Project(Base):
    __tablename__ = "projects"

    project_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    project_name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    color = Column(String(7), default="#D9F45C", server_default="#D9F45C", nullable=False)
    icon = Column(String(50), nullable=True)
    # Explicit order for the Projects page; the client sends it, nothing sorts by created_at.
    position = Column(Integer, default=0, server_default="0", nullable=False)
    # Archive instead of delete: archived projects keep their todos but drop out of pickers.
    archived_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    user = relationship(User, back_populates="projects", foreign_keys=[user_id])
    todos = relationship("Todo", back_populates="project", foreign_keys="Todo.project_id")
