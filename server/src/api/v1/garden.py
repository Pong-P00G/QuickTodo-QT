"""Garden meta-layer endpoints.

The client names a species or a supply; prices, caps and stage changes are
decided in ``src.core.garden``. Every route here is auth-scoped to the caller.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.database import get_db, utcnow
from ...core.garden import (
    SPECIES_LEVELS_PER_STAGE,
    claim_daily_streak,
    daily_shop_selection,
    give_care,
    get_or_create_profile,
    level_for_exp,
    moment_balance,
    progression_dict,
    purchase_species,
    refresh_daily_counters,
    refresh_supplies,
    restock_supply,
    sell_species,
    species_level,
    upgrade_backpack,
)
from ...models import User
from ...models.garden import (
    GardenBiome,
    GardenCharacter,
    GardenChronicleChapter,
    GardenMomentTransaction,
    GardenSpecies,
    GardenSpeciesBiome,
    GardenUserChronicleProgress,
    GardenUserEquipment,
    GardenUserProfile,
    GardenUserSpecies,
    GardenWorldPlacement,
)
from ...schemas import (
    GardenBiomeRead,
    GardenCareRequest,
    GardenCharacterRead,
    GardenEquipmentUpdate,
    GardenMomentTransactionRead,
    GardenSpeciesPurchase,
    GardenSpeciesRead,
    GardenStoryChapterRead,
    GardenStoryRead,
    GardenSupplyRestock,
    GardenUserProfileRead,
    GardenUserProfileUpdate,
    GardenUserSpeciesRead,
)
from .deps import get_current_user

router = APIRouter(prefix="/garden", tags=["garden"])


async def load_profile(session: AsyncSession, user: User) -> GardenUserProfile:
    """Every garden route lazily creates the caller's profile."""
    return await get_or_create_profile(session, user)


async def get_owned_species(
    asset_id: str,
    user: User,
    session: AsyncSession,
) -> GardenUserSpecies:
    owned = await session.scalar(
        select(GardenUserSpecies)
        .options(
            selectinload(GardenUserSpecies.species).selectinload(GardenSpecies.growth_stages),
            selectinload(GardenUserSpecies.progress),
            selectinload(GardenUserSpecies.equipment),
            selectinload(GardenUserSpecies.placements),
        )
        .where(
            GardenUserSpecies.user_id == user.user_id,
            GardenUserSpecies.species_asset_id == asset_id,
        )
    )
    if owned is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Species not owned")
    return owned


def _profile_payload(profile: GardenUserProfile) -> dict:
    return GardenUserProfileRead.model_validate(profile).model_dump(mode="json")


def _species_level_of(row) -> int:
    """A species gains 5 levels per growth stage; unknown species start at 5."""
    if row.species is None:
        return SPECIES_LEVELS_PER_STAGE
    moments = row.progress.growth_moments if row.progress else 0
    return species_level(row.species, moments or 0)


# --- state ------------------------------------------------------------------


