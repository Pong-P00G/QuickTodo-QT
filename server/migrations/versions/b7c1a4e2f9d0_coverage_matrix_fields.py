"""coverage matrix: project ordering/archive, todo soft delete, device-bound refresh tokens

Revision ID: b7c1a4e2f9d0
Revises: 093b21728c9d
Create Date: 2026-11-18 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c1a4e2f9d0'
down_revision: Union[str, Sequence[str], None] = '093b21728c9d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _columns(table: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table)}


def _add_column(table: str, column: sa.Column) -> None:
    # create_all() can have added the table and its columns before Alembic ran.
    if column.name not in _columns(table):
        op.add_column(table, column)



def upgrade() -> None:
    """Upgrade schema."""
    # Projects: archive instead of delete, ordered picker entries.
    _add_column('projects', sa.Column('color', sa.String(length=7), server_default='#D9F45C', nullable=False))
    _add_column('projects', sa.Column('icon', sa.String(length=50), nullable=True))
    _add_column('projects', sa.Column('position', sa.Integer(), server_default='0', nullable=False))
    _add_column('projects', sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True))

    # Todos: tombstones travel with /sync, so deletes stay reversible.
    _add_column('todos', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    if 'ix_todos_user_updated' not in _indexes('todos'):
        op.create_index('ix_todos_user_updated', 'todos', ['user_id', 'updated_at'], unique=False)
    if 'ix_todos_user_deleted' not in _indexes('todos'):
        op.create_index('ix_todos_user_deleted', 'todos', ['user_id', 'deleted_at'], unique=False)

    # Refresh tokens: per-device sessions, rotation and revocation.
    _add_column('refresh_tokens', sa.Column('device_id', sa.String(length=128), nullable=True))
    _add_column('refresh_tokens', sa.Column('user_agent', sa.String(length=256), nullable=True))
    _add_column('refresh_tokens', sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True))
    _add_column('refresh_tokens', sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True))
    _add_column('refresh_tokens', sa.Column('replaced_by', sa.Integer(), nullable=True))

    if 'devices' not in _tables():
        op.create_table(
            'devices',
            sa.Column('device_id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('device_identifier', sa.String(length=128), nullable=False),
            sa.Column('platform', sa.String(length=20), nullable=True),
            sa.Column('push_token', sa.String(length=512), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('device_id'),
            sa.UniqueConstraint('user_id', 'device_identifier', name='uq_devices_user_identifier'),
        )


def downgrade() -> None:
    """Downgrade schema."""
    if 'devices' in _tables():
        op.drop_table('devices')

    for column in ('replaced_by', 'revoked_at', 'expires_at', 'user_agent', 'device_id'):
        if column in _columns('refresh_tokens'):
            op.drop_column('refresh_tokens', column)

    if 'ix_todos_user_deleted' in _indexes('todos'):
        op.drop_index('ix_todos_user_deleted', table_name='todos')
    if 'ix_todos_user_updated' in _indexes('todos'):
        op.drop_index('ix_todos_user_updated', table_name='todos')
    if 'deleted_at' in _columns('todos'):
        op.drop_column('todos', 'deleted_at')

    for column in ('archived_at', 'position', 'icon', 'color'):
        if column in _columns('projects'):
            op.drop_column('projects', column)
