from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

from ..core.database import Base, utcnow


class AdminAuditLog(Base):
    """One row per moderation action, for accountability and support.

    Actor and target FKs are SET NULL so the history survives account deletion.
    """

    __tablename__ = "admin_audit_logs"
    __table_args__ = (Index("ix_admin_audit_logs_created", "created_at"),)

    audit_id = Column(BigInteger, primary_key=True, autoincrement=True)
    actor_user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    # Dotted verb, e.g. "user.role_change" or "task.removed".
    action = Column(String(60), nullable=False, index=True)
    target_user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    target_type = Column(String(40), nullable=True)
    target_id = Column(String(80), nullable=True)
    detail = Column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
