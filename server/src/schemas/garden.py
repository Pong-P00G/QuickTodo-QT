"""Pydantic schemas for the Garden world.

The models in :mod:`src.models.garden` are the source of truth for columns and
constraints. Every ``Literal`` below mirrors a database ``CheckConstraint`` so a
bad payload is rejected before it reaches PostgreSQL; bounds in ``Field`` mirror
the column lengths.
"""

from datetime import date, datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Enumerations matching the model CheckConstraints 

GardenCategory = Literal["tree", "pet"]
GardenRarity = Literal["common", "uncommon", "rare", "epic", "legendary", "secret"]
GardenAssetType = Literal["world", "environment", "prop", "portal"]
GardenAcquisitionType = Literal[
    "starter", "purchase", "discovery", "reward", "quest", "admin", "import"
]
GardenMomentSource = Literal[
    "todo_completion",
    "achievement_reward",
    "daily_streak",
    "quest_reward",
    "admin_adjustment",
    "spend",
    "bonus",
]
GardenPlacementSlot = GardenCategory
GardenUnlockSource = str


def _origin() -> list[float]:
    """Default for the JSONB world-position columns."""
    return [0.0, 0.0, 0.0]


# Biomes 


class GardenBiomeBase(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=100)
    tagline: Optional[str] = Field(None, max_length=180)
    description: Optional[str] = None
    is_secret: bool = False
    sort_order: int = 0
    center_position: list[float] = Field(default_factory=_origin, min_length=3, max_length=3)
    camera_focus: list[float] = Field(default_factory=_origin, min_length=3, max_length=3)
    # NULL means the biome is reachable from the start.
    unlock_moment_threshold: Optional[int] = Field(None, ge=0)


class GardenBiomeCreate(GardenBiomeBase):
    biome_key: str = Field(..., min_length=1, max_length=40)


class GardenBiomeUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    tagline: Optional[str] = Field(None, max_length=180)
    description: Optional[str] = None
    is_secret: Optional[bool] = None
    sort_order: Optional[int] = None
    center_position: Optional[list[float]] = Field(None, min_length=3, max_length=3)
    camera_focus: Optional[list[float]] = Field(None, min_length=3, max_length=3)
    unlock_moment_threshold: Optional[int] = Field(None, ge=0)


class GardenBiomeRead(GardenBiomeBase):
    model_config = ConfigDict(from_attributes=True)

    biome_key: str
    created_at: datetime
    updated_at: datetime


# Scene assets 


class GardenSceneAssetBase(BaseModel):
    asset_type: GardenAssetType
    display_name: str = Field(..., min_length=1, max_length=120)
    model_path: str = Field(..., min_length=1)
    # Exposed as metadata_json because `metadata` is reserved on Declarative models.
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class GardenSceneAssetCreate(GardenSceneAssetBase):
    asset_key: str = Field(..., min_length=1, max_length=100)


class GardenSceneAssetUpdate(BaseModel):
    asset_type: Optional[GardenAssetType] = None
    display_name: Optional[str] = Field(None, min_length=1, max_length=120)
    model_path: Optional[str] = Field(None, min_length=1)
    metadata_json: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None


class GardenSceneAssetRead(GardenSceneAssetBase):
    model_config = ConfigDict(from_attributes=True)

    asset_key: str
    created_at: datetime
    updated_at: datetime


#  Chronicle 


class GardenChronicleChapterBase(BaseModel):
    chapter_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=1, max_length=160)
    tag: Optional[str] = Field(None, max_length=80)
    body: str = Field(..., min_length=1)


class GardenChronicleChapterCreate(GardenChronicleChapterBase):
    chapter_key: str = Field(..., min_length=1, max_length=60)


class GardenChronicleChapterUpdate(BaseModel):
    chapter_number: Optional[int] = Field(None, ge=1)
    title: Optional[str] = Field(None, min_length=1, max_length=160)
    tag: Optional[str] = Field(None, max_length=80)
    body: Optional[str] = Field(None, min_length=1)


class GardenChronicleChapterRead(GardenChronicleChapterBase):
    model_config = ConfigDict(from_attributes=True)

    chapter_key: str
    created_at: datetime
    updated_at: datetime


# Species and growth 


