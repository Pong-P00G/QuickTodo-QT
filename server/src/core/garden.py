"""The Garden meta-layer core.

* 100 levels on ``25 x (L - 1) x (L + 2)`` EXP and +10 Points per level.
* 8 growth forms at 0/4/10/20/35/55/80/120 Moments; the last form is the
    permanent Elder lock.
* A daily Moment cap; care actions are uncapped (each still costs a supply).
* 1.5x growth while care is recent, growth pauses after 2x the care interval.
* Secret Relics at Level 100+: 5% per Moment, pity at 100, duplicates excluded.
* Streak table for days 1-7; bonuses restart at day 1 after day 7.

The client only ever names a *source* of Moments. Amounts, caps, stage
transitions and discoveries are all decided here, never by the client.
"""

import json
import logging
import random
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .database import async_session, utcnow
from ..models.garden import (
    GardenCharacter,
    GardenChronicleChapter,
    GardenGrowthContribution,
    GardenGrowthStage,
    GardenMomentTransaction,
    GardenSpecies,
    GardenSpeciesBiome,
    GardenSpeciesProgress,
    GardenUserProfile,
    GardenUserSpecies,
    GardenWorldPlacement,
    GardenBiome,
)

logger = logging.getLogger("garden")

CATALOG_PATH = Path(__file__).resolve().parents[2] / "garden_seed" / "garden_catalog.json"

#  Progression 
MAX_LEVEL = 100

# EXP needed to *reach* a level. Level 1 is free.
def exp_required(level: int) -> int:
    if level <= 1:
        return 0
    return 25 * (level - 1) * (level + 2)

def care_exp(level: int) -> int:
    return 2 * max(1, min(level, MAX_LEVEL))


# A species gains 5 levels with every growth stage: stage 1 is level 5 and the
# eighth (Elder) form is level 40.
SPECIES_LEVELS_PER_STAGE = 5


def species_level_for_stage(stage_index: int) -> int:
    """Species level for a growth stage (5 levels per stage)."""
    return max(1, int(stage_index)) * SPECIES_LEVELS_PER_STAGE

LEVEL_TITLES: list[tuple[int, str]] = [
    (100, "GOD"),
    (75, "Archon"),
    (50, "Elder"),
    (25, "Caretaker"),
    (10, "Gardener"),
    (5, "Sprout"),
    (1, "Seedling"),
]

EXP_PER_MOMENT = 10
PROJECT_BONUS_EXP = 25
ELDER_EXP = 100
SECRET_EXP = 250
POINTS_PER_LEVEL = 10

MOMENT_DAILY_CAP = 30

# The shop stocks a rotating shelf: this many species per UTC day, reseeded at
# midnight so every player sees the same shelf but it changes each day.
DAILY_SHOP_SIZE = 10


def daily_shop_selection(
    species: list[Any], day: date, size: int = DAILY_SHOP_SIZE
) -> list[Any]:
    """A stable, day-seeded subset of the catalog for the shop.

    Seeding from the calendar day keeps the shelf random-looking yet identical
    across refreshes and clients for the whole day.
    """
    if len(species) <= size:
        return list(species)
    return random.Random(day.toordinal()).sample(list(species), size)

# (moments, points, exp) for streak day 1..7; bonuses restart after day 7.
STREAK_REWARDS: dict[int, tuple[int, int, int]] = {
    1: (1, 0, 5),
    2: (2, 0, 10),
    3: (3, 0, 15),
    4: (4, 1, 20),
    5: (5, 2, 30),
    6: (6, 3, 40),
    7: (8, 5, 50),
}
STREAK_BONUS_DAYS = len(STREAK_REWARDS)

#  Growth (architecture 05) 

# Cumulative Moment thresholds for forms 0..7, used when a species has no
# growth-stage rows of its own.
GROWTH_THRESHOLDS: tuple[int, ...] = (0, 4, 10, 20, 35, 55, 80, 120)
CARE_BOOST = 2.5
NEGLECT_FACTOR = 2
DEFAULT_CARE_INTERVAL_HOURS = 24

#  Secrets (architecture 06) 

SECRET_LEVEL = 100
SECRET_RATE = 0.05
SECRET_PITY = 100

#  Economy 

WATER_CAP = 50
FOOD_CAP = 50
# Per-supply cap, natural regeneration and restock price in each currency.
SUPPLY_RULES: dict[str, dict[str, int]] = {
    "water": {"cap": WATER_CAP, "regen_hours": 3, "cost_moments": 5, "cost_points": 1},
    "food": {"cap": FOOD_CAP, "regen_hours": 4, "cost_moments": 8, "cost_points": 2},
}

SUPPLY_PURCHASE_DAILY_CAP = 5
SPECIES_SALE_DAILY_CAP = 15
BACKPACK_CAPACITY: dict[int, int] = {1: 8, 2: 12, 3: 16, 4: 20}
BACKPACK_MAX_TIER = max(BACKPACK_CAPACITY)
BACKPACK_UPGRADE_POINTS = 50

# Prices and unlock gates per rarity tier. The catalog may override any value.
RARITY_ECONOMY: dict[str, dict[str, int]] = {
    "common": {"unlock_level": 1, "cost_moments": 5, "cost_points": 0, "sell_value": 1},
    "uncommon": {"unlock_level": 5, "cost_moments": 10, "cost_points": 0, "sell_value": 2},
    "rare": {"unlock_level": 15, "cost_moments": 20, "cost_points": 0, "sell_value": 3},
    "epic": {"unlock_level": 30, "cost_moments": 35, "cost_points": 0, "sell_value": 4},
    "legendary": {"unlock_level": 50, "cost_moments": 50, "cost_points": 10, "sell_value": 5},
    "secret": {"unlock_level": 25, "cost_moments": 0, "cost_points": 0, "sell_value": 0},
}