@router.get("/state")
async def read_state(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Progression, supplies, backpack and collection for one player."""
    profile = await load_profile(session, user)
    now = utcnow()
    refresh_daily_counters(profile, now)
    refresh_supplies(profile, now)

    owned = list(
        (
            await session.scalars(
                select(GardenUserSpecies)
                .options(
                    selectinload(GardenUserSpecies.progress),
                    selectinload(GardenUserSpecies.species).selectinload(
                        GardenSpecies.growth_stages
                    ),
                )
                .where(GardenUserSpecies.user_id == user.user_id)
                .order_by(GardenUserSpecies.acquired_at)
            )
        ).all()
    )
    equipment = list(
        (
            await session.scalars(
                select(GardenUserEquipment).where(GardenUserEquipment.user_id == user.user_id)
            )
        ).all()
    )
    equipped = {"tree": None, "pet": None}
    for row in equipment:
        equipped[row.slot_type] = row.species_asset_id

    balance = await moment_balance(session, user.user_id)
    await session.commit()

    return {
        "profile": _profile_payload(profile),
        "progression": progression_dict(profile, now),
        "equipment": equipped,
        "moments_balance": balance,
        "owned_species": [
            {
                **GardenUserSpeciesRead.model_validate(row).model_dump(mode="json"),
                "species_level": _species_level_of(row),
            }
            for row in owned
        ],
    }


@router.patch("/state")
async def update_state(
    payload: GardenUserProfileUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Settings and the current biome. Progression is server-owned."""
    profile = await load_profile(session, user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await session.flush()
    await session.commit()
    return {"profile": _profile_payload(profile), "progression": progression_dict(profile)}


# --- catalog ----------------------------------------------------------------


@router.get("/species")
async def list_species(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """The catalog with per-player unlock and ownership flags."""
    profile = await load_profile(session, user)
    level = level_for_exp(profile.exp or 0)

    rows = list(
        (
            await session.scalars(
                select(GardenSpecies)
                .options(
                    selectinload(GardenSpecies.growth_stages),
                    selectinload(GardenSpecies.biome_links),
                )
                .where(GardenSpecies.is_enabled.is_(True))
                .order_by(GardenSpecies.sort_order)
            )
        ).all()
    )
    owned = set(
        (
            await session.scalars(
                select(GardenUserSpecies.species_asset_id).where(
                    GardenUserSpecies.user_id == user.user_id
                )
            )
        ).all()
    )

    return [
        {
            **GardenSpeciesRead.model_validate(row).model_dump(mode="json"),
            "unlocked": level >= (row.unlock_level or 1),
            "owned": row.asset_id in owned,
        }
        for row in rows
    ]


# --- shop, world, story -----------------------------------------------------


@router.get("/shop")
async def list_shop(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Today's shop: 10 species from the catalog, rotating at midnight UTC.

    Prices and the daily selection are server-owned; Secrets never appear.
    """
    profile = await load_profile(session, user)
    level = level_for_exp(profile.exp or 0)
    rows = list(
        (
            await session.scalars(
                select(GardenSpecies)
                .where(
                    GardenSpecies.is_enabled.is_(True),
                    GardenSpecies.rarity != "secret",
                )
                .order_by(GardenSpecies.unlock_level, GardenSpecies.sort_order)
            )
        ).all()
    )
    rows = daily_shop_selection(rows, utcnow().date())
    rows.sort(key=lambda row: (row.unlock_level or 1, row.sort_order or 0))
    return [
        {
            "item_key": f"seed.{row.asset_id.split('.', 1)[-1]}",
            "species_asset_id": row.asset_id,
            "name": row.display_name,
            "description": row.short_description,
            "kind": row.category,
            "rarity": row.rarity,
            "price_moments": row.cost_moments,
            "price_points": row.cost_points,
            "unlock_level": row.unlock_level,
            "unlocked": level >= (row.unlock_level or 1),
        }
        for row in rows
    ]


@router.get("/world")
async def read_world(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Biomes with their species, characters and the caller's placements."""
    profile = await load_profile(session, user)
    biomes = list(
        (await session.scalars(select(GardenBiome).order_by(GardenBiome.sort_order))).all()
    )
    links = list((await session.scalars(select(GardenSpeciesBiome))).all())
    species = list(
        (
            await session.scalars(
                select(GardenSpecies).options(
                    selectinload(GardenSpecies.growth_stages),
                    selectinload(GardenSpecies.biome_links),
                )
            )
        ).all()
    )
    characters = list(
        (
            await session.scalars(
                select(GardenCharacter).where(GardenCharacter.is_active.is_(True))
            )
        ).all()
    )
    placements = list(
        (
            await session.scalars(
                select(GardenWorldPlacement).where(
                    GardenWorldPlacement.user_id == user.user_id
                )
            )
        ).all()
    )

    species_by_id = {row.asset_id: row for row in species}
    links_by_biome: dict[str, list[str]] = {}
    for link in links:
        links_by_biome.setdefault(link.biome_key, []).append(link.species_asset_id)

    return {
        "current_biome_key": profile.current_biome_key,
        "biomes": [
            {
                "biome": GardenBiomeRead.model_validate(biome).model_dump(mode="json"),
                "species": [
                    GardenSpeciesRead.model_validate(species_by_id[asset_id]).model_dump(mode="json")
                    for asset_id in links_by_biome.get(biome.biome_key, [])
                    if asset_id in species_by_id
                ],
                "characters": [
                    GardenCharacterRead.model_validate(character).model_dump(mode="json")
                    for character in characters
                    if character.default_biome_key in (None, biome.biome_key)
                ],
                "placements": [
                    {
                        "placement_id": row.placement_id,
                        "species_asset_id": row.species_asset_id,
                        "placement_slot": row.placement_slot,
                        "position_x": float(row.position_x),
                        "position_y": float(row.position_y),
                        "position_z": float(row.position_z),
                        "rotation_y": float(row.rotation_y),
                        "scale": float(row.scale),
                        "sort_order": row.sort_order,
                    }
                    for row in placements
                    if row.biome_key == biome.biome_key
                ],
            }
            for biome in biomes
        ],
    }


@router.get("/story", response_model=GardenStoryRead)
async def read_story(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """The Chronicle: seeded chapters, the species and biomes in each, and read progress."""
    chapters = list(
        (
            await session.scalars(
                select(GardenChronicleChapter).order_by(GardenChronicleChapter.chapter_number)
            )
        ).all()
    )
    species = list(
        (
            await session.scalars(
                select(GardenSpecies).options(
                    selectinload(GardenSpecies.growth_stages),
                    selectinload(GardenSpecies.biome_links),
                )
            )
        ).all()
    )
    owned = set(
        (
            await session.scalars(
                select(GardenUserSpecies.species_asset_id).where(
                    GardenUserSpecies.user_id == user.user_id
                )
            )
        ).all()
    )
    progress = {
        row.chapter_key: row
        for row in (
            await session.scalars(
                select(GardenUserChronicleProgress).where(
                    GardenUserChronicleProgress.user_id == user.user_id
                )
            )
        ).all()
    }

    # Map each chapter title to its species rows.
    by_chapter: dict[str, list[GardenSpecies]] = {}
    for row in species:
        if row.story_chapter:
            by_chapter.setdefault(row.story_chapter, []).append(row)

    # Map each biome key to its rows so we can surface a chapter's biomes.
    biome_lookup: dict[str, GardenBiome] = {
        row.biome_key: row for row in (await session.scalars(select(GardenBiome))).all()
    }

    payload = []
    for chapter in chapters:
        members = by_chapter.get(chapter.title, [])
        seen = progress.get(chapter.chapter_key)

        # A chapter is unlocked when the user owns at least one of its species.
        unlocked = any(member.asset_id in owned for member in members)

        # Collect the distinct biomes represented by this chapter's species,
        # keeping seed order.
        seen_biomes: list[str] = []
        biomes: list[GardenBiomeRead] = []
        for member in members:
            for link in member.biome_links:
                if link.biome_key not in seen_biomes and link.biome_key in biome_lookup:
                    seen_biomes.append(link.biome_key)
                    biomes.append(
                        GardenBiomeRead.model_validate(biome_lookup[link.biome_key]).model_dump(
                            mode="json"
                        )
                    )

        payload.append(
            GardenStoryChapterRead(
                chapter_key=chapter.chapter_key,
                chapter_number=chapter.chapter_number,
                title=chapter.title,
                tag=chapter.tag,
                body=chapter.body,
                unlocked=unlocked,
                read=bool(seen and seen.completed_at),
                species=[
                    GardenSpeciesRead.model_validate(member).model_dump(mode="json")
                    for member in members
                ]
                if unlocked
                else [],
                biomes=biomes,
            )
        )
    return GardenStoryRead(chapters=payload)


# --- collection -------------------------------------------------------------


@router.post("/items", status_code=status.HTTP_201_CREATED)
async def buy_species(
    payload: GardenSpeciesPurchase,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    species = await session.scalar(
        select(GardenSpecies).where(GardenSpecies.asset_id == payload.species_asset_id)
    )
    if species is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown species")

    # Only today's featured shelf is for sale; the selection is server-owned.
    shelf = list(
        (
            await session.scalars(
                select(GardenSpecies).where(
                    GardenSpecies.is_enabled.is_(True),
                    GardenSpecies.rarity != "secret",
                )
            )
        ).all()
    )
    if species.asset_id not in {
        row.asset_id for row in daily_shop_selection(shelf, utcnow().date())
    }:
        raise HTTPException(status.HTTP_409_CONFLICT, "Not in today's shop")

    profile = await load_profile(session, user)
    result = await purchase_species(session, profile, species)
    if not result["purchased"]:
        raise purchase_error(result)
    await session.commit()
    return result


def purchase_error(result: dict) -> HTTPException:
    reason = result.get("reason")
    if reason == "already_owned":
        return HTTPException(status.HTTP_409_CONFLICT, "Species already owned")
    if reason == "level_locked":
        return HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Level {result.get('unlock_level')} required",
        )
    if reason == "backpack_full":
        return HTTPException(status.HTTP_409_CONFLICT, "Backpack full")
    if reason == "insufficient_moments":
        return HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough Moments")
    if reason == "insufficient_points":
        return HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough Points")
    return HTTPException(status.HTTP_400_BAD_REQUEST, "Not purchasable")


@router.post("/items/{asset_id}/care")
async def care_for_species(
    asset_id: str,
    payload: GardenCareRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    profile = await load_profile(session, user)
    owned = await get_owned_species(asset_id, user, session)

    result = await give_care(session, profile, owned, supply=payload.supply)
    if not result["applied"]:
        raise HTTPException(status.HTTP_409_CONFLICT, f"No {payload.supply} left")

    await session.commit()
    return result


@router.post("/items/{asset_id}/sell")
async def sell_owned_species(
    asset_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    profile = await load_profile(session, user)
    owned = await get_owned_species(asset_id, user, session)

    result = await sell_species(session, profile, owned)
    if not result["sold"]:
        raise sell_error(result)

    await session.commit()
    return result


def sell_error(result: dict) -> HTTPException:
    reason = result.get("reason")
    if reason == "secret_cannot_be_sold":
        return HTTPException(status.HTTP_400_BAD_REQUEST, "Secret Relics cannot be sold")
    if reason == "daily_cap":
        return HTTPException(status.HTTP_409_CONFLICT, "Daily sale limit reached")
    if reason == "unknown_species":
        return HTTPException(status.HTTP_404_NOT_FOUND, "Unknown species")
    return HTTPException(status.HTTP_400_BAD_REQUEST, "Species has no sell value")


@router.post("/items/{asset_id}/unequip")
async def unequip_species(
    asset_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Move a species from the world back into the backpack."""
    await get_owned_species(asset_id, user, session)

    placements = list(
        (
            await session.scalars(
                select(GardenWorldPlacement).where(
                    GardenWorldPlacement.user_id == user.user_id,
                    GardenWorldPlacement.species_asset_id == asset_id,
                )
            )
        ).all()
    )
    for placement in placements:
        await session.delete(placement)

    equipment = await session.scalar(
        select(GardenUserEquipment).where(
            GardenUserEquipment.user_id == user.user_id,
            GardenUserEquipment.species_asset_id == asset_id,
        )
    )
    if equipment is not None:
        await session.delete(equipment)

    await session.commit()
    return {"unequipped": True, "removed_placements": len(placements)}


# --- economy ----------------------------------------------------------------


@router.post("/supplies/restock")
async def restock(
    payload: GardenSupplyRestock,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    profile = await load_profile(session, user)
    result = await restock_supply(
        session, profile, payload.supply, currency=payload.currency
    )
    if not result["restocked"]:
        raise restock_error(result)
    await session.commit()
    return result


def restock_error(result: dict) -> HTTPException:
    reason = result.get("reason")
    if reason == "daily_cap":
        return HTTPException(status.HTTP_409_CONFLICT, "Supply purchase limit reached")
    if reason == "full":
        return HTTPException(status.HTTP_409_CONFLICT, "Supply already full")
    if reason == "insufficient_points":
        return HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough Points")
    if reason == "insufficient_moments":
        return HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough Moments")
    return HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown supply")


@router.post("/backpack/upgrade")
async def upgrade_backpack_tier(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    profile = await load_profile(session, user)
    result = upgrade_backpack(profile)
    if not result["upgraded"]:
        if result.get("reason") == "max_tier":
            raise HTTPException(status.HTTP_409_CONFLICT, "Backpack already at max tier")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough Points")
    await session.commit()
    return result


# --- equipment ---------------------------------------------------------------


def equipment_map(rows) -> dict[str, str | None]:
    equipped: dict[str, str | None] = {"tree": None, "pet": None}
    for row in rows:
        equipped[row.slot_type] = row.species_asset_id
    return {
        "equipped_tree_asset_id": equipped["tree"],
        "equipped_pet_asset_id": equipped["pet"],
    }


@router.put("/equipment")
async def equip_species(
    payload: GardenEquipmentUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Equip an owned species in the tree or pet slot."""
    owned = await get_owned_species(payload.species_asset_id, user, session)
    category = owned.species.category if owned.species is not None else None
    if category is not None and category != payload.slot:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"{owned.species.display_name} is a {category}; use the {category} slot",
        )

    rows = list(
        (
            await session.scalars(
                select(GardenUserEquipment).where(GardenUserEquipment.user_id == user.user_id)
            )
        ).all()
    )
    # A species may live in one slot only; clear stale rows from the other one.
    for row in list(rows):
        if row.species_asset_id == payload.species_asset_id and row.slot_type != payload.slot:
            await session.delete(row)
            rows.remove(row)
    current = next((row for row in rows if row.slot_type == payload.slot), None)
    if current is None:
        current = GardenUserEquipment(
            user_id=user.user_id,
            slot_type=payload.slot,
            species_asset_id=payload.species_asset_id,
        )
        session.add(current)
        rows.append(current)
    else:
        current.species_asset_id = payload.species_asset_id

    await session.flush()
    await session.commit()
    return equipment_map(rows)


@router.delete("/equipment/{slot}")
async def unequip_slot(
    slot: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    if slot not in {"tree", "pet"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown slot")
    rows = list(
        (
            await session.scalars(
                select(GardenUserEquipment).where(GardenUserEquipment.user_id == user.user_id)
            )
        ).all()
    )
    current = next((row for row in rows if row.slot_type == slot), None)
    if current is not None:
        await session.delete(current)
        rows.remove(current)
    await session.commit()
    return equipment_map(rows)


@router.post("/streak")
async def claim_streak(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Claim the day's streak reward; the server decides the tier."""
    profile = await load_profile(session, user)
    result = await claim_daily_streak(session, profile)
    await session.commit()
    return {**result, "progression": progression_dict(profile)}


# --- ledger -----------------------------------------------------------------


@router.get("/moments")
async def list_moments(
    limit: int = Query(100, ge=1, le=500),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    rows = list(
        (
            await session.scalars(
                select(GardenMomentTransaction)
                .where(GardenMomentTransaction.user_id == user.user_id)
                .order_by(
                    GardenMomentTransaction.created_at.desc(),
                    GardenMomentTransaction.moment_transaction_id.desc(),
                )
                .limit(limit)
            )
        ).all()
    )
    return [GardenMomentTransactionRead.model_validate(row).model_dump(mode="json") for row in rows]