class GardenGrowthStageBase(BaseModel):
    stage_index: int = Field(..., ge=1, le=8)
    stage_key: str = Field(..., min_length=1, max_length=80)
    display_name: str = Field(..., min_length=1, max_length=100)
    moment_threshold: int = Field(..., ge=0)
    model_path: str = Field(..., min_length=1)
    short_description: Optional[str] = None
    lore: Optional[str] = None
    voxel_count: Optional[int] = Field(None, ge=0)
    vertex_count: Optional[int] = Field(None, ge=0)
    face_count: Optional[int] = Field(None, ge=0)
    dimensions: list[float] = Field(default_factory=list)
    secret_design: bool = False
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class GardenGrowthStageCreate(GardenGrowthStageBase):
    asset_id: str = Field(..., min_length=1, max_length=140)
    species_asset_id: str = Field(..., min_length=1, max_length=100)


class GardenGrowthStageUpdate(BaseModel):
    stage_index: Optional[int] = Field(None, ge=1, le=8)
    stage_key: Optional[str] = Field(None, min_length=1, max_length=80)
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    moment_threshold: Optional[int] = Field(None, ge=0)
    model_path: Optional[str] = Field(None, min_length=1)
    short_description: Optional[str] = None
    lore: Optional[str] = None
    voxel_count: Optional[int] = Field(None, ge=0)
    vertex_count: Optional[int] = Field(None, ge=0)
    face_count: Optional[int] = Field(None, ge=0)
    dimensions: Optional[list[float]] = None
    secret_design: Optional[bool] = None
    metadata_json: Optional[dict[str, Any]] = None


class GardenGrowthStageRead(GardenGrowthStageBase):
    model_config = ConfigDict(from_attributes=True)

    asset_id: str
    species_asset_id: str
    created_at: datetime
    updated_at: datetime


class GardenSpeciesBiomeBase(BaseModel):
    is_primary: bool = False
    sort_order: int = 0


class GardenSpeciesBiomeCreate(GardenSpeciesBiomeBase):
    biome_key: str = Field(..., min_length=1, max_length=40)
    species_asset_id: str = Field(..., min_length=1, max_length=100)


class GardenSpeciesBiomeUpdate(BaseModel):
    is_primary: Optional[bool] = None
    sort_order: Optional[int] = None


class GardenSpeciesBiomeRead(GardenSpeciesBiomeBase):
    model_config = ConfigDict(from_attributes=True)

    biome_key: str
    species_asset_id: str
    created_at: datetime


class GardenSpeciesBase(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=120)
    category: GardenCategory
    rarity: GardenRarity
    is_secret: bool = False
    is_starter: bool = False
    short_description: Optional[str] = None
    lore: Optional[str] = None
    story_chapter: Optional[str] = Field(None, max_length=120)
    model_path: str = Field(..., min_length=1)
    default_world_x: Optional[float] = None
    default_world_y: Optional[float] = None
    default_world_z: Optional[float] = None
    voxel_count: Optional[int] = Field(None, ge=0)
    unlock_level: int = Field(1, ge=1)
    cost_moments: int = Field(0, ge=0)
    cost_points: int = Field(0, ge=0)
    sell_value: int = Field(0, ge=0)
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True
    sort_order: int = 0


class GardenSpeciesCreate(GardenSpeciesBase):
    asset_id: str = Field(..., min_length=1, max_length=100)


class GardenSpeciesUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=120)
    category: Optional[GardenCategory] = None
    rarity: Optional[GardenRarity] = None
    is_secret: Optional[bool] = None
    is_starter: Optional[bool] = None
    short_description: Optional[str] = None
    lore: Optional[str] = None
    story_chapter: Optional[str] = Field(None, max_length=120)
    model_path: Optional[str] = Field(None, min_length=1)
    default_world_x: Optional[float] = None
    default_world_y: Optional[float] = None
    default_world_z: Optional[float] = None
    voxel_count: Optional[int] = Field(None, ge=0)
    unlock_level: Optional[int] = Field(None, ge=1)
    cost_moments: Optional[int] = Field(None, ge=0)
    cost_points: Optional[int] = Field(None, ge=0)
    sell_value: Optional[int] = Field(None, ge=0)
    metadata_json: Optional[dict[str, Any]] = None
    is_enabled: Optional[bool] = None
    sort_order: Optional[int] = None