#  Catalog 

STARTER_SPECIES: tuple[str, ...] = ("tree.oak", "pet.cat")
STARTER_BIOME = "rootbound"
VALID_RARITIES = {"common", "uncommon", "rare", "epic", "legendary", "secret"}
VALID_CATEGORIES = {"tree", "pet"}


# Time helpers 


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    """Normalise a datetime coming back from a driver that drops tzinfo."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _hours_since(moment: datetime, earlier: Optional[datetime]) -> Optional[float]:
    seen = _aware(earlier)
    if seen is None:
        return None
    return (moment - seen).total_seconds() / 3600.0


# Levels 


def level_for_exp(exp: int) -> int:
    """Highest level whose cumulative EXP requirement is met (1-100)."""
    level = 1
    while level < MAX_LEVEL and exp >= exp_required(level + 1):
        level += 1
    return level


def title_for_level(level: int) -> str:
    for threshold, title in LEVEL_TITLES:
        if level >= threshold:
            return title
    return "Seedling"


def next_title(level: int) -> tuple[Optional[int], Optional[str]]:
    for threshold in sorted(threshold for threshold, _ in LEVEL_TITLES):
        if threshold > level:
            return threshold, title_for_level(threshold)
    return None, None


def apply_exp(profile: GardenUserProfile, amount: int) -> tuple[int, int]:
    """Add EXP, paying +10 Points per level gained. Returns (levels, points)."""
    if amount <= 0:
        return 0, 0
    before = level_for_exp(profile.exp or 0)
    profile.exp = (profile.exp or 0) + amount
    after = level_for_exp(profile.exp)
    gained = max(after - before, 0)
    points = gained * POINTS_PER_LEVEL
    if points:
        profile.points = (profile.points or 0) + points
    return gained, points


def streak_day_index(streak_days: int) -> int:
    """Streak reward slot for a streak length; wraps back to day 1 after 7."""
    if streak_days <= 0:
        return 1
    return ((streak_days - 1) % STREAK_BONUS_DAYS) + 1


def streak_reward(streak_days: int) -> tuple[int, int, int]:
    return STREAK_REWARDS[streak_day_index(streak_days)]


def next_streak_bonus(streak_days: int) -> dict[str, int]:
    """The reward waiting on the next streak claim."""
    moments, points, exp = streak_reward(streak_days + 1)
    return {"moments": moments, "points": points, "exp": exp}


def refresh_daily_counters(profile: GardenUserProfile, now: Optional[datetime] = None) -> None:
    """Roll Moment and care counters over at the start of a new UTC day."""
    today = (now or utcnow()).date()
    if profile.moments_date != today:
        profile.moments_date = today
        profile.moments_today = 0
    if profile.care_date != today:
        profile.care_date = today
        profile.care_today = 0
    if getattr(profile, "supply_purchases_date", None) != today:
        profile.supply_purchases_date = today
        profile.supply_purchases_today = 0
    if getattr(profile, "sales_date", None) != today:
        profile.sales_date = today
        profile.sales_today = 0


def moments_available(profile: GardenUserProfile) -> int:
    """Moments that may still be earned today (spending is separate)."""
    return max(MOMENT_DAILY_CAP - (profile.moments_today or 0), 0)


def backpack_capacity(tier: Optional[int]) -> int:
    """Off-garden slots for a backpack tier (1-4)."""
    return BACKPACK_CAPACITY.get(int(tier or 1), BACKPACK_CAPACITY[1])


def backpack_used(owned_count: int, placed_count: int) -> int:
    """Species held in the backpack are the ones not placed in the world."""
    return max(owned_count - placed_count, 0)


def refresh_supplies(profile: GardenUserProfile, now: Optional[datetime] = None) -> None:
    """Regenerate water (+1 per 3h) and food (+1 per 4h) up to their caps."""
    moment = now or utcnow()
    for supply, rules in SUPPLY_RULES.items():
        current = getattr(profile, supply, 0) or 0
        anchor = _aware(getattr(profile, f"{supply}_regen_at", None))
        if anchor is None:
            setattr(profile, f"{supply}_regen_at", moment)
            continue
        if current >= rules["cap"]:
            setattr(profile, f"{supply}_regen_at", moment)
            continue
        step = timedelta(hours=rules["regen_hours"])
        ticks = int((moment - anchor).total_seconds() // step.total_seconds())
        if ticks <= 0:
            continue
        setattr(profile, supply, min(rules["cap"], current + ticks))
        setattr(profile, f"{supply}_regen_at", anchor + step * ticks)


def supply_state(profile: GardenUserProfile) -> dict[str, int]:
    return {
        "water": getattr(profile, "water", 0) or 0,
        "water_cap": WATER_CAP,
        "food": getattr(profile, "food", 0) or 0,
        "food_cap": FOOD_CAP,
    }


def progression_dict(profile: GardenUserProfile, now: Optional[datetime] = None) -> dict[str, Any]:
    """The GET /v1/garden/state progression block."""
    moment = now or utcnow()
    refresh_daily_counters(profile, moment)
    level = level_for_exp(profile.exp or 0)
    current_floor = exp_required(level)
    next_floor = exp_required(min(level + 1, MAX_LEVEL))
    next_title_level, next_title_name = next_title(level)
    return {
        "level": level,
        "title": title_for_level(level),
        "exp": profile.exp or 0,
        "exp_into_level": max((profile.exp or 0) - current_floor, 0),
        "exp_for_level": max(next_floor - current_floor, 0) if level < MAX_LEVEL else 0,
        "exp_to_next": max(next_floor - (profile.exp or 0), 0) if level < MAX_LEVEL else 0,
        "points": profile.points or 0,
        "moments_total": profile.moments_total or 0,
        "moments_today": profile.moments_today or 0,
        "moments_cap": MOMENT_DAILY_CAP,
        "moments_available_today": moments_available(profile),
        "care_today": profile.care_today or 0,
        "supplies": supply_state(profile),
        "backpack_tier": getattr(profile, "backpack_tier", 1) or 1,
        "backpack_capacity": backpack_capacity(getattr(profile, "backpack_tier", 1)),
        "streak_days": profile.streak_days or 0,
        "streak_bonus_tomorrow": next_streak_bonus(profile.streak_days or 0),
        "secret_pity": profile.secret_pity or 0,
        "next_title": next_title_name,
        "next_title_level": next_title_level,
    }


# Growth


def care_interval_hours(species: GardenSpecies) -> float:
    raw = (species.metadata_json or {}).get("care_interval_hours", DEFAULT_CARE_INTERVAL_HOURS)
    try:
        hours = float(raw)
    except (TypeError, ValueError):
        return float(DEFAULT_CARE_INTERVAL_HOURS)
    return hours if hours > 0 else float(DEFAULT_CARE_INTERVAL_HOURS)


def stage_thresholds(species: GardenSpecies) -> list[tuple[int, int]]:
    """(stage_index, moment_threshold) pairs, lowest stage first."""
    rows = [
        (int(stage.stage_index), int(stage.moment_threshold))
        for stage in (species.growth_stages or [])
    ]
    if not rows:
        return [(index + 1, threshold) for index, threshold in enumerate(GROWTH_THRESHOLDS)]
    return sorted(rows)


def stage_index_for_moments(species: GardenSpecies, moments: int) -> int:
    """1-based stage reached with ``moments`` accumulated; never below 1."""
    reached = 1
    for index, threshold in stage_thresholds(species):
        if moments >= threshold:
            reached = max(reached, index)
    return reached


def final_stage_index(species: GardenSpecies) -> int:
    return max(index for index, _ in stage_thresholds(species))


def species_level(species: GardenSpecies, moments: int) -> int:
    """The species' own level, derived from the form it has grown into."""
    return species_level_for_stage(stage_index_for_moments(species, moments))


