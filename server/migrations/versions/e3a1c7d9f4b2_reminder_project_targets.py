"""reminders can watch a project, and fire alerts by due time

Revision ID: e3a1c7d9f4b2
Revises: b2f5d8c1a9e4
Create Date: 2026-12-05 10:00:00.000000

A reminder now targets either a task or a project, so ``todo_id`` becomes
nullable and ``project_id`` is added. The composite index backs the client's
``GET /reminders/due`` poll.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e3a1c7d9f4b2'
down_revision: Union[str, Sequence[str], None] = 'b2f5d8c1a9e4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(table: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    """Upgrade schema."""
    # create_all() may have added the column before Alembic ran.
    if 'project_id' not in _columns('reminders'):
        op.add_column('reminders', sa.Column('project_id', sa.Integer(), nullable=True))
        op.create_foreign_key(
            'fk_reminders_project_id',
            'reminders',
            'projects',
            ['project_id'],
            ['project_id'],
            ondelete='CASCADE',
        )

    op.alter_column('reminders', 'todo_id', existing_type=sa.Integer(), nullable=True)

    if 'ix_reminders_user_due' not in _indexes('reminders'):
        op.create_index(
            'ix_reminders_user_due', 'reminders', ['user_id', 'remind_at'], unique=False
        )


def downgrade() -> None:
    """Downgrade schema."""
    if 'ix_reminders_user_due' in _indexes('reminders'):
        op.drop_index('ix_reminders_user_due', table_name='reminders')

    op.alter_column('reminders', 'todo_id', existing_type=sa.Integer(), nullable=False)

    if 'project_id' in _columns('reminders'):
        op.drop_constraint('fk_reminders_project_id', 'reminders', type_='foreignkey')
        op.drop_column('reminders', 'project_id')
