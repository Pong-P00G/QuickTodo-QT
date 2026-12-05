"""Contract tests for the /garden endpoints.

The Garden rules themselves live in ``src.core.garden`` and are exercised with
plain objects; these tests only prove the HTTP surface wires them correctly.
"""

from datetime import date, timedelta

from src.core.database import utcnow
from src.core.garden import DAILY_SHOP_SIZE, daily_shop_selection, exp_required
from src.models.garden import (
    GardenBiome,
    GardenCharacter,
    GardenChronicleChapter,
    GardenMomentTransaction,
    GardenSpecies,
    GardenSpeciesBiome,
    GardenSpeciesProgress,
    GardenUserEquipment,
    GardenUserProfile,
    GardenUserSpecies,
    GardenWorldPlacement,
)


def make_profile(**overrides) -> GardenUserProfile:
    now = utcnow()
    values = {
        "user_id": 7,
        "current_biome_key": "rootbound",
        "exp": 0,
        "points": 0,
        "moments_total": 0,
        "moments_today": 0,
        "moments_date": None,
        "care_today": 0,
        "care_date": None,
        "streak_days": 0,
        "streak_last_date": None,
        "secret_pity": 0,
        "backpack_tier": 1,
        "water": 50,
        "food": 50,
        # Anchored "now" so regen cannot change the numbers mid-test.
        "water_regen_at": now,
        "food_regen_at": now,
        "supply_purchases_today": 0,
        "supply_purchases_date": None,
        "sales_today": 0,
        "sales_date": None,
        "settings": {},
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return GardenUserProfile(**values)


def make_species(**overrides) -> GardenSpecies:
    now = utcnow()
    values = {
        "asset_id": "tree.pine",
        "display_name": "Pine",
        "category": "tree",
        "rarity": "common",
        "is_secret": False,
        "is_starter": False,
        "short_description": "A watchful evergreen.",
        "lore": None,
        "story_chapter": None,
        "model_path": "/garden/models/tree_pine.glb",
        "default_world_x": None,
        "default_world_y": None,
        "default_world_z": None,
        "voxel_count": 100,
        "unlock_level": 1,
        "cost_moments": 5,
        "cost_points": 0,
        "sell_value": 1,
        "metadata_json": {},
        "is_enabled": True,
        "sort_order": 0,
        "created_at": now,
        "updated_at": now,
        "growth_stages": [],
        "biome_links": [],
    }
    values.update(overrides)
    return GardenSpecies(**values)


def make_progress(**overrides) -> GardenSpeciesProgress:
    now = utcnow()
    values = {
        "user_id": 7,
        "species_asset_id": "tree.pine",
        "growth_moments": 0,
        "last_grown_at": None,
        "last_care_at": None,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return GardenSpeciesProgress(**values)


def make_owned(**overrides) -> GardenUserSpecies:
    now = utcnow()
    values = {
        "user_id": 7,
        "species_asset_id": "tree.pine",
        "acquisition_type": "purchase",
        "acquired_at": now,
        "is_favorite": False,
        "acquisition_data": {},
        "species": make_species(),
        "progress": make_progress(),
    }
    values.update(overrides)
    return GardenUserSpecies(**values)


def make_transaction(index: int = 1, **overrides) -> GardenMomentTransaction:
    values = {
        "moment_transaction_id": index,
        "user_id": 7,
        "todo_id": None,
        "amount": 1,
        "source_type": "todo_completion",
        "idempotency_key": f"todo:{index}:completion",
        "description": None,
        "metadata_json": {},
        "created_at": utcnow(),
    }
    values.update(overrides)
    return GardenMomentTransaction(**values)


# --- state ------------------------------------------------------------------


async def test_state_requires_authentication(client):
    response = await client.get("/garden/state")

    assert response.status_code == 401


async def test_state_returns_progression_supplies_and_collection(client, session, as_user):
    as_user()
    profile = make_profile(exp=exp_required(10), points=45, water=14, food=9, backpack_tier=2)
    session.get_result = profile
    session.scalars_results = [[make_owned()]]
    session.scalar_result = 12  # ledger balance

    response = await client.get("/garden/state")

    assert response.status_code == 200
    body = response.json()
    assert body["progression"]["level"] == 10
    assert body["progression"]["title"] == "Gardener"
    assert body["progression"]["points"] == 45
    assert body["progression"]["supplies"] == {
        "water": 14,
        "water_cap": 50,
        "food": 9,
        "food_cap": 50,
    }
    assert body["progression"]["backpack_tier"] == 2
    assert body["progression"]["backpack_capacity"] == 12
    assert body["moments_balance"] == 12
    assert body["profile"]["user_id"] == 7
    assert [row["species_asset_id"] for row in body["owned_species"]] == ["tree.pine"]
    assert body["owned_species"][0]["species_level"] == 5


async def test_patch_state_updates_settings(client, session, as_user):
    as_user()
    profile = make_profile()
    session.get_result = profile

    response = await client.patch(
        "/garden/state", json={"settings": {"notifications": False}}
    )

    assert response.status_code == 200
    assert profile.settings == {"notifications": False}
    assert session.commits == 1
    assert response.json()["profile"]["settings"] == {"notifications": False}


# --- species ----------------------------------------------------------------


async def test_species_catalog_marks_unlocked_and_owned(client, session, as_user):
    as_user()
    session.get_result = make_profile(exp=exp_required(5))
    session.scalars_results = [
        [make_species(), make_species(asset_id="tree.maple", display_name="Maple", unlock_level=15, sort_order=1)],
        ["tree.pine"],
    ]

    response = await client.get("/garden/species")

    assert response.status_code == 200
    catalog = response.json()
    assert [row["asset_id"] for row in catalog] == ["tree.pine", "tree.maple"]
    assert catalog[0]["unlocked"] is True
    assert catalog[0]["owned"] is True
    assert catalog[1]["unlocked"] is False
    assert catalog[1]["owned"] is False


# --- purchase ---------------------------------------------------------------


async def test_purchase_unknown_species_404(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.post("/garden/items", json={"species_asset_id": "tree.nope"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown species"


async def test_purchase_success_201(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalars_result = [make_species()]  # today's shelf
    # species, owned lookup, owned count, placed count, affordability, debit, grant check
    session.scalar_results = [make_species(), None, 3, 0, 10, 10, None]

    response = await client.post("/garden/items", json={"species_asset_id": "tree.pine"})

    assert response.status_code == 201
    body = response.json()
    assert body["purchased"] is True
    assert body["cost_moments"] == 5
    assert session.commits == 1
    assert any(row.__tablename__ == "garden_user_species" for row in session.added)


async def test_purchase_rejects_species_off_todays_shelf(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    # A full shelf that does not include the requested species.
    session.scalars_result = [
        make_species(asset_id=f"tree.s{index}", sort_order=index) for index in range(12)
    ]
    session.scalar_result = make_species()

    response = await client.post("/garden/items", json={"species_asset_id": "tree.pine"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Not in today's shop"
    assert session.commits == 0


async def test_purchase_level_locked_403(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalars_result = [make_species(asset_id="tree.maple", unlock_level=15)]
    session.scalar_results = [make_species(asset_id="tree.maple", unlock_level=15), None]

    response = await client.post("/garden/items", json={"species_asset_id": "tree.maple"})

    assert response.status_code == 403
    assert response.json()["detail"] == "Level 15 required"


# --- care -------------------------------------------------------------------


async def test_care_consumes_supply_and_grants_exp(client, session, as_user):
    as_user()
    profile = make_profile(water=1)
    session.get_result = profile
    session.scalar_result = make_owned()

    response = await client.post(
        "/garden/items/tree.pine/care", json={"supply": "water"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["applied"] is True
    # Stage 1 is species level 5, so care pays 10 EXP.
    assert body["species_level"] == 5
    assert body["exp"] == 10
    assert profile.water == 0
    assert profile.care_today == 1
    assert profile.exp == 10
    assert session.commits == 1


async def test_care_exp_scales_with_species_level(client, session, as_user):
    as_user()
    # 20 growth Moments is the fourth form: species level 20, so care pays 40 EXP
    # no matter what the player's level is.
    profile = make_profile(exp=exp_required(10))
    session.get_result = profile
    session.scalar_result = make_owned(progress=make_progress(growth_moments=20))

    response = await client.post(
        "/garden/items/tree.pine/care", json={"supply": "water"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["species_level"] == 20
    assert body["exp"] == 40
    assert profile.exp == exp_required(10) + 40


async def test_care_unknown_species_404(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalar_result = None

    response = await client.post("/garden/items/tree.nope/care", json={"supply": "water"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Species not owned"


async def test_care_without_supply_conflicts(client, session, as_user):
    as_user()
    session.get_result = make_profile(water=0)
    session.scalar_result = make_owned()

    response = await client.post(
        "/garden/items/tree.pine/care", json={"supply": "water"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "No water left"
    assert session.commits == 0


# --- sell -------------------------------------------------------------------


async def test_sell_credits_moments(client, session, as_user):
    as_user()
    profile = make_profile()
    owned = make_owned(species=make_species(sell_value=1))
    session.get_result = profile
    session.scalar_result = owned

    response = await client.post("/garden/items/tree.pine/sell")

    assert response.status_code == 200
    body = response.json()
    assert body["sold"] is True
    assert body["moments"] == 1
    assert profile.sales_today == 1
    assert session.deleted == [owned]
    assert any(isinstance(row, GardenMomentTransaction) and row.amount == 1 for row in session.added)


async def test_sell_blocks_secret_relic(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalar_result = make_owned(
        species=make_species(
            asset_id="tree.celestial", rarity="secret", is_secret=True, sell_value=0
        )
    )

    response = await client.post("/garden/items/tree.celestial/sell")

    assert response.status_code == 400
    assert response.json()["detail"] == "Secret Relics cannot be sold"
    assert session.deleted == []


# --- supplies ---------------------------------------------------------------


async def test_restock_supply(client, session, as_user):
    as_user()
    profile = make_profile(water=3)
    session.get_result = profile
    session.scalar_result = 5  # ledger balance

    response = await client.post(
        "/garden/supplies/restock", json={"supply": "water", "currency": "moments"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["restocked"] is True
    assert profile.water == 50
    assert profile.supply_purchases_today == 1


async def test_restock_respects_daily_cap(client, session, as_user):
    as_user()
    session.get_result = make_profile(
        water=50,
        supply_purchases_today=5,
        supply_purchases_date=utcnow().date(),
    )
    session.scalar_result = 100

    response = await client.post(
        "/garden/supplies/restock", json={"supply": "water", "currency": "moments"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Supply purchase limit reached"
    assert session.commits == 0


# --- backpack ---------------------------------------------------------------


async def test_upgrade_backpack_spends_points(client, session, as_user):
    as_user()
    profile = make_profile(points=60)
    session.get_result = profile

    response = await client.post("/garden/backpack/upgrade")

    assert response.status_code == 200
    body = response.json()
    assert body["upgraded"] is True
    assert body["tier"] == 2
    assert profile.points == 10
    assert session.commits == 1


# --- unequip ----------------------------------------------------------------


async def test_unequip_removes_placements(client, session, as_user):
    as_user()
    owned = make_owned()
    placement = GardenWorldPlacement(
        placement_id=1,
        user_id=7,
        biome_key="rootbound",
        species_asset_id="tree.pine",
        placement_slot="tree",
        position_x=0,
        position_y=0,
        position_z=0,
        rotation_y=0,
        scale=1,
        sort_order=0,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    session.scalar_results = [owned, None]  # owned species, no equipment row
    session.scalars_results = [[placement]]

    response = await client.post("/garden/items/tree.pine/unequip")

    assert response.status_code == 200
    assert response.json()["removed_placements"] == 1
    assert placement in session.deleted
    assert session.commits == 1


# --- ledger -----------------------------------------------------------------


async def test_moments_lists_ledger(client, session, as_user):
    as_user()
    session.scalars_results = [
        [make_transaction(2, amount=3, source_type="daily_streak"), make_transaction(1)]
    ]

    response = await client.get("/garden/moments")

    assert response.status_code == 200
    body = response.json()
    assert [row["moment_transaction_id"] for row in body] == [2, 1]
    assert body[0]["source_type"] == "daily_streak"
    assert utcnow() - _as_datetime(body[0]["created_at"]) < timedelta(seconds=5)


def _as_datetime(value: str):
    from datetime import datetime

    return datetime.fromisoformat(value)


# --- shop, world, story -----------------------------------------------------


def make_biome(**overrides) -> GardenBiome:
    now = utcnow()
    values = {
        "biome_key": "rootbound",
        "display_name": "Rootbound Woods",
        "tagline": "Where the first promises took root.",
        "description": None,
        "is_secret": False,
        "sort_order": 0,
        "center_position": [0, 0, 0],
        "camera_focus": [0, 0, 0],
        "unlock_moment_threshold": None,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return GardenBiome(**values)


def make_character(**overrides) -> GardenCharacter:
    now = utcnow()
    values = {
        "character_id": "character.aster",
        "display_name": "Aster",
        "character_role": "character",
        "short_description": "The first gardener.",
        "lore": None,
        "visual_interpretation": None,
        "model_path": "/garden/models/aster.glb",
        "default_biome_key": None,
        "default_world_position": [0, 0, 0],
        "is_active": True,
        "metadata_json": {},
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return GardenCharacter(**values)


def make_chapter(**overrides) -> GardenChronicleChapter:
    now = utcnow()
    values = {
        "chapter_key": "chapter.the-first-promise",
        "chapter_number": 1,
        "title": "The First Promise",
        "tag": "rootbound",
        "body": "Before the Grove had a name.",
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return GardenChronicleChapter(**values)


async def test_state_includes_equipment(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalars_results = [
        [make_owned()],
        [
            GardenUserEquipment(
                user_id=7, slot_type="tree", species_asset_id="tree.pine", equipped_at=utcnow()
            )
        ],
    ]
    session.scalar_result = 5

    response = await client.get("/garden/state")

    assert response.status_code == 200
    assert response.json()["equipment"] == {"tree": "tree.pine", "pet": None}


async def test_shop_lists_purchasable_species(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalars_results = [[make_species(), make_species(asset_id="tree.maple", unlock_level=15)]]

    response = await client.get("/garden/shop")

    assert response.status_code == 200
    shop = response.json()
    assert [item["item_key"] for item in shop] == ["seed.pine", "seed.maple"]
    assert shop[0]["price_moments"] == 5
    assert shop[0]["unlocked"] is True
    assert shop[1]["unlocked"] is False


def test_daily_shop_selection_caps_and_is_stable_per_day():
    catalog = [f"tree.species-{index}" for index in range(30)]

    first = daily_shop_selection(catalog, date(2026, 12, 5))
    repeat = daily_shop_selection(catalog, date(2026, 12, 5))
    tomorrow = daily_shop_selection(catalog, date(2026, 12, 6))

    assert len(first) == DAILY_SHOP_SIZE
    assert first == repeat
    assert first != tomorrow
    assert set(first) <= set(catalog)


async def test_shop_shows_at_most_ten_species_per_day(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalars_result = [
        make_species(asset_id=f"tree.s{index}", sort_order=index) for index in range(12)
    ]

    first = await client.get("/garden/shop")
    repeat = await client.get("/garden/shop")

    assert first.status_code == 200
    assert len(first.json()) == DAILY_SHOP_SIZE
    assert [item["item_key"] for item in first.json()] == [
        item["item_key"] for item in repeat.json()
    ]
    assert len({item["species_asset_id"] for item in first.json()}) == DAILY_SHOP_SIZE


async def test_world_groups_species_by_biome(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalars_results = [
        [make_biome()],
        [
            GardenSpeciesBiome(
                biome_key="rootbound", species_asset_id="tree.pine", is_primary=True, sort_order=0
            )
        ],
        [make_species()],
        [make_character()],
        [
            GardenWorldPlacement(
                placement_id=1,
                user_id=7,
                biome_key="rootbound",
                species_asset_id="tree.pine",
                placement_slot="tree",
                position_x=0,
                position_y=0,
                position_z=0,
                rotation_y=0,
                scale=1,
                sort_order=0,
            )
        ],
    ]

    response = await client.get("/garden/world")

    assert response.status_code == 200
    world = response.json()
    assert world["current_biome_key"] == "rootbound"
    biome = world["biomes"][0]
    assert biome["biome"]["biome_key"] == "rootbound"
    assert [row["asset_id"] for row in biome["species"]] == ["tree.pine"]
    assert [row["character_id"] for row in biome["characters"]] == ["character.aster"]
    assert biome["placements"][0]["species_asset_id"] == "tree.pine"


async def test_story_marks_unlocked_chapters(client, session, as_user):
    as_user()
    session.scalars_results = [
        [make_chapter()],
        [make_species(story_chapter="The First Promise")],
        ["tree.pine"],
        [],
    ]

    response = await client.get("/garden/story")

    assert response.status_code == 200
    chapter = response.json()["chapters"][0]
    assert chapter["title"] == "The First Promise"
    assert chapter["unlocked"] is True
    assert [row["asset_id"] for row in chapter["species"]] == ["tree.pine"]


async def test_story_includes_chapter_biomes(client, session, as_user):
    as_user()
    now = utcnow()
    biome = make_biome(biome_key="rootbound", display_name="Rootbound Woods")
    species = make_species(
        story_chapter="The First Promise",
        biome_links=[
            GardenSpeciesBiome(
                biome_key="rootbound",
                species_asset_id="tree.pine",
                is_primary=True,
                sort_order=0,
                created_at=now,
            )
        ],
    )
    session.scalars_results = [
        [make_chapter()],
        [species],
        ["tree.pine"],
        [],
        [biome],
    ]

    response = await client.get("/garden/story")

    assert response.status_code == 200
    chapter = response.json()["chapters"][0]
    assert chapter["title"] == "The First Promise"
    assert chapter["biomes"][0]["biome_key"] == "rootbound"
    assert chapter["biomes"][0]["display_name"] == "Rootbound Woods"
    assert chapter["species"][0]["biome_links"][0]["biome_key"] == "rootbound"


async def test_story_chapter_is_locked_when_no_species_owned(client, session, as_user):
    as_user()
    session.scalars_results = [
        [make_chapter()],
        [make_species(story_chapter="The First Promise")],
        [],
        [],
    ]

    response = await client.get("/garden/story")

    assert response.status_code == 200
    chapter = response.json()["chapters"][0]
    assert chapter["title"] == "The First Promise"
    assert chapter["unlocked"] is False
    assert chapter["species"] == []


# --- equipment --------------------------------------------------------------


async def test_equip_species(client, session, as_user):
    as_user()
    session.scalar_result = make_owned()
    session.scalars_results = [[]]

    response = await client.put(
        "/garden/equipment", json={"slot": "tree", "species_asset_id": "tree.pine"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "equipped_tree_asset_id": "tree.pine",
        "equipped_pet_asset_id": None,
    }
    assert any(row.__tablename__ == "garden_user_equipment" for row in session.added)
    assert session.commits == 1


async def test_equip_pet_in_pet_slot(client, session, as_user):
    as_user()
    fox = make_species(asset_id="pet.fox", display_name="Fox", category="pet")
    session.scalar_result = make_owned(species_asset_id="pet.fox", species=fox)
    session.scalars_results = [[]]

    response = await client.put(
        "/garden/equipment", json={"slot": "pet", "species_asset_id": "pet.fox"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "equipped_tree_asset_id": None,
        "equipped_pet_asset_id": "pet.fox",
    }


async def test_equip_rejects_species_in_wrong_slot(client, session, as_user):
    as_user()
    session.scalar_result = make_owned()

    response = await client.put(
        "/garden/equipment", json={"slot": "pet", "species_asset_id": "tree.pine"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Pine is a tree; use the tree slot"
    assert not any(row.__tablename__ == "garden_user_equipment" for row in session.added)


async def test_equip_requires_ownership(client, session, as_user):
    as_user()
    session.scalar_result = None

    response = await client.put(
        "/garden/equipment", json={"slot": "tree", "species_asset_id": "tree.nope"}
    )

    assert response.status_code == 404


async def test_unequip_slot(client, session, as_user):
    as_user()
    row = GardenUserEquipment(
        user_id=7, slot_type="tree", species_asset_id="tree.pine", equipped_at=utcnow()
    )
    session.scalars_results = [[row]]

    response = await client.delete("/garden/equipment/tree")

    assert response.status_code == 200
    assert response.json()["equipped_tree_asset_id"] is None
    assert row in session.deleted


# --- streak -----------------------------------------------------------------


async def test_claim_streak(client, session, as_user):
    as_user()
    session.get_result = make_profile()
    session.scalar_result = None  # no transaction with this idempotency key yet
    session.scalars_results = [[]]  # no owned species to grow

    response = await client.post("/garden/streak")

    assert response.status_code == 200
    body = response.json()
    assert body["claimed"] is True
    assert body["streak_day"] == 1
    assert body["moments_reward"] == 1
    assert body["exp_reward"] == 5
    assert body["progression"]["streak_days"] == 1


async def test_claim_streak_twice_is_idempotent_per_day(client, session, as_user):
    as_user()
    session.get_result = make_profile(streak_days=3, streak_last_date=utcnow().date())

    response = await client.post("/garden/streak")

    assert response.status_code == 200
    body = response.json()
    assert body["claimed"] is False
    assert body["already_claimed"] is True
    assert body["streak_days"] == 3
