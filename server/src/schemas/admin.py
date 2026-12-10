from datetime import datetime

from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class AdminSystemStatus(BaseModel):
    """Live operational state for the admin system page."""

    status: str  # "ok" | "degraded"
    database_ok: bool
    # Driver, host, port and database name — never the password.
    database_target: str | None = None
    schema_revision: str | None = None
    firebase_configured: bool
    active_sessions: int
    uptime_seconds: int
    server_time: datetime
    auto_create_schema: bool
    debug: bool
    cookie_secure: bool
    cors_origins: list[str]


class AdminTaskRead(BaseModel):
    """One task as moderation sees it, with its owner and project."""

    todo_id: int
    user_id: int
    email: EmailStr
    title: str
    description: str | None = None
    is_completed: bool
    priority: int
    due_date: datetime | None = None
    completed_at: datetime | None = None
    project_id: int | None = None
    project_name: str | None = None
    created_at: datetime | None = None


class AdminTaskCreate(BaseModel):
    """A task an operator files on a user's behalf."""

    user_id: int
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    priority: int = Field(2, ge=1, le=3)
    due_date: datetime | None = None
    project_id: int | None = None


class AdminTaskUpdate(BaseModel):
    """Only sent fields are applied; null clears a nullable field."""

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    priority: int | None = Field(None, ge=1, le=3)
    due_date: datetime | None = None
    project_id: int | None = None
    is_completed: bool | None = None


GardenCategory = Literal["tree", "pet"]
GardenRarity = Literal["common", "uncommon", "rare", "epic", "legendary", "secret"]


class AdminGardenSpeciesRead(BaseModel):
    asset_id: str
    display_name: str
    category: str
    rarity: str
    short_description: str | None = None
    lore: str | None = None
    model_path: str | None = None
    unlock_level: int
    cost_moments: int
    cost_points: int = 0
    sell_value: int
    is_enabled: bool
    is_starter: bool
    sort_order: int = 0
    owner_count: int


class AdminGardenGrowthStage(BaseModel):
    """One growth form uploaded with a new species."""

    stage_index: int = Field(..., ge=1, le=8)
    display_name: str = Field(..., min_length=1, max_length=100)
    moment_threshold: int = Field(..., ge=0)
    model_path: str = Field(..., min_length=1, max_length=500)
    short_description: str | None = None
    lore: str | None = None


class AdminGardenSpeciesCreate(BaseModel):
    """A new catalog row. Secrets are derived from the rarity, never sent."""

    asset_id: str = Field(..., min_length=1, max_length=100)
    display_name: str = Field(..., min_length=1, max_length=120)
    category: GardenCategory
    rarity: GardenRarity
    model_path: str = Field(..., min_length=1, max_length=500)
    short_description: str | None = None
    lore: str | None = None
    unlock_level: int = Field(1, ge=1)
    cost_moments: int = Field(0, ge=0)
    cost_points: int = Field(0, ge=0)
    sell_value: int = Field(0, ge=0)
    is_enabled: bool = True
    is_starter: bool = False
    sort_order: int = Field(0, ge=0)
    growth_stages: list[AdminGardenGrowthStage] = Field(default_factory=list)


class AdminGardenUploadedFile(BaseModel):
    filename: str
    path: str
    kind: str
    size: int


class AdminGardenAssetUploadResult(BaseModel):
    """Where an admin's dropped model files were stored."""

    asset_id: str
    model_path: str | None = None
    files: list[AdminGardenUploadedFile] = Field(default_factory=list)
    manifest: dict[str, Any] | None = None


class AdminGardenSpeciesUpdate(BaseModel):
    """Operator overrides. The seeder preserves visibility across reboots."""

    display_name: str | None = Field(None, min_length=1, max_length=120)
    category: GardenCategory | None = None
    rarity: GardenRarity | None = None
    model_path: str | None = Field(None, min_length=1, max_length=500)
    short_description: str | None = None
    lore: str | None = None
    unlock_level: int | None = Field(None, ge=1)
    cost_moments: int | None = Field(None, ge=0)
    cost_points: int | None = Field(None, ge=0)
    sell_value: int | None = Field(None, ge=0)
    is_enabled: bool | None = None
    is_starter: bool | None = None
    sort_order: int | None = Field(None, ge=0)


