from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
    func,
    Column
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from ..core.database import Base


def utcnow() -> datetime:
    """Return a timezone-aware UTC timestamp.

    Note: SQLAlchemy does NOT export utcnow from sqlalchemy.dialects.postgresql.
    Use this helper for Python-side defaults; server_default=func.now() keeps
    the database-side default as well.
    """
    return datetime.now(timezone.utc)


class GardenBiome(Base):
    __tablename__ = "garden_biomes"
    __table_args__ = (
        CheckConstraint(
            "unlock_moment_threshold IS NULL OR unlock_moment_threshold >= 0",
            name="ck_garden_biomes_unlock_threshold",
        ),
        {"schema": "public"},
    )

    biome_key = Column(String(40), primary_key=True)
    display_name = Column(String(100), nullable=False)
    tagline = Column(String(180), nullable=True)
    description = Column(Text, nullable=True)
    is_secret = Column(Boolean, nullable=False, default=False, server_default=text("FALSE"))
    sort_order = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    center_position = Column(JSONB, nullable=False, default=lambda: [0, 0, 0], server_default=text("'[0,0,0]'::jsonb"))
    camera_focus = Column(JSONB, nullable=False, default=lambda: [0, 0, 0], server_default=text("'[0,0,0]'::jsonb"))
    unlock_moment_threshold = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    placements = relationship("GardenWorldPlacement", back_populates="biome")
    user_profiles = relationship("GardenUserProfile", back_populates="current_biome")
    user_biomes = relationship("GardenUserBiome", back_populates="biome", cascade="all, delete-orphan")
    species_links = relationship("GardenSpeciesBiome", back_populates="biome", cascade="all, delete-orphan")
    characters = relationship("GardenCharacter", back_populates="default_biome")


class GardenSceneAsset(Base):
    __tablename__ = "garden_scene_assets"
    __table_args__ = (
        CheckConstraint(
            "asset_type IN ('world','environment','prop','portal')",
            name="ck_garden_scene_asset_type",
        ),
        {"schema": "public"},
    )

    asset_key = Column(String(100), primary_key=True)
    asset_type = Column(String(24), nullable=False)
    display_name = Column(String(120), nullable=False)
    model_path = Column(Text, nullable=False)
    # `metadata` is reserved by SQLAlchemy Declarative, so use metadata_json.
    metadata_json = Column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("TRUE"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())


class GardenChronicleChapter(Base):
    __tablename__ = "garden_chronicle_chapters"
    __table_args__ = ({"schema": "public"},)

    chapter_key = Column(String(60), primary_key=True)
    chapter_number = Column(SmallInteger, nullable=False, unique=True)
    title = Column(String(160), nullable=False)
    tag = Column(String(80), nullable=True)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    user_progress = relationship("GardenUserChronicleProgress", back_populates="chapter", cascade="all, delete-orphan")


class GardenSpecies(Base):
    __tablename__ = "garden_species"
    __table_args__ = (
        CheckConstraint("category IN ('tree','pet')", name="ck_garden_species_category"),
        CheckConstraint(
            "rarity IN ('common','uncommon','rare','epic','legendary','secret')",
            name="ck_garden_species_rarity",
        ),
        CheckConstraint("is_secret = (rarity = 'secret')", name="ck_garden_species_secret_matches_rarity"),
        CheckConstraint("voxel_count IS NULL OR voxel_count >= 0", name="ck_garden_species_voxel_count"),
        CheckConstraint("unlock_level >= 1", name="ck_garden_species_unlock_level"),
        CheckConstraint("cost_moments >= 0 AND cost_points >= 0", name="ck_garden_species_prices"),
        CheckConstraint("sell_value >= 0", name="ck_garden_species_sell_value"),
        Index("ix_garden_species_category_rarity", "category", "rarity", "sort_order"),
        {"schema": "public"},
    )

    asset_id = Column(String(100), primary_key=True)
    display_name = Column(String(120), nullable=False)
    category = Column(String(12), nullable=False)
    rarity = Column(String(12), nullable=False)
    is_secret = Column(Boolean, nullable=False, default=False, server_default=text("FALSE"))
    is_starter = Column(Boolean, nullable=False, default=False, server_default=text("FALSE"))
    short_description = Column(Text, nullable=True)
    lore = Column(Text, nullable=True)
    story_chapter = Column(String(120), nullable=True)
    model_path = Column(Text, nullable=False)
    default_world_x = Column(Double, nullable=True)
    default_world_y = Column(Double, nullable=True)
    default_world_z = Column(Double, nullable=True)
    voxel_count = Column(Integer, nullable=True)
    # Economy, seeded from the rarity tier and overridable per species.
    unlock_level = Column(Integer, nullable=False, default=1, server_default=text("1"))
    cost_moments = Column(Integer, nullable=False, default=0, server_default=text("0"))
    cost_points = Column(Integer, nullable=False, default=0, server_default=text("0"))
    sell_value = Column(Integer, nullable=False, default=0, server_default=text("0"))
    metadata_json = Column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    is_enabled = Column(Boolean, nullable=False, default=True, server_default=text("TRUE"))
    sort_order = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    biome_links = relationship("GardenSpeciesBiome", back_populates="species", cascade="all, delete-orphan")
    growth_stages = relationship("GardenGrowthStage", back_populates="species", cascade="all, delete-orphan", order_by="GardenGrowthStage.stage_index")
    user_species = relationship("GardenUserSpecies", back_populates="species")