class GardenSpeciesRead(GardenSpeciesBase):
    model_config = ConfigDict(from_attributes=True)

    asset_id: str
    created_at: datetime
    updated_at: datetime
    # Ordered by stage_index on the model relationship.
    growth_stages: list[GardenGrowthStageRead] = Field(default_factory=list)
    biome_links: list[GardenSpeciesBiomeRead] = Field(default_factory=list)


# Characters


class GardenCharacterBase(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=120)
    character_role: str = Field(..., min_length=1, max_length=40)
    short_description: Optional[str] = None
    lore: Optional[str] = None
    visual_interpretation: Optional[str] = None
    model_path: str = Field(..., min_length=1)
    default_biome_key: Optional[str] = Field(None, max_length=40)
    default_world_position: list[float] = Field(default_factory=_origin, min_length=3, max_length=3)
    is_active: bool = True
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class GardenCharacterCreate(GardenCharacterBase):
    character_id: str = Field(..., min_length=1, max_length=100)


class GardenCharacterUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=120)
    character_role: Optional[str] = Field(None, min_length=1, max_length=40)
    short_description: Optional[str] = None
    lore: Optional[str] = None
    visual_interpretation: Optional[str] = None
    model_path: Optional[str] = Field(None, min_length=1)
    default_biome_key: Optional[str] = Field(None, max_length=40)
    default_world_position: Optional[list[float]] = Field(None, min_length=3, max_length=3)
    is_active: Optional[bool] = None
    metadata_json: Optional[dict[str, Any]] = None


class GardenCharacterRead(GardenCharacterBase):
    model_config = ConfigDict(from_attributes=True)

    character_id: str
    created_at: datetime
    updated_at: datetime


# Player state 


# user_id comes from the auth layer, never from the client payload.
class GardenUserProfileCreate(BaseModel):
    current_biome_key: str = Field("rootbound", min_length=1, max_length=40)
    settings: dict[str, Any] = Field(default_factory=dict)


class GardenUserProfileUpdate(BaseModel):
    current_biome_key: Optional[str] = Field(None, min_length=1, max_length=40)
    settings: Optional[dict[str, Any]] = None


class GardenUserProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    current_biome_key: str
    # Garden state (architecture 08). Level is derived from exp server-side.
    exp: int
    points: int
    moments_total: int
    moments_today: int
    moments_date: Optional[date] = None
    care_today: int
    care_date: Optional[date] = None
    streak_days: int
    streak_last_date: Optional[date] = None
    secret_pity: int
    # Supplies, backpack and daily economy counters. Caps live in core rules.
    backpack_tier: int = Field(1, ge=1, le=4)
    water: int = Field(0, ge=0)
    food: int = Field(0, ge=0)
    water_regen_at: Optional[datetime] = None
    food_regen_at: Optional[datetime] = None
    supply_purchases_today: int = Field(0, ge=0)
    supply_purchases_date: Optional[date] = None
    sales_today: int = Field(0, ge=0)
    sales_date: Optional[date] = None
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class GardenUserBiomeCreate(BaseModel):
    biome_key: str = Field(..., min_length=1, max_length=40)
    unlock_source: GardenUnlockSource = "starter"


class GardenUserBiomeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    biome_key: str
    unlocked_at: datetime
    unlock_source: str


class GardenSpeciesProgressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    species_asset_id: str
    growth_moments: int
    last_grown_at: Optional[datetime] = None
    last_care_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class GardenUserSpeciesCreate(BaseModel):
    species_asset_id: str = Field(..., min_length=1, max_length=100)
    acquisition_type: GardenAcquisitionType = "discovery"
    is_favorite: bool = False
    acquisition_data: dict[str, Any] = Field(default_factory=dict)


class GardenUserSpeciesUpdate(BaseModel):
    is_favorite: Optional[bool] = None
    acquisition_data: Optional[dict[str, Any]] = None


class GardenUserSpeciesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    species_asset_id: str
    acquisition_type: GardenAcquisitionType
    acquired_at: datetime
    is_favorite: bool
    acquisition_data: dict[str, Any]
    # One-to-one; present once the species has grown at least once.
    progress: Optional[GardenSpeciesProgressRead] = None


class GardenUserEquipmentCreate(BaseModel):
    slot_type: GardenPlacementSlot
    species_asset_id: str = Field(..., min_length=1, max_length=100)


class GardenUserEquipmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    slot_type: GardenPlacementSlot
    species_asset_id: str
    equipped_at: datetime


