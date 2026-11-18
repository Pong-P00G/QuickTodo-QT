"""timestamptz for server-populated timestamps

Revision ID: c4d8e1f6a2b3
Revises: b7c1a4e2f9d0
Create Date: 2026-11-18 14:45:00.000000

The app writes timezone-aware UTC values (``utcnow()``) into these columns.
They were declared as ``TIMESTAMP WITHOUT TIME ZONE``, so asyncpg rejected every
insert into projects, tags, subtasks, refresh_tokens and devices.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4d8e1f6a2b3'
down_revision: Union[str, Sequence[str], None] = 'b7c1a4e2f9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = ("projects", "tags", "subtasks", "refresh_tokens", "devices")
COLUMNS = ("created_at", "updated_at")


def upgrade() -> None:
    """Upgrade schema: existing values were stored as UTC, so label them UTC."""
    for table in TABLES:
        for column in COLUMNS:
            op.alter_column(
                table,
                column,
                type_=sa.DateTime(timezone=True),
                postgresql_using=f"{column} AT TIME ZONE 'UTC'",
            )


def downgrade() -> None:
    """Downgrade schema."""
    for table in TABLES:
        for column in COLUMNS:
            op.alter_column(
                table,
                column,
                type_=sa.DateTime(timezone=False),
                postgresql_using=f"{column} AT TIME ZONE 'UTC'",
            )