class GardenSpeciesBiome(Base):
    __tablename__ = "garden_species_biomes"
    __table_args__ = (
        Index(
            "uq_garden_species_primary_biome",
            "species_asset_id",
            unique=True,
            postgresql_where=text("is_primary = TRUE"),
        ),
        {"schema": "public"},
    )

    biome_key = Column(String(40), ForeignKey("public.garden_biomes.biome_key", ondelete="CASCADE"), primary_key=True)
    species_asset_id = Column(String(100), ForeignKey("public.garden_species.asset_id", ondelete="CASCADE"), primary_key=True)
    is_primary = Column(Boolean, nullable=False, default=False, server_default=text("FALSE"))
    sort_order = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())

    # Relationships
    biome = relationship("GardenBiome", back_populates="species_links")
    species = relationship("GardenSpecies", back_populates="biome_links")


class GardenGrowthStage(Base):
    __tablename__ = "garden_growth_stages"
    __table_args__ = (
        UniqueConstraint("species_asset_id", "stage_index", name="uq_garden_growth_stage_number"),
        UniqueConstraint("species_asset_id", "asset_id", name="uq_garden_growth_species_asset"),
        CheckConstraint("stage_index BETWEEN 1 AND 8", name="ck_garden_growth_stage_index"),
        CheckConstraint("moment_threshold >= 0", name="ck_garden_growth_threshold"),
        CheckConstraint(
            "(voxel_count IS NULL OR voxel_count >= 0) AND "
            "(vertex_count IS NULL OR vertex_count >= 0) AND "
            "(face_count IS NULL OR face_count >= 0)",
            name="ck_garden_growth_counts",
        ),
        Index("ix_garden_growth_stages_species_threshold", "species_asset_id", "moment_threshold"),
        {"schema": "public"},
    )

    asset_id = Column(String(140), primary_key=True)
    species_asset_id = Column(String(100), ForeignKey("public.garden_species.asset_id", ondelete="CASCADE"), nullable=False)
    stage_index = Column(SmallInteger, nullable=False)
    stage_key = Column(String(80), nullable=False)
    display_name = Column(String(100), nullable=False)
    moment_threshold = Column(Integer, nullable=False)
    model_path = Column(Text, nullable=False)
    short_description = Column(Text, nullable=True)
    lore = Column(Text, nullable=True)
    voxel_count = Column(Integer, nullable=True)
    vertex_count = Column(Integer, nullable=True)
    face_count = Column(Integer, nullable=True)
    dimensions = Column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))
    secret_design = Column(Boolean, nullable=False, default=False, server_default=text("FALSE"))
    metadata_json = Column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    species = relationship("GardenSpecies", back_populates="growth_stages")


class GardenCharacter(Base):
    __tablename__ = "garden_characters"
    __table_args__ = ({"schema": "public"},)

    character_id = Column(String(100), primary_key=True)
    display_name = Column(String(120), nullable=False)
    character_role = Column(String(40), nullable=False)
    short_description = Column(Text, nullable=True)
    lore = Column(Text, nullable=True)
    visual_interpretation = Column(Text, nullable=True)
    model_path = Column(Text, nullable=False)
    default_biome_key = Column(String(40), ForeignKey("public.garden_biomes.biome_key", ondelete="SET NULL"), nullable=True)
    default_world_position = Column(JSONB, nullable=False, default=lambda: [0, 0, 0], server_default=text("'[0,0,0]'::jsonb"))
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("TRUE"))
    metadata_json = Column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    default_biome = relationship("GardenBiome", back_populates="characters")