def care_state(
    species: GardenSpecies,
    progress: GardenSpeciesProgress,
    now: datetime,
) -> tuple[float, bool]:
    """Return (multiplier, paused) for growth based on the last care action."""
    interval = care_interval_hours(species)
    elapsed = _hours_since(now, progress.last_care_at)
    if elapsed is None:
        return 1.0, False
    if elapsed > interval * NEGLECT_FACTOR:
        return 0.0, True
    if elapsed <= interval:
        return CARE_BOOST, False
    return 1.0, False


def grow_species(
    species: GardenSpecies,
    progress: GardenSpeciesProgress,
    moments: int,
    now: Optional[datetime] = None,
) -> tuple[int, int, bool, bool]:
    """Grow one owned species by ``moments``.

    Returns (growth added, stage reached, stage advanced, became elder).
    Elders stop accumulating Moments; they are permanent trophies.
    """
    moment = now or utcnow()
    current = stage_index_for_moments(species, progress.growth_moments or 0)
    if current >= final_stage_index(species):
        return 0, current, False, False

    multiplier, paused = care_state(species, progress, moment)
    if paused or multiplier <= 0:
        return 0, current, False, False

    gained = moments * 3 // 2 if multiplier == CARE_BOOST else moments
    if gained <= 0:
        return 0, current, False, False

    progress.growth_moments = (progress.growth_moments or 0) + gained
    progress.last_grown_at = moment
    stage = stage_index_for_moments(species, progress.growth_moments)
    became_elder = stage >= final_stage_index(species)
    return gained, stage, stage > current, became_elder


# Catalog seeding


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _position3(values: Any) -> list[float]:
    """Normalise a catalog position (2D or 3D) to an [x, y, z] triple."""
    numbers = [float(value) for value in (values or [])][:3]
    if len(numbers) == 2:
        return [numbers[0], 0.0, numbers[1]]
    while len(numbers) < 3:
        numbers.append(0.0)
    return numbers