class AdminGardenTopSpecies(BaseModel):
    asset_id: str
    display_name: str
    owner_count: int


class AdminGardenTransactionRead(BaseModel):
    moment_transaction_id: int
    email: EmailStr
    amount: int
    source_type: str
    description: str | None = None
    created_at: datetime | None = None


class AdminGardenOverview(BaseModel):
    """Catalog size and player engagement for the garden admin page."""

    species_total: int
    species_enabled: int
    biome_count: int
    character_count: int
    chapter_count: int
    user_profiles: int
    owned_species: int
    placements: int
    moments_total: int
    transactions: int
    top_species: list[AdminGardenTopSpecies]
    recent_transactions: list[AdminGardenTransactionRead]


class AdminAuditRead(BaseModel):
    audit_id: int
    actor_user_id: int | None = None
    actor_email: EmailStr | None = None
    action: str
    target_user_id: int | None = None
    target_type: str | None = None
    target_id: str | None = None
    detail: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class AdminGardenOwnedSpecies(BaseModel):
    asset_id: str
    display_name: str
    category: str
    rarity: str
    acquisition_type: str
    acquired_at: datetime | None = None
    is_favorite: bool = False
    growth_moments: int = 0


class AdminUserGarden(BaseModel):
    user_id: int
    email: EmailStr
    has_profile: bool
    moments_total: int
    balance: int
    streak_days: int
    owned: list[AdminGardenOwnedSpecies]


class AdminMomentAdjustment(BaseModel):
    """A signed correction to a player's spendable Moments."""

    amount: int = Field(..., ge=-1_000_000, le=1_000_000)
    reason: str | None = Field(None, max_length=500)

    @field_validator("amount")
    @classmethod
    def _nonzero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("amount must not be zero")
        return value


class AdminMomentAdjustmentResult(BaseModel):
    user_id: int
    applied: int
    balance: int


class AdminGardenGrant(BaseModel):
    species_asset_id: str = Field(..., min_length=1, max_length=100)


class AdminBroadcastRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    message: str | None = Field(None, max_length=2000)


class AdminBroadcastResult(BaseModel):
    created: int


class AdminProjectRead(BaseModel):
    """One project across all accounts, for moderation."""

    project_id: int
    user_id: int
    email: EmailStr
    project_name: str
    description: str | None = None
    color: str
    icon: str | None = None
    position: int
    archived_at: datetime | None = None
    task_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AdminTagRead(BaseModel):
    tag_id: int
    user_id: int
    email: EmailStr
    tag_name: str
    description: str | None = None
    task_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AdminReminderRead(BaseModel):
    reminder_id: int
    user_id: int
    email: EmailStr
    todo_id: int | None = None
    project_id: int | None = None
    title: str
    message: str | None = None
    remind_at: datetime
    is_active: bool
    is_daily: bool
    sent_at: datetime | None = None
    created_at: datetime | None = None


class AdminSessionRead(BaseModel):
    """One live refresh token, as support sees it."""

    refresh_token_id: int
    user_id: int
    email: EmailStr
    device_id: str | None = None
    user_agent: str | None = None
    created_at: datetime | None = None
    expires_at: datetime | None = None


class AdminNotificationRead(BaseModel):
    """One inbox entry across all accounts, including unsent entries."""

    notification_id: int
    user_id: int
    email: EmailStr
    todo_id: int | None = None
    title: str
    message: str | None = None
    is_read: bool
    remind_at: datetime | None = None
    sent_at: datetime | None = None
    created_at: datetime


class AdminDeviceRead(BaseModel):
    """One registered install and its push target."""

    device_id: int
    user_id: int
    email: EmailStr
    device_identifier: str
    platform: str | None = None
    push_token: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