class GardenUserProfile(Base):
    __tablename__ = "garden_user_profiles"
    __table_args__ = (
        CheckConstraint("exp >= 0", name="ck_garden_profile_exp"),
        CheckConstraint("points >= 0", name="ck_garden_profile_points"),
        CheckConstraint("moments_today >= 0", name="ck_garden_profile_moments_today"),
        CheckConstraint("care_today >= 0", name="ck_garden_profile_care_today"),
        CheckConstraint("streak_days >= 0", name="ck_garden_profile_streak"),
        CheckConstraint("secret_pity >= 0", name="ck_garden_profile_pity"),
        CheckConstraint("water >= 0 AND food >= 0", name="ck_garden_profile_supplies"),
        CheckConstraint("backpack_tier BETWEEN 1 AND 4", name="ck_garden_profile_backpack_tier"),
        CheckConstraint(
            "supply_purchases_today >= 0 AND sales_today >= 0",
            name="ck_garden_profile_economy_counters",
        ),
        {"schema": "public"},
    )

    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    current_biome_key = Column(String(40), ForeignKey("public.garden_biomes.biome_key", ondelete="RESTRICT"), nullable=False, default="rootbound", server_default=text("'rootbound'"))
    # Garden state (architecture 08, garden_state): level is derived from exp.
    exp = Column(Integer, nullable=False, default=0, server_default=text("0"))
    points = Column(Integer, nullable=False, default=0, server_default=text("0"))
    moments_total = Column(BigInteger, nullable=False, default=0, server_default=text("0"))
    moments_today = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    moments_date = Column(Date, nullable=True)
    care_today = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    care_date = Column(Date, nullable=True)
    streak_days = Column(Integer, nullable=False, default=0, server_default=text("0"))
    streak_last_date = Column(Date, nullable=True)
    secret_pity = Column(Integer, nullable=False, default=0, server_default=text("0"))
    # Economy: supplies regenerate on their own clock; dates gate the daily caps.
    backpack_tier = Column(SmallInteger, nullable=False, default=1, server_default=text("1"))
    water = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    food = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    water_regen_at = Column(DateTime(timezone=True), nullable=True)
    food_regen_at = Column(DateTime(timezone=True), nullable=True)
    supply_purchases_today = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    supply_purchases_date = Column(Date, nullable=True)
    sales_today = Column(SmallInteger, nullable=False, default=0, server_default=text("0"))
    sales_date = Column(Date, nullable=True)
    # Preferences only; progression lives in the columns above.
    settings = Column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    current_biome = relationship("GardenBiome", back_populates="user_profiles")


class GardenUserBiome(Base):
    __tablename__ = "garden_user_biomes"
    __table_args__ = ({"schema": "public"},)

    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    biome_key = Column(String(40), ForeignKey("public.garden_biomes.biome_key", ondelete="RESTRICT"), primary_key=True)
    unlocked_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    unlock_source = Column(String(40), nullable=False, default="starter", server_default=text("'starter'"))

    # Relationships
    biome = relationship("GardenBiome", back_populates="user_biomes")


class GardenUserSpecies(Base):
    __tablename__ = "garden_user_species"
    __table_args__ = (
        CheckConstraint(
            "acquisition_type IN ('starter','purchase','discovery','reward','quest','admin','import')",
            name="ck_garden_acquisition_type",
        ),
        Index("ix_garden_user_species_user_acquired", "user_id", text("acquired_at DESC")),
        {"schema": "public"},
    )

    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    species_asset_id = Column(String(100), ForeignKey("public.garden_species.asset_id", ondelete="RESTRICT"), primary_key=True)
    acquisition_type = Column(String(24), nullable=False, default="discovery", server_default=text("'discovery'"))
    acquired_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    is_favorite = Column(Boolean, nullable=False, default=False, server_default=text("FALSE"))
    acquisition_data = Column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))

    # Relationships
    species = relationship("GardenSpecies", back_populates="user_species")
    progress = relationship("GardenSpeciesProgress", back_populates="owned_species", uselist=False, cascade="all, delete-orphan")
    # Selling a species deletes it; the database cascades these children.
    equipment = relationship("GardenUserEquipment", back_populates="owned_species", passive_deletes=True)
    placements = relationship("GardenWorldPlacement", back_populates="owned_species", passive_deletes=True)


class GardenSpeciesProgress(Base):
    __tablename__ = "garden_species_progress"
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "species_asset_id"],
            ["public.garden_user_species.user_id", "public.garden_user_species.species_asset_id"],
            ondelete="CASCADE",
            name="fk_garden_progress_owned_species",
        ),
        CheckConstraint("growth_moments >= 0", name="ck_garden_species_growth_nonnegative"),
        {"schema": "public"},
    )

    user_id = Column(Integer, primary_key=True)
    species_asset_id = Column(String(100), primary_key=True)
    growth_moments = Column(BigInteger, nullable=False, default=0, server_default=text("0"))
    last_grown_at = Column(DateTime(timezone=True), nullable=True)
    # Drives the 1.5x care boost and the neglect pause.
    last_care_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    owned_species = relationship("GardenUserSpecies", back_populates="progress")
    growth_contributions = relationship("GardenGrowthContribution", back_populates="species_progress", cascade="all, delete-orphan")


