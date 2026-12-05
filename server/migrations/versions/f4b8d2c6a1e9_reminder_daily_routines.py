"""daily routine reminders

Revision ID: f4b8d2c6a1e9
Revises: e3a1c7d9f4b2
Create Date: 2026-12-05 12:00:00.000000

A reminder can now repeat every day at the same time (``is_daily``). The due
endpoint rolls ``remind_at`` forward for those rows instead of stamping them
one-shot.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f4b8d2c6a1e9'
down_revision: Union[str, Sequence[str], None] = 'e3a1c7d9f4b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(table: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    """Upgrade schema."""
    # create_all() may have added the column before Alembic ran.
    if 'is_daily' not in _columns('reminders'):
        op.add_column(
            'reminders',
            sa.Column(
                'is_daily',
                sa.Boolean(),
                server_default=sa.text('FALSE'),
                nullable=False,
            ),
        )


def downgrade() -> None:
    """Downgrade schema."""
    if 'is_daily' in _columns('reminders'):
        op.drop_column('reminders', 'is_daily')