class GardenMomentTransactionCreate(BaseModel):
    amount: int = Field(..., description="Non-zero; negative values are spends")
    source_type: GardenMomentSource
    todo_id: Optional[int] = None
    idempotency_key: str = Field(..., min_length=1, max_length=180)
    description: Optional[str] = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)

    @field_validator("amount")
    @classmethod
    def _amount_nonzero(cls, value: int) -> int:
        # Mirrors CheckConstraint("amount <> 0").
        if value == 0:
            raise ValueError("amount must not be zero")
        return value


class GardenMomentTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    moment_transaction_id: int
    user_id: int
    todo_id: Optional[int] = None
    amount: int
    source_type: GardenMomentSource
    idempotency_key: str
    description: Optional[str] = None
    metadata_json: dict[str, Any]
    created_at: datetime


class GardenGrowthContributionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    moment_transaction_id: int
    species_asset_id: str
    user_id: int
    amount: int
    created_at: datetime


class GardenWorldPlacementBase(BaseModel):
    biome_key: str = Field(..., min_length=1, max_length=40)
    species_asset_id: str = Field(..., min_length=1, max_length=100)
    placement_slot: GardenPlacementSlot
    position_x: float = 0
    position_y: float = 0
    position_z: float = 0
    rotation_y: float = 0
    scale: float = Field(1, gt=0)
    sort_order: int = 0


class GardenWorldPlacementCreate(GardenWorldPlacementBase):
    pass


class GardenWorldPlacementUpdate(BaseModel):
    biome_key: Optional[str] = Field(None, min_length=1, max_length=40)
    placement_slot: Optional[GardenPlacementSlot] = None
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    position_z: Optional[float] = None
    rotation_y: Optional[float] = None
    scale: Optional[float] = Field(None, gt=0)
    sort_order: Optional[int] = None


class GardenWorldPlacementRead(GardenWorldPlacementBase):
    model_config = ConfigDict(from_attributes=True)

    placement_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class GardenChronicleProgressUpdate(BaseModel):
    unlocked_at: Optional[datetime] = None
    first_read_at: Optional[datetime] = None
    last_read_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class GardenChronicleProgressRead(GardenChronicleProgressUpdate):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    chapter_key: str


# Economy requests


GardenSupply = Literal["water", "food"]
GardenCurrency = Literal["moments", "points"]


class GardenSpeciesPurchase(BaseModel):
    # The species row carries its own prices, so no currency is chosen by the client.
    species_asset_id: str = Field(..., min_length=1, max_length=100)


class GardenSupplyRestock(BaseModel):
    supply: GardenSupply
    currency: GardenCurrency = "moments"


class GardenCareRequest(BaseModel):
    supply: GardenSupply = "water"


class GardenEquipmentUpdate(BaseModel):
    slot: GardenPlacementSlot
    species_asset_id: str = Field(..., min_length=1, max_length=100)


# Aggregate reads


class GardenStateRead(BaseModel):
    """Everything the Garden pages need for one signed-in player."""

    profile: GardenUserProfileRead
    owned_species: list[GardenUserSpeciesRead] = Field(default_factory=list)
    equipment: list[GardenUserEquipmentRead] = Field(default_factory=list)
    placements: list[GardenWorldPlacementRead] = Field(default_factory=list)
    chronicle: list[GardenChronicleProgressRead] = Field(default_factory=list)
    biomes: list[GardenBiomeRead] = Field(default_factory=list)


class GardenWorldRead(BaseModel):
    """One biome as the 3D world renders it."""

    biome: GardenBiomeRead
    species: list[GardenSpeciesRead] = Field(default_factory=list)
    characters: list[GardenCharacterRead] = Field(default_factory=list)
    placements: list[GardenWorldPlacementRead] = Field(default_factory=list)


# Chronicle story reads


class GardenStoryChapterRead(BaseModel):
    """A Chronicle chapter with the species and biomes it introduces."""

    chapter_key: str
    chapter_number: int
    title: str
    tag: Optional[str] = None
    body: str
    unlocked: bool = False
    read: bool = False
    species: list[GardenSpeciesRead] = Field(default_factory=list)
    biomes: list[GardenBiomeRead] = Field(default_factory=list)


class GardenStoryRead(BaseModel):
    """The full Chronicle: every chapter, its species, and its biomes."""

    chapters: list[GardenStoryChapterRead] = Field(default_factory=list)