class GardenUserEquipment(Base):
    __tablename__ = "garden_user_equipment"
    __table_args__ = (
        UniqueConstraint("user_id", "species_asset_id", name="uq_garden_user_equipment_species"),
        CheckConstraint("slot_type IN ('tree','pet')", name="ck_garden_equipment_slot"),
        ForeignKeyConstraint(
            ["user_id", "species_asset_id"],
            ["public.garden_user_species.user_id", "public.garden_user_species.species_asset_id"],
            ondelete="CASCADE",
            name="fk_garden_equipment_owned_species",
        ),
        {"schema": "public"},
    )

    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    slot_type = Column(String(8), primary_key=True)
    species_asset_id = Column(String(100), nullable=False)
    equipped_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())

    # Relationships
    owned_species = relationship("GardenUserSpecies", back_populates="equipment")


class GardenMomentTransaction(Base):
    __tablename__ = "garden_moment_transactions"
    __table_args__ = (
        CheckConstraint("amount <> 0", name="ck_garden_moment_amount_nonzero"),
        CheckConstraint(
            "source_type IN ('todo_completion','achievement_reward','daily_streak','quest_reward','admin_adjustment','spend','bonus')",
            name="ck_garden_moment_source",
        ),
        Index("ix_garden_moment_transactions_user_created", "user_id", text("created_at DESC")),
        Index("ix_garden_moment_transactions_todo", "todo_id", postgresql_where=text("todo_id IS NOT NULL")),
        {"schema": "public"},
    )

    moment_transaction_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    todo_id = Column(Integer, ForeignKey("todos.todo_id", ondelete="SET NULL"), nullable=True)
    amount = Column(Integer, nullable=False)
    source_type = Column(String(24), nullable=False)
    idempotency_key = Column(String(180), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    metadata_json = Column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())

    # Relationships
    growth_contributions = relationship("GardenGrowthContribution", back_populates="transaction", cascade="all, delete-orphan")


class GardenGrowthContribution(Base):
    __tablename__ = "garden_growth_contributions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_garden_growth_contribution_positive"),
        ForeignKeyConstraint(
            ["user_id", "species_asset_id"],
            ["public.garden_species_progress.user_id", "public.garden_species_progress.species_asset_id"],
            ondelete="CASCADE",
            name="fk_garden_contribution_progress",
        ),
        {"schema": "public"},
    )

    moment_transaction_id = Column(BigInteger, ForeignKey("public.garden_moment_transactions.moment_transaction_id", ondelete="CASCADE"), primary_key=True)
    species_asset_id = Column(String(100), primary_key=True)
    user_id = Column(Integer, nullable=False)
    amount = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())

    # Relationships
    transaction = relationship("GardenMomentTransaction", back_populates="growth_contributions")
    species_progress = relationship("GardenSpeciesProgress", back_populates="growth_contributions")


class GardenWorldPlacement(Base):
    __tablename__ = "garden_world_placements"
    __table_args__ = (
        CheckConstraint("scale > 0", name="ck_garden_placement_scale"),
        CheckConstraint("placement_slot IN ('tree','pet')", name="ck_garden_placement_slot"),
        ForeignKeyConstraint(
            ["user_id", "species_asset_id"],
            ["public.garden_user_species.user_id", "public.garden_user_species.species_asset_id"],
            ondelete="CASCADE",
            name="fk_garden_placement_owned_species",
        ),
        Index("ix_garden_world_placements_user_biome", "user_id", "biome_key", "sort_order"),
        {"schema": "public"},
    )

    placement_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    biome_key = Column(String(40), ForeignKey("public.garden_biomes.biome_key", ondelete="RESTRICT"), nullable=False)
    species_asset_id = Column(String(100), nullable=False)
    placement_slot = Column(String(8), nullable=False)
    position_x = Column(Numeric(10, 3), nullable=False, default=0, server_default=text("0"))
    position_y = Column(Numeric(10, 3), nullable=False, default=0, server_default=text("0"))
    position_z = Column(Numeric(10, 3), nullable=False, default=0, server_default=text("0"))
    rotation_y = Column(Numeric(8, 3), nullable=False, default=0, server_default=text("0"))
    scale = Column(Numeric(6, 3), nullable=False, default=1, server_default=text("1"))
    sort_order = Column(Integer, nullable=False, default=0, server_default=text("0"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now())

    # Relationships
    biome = relationship("GardenBiome", back_populates="placements")
    owned_species = relationship("GardenUserSpecies", back_populates="placements")


class GardenUserChronicleProgress(Base):
    __tablename__ = "garden_user_chronicle_progress"
    __table_args__ = ({"schema": "public"},)

    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    chapter_key = Column(String(60), ForeignKey("public.garden_chronicle_chapters.chapter_key", ondelete="CASCADE"), primary_key=True)
    unlocked_at = Column(DateTime(timezone=True), nullable=True)
    first_read_at = Column(DateTime(timezone=True), nullable=True)
    last_read_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    chapter = relationship("GardenChronicleChapter", back_populates="user_progress")
