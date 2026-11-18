"""timestamptz for todo_tags.created_at

Revision ID: d9e2f7a1b6c4
Revises: c4d8e1f6a2b3
Create Date: 2026-11-18 14:55:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd9e2f7a1b6c4'
down_revision: Union[str, Sequence[str], None] = 'c4d8e1f6a2b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'todo_tags',
        'created_at',
        type_=sa.DateTime(timezone=True),
        postgresql_using="created_at AT TIME ZONE 'UTC'",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'todo_tags',
        'created_at',
        type_=sa.DateTime(timezone=False),
        postgresql_using="created_at AT TIME ZONE 'UTC'",
    )
