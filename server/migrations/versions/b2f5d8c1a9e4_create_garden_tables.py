"""create the Garden meta-layer tables

Revision ID: b2f5d8c1a9e4
Revises: d9e2f7a1b6c4
Create Date: 2026-11-29 12:00:00.000000

Creates the 16 Garden tables from ``src.models.garden``. Game rules and prices
live in ``src.core.garden``; this migration only owns the schema. The
``acquisition_type`` check includes ``purchase`` because the shop grants owned
species through that path.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'b2f5d8c1a9e4'
down_revision: Union[str, Sequence[str], None] = 'd9e2f7a1b6c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB = postgresql.JSONB
NOW = sa.text('now()')
EMPTY_JSON = sa.text("'{}'::jsonb")
ORIGIN = sa.text("'[0,0,0]'::jsonb")
EMPTY_ARRAY = sa.text("'[]'::jsonb")


def upgrade() -> None:
    """Create the Garden schema in foreign-key dependency order."""
    op.create_table(
        'garden_biomes',
        sa.Column('biome_key', sa.String(length=40), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('tagline', sa.String(length=180), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_secret', sa.Boolean(), server_default=sa.text('FALSE'), nullable=False),
        sa.Column('sort_order', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('center_position', JSONB, server_default=ORIGIN, nullable=False),
        sa.Column('camera_focus', JSONB, server_default=ORIGIN, nullable=False),
        sa.Column('unlock_moment_threshold', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            'unlock_moment_threshold IS NULL OR unlock_moment_threshold >= 0',
            name='ck_garden_biomes_unlock_threshold',
        ),
        sa.PrimaryKeyConstraint('biome_key'),
        schema='public',
    )

    op.create_table(
        'garden_scene_assets',
        sa.Column('asset_key', sa.String(length=100), nullable=False),
        sa.Column('asset_type', sa.String(length=24), nullable=False),
        sa.Column('display_name', sa.String(length=120), nullable=False),
        sa.Column('model_path', sa.Text(), nullable=False),
        sa.Column('metadata', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('TRUE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "asset_type IN ('world','environment','prop','portal')",
            name='ck_garden_scene_asset_type',
        ),
        sa.PrimaryKeyConstraint('asset_key'),
        schema='public',
    )

    op.create_table(
        'garden_chronicle_chapters',
        sa.Column('chapter_key', sa.String(length=60), nullable=False),
        sa.Column('chapter_number', sa.SmallInteger(), nullable=False),
        sa.Column('title', sa.String(length=160), nullable=False),
        sa.Column('tag', sa.String(length=80), nullable=True),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.PrimaryKeyConstraint('chapter_key'),
        sa.UniqueConstraint('chapter_number'),
        schema='public',
    )

    op.create_table(
        'garden_species',
        sa.Column('asset_id', sa.String(length=100), nullable=False),
        sa.Column('display_name', sa.String(length=120), nullable=False),
        sa.Column('category', sa.String(length=12), nullable=False),
        sa.Column('rarity', sa.String(length=12), nullable=False),
        sa.Column('is_secret', sa.Boolean(), server_default=sa.text('FALSE'), nullable=False),
        sa.Column('is_starter', sa.Boolean(), server_default=sa.text('FALSE'), nullable=False),
        sa.Column('short_description', sa.Text(), nullable=True),
        sa.Column('lore', sa.Text(), nullable=True),
        sa.Column('story_chapter', sa.String(length=120), nullable=True),
        sa.Column('model_path', sa.Text(), nullable=False),
        sa.Column('default_world_x', sa.Double(), nullable=True),
        sa.Column('default_world_y', sa.Double(), nullable=True),
        sa.Column('default_world_z', sa.Double(), nullable=True),
        sa.Column('voxel_count', sa.Integer(), nullable=True),
        sa.Column('unlock_level', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('cost_moments', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('cost_points', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('sell_value', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('metadata', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.Column('is_enabled', sa.Boolean(), server_default=sa.text('TRUE'), nullable=False),
        sa.Column('sort_order', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint("category IN ('tree','pet')", name='ck_garden_species_category'),
        sa.CheckConstraint(
            "rarity IN ('common','uncommon','rare','epic','legendary','secret')",
            name='ck_garden_species_rarity',
        ),
        sa.CheckConstraint(
            "is_secret = (rarity = 'secret')", name='ck_garden_species_secret_matches_rarity'
        ),
        sa.CheckConstraint(
            'voxel_count IS NULL OR voxel_count >= 0', name='ck_garden_species_voxel_count'
        ),
        sa.CheckConstraint('unlock_level >= 1', name='ck_garden_species_unlock_level'),
        sa.CheckConstraint(
            'cost_moments >= 0 AND cost_points >= 0', name='ck_garden_species_prices'
        ),
        sa.CheckConstraint('sell_value >= 0', name='ck_garden_species_sell_value'),
        sa.PrimaryKeyConstraint('asset_id'),
        schema='public',
    )
    op.create_index(
        'ix_garden_species_category_rarity',
        'garden_species',
        ['category', 'rarity', 'sort_order'],
        unique=False,
        schema='public',
    )

    op.create_table(
        'garden_species_biomes',
        sa.Column('biome_key', sa.String(length=40), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column('is_primary', sa.Boolean(), server_default=sa.text('FALSE'), nullable=False),
        sa.Column('sort_order', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ['biome_key'], ['public.garden_biomes.biome_key'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['species_asset_id'], ['public.garden_species.asset_id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('biome_key', 'species_asset_id'),
        schema='public',
    )
    op.create_index(
        'uq_garden_species_primary_biome',
        'garden_species_biomes',
        ['species_asset_id'],
        unique=True,
        schema='public',
        postgresql_where=sa.text('is_primary = TRUE'),
    )

    op.create_table(
        'garden_growth_stages',
        sa.Column('asset_id', sa.String(length=140), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column('stage_index', sa.SmallInteger(), nullable=False),
        sa.Column('stage_key', sa.String(length=80), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('moment_threshold', sa.Integer(), nullable=False),
        sa.Column('model_path', sa.Text(), nullable=False),
        sa.Column('short_description', sa.Text(), nullable=True),
        sa.Column('lore', sa.Text(), nullable=True),
        sa.Column('voxel_count', sa.Integer(), nullable=True),
        sa.Column('vertex_count', sa.Integer(), nullable=True),
        sa.Column('face_count', sa.Integer(), nullable=True),
        sa.Column('dimensions', JSONB, server_default=EMPTY_ARRAY, nullable=False),
        sa.Column('secret_design', sa.Boolean(), server_default=sa.text('FALSE'), nullable=False),
        sa.Column('metadata', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint('stage_index BETWEEN 1 AND 8', name='ck_garden_growth_stage_index'),
        sa.CheckConstraint('moment_threshold >= 0', name='ck_garden_growth_threshold'),
        sa.CheckConstraint(
            '(voxel_count IS NULL OR voxel_count >= 0) AND '
            '(vertex_count IS NULL OR vertex_count >= 0) AND '
            '(face_count IS NULL OR face_count >= 0)',
            name='ck_garden_growth_counts',
        ),
        sa.ForeignKeyConstraint(
            ['species_asset_id'], ['public.garden_species.asset_id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('asset_id'),
        sa.UniqueConstraint(
            'species_asset_id', 'stage_index', name='uq_garden_growth_stage_number'
        ),
        sa.UniqueConstraint(
            'species_asset_id', 'asset_id', name='uq_garden_growth_species_asset'
        ),
        schema='public',
    )
    op.create_index(
        'ix_garden_growth_stages_species_threshold',
        'garden_growth_stages',
        ['species_asset_id', 'moment_threshold'],
        unique=False,
        schema='public',
    )

    op.create_table(
        'garden_characters',
        sa.Column('character_id', sa.String(length=100), nullable=False),
        sa.Column('display_name', sa.String(length=120), nullable=False),
        sa.Column('character_role', sa.String(length=40), nullable=False),
        sa.Column('short_description', sa.Text(), nullable=True),
        sa.Column('lore', sa.Text(), nullable=True),
        sa.Column('visual_interpretation', sa.Text(), nullable=True),
        sa.Column('model_path', sa.Text(), nullable=False),
        sa.Column('default_biome_key', sa.String(length=40), nullable=True),
        sa.Column('default_world_position', JSONB, server_default=ORIGIN, nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('TRUE'), nullable=False),
        sa.Column('metadata', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ['default_biome_key'], ['public.garden_biomes.biome_key'], ondelete='SET NULL'
        ),
        sa.PrimaryKeyConstraint('character_id'),
        schema='public',
    )

    op.create_table(
        'garden_user_profiles',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column(
            'current_biome_key',
            sa.String(length=40),
            server_default=sa.text("'rootbound'"),
            nullable=False,
        ),
        sa.Column('exp', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('points', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('moments_total', sa.BigInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('moments_today', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('moments_date', sa.Date(), nullable=True),
        sa.Column('care_today', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('care_date', sa.Date(), nullable=True),
        sa.Column('streak_days', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('streak_last_date', sa.Date(), nullable=True),
        sa.Column('secret_pity', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('backpack_tier', sa.SmallInteger(), server_default=sa.text('1'), nullable=False),
        sa.Column('water', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('food', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('water_regen_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('food_regen_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            'supply_purchases_today', sa.SmallInteger(), server_default=sa.text('0'), nullable=False
        ),
        sa.Column('supply_purchases_date', sa.Date(), nullable=True),
        sa.Column('sales_today', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('sales_date', sa.Date(), nullable=True),
        sa.Column('settings', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint('exp >= 0', name='ck_garden_profile_exp'),
        sa.CheckConstraint('points >= 0', name='ck_garden_profile_points'),
        sa.CheckConstraint('moments_today >= 0', name='ck_garden_profile_moments_today'),
        sa.CheckConstraint('care_today >= 0', name='ck_garden_profile_care_today'),
        sa.CheckConstraint('streak_days >= 0', name='ck_garden_profile_streak'),
        sa.CheckConstraint('secret_pity >= 0', name='ck_garden_profile_pity'),
        sa.CheckConstraint('water >= 0 AND food >= 0', name='ck_garden_profile_supplies'),
        sa.CheckConstraint('backpack_tier BETWEEN 1 AND 4', name='ck_garden_profile_backpack_tier'),
        sa.CheckConstraint(
            'supply_purchases_today >= 0 AND sales_today >= 0',
            name='ck_garden_profile_economy_counters',
        ),
        sa.ForeignKeyConstraint(
            ['current_biome_key'], ['public.garden_biomes.biome_key'], ondelete='RESTRICT'
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id'),
        schema='public',
    )

    op.create_table(
        'garden_user_biomes',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('biome_key', sa.String(length=40), nullable=False),
        sa.Column('unlocked_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column(
            'unlock_source',
            sa.String(length=40),
            server_default=sa.text("'starter'"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(['biome_key'], ['public.garden_biomes.biome_key'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'biome_key'),
        schema='public',
    )

    op.create_table(
        'garden_user_species',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column(
            'acquisition_type',
            sa.String(length=24),
            server_default=sa.text("'discovery'"),
            nullable=False,
        ),
        sa.Column('acquired_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('is_favorite', sa.Boolean(), server_default=sa.text('FALSE'), nullable=False),
        sa.Column('acquisition_data', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.CheckConstraint(
            "acquisition_type IN "
            "('starter','purchase','discovery','reward','quest','admin','import')",
            name='ck_garden_acquisition_type',
        ),
        sa.ForeignKeyConstraint(
            ['species_asset_id'], ['public.garden_species.asset_id'], ondelete='RESTRICT'
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'species_asset_id'),
        schema='public',
    )
    op.create_index(
        'ix_garden_user_species_user_acquired',
        'garden_user_species',
        ['user_id', sa.text('acquired_at DESC')],
        unique=False,
        schema='public',
    )

    op.create_table(
        'garden_species_progress',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column('growth_moments', sa.BigInteger(), server_default=sa.text('0'), nullable=False),
        sa.Column('last_grown_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_care_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint('growth_moments >= 0', name='ck_garden_species_growth_nonnegative'),
        sa.ForeignKeyConstraint(
            ['user_id', 'species_asset_id'],
            [
                'public.garden_user_species.user_id',
                'public.garden_user_species.species_asset_id',
            ],
            name='fk_garden_progress_owned_species',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('user_id', 'species_asset_id'),
        schema='public',
    )

    op.create_table(
        'garden_user_equipment',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('slot_type', sa.String(length=8), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column('equipped_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint("slot_type IN ('tree','pet')", name='ck_garden_equipment_slot'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(
            ['user_id', 'species_asset_id'],
            [
                'public.garden_user_species.user_id',
                'public.garden_user_species.species_asset_id',
            ],
            name='fk_garden_equipment_owned_species',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('user_id', 'slot_type'),
        sa.UniqueConstraint(
            'user_id', 'species_asset_id', name='uq_garden_user_equipment_species'
        ),
        schema='public',
    )

    op.create_table(
        'garden_moment_transactions',
        sa.Column(
            'moment_transaction_id', sa.BigInteger(), autoincrement=True, nullable=False
        ),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('todo_id', sa.Integer(), nullable=True),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('source_type', sa.String(length=24), nullable=False),
        sa.Column('idempotency_key', sa.String(length=180), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('metadata', JSONB, server_default=EMPTY_JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint('amount <> 0', name='ck_garden_moment_amount_nonzero'),
        sa.CheckConstraint(
            "source_type IN "
            "('todo_completion','achievement_reward','daily_streak','quest_reward',"
            "'admin_adjustment','spend','bonus')",
            name='ck_garden_moment_source',
        ),
        sa.ForeignKeyConstraint(['todo_id'], ['todos.todo_id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('moment_transaction_id'),
        sa.UniqueConstraint('idempotency_key'),
        schema='public',
    )
    op.create_index(
        'ix_garden_moment_transactions_user_created',
        'garden_moment_transactions',
        ['user_id', sa.text('created_at DESC')],
        unique=False,
        schema='public',
    )
    op.create_index(
        'ix_garden_moment_transactions_todo',
        'garden_moment_transactions',
        ['todo_id'],
        unique=False,
        schema='public',
        postgresql_where=sa.text('todo_id IS NOT NULL'),
    )

    op.create_table(
        'garden_growth_contributions',
        sa.Column('moment_transaction_id', sa.BigInteger(), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint('amount > 0', name='ck_garden_growth_contribution_positive'),
        sa.ForeignKeyConstraint(
            ['moment_transaction_id'],
            ['public.garden_moment_transactions.moment_transaction_id'],
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['user_id', 'species_asset_id'],
            [
                'public.garden_species_progress.user_id',
                'public.garden_species_progress.species_asset_id',
            ],
            name='fk_garden_contribution_progress',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('moment_transaction_id', 'species_asset_id'),
        schema='public',
    )

    op.create_table(
        'garden_world_placements',
        sa.Column('placement_id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('biome_key', sa.String(length=40), nullable=False),
        sa.Column('species_asset_id', sa.String(length=100), nullable=False),
        sa.Column('placement_slot', sa.String(length=8), nullable=False),
        sa.Column('position_x', sa.Numeric(precision=10, scale=3), server_default=sa.text('0'), nullable=False),
        sa.Column('position_y', sa.Numeric(precision=10, scale=3), server_default=sa.text('0'), nullable=False),
        sa.Column('position_z', sa.Numeric(precision=10, scale=3), server_default=sa.text('0'), nullable=False),
        sa.Column('rotation_y', sa.Numeric(precision=8, scale=3), server_default=sa.text('0'), nullable=False),
        sa.Column('scale', sa.Numeric(precision=6, scale=3), server_default=sa.text('1'), nullable=False),
        sa.Column('sort_order', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint('scale > 0', name='ck_garden_placement_scale'),
        sa.CheckConstraint("placement_slot IN ('tree','pet')", name='ck_garden_placement_slot'),
        sa.ForeignKeyConstraint(
            ['biome_key'], ['public.garden_biomes.biome_key'], ondelete='RESTRICT'
        ),
        sa.ForeignKeyConstraint(
            ['user_id', 'species_asset_id'],
            [
                'public.garden_user_species.user_id',
                'public.garden_user_species.species_asset_id',
            ],
            name='fk_garden_placement_owned_species',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('placement_id'),
        schema='public',
    )
    op.create_index(
        'ix_garden_world_placements_user_biome',
        'garden_world_placements',
        ['user_id', 'biome_key', 'sort_order'],
        unique=False,
        schema='public',
    )

    op.create_table(
        'garden_user_chronicle_progress',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('chapter_key', sa.String(length=60), nullable=False),
        sa.Column('unlocked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('first_read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ['chapter_key'], ['public.garden_chronicle_chapters.chapter_key'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'chapter_key'),
        schema='public',
    )


def downgrade() -> None:
    """Drop the Garden schema in reverse dependency order."""
    op.drop_table('garden_user_chronicle_progress', schema='public')
    op.drop_index(
        'ix_garden_world_placements_user_biome',
        table_name='garden_world_placements',
        schema='public',
    )
    op.drop_table('garden_world_placements', schema='public')
    op.drop_table('garden_growth_contributions', schema='public')
    op.drop_index(
        'ix_garden_moment_transactions_todo',
        table_name='garden_moment_transactions',
        schema='public',
    )
    op.drop_index(
        'ix_garden_moment_transactions_user_created',
        table_name='garden_moment_transactions',
        schema='public',
    )
    op.drop_table('garden_moment_transactions', schema='public')
    op.drop_table('garden_user_equipment', schema='public')
    op.drop_table('garden_species_progress', schema='public')
    op.drop_index(
        'ix_garden_user_species_user_acquired',
        table_name='garden_user_species',
        schema='public',
    )
    op.drop_table('garden_user_species', schema='public')
    op.drop_table('garden_user_biomes', schema='public')
    op.drop_table('garden_user_profiles', schema='public')
    op.drop_table('garden_characters', schema='public')
    op.drop_index(
        'ix_garden_growth_stages_species_threshold',
        table_name='garden_growth_stages',
        schema='public',
    )
    op.drop_table('garden_growth_stages', schema='public')
    op.drop_index(
        'uq_garden_species_primary_biome',
        table_name='garden_species_biomes',
        schema='public',
    )
    op.drop_table('garden_species_biomes', schema='public')
    op.drop_index(
        'ix_garden_species_category_rarity', table_name='garden_species', schema='public'
    )
    op.drop_table('garden_species', schema='public')
    op.drop_table('garden_chronicle_chapters', schema='public')
    op.drop_table('garden_scene_assets', schema='public')
    op.drop_table('garden_biomes', schema='public')