async def seed_catalog(session: AsyncSession) -> None:
    """Upsert the static world catalog. Immutable at runtime, safe on every boot."""
    catalog = load_catalog()

    zones = catalog.get("zones", [])
    existing_biomes = {
        row.biome_key: row for row in (await session.scalars(select(GardenBiome))).all()
    }
    for order, zone in enumerate(zones):
        row = existing_biomes.get(zone["id"])
        if row is None:
            row = GardenBiome(biome_key=zone["id"])
            session.add(row)
        row.display_name = zone["name"]
        row.tagline = zone.get("tagline")
        row.description = zone.get("description")
        row.is_secret = zone["id"] == "secret"
        row.sort_order = order
        row.center_position = _position3(zone.get("position"))
        row.camera_focus = _position3(zone.get("focus") or zone.get("position"))
        row.unlock_moment_threshold = None

    existing_species = {
        row.asset_id: row for row in (await session.scalars(select(GardenSpecies))).all()
    }
    seeded_species: list[dict[str, Any]] = []
    for order, entry in enumerate(catalog.get("species", [])):
        if entry.get("category") not in VALID_CATEGORIES or entry.get("rarity") not in VALID_RARITIES:
            # Characters and other non-playable entries are seeded separately.
            continue
        seeded_species.append(entry)
        row = existing_species.get(entry["asset_id"])
        if row is None:
            row = GardenSpecies(asset_id=entry["asset_id"])
            session.add(row)
            # Visibility is operator-controlled: the admin dashboard can hide a
            # species, and a reboot must not switch it back on.
            row.is_enabled = True
        x, y, z = _position3(entry.get("position"))
        row.display_name = entry["name"]
        row.category = entry["category"]
        row.rarity = entry["rarity"]
        row.is_secret = entry["rarity"] == "secret"
        row.is_starter = entry["asset_id"] in STARTER_SPECIES
        economy = RARITY_ECONOMY[entry["rarity"]]
        row.unlock_level = int(entry.get("unlock_level", economy["unlock_level"]))
        row.cost_moments = int(entry.get("cost_moments", economy["cost_moments"]))
        row.cost_points = int(entry.get("cost_points", economy["cost_points"]))
        row.sell_value = int(entry.get("sell_value", economy["sell_value"]))
        row.short_description = entry.get("short_description")
        row.lore = entry.get("lore")
        row.story_chapter = entry.get("story_chapter")
        row.model_path = entry["model_path"]
        row.default_world_x = x
        row.default_world_y = y
        row.default_world_z = z
        row.voxel_count = entry.get("voxel_count")
        row.metadata_json = {
            "zone_id": entry.get("zone_id"),
            "icon": entry.get("icon"),
            "care_interval_hours": DEFAULT_CARE_INTERVAL_HOURS,
        }
        row.sort_order = order
    await session.flush()

    existing_stages = {
        row.asset_id: row for row in (await session.scalars(select(GardenGrowthStage))).all()
    }
    for entry in seeded_species:
        for stage in entry.get("stages", []):
            row = existing_stages.get(stage["asset_id"])
            if row is None:
                row = GardenGrowthStage(asset_id=stage["asset_id"])
                session.add(row)
            row.species_asset_id = entry["asset_id"]
            row.stage_index = stage["stage_index"]
            row.stage_key = stage["asset_id"]
            row.display_name = stage["name"]
            row.moment_threshold = stage["moment_threshold"]
            row.model_path = stage["model_path"]
            row.short_description = stage.get("short_description")
            row.lore = stage.get("lore")
            row.voxel_count = stage.get("voxel_count")
            row.vertex_count = stage.get("vertex_count")
            row.face_count = stage.get("face_count")
            row.dimensions = stage.get("dimensions") or []
            row.secret_design = bool(stage.get("secret_design"))
            row.metadata_json = {}

    known_species = {entry["asset_id"] for entry in seeded_species}
    existing_links = {
        (link.biome_key, link.species_asset_id): link
        for link in (await session.scalars(select(GardenSpeciesBiome))).all()
    }
    for zone in zones:
        for order, asset_id in enumerate(zone.get("species", [])):
            if asset_id not in known_species:
                continue
            row = existing_links.get((zone["id"], asset_id))
            if row is None:
                row = GardenSpeciesBiome(biome_key=zone["id"], species_asset_id=asset_id)
                session.add(row)
                existing_links[(zone["id"], asset_id)] = row
            row.is_primary = False
            row.sort_order = order
    # Primary biome: the species' declared zone, else the first zone listing it.
    first_zone: dict[str, str] = {}
    for zone in zones:
        for asset_id in zone.get("species", []):
            first_zone.setdefault(asset_id, zone["id"])
    primary_zone = {
        entry["asset_id"]: entry.get("zone_id") or first_zone.get(entry["asset_id"])
        for entry in seeded_species
    }
    for (biome_key, asset_id), link in existing_links.items():
        if asset_id in known_species:
            link.is_primary = biome_key == primary_zone.get(asset_id)

    existing_characters = {
        row.character_id: row for row in (await session.scalars(select(GardenCharacter))).all()
    }
    biome_keys = {zone["id"] for zone in zones}
    for entry in catalog.get("species", []):
        if entry.get("category") != "character":
            continue
        row = existing_characters.get(entry["asset_id"])
        if row is None:
            row = GardenCharacter(character_id=entry["asset_id"])
            session.add(row)
        zone_id = entry.get("zone_id")
        row.display_name = entry["name"]
        row.character_role = "character"
        row.short_description = entry.get("short_description")
        row.lore = entry.get("lore")
        row.visual_interpretation = entry.get("visual_interpretation")
        row.model_path = entry["model_path"]
        row.default_biome_key = zone_id if zone_id in biome_keys else None
        row.default_world_position = _position3(entry.get("position"))
        row.is_active = True
        row.metadata_json = {"icon": entry.get("icon"), "story_chapter": entry.get("story_chapter")}

    # The Chronicle is assembled from the catalog's story chapters: one chapter
    # per distinct chapter title, ordered by first appearance.
    chapters: dict[str, list[dict[str, Any]]] = {}
    for entry in seeded_species:
        title = entry.get("story_chapter")
        if title:
            chapters.setdefault(title, []).append(entry)
    existing_chapters = {
        row.chapter_key: row
        for row in (await session.scalars(select(GardenChronicleChapter))).all()
    }
    for order, (title, entries) in enumerate(chapters.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or f"chapter-{order + 1}"
        key = f"chapter.{slug}"[:60]
        row = existing_chapters.get(key)
        if row is None:
            row = GardenChronicleChapter(chapter_key=key)
            session.add(row)
        first = entries[0]
        row.chapter_number = order + 1
        row.title = title[:160]
        row.tag = first.get("zone_id")
        row.body = first.get("lore") or first.get("short_description") or title

    await session.commit()


# Profiles


async def get_or_create_profile(session: AsyncSession, user) -> GardenUserProfile:
    """One profile per player, started with the Oak and Cat."""
    profile = await session.get(GardenUserProfile, user.user_id)
    if profile is not None:
        return profile

    profile = GardenUserProfile(user_id=user.user_id, current_biome_key=STARTER_BIOME)
    # A new gardener starts with a full can and a full bowl.
    profile.water = WATER_CAP
    profile.food = FOOD_CAP
    profile.water_regen_at = utcnow()
    profile.food_regen_at = utcnow()
    session.add(profile)
    await session.flush()

    for asset_id in STARTER_SPECIES:
        species = await session.get(GardenSpecies, asset_id)
        if species is not None:
            await grant_species(session, user.user_id, species, "starter", {"source": "profile_creation"})
    return profile


async def grant_species(
    session: AsyncSession,
    user_id: int,
    species: GardenSpecies,
    acquisition_type: str,
    data: Optional[dict[str, Any]] = None,
) -> GardenUserSpecies:
    """Add a species to a collection unless it is already owned."""
    owned = await session.scalar(
        select(GardenUserSpecies).where(
            GardenUserSpecies.user_id == user_id,
            GardenUserSpecies.species_asset_id == species.asset_id,
        )
    )
    if owned is not None:
        return owned

    owned = GardenUserSpecies(
        user_id=user_id,
        species_asset_id=species.asset_id,
        acquisition_type=acquisition_type,
        acquisition_data=data or {},
    )
    session.add(owned)
    session.add(
        GardenSpeciesProgress(
            user_id=user_id,
            species_asset_id=species.asset_id,
            growth_moments=0,
        )
    )
    return owned


async def moment_balance(session: AsyncSession, user_id: int) -> int:
    """Spendable Moments: the signed ledger sum for one player."""
    total = await session.scalar(
        select(func.coalesce(func.sum(GardenMomentTransaction.amount), 0)).where(
            GardenMomentTransaction.user_id == user_id
        )
    )
    return int(total or 0)


# Moment pipeline


async def _credit_moments(
    session: AsyncSession,
    profile: GardenUserProfile,
    *,
    amount: int,
    source_type: str,
    now: datetime,
    note: Optional[str] = None,
    todo_id: Optional[int] = None,
    idempotency_key: Optional[str] = None,
) -> tuple[int, Optional[GardenMomentTransaction], bool]:
    """Apply the daily cap and write the ledger row.

    Returns (granted, transaction, duplicate). ``duplicate`` is True when the
    idempotency key was already used, which makes offline replays safe.
    """
    key = idempotency_key or f"{source_type}:{uuid.uuid4().hex}"
    if idempotency_key is not None:
        existing = await session.scalar(
            select(GardenMomentTransaction).where(
                GardenMomentTransaction.idempotency_key == key
            )
        )
        if existing is not None:
            return 0, existing, True

    refresh_daily_counters(profile, now)
    granted = min(max(int(amount), 0), moments_available(profile))
    if granted <= 0:
        return 0, None, False

    profile.moments_today = (profile.moments_today or 0) + granted
    profile.moments_total = (profile.moments_total or 0) + granted
    transaction = GardenMomentTransaction(
        user_id=profile.user_id,
        todo_id=todo_id,
        amount=granted,
        source_type=source_type,
        idempotency_key=key,
        description=note,
        metadata_json={},
    )
    session.add(transaction)
    await session.flush()
    return granted, transaction, False


async def _grow_collection(
    session: AsyncSession,
    profile: GardenUserProfile,
    moments: int,
    now: datetime,
    transaction: Optional[GardenMomentTransaction],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Grow every owned species and record growth contributions."""
    owned = (
        await session.scalars(
            select(GardenUserSpecies)
            .options(
                selectinload(GardenUserSpecies.species).selectinload(GardenSpecies.growth_stages),
                selectinload(GardenUserSpecies.progress),
            )
            .where(GardenUserSpecies.user_id == profile.user_id)
        )
    ).all()

    grown: list[dict[str, Any]] = []
    elders: list[dict[str, Any]] = []
    for row in owned:
        species = row.species
        if species is None or not species.is_enabled:
            continue
        progress = row.progress
        if progress is None:
            progress = GardenSpeciesProgress(
                user_id=profile.user_id,
                species_asset_id=row.species_asset_id,
                growth_moments=0,
            )
            session.add(progress)
            row.progress = progress

        gained, stage, advanced, elder = grow_species(species, progress, moments, now)
        if gained <= 0:
            continue
        if transaction is not None:
            session.add(
                GardenGrowthContribution(
                    moment_transaction_id=transaction.moment_transaction_id,
                    species_asset_id=row.species_asset_id,
                    user_id=profile.user_id,
                    amount=gained,
                )
            )
        entry = {
            "species_asset_id": row.species_asset_id,
            "display_name": species.display_name,
            "growth_moments": progress.growth_moments,
            "stage_index": stage,
            "stage_display_name": None,
            "advanced": advanced,
            "elder": elder,
        }
        stage_row = next(
            (item for item in species.growth_stages if item.stage_index == stage),
            None,
        )
        if stage_row is not None:
            entry["stage_display_name"] = stage_row.display_name
        grown.append(entry)
        if elder:
            elders.append(entry)
    return grown, elders


async def _roll_secret(
    session: AsyncSession,
    profile: GardenUserProfile,
    attempts: int,
    now: datetime,
) -> Optional[GardenSpecies]:
    """Roll for a Secret Relic once per generated Moment (architecture 06)."""
    if attempts <= 0 or level_for_exp(profile.exp or 0) < SECRET_LEVEL:
        return None

    owned_ids = set(
        (
            await session.scalars(
                select(GardenUserSpecies.species_asset_id).where(
                    GardenUserSpecies.user_id == profile.user_id
                )
            )
        ).all()
    )
    pool = [
        species
        for species in (
            await session.scalars(
                select(GardenSpecies).where(
                    GardenSpecies.rarity == "secret",
                    GardenSpecies.is_enabled.is_(True),
                )
            )
        ).all()
        if species.asset_id not in owned_ids
    ]
    if not pool:
        return None

    for _ in range(attempts):
        profile.secret_pity = (profile.secret_pity or 0) + 1
        if profile.secret_pity >= SECRET_PITY or random.random() < SECRET_RATE:
            chosen = random.choice(pool)
            await grant_species(
                session,
                profile.user_id,
                chosen,
                "discovery",
                {"source": "secret_roll", "rolled_at": now.isoformat()},
            )
            profile.secret_pity = 0
            return chosen
    return None


async def _effects_of_moments(
    session: AsyncSession,
    profile: GardenUserProfile,
    moments: int,
    now: datetime,
    transaction: Optional[GardenMomentTransaction],
) -> dict[str, Any]:
    """EXP, growth, Elder bonuses and Secret discovery for generated Moments."""
    levels, points = apply_exp(profile, moments * EXP_PER_MOMENT)
    grown, elders = await _grow_collection(session, profile, moments, now, transaction)
    if elders:
        gained_levels, gained_points = apply_exp(profile, ELDER_EXP * len(elders))
        levels += gained_levels
        points += gained_points
    secret = await _roll_secret(session, profile, moments, now)
    if secret is not None:
        gained_levels, gained_points = apply_exp(profile, SECRET_EXP)
        levels += gained_levels
        points += gained_points
    return {
        "levels": levels,
        "points": points,
        "grown": grown,
        "elder": elders,
        "secret_asset_id": secret.asset_id if secret is not None else None,
        "secret_display_name": secret.display_name if secret is not None else None,
    }


async def award_moments(
    session: AsyncSession,
    profile: GardenUserProfile,
    *,
    amount: int,
    source_type: str,
    note: Optional[str] = None,
    todo_id: Optional[int] = None,
    idempotency_key: Optional[str] = None,
    bonus_exp: int = 0,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Grant Moments from a server-known source and run the full pipeline.

    The caller owns the transaction: commit after this returns.
    """
    moment = now or utcnow()
    granted, transaction, duplicate = await _credit_moments(
        session,
        profile,
        amount=amount,
        source_type=source_type,
        now=moment,
        note=note,
        todo_id=todo_id,
        idempotency_key=idempotency_key,
    )
    result: dict[str, Any] = {
        "applied": granted,
        "duplicate": duplicate,
        "capped": not duplicate and granted < max(amount, 0),
        "levels": 0,
        "points": 0,
        "grown": [],
        "elder": [],
        "secret_asset_id": None,
        "secret_display_name": None,
    }
    if duplicate or granted <= 0:
        return result

    if bonus_exp > 0:
        levels, points = apply_exp(profile, bonus_exp)
        result["levels"] += levels
        result["points"] += points

    effects = await _effects_of_moments(session, profile, granted, moment, transaction)
    for key, value in effects.items():
        if key in {"levels", "points"}:
            result[key] += value
        else:
            result[key] = value
    return result


async def give_care(
    session: AsyncSession,
    profile: GardenUserProfile,
    owned: GardenUserSpecies,
    *,
    supply: str = "water",
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Water/feed one owned species: consumes a supply, 1.5x growth.

    Care EXP scales with the species' own level (2 per species level).
    """
    moment = now or utcnow()
    refresh_daily_counters(profile, moment)
    refresh_supplies(profile, moment)
    if supply not in SUPPLY_RULES:
        return {
            "applied": False,
            "capped": False,
            "no_supply": True,
            "supply": supply,
            "exp": 0,
            "species_level": 0,
            "levels": 0,
            "points": 0,
        }
    if (getattr(profile, supply) or 0) <= 0:
        return {
            "applied": False,
            "capped": False,
            "no_supply": True,
            "supply": supply,
            "care_today": profile.care_today or 0,
            "exp": 0,
            "species_level": 0,
            "levels": 0,
            "points": 0,
        }

    progress = owned.progress
    if progress is None:
        progress = GardenSpeciesProgress(
            user_id=profile.user_id,
            species_asset_id=owned.species_asset_id,
            growth_moments=0,
        )
        session.add(progress)
        owned.progress = progress
    progress.last_care_at = moment

    profile.care_today = (profile.care_today or 0) + 1
    setattr(profile, supply, (getattr(profile, supply) or 0) - 1)
    species_grade = species_level(owned.species, progress.growth_moments or 0)
    exp = care_exp(species_grade)
    levels, points = apply_exp(profile, exp)
    return {
        "applied": True,
        "capped": False,
        "no_supply": False,
        "supply": supply,
        "supplies": supply_state(profile),
        "care_today": profile.care_today,
        "species_level": species_grade,
        "exp": exp,
        "levels": levels,
        "points": points,
    }


async def claim_daily_streak(
    session: AsyncSession,
    profile: GardenUserProfile,
    *,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Claim the day's streak reward (architecture 07 streak table)."""
    moment = now or utcnow()
    today = moment.date()
    if profile.streak_last_date == today:
        return {
            "claimed": False,
            "already_claimed": True,
            "streak_days": profile.streak_days or 0,
            "applied": 0,
            "levels": 0,
            "points": 0,
            "grown": [],
            "elder": [],
            "secret_asset_id": None,
            "secret_display_name": None,
        }

    yesterday = today - timedelta(days=1)
    if profile.streak_last_date == yesterday:
        profile.streak_days = (profile.streak_days or 0) + 1
    else:
        profile.streak_days = 1
    profile.streak_last_date = today

    day = streak_day_index(profile.streak_days)
    moments, points, exp = STREAK_REWARDS[day]
    granted, transaction, duplicate = await _credit_moments(
        session,
        profile,
        amount=moments,
        source_type="daily_streak",
        now=moment,
        note=f"Streak day {day}",
        idempotency_key=f"streak:{profile.user_id}:{today.isoformat()}",
    )

    levels, earned_points = apply_exp(profile, exp)
    profile.points = (profile.points or 0) + points

    grown: list[dict[str, Any]] = []
    elders: list[dict[str, Any]] = []
    secret_id = None
    secret_name = None
    if granted:
        effects = await _effects_of_moments(session, profile, granted, moment, transaction)
        levels += effects["levels"]
        earned_points += effects["points"]
        grown = effects["grown"]
        elders = effects["elder"]
        secret_id = effects["secret_asset_id"]
        secret_name = effects["secret_display_name"]

    return {
        "claimed": True,
        "already_claimed": False,
        "streak_day": day,
        "streak_days": profile.streak_days,
        "applied": granted,
        "moments_reward": moments,
        "points_reward": points,
        "exp_reward": exp,
        "levels": levels,
        "points": earned_points,
        "grown": grown,
        "elder": elders,
        "secret_asset_id": secret_id,
        "secret_display_name": secret_name,
    }


def spend_points(profile: GardenUserProfile, amount: int) -> bool:
    """Deduct Points if the balance covers it."""
    if amount <= 0:
        return True
    if (profile.points or 0) < amount:
        return False
    profile.points -= amount
    return True


async def debit_moments(
    session: AsyncSession,
    profile: GardenUserProfile,
    amount: int,
    *,
    description: Optional[str] = None,
    source_type: str = "spend",
) -> bool:
    """Deduct Moments against the ledger balance, writing a negative row."""
    if amount <= 0:
        return True
    if await moment_balance(session, profile.user_id) < amount:
        return False
    session.add(
        GardenMomentTransaction(
            user_id=profile.user_id,
            amount=-amount,
            source_type=source_type,
            idempotency_key=f"spend:{profile.user_id}:{uuid.uuid4().hex}",
            description=description,
            metadata_json={},
        )
    )
    await session.flush()
    return True


async def purchase_species(
    session: AsyncSession,
    profile: GardenUserProfile,
    species: GardenSpecies,
    *,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Buy one species with the prices stored on the catalog row."""
    moment = now or utcnow()
    refresh_daily_counters(profile, moment)
    result: dict[str, Any] = {
        "purchased": False,
        "species_asset_id": species.asset_id,
        "reason": None,
        "cost_moments": species.cost_moments or 0,
        "cost_points": species.cost_points or 0,
    }

    # Secret Relics are discovered, never bought.
    if species.rarity == "secret" or (not species.cost_moments and not species.cost_points):
        result["reason"] = "not_purchasable"
        return result

    owned = await session.scalar(
        select(GardenUserSpecies).where(
            GardenUserSpecies.user_id == profile.user_id,
            GardenUserSpecies.species_asset_id == species.asset_id,
        )
    )
    if owned is not None:
        result["reason"] = "already_owned"
        return result

    level = level_for_exp(profile.exp or 0)
    result["level"] = level
    result["unlock_level"] = species.unlock_level or 1
    if level < (species.unlock_level or 1):
        result["reason"] = "level_locked"
        return result

    owned_count = await session.scalar(
        select(func.count()).select_from(GardenUserSpecies).where(
            GardenUserSpecies.user_id == profile.user_id
        )
    )
    placed_count = await session.scalar(
        select(func.count(func.distinct(GardenWorldPlacement.species_asset_id))).where(
            GardenWorldPlacement.user_id == profile.user_id
        )
    )
    used = backpack_used(int(owned_count or 0), int(placed_count or 0))
    capacity = backpack_capacity(profile.backpack_tier)
    result["backpack_used"] = used
    result["backpack_capacity"] = capacity
    if used >= capacity:
        result["reason"] = "backpack_full"
        return result

    # Affordability is checked before anything is charged.
    if (species.cost_moments or 0) > await moment_balance(session, profile.user_id):
        result["reason"] = "insufficient_moments"
        return result
    if (species.cost_points or 0) > (profile.points or 0):
        result["reason"] = "insufficient_points"
        return result

    if species.cost_moments:
        await debit_moments(
            session, profile, species.cost_moments, description=f"Bought {species.display_name}"
        )
    if species.cost_points:
        spend_points(profile, species.cost_points)

    await grant_species(
        session,
        profile.user_id,
        species,
        "purchase",
        {"source": "purchase", "purchased_at": moment.isoformat()},
    )
    result["purchased"] = True
    result["backpack_used"] = used + 1
    return result


async def restock_supply(
    session: AsyncSession,
    profile: GardenUserProfile,
    supply: str,
    *,
    currency: str = "moments",
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Top a supply back up to its cap (3 purchases per day)."""
    moment = now or utcnow()
    refresh_daily_counters(profile, moment)
    refresh_supplies(profile, moment)
    rules = SUPPLY_RULES.get(supply)
    if rules is None:
        return {"restocked": False, "reason": "unknown_supply", "supply": supply}

    purchases = getattr(profile, "supply_purchases_today", 0) or 0
    result: dict[str, Any] = {
        "restocked": False,
        "supply": supply,
        "reason": None,
        "purchases_today": purchases,
        "daily_cap": SUPPLY_PURCHASE_DAILY_CAP,
        "currency": currency,
    }
    if purchases >= SUPPLY_PURCHASE_DAILY_CAP:
        result["reason"] = "daily_cap"
        return result
    if (getattr(profile, supply) or 0) >= rules["cap"]:
        result["reason"] = "full"
        return result

    if currency == "points":
        cost = rules["cost_points"]
        if not spend_points(profile, cost):
            result["reason"] = "insufficient_points"
            return result
    elif currency == "moments":
        cost = rules["cost_moments"]
        if await moment_balance(session, profile.user_id) < cost:
            result["reason"] = "insufficient_moments"
            return result
        await debit_moments(session, profile, cost, description=f"Restocked {supply}")
    else:
        result["reason"] = "unknown_currency"
        return result

    setattr(profile, supply, rules["cap"])
    profile.supply_purchases_today = purchases + 1
    result.update(
        {
            "restocked": True,
            "cost": cost,
            "purchases_today": profile.supply_purchases_today,
            "supplies": supply_state(profile),
        }
    )
    return result


def upgrade_backpack(profile: GardenUserProfile) -> dict[str, Any]:
    """Spend 50 Points to add a backpack tier (max 4)."""
    tier = getattr(profile, "backpack_tier", 1) or 1
    result: dict[str, Any] = {
        "upgraded": False,
        "tier": tier,
        "reason": None,
        "cost_points": BACKPACK_UPGRADE_POINTS,
    }
    if tier >= BACKPACK_MAX_TIER:
        result["reason"] = "max_tier"
        return result
    if not spend_points(profile, BACKPACK_UPGRADE_POINTS):
        result["reason"] = "insufficient_points"
        return result
    profile.backpack_tier = tier + 1
    result.update(
        {
            "upgraded": True,
            "tier": profile.backpack_tier,
            "capacity": backpack_capacity(profile.backpack_tier),
        }
    )
    return result


async def sell_species(
    session: AsyncSession,
    profile: GardenUserProfile,
    owned: GardenUserSpecies,
    *,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Sell one owned species for Moments (15 per day, Secrets never)."""
    moment = now or utcnow()
    refresh_daily_counters(profile, moment)
    species = owned.species
    if species is None:
        return {"sold": False, "reason": "unknown_species"}
    if species.rarity == "secret":
        return {"sold": False, "reason": "secret_cannot_be_sold", "species_asset_id": species.asset_id}

    sales = getattr(profile, "sales_today", 0) or 0
    if sales >= SPECIES_SALE_DAILY_CAP:
        return {
            "sold": False,
            "reason": "daily_cap",
            "sales_today": sales,
            "daily_cap": SPECIES_SALE_DAILY_CAP,
        }
    value = int(species.sell_value or 0)
    if value <= 0:
        return {"sold": False, "reason": "no_sell_value", "species_asset_id": species.asset_id}

    session.add(
        GardenMomentTransaction(
            user_id=profile.user_id,
            amount=value,
            source_type="bonus",
            idempotency_key=f"sale:{profile.user_id}:{uuid.uuid4().hex}",
            description=f"Sold {species.display_name}",
            metadata_json={"species_asset_id": species.asset_id},
        )
    )
    await session.flush()
    profile.sales_today = sales + 1
    await session.delete(owned)
    return {
        "sold": True,
        "species_asset_id": species.asset_id,
        "moments": value,
        "sales_today": profile.sales_today,
        "daily_cap": SPECIES_SALE_DAILY_CAP,
    }


async def award_task_moment(
    user_id: int,
    note: Optional[str] = None,
    *,
    todo_id: Optional[int] = None,
    project_bonus: bool = False,
) -> None:
    """Best-effort Moment award for a finished todo; never blocks the todo path.

    ``todo_id`` doubles as the idempotency key, so replayed offline completions
    cannot mint twice.
    """
    try:
        async with async_session() as session:
            profile = await session.get(GardenUserProfile, user_id)
            if profile is None:
                from ..models.user import User

                user = await session.get(User, user_id)
                if user is None:
                    return
                profile = await get_or_create_profile(session, user)
            await award_moments(
                session,
                profile,
                amount=1,
                source_type="todo_completion",
                note=note,
                todo_id=todo_id,
                idempotency_key=f"todo:{todo_id}:completion" if todo_id is not None else None,
                bonus_exp=PROJECT_BONUS_EXP if project_bonus else 0,
            )
            await session.commit()
    except Exception:  # pragma: no cover - Garden must never break todos
        logger.exception("Could not award a Moment for todo")


__all__ = [
    "MAX_LEVEL",
    "MOMENT_DAILY_CAP",
    "SECRET_LEVEL",
    "SECRET_RATE",
    "SECRET_PITY",
    "GROWTH_THRESHOLDS",
    "STREAK_REWARDS",
    "STARTER_SPECIES",
    "exp_required",
    "level_for_exp",
    "SPECIES_LEVELS_PER_STAGE",
    "species_level_for_stage",
    "species_level",
    "title_for_level",
    "apply_exp",
    "streak_day_index",
    "streak_reward",
    "refresh_daily_counters",
    "moments_available",
    "progression_dict",
    "care_interval_hours",
    "stage_thresholds",
    "stage_index_for_moments",
    "care_state",
    "grow_species",
    "load_catalog",
    "seed_catalog",
    "get_or_create_profile",
    "grant_species",
    "moment_balance",
    "award_moments",
    "backpack_capacity",
    "refresh_supplies",
    "supply_state",
    "spend_points",
    "debit_moments",
    "purchase_species",
    "restock_supply",
    "upgrade_backpack",
    "sell_species",
    "give_care",
    "claim_daily_streak",
    "award_task_moment",
]
