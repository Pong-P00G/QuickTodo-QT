"""reminders table

Alembic had no baseline for ``reminders``: the table only ever existed through
``Base.metadata.create_all`` at startup, which made ``upgrade head`` fail on an
empty database. This creates the pre-``e3a1c7d9f4b2`` shape; the following
revisions add ``project_id`` and ``is_daily``.

Revision ID: c7f2a9d4e8b1
Revises: b2f5d8c1a9e4
Create Date: 2026-12-06 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7f2a9d4e8b1'
down_revision: Union[str, Sequence[str], None] = 'b2f5d8c1a9e4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Dev databases were filled in by create_all() before Alembic ran; the
    # table already exists there and this revision must be a no-op.
    if sa.inspect(op.get_bind()).has_table('reminders'):
        return

    op.create_table(
        'reminders',
        sa.Column('reminder_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('todo_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('remind_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['todo_id'], ['todos.todo_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('reminder_id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('reminders')
