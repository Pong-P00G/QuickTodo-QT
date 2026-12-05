/**
 * Offline Garden backend used by the demo workspace.
 *
 * It mirrors the JSON shapes of `server/src/api/v1/garden.py` and persists to
 * localStorage so the demo behaves like a real, if small, garden. It is only
 * reached through `gardenApi` when the auth store is in demo mode.
 */
import type {
  GardenBiome,
  GardenCategory,
  GardenGrowthStage,
  GardenMomentTransaction,
  GardenProgression,
  GardenRarity,
  GardenShopItem,
  GardenSpecies,
  GardenState,
  GardenStory,
  GardenSupply,
  GardenUserSpecies,
  GardenWorld,
} from '../types/garden'

const STORAGE_KEY = 'the-garden.demo-backend.v1'
const DAILY_MOMENTS = 8
const MOMENT_CAP = 30

type DemoOwned = { species_asset_id: string; growth_moments: number; acquired_at: string }

interface DemoState {
  exp: number
  points: number
  moments_today: number
  care_today: number
  streak_days: number
  streak_last_date: string | null
  water: number
  food: number
  backpack_tier: number
  balance: number
  day: string
  owned: DemoOwned[]
  equipment: { tree: string | null; pet: string | null }
  ledger: GardenMomentTransaction[]
  next_id: number
}

const STAGE_THRESHOLDS = [0, 4, 10, 20, 35, 55, 80, 120]

/** Stage file stems and labels, matching the real growth catalog per category. */
const TREE_STAGES = [
  ['seed', 'Seed'],
  ['germinating_seed', 'Germinating Seed'],
  ['sprout', 'Sprout'],
  ['seedling', 'Seedling'],
  ['sapling', 'Sapling'],
  ['young_tree', 'Young Tree'],
  ['mature', 'Mature'],
  ['elder', 'Elder'],
] as const

const PET_STAGES = [
  ['egg', 'Egg'],
  ['hatchling', 'Hatchling'],
  ['baby', 'Baby'],
  ['youngling', 'Youngling'],
  ['juvenile', 'Juvenile'],
  ['young_adult', 'Young Adult'],
  ['adult', 'Adult'],
  ['elder', 'Elder'],
] as const

function today(): string {
  return new Date().toISOString().slice(0, 10)
}

function stageRows(
  assetId: string,
  name: string,
  category: GardenCategory,
): GardenGrowthStage[] {
  const slug = assetId.split('.')[1] ?? assetId
  const stages = category === 'tree' ? TREE_STAGES : PET_STAGES
  return stages.map(([stem, label], index) => ({
    asset_id: `${assetId}.stage_${index}`,
    species_asset_id: assetId,
    stage_index: index + 1,
    stage_key: stem.replace(/_/g, '-'),
    display_name: `${name} · ${label}`,
    moment_threshold: STAGE_THRESHOLDS[index] ?? 120,
    model_path: `/garden/models/growth/growth_${slug}_${stem}.glb`,
    short_description: `${name} in its ${label.toLowerCase()} form.`,
    lore: null,
    voxel_count: null,
    vertex_count: null,
    face_count: null,
    dimensions: [],
    secret_design: false,
    metadata_json: {},
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  }))
}

function species(
  assetId: string,
  name: string,
  rarity: GardenRarity,
  category: GardenCategory,
  cost: number,
  lore: string,
  chapter: string,
): GardenSpecies {
  const now = new Date().toISOString()
  return {
    asset_id: assetId,
    display_name: name,
    category,
    rarity,
    is_secret: rarity === 'secret',
    is_starter: rarity === 'common',
    short_description: `${name} of the Grove.`,
    lore,
    story_chapter: chapter,
    model_path: `/garden/models/species/${assetId.replace('.', '_')}.glb`,
    default_world_x: null,
    default_world_y: null,
    default_world_z: null,
    voxel_count: null,
    unlock_level: rarity === 'legendary' ? 10 : rarity === 'secret' ? 25 : 1,
    cost_moments: cost,
    cost_points: 0,
    sell_value: Math.floor(cost / 2),
    metadata_json: {},
    is_enabled: true,
    sort_order: 0,
    growth_stages: stageRows(assetId, name, category),
    biome_links: [
      {
        biome_key: 'rootbound',
        species_asset_id: assetId,
        is_primary: true,
        sort_order: 0,
        created_at: now,
      },
    ],
    created_at: now,
    updated_at: now,
  }
}

const CATALOG: GardenSpecies[] = [
  species('tree.pine', 'Pine', 'common', 'tree', 0, 'The first tree that answers when you call.', 'The First Promise'),
  species('tree.maple', 'Maple', 'uncommon', 'tree', 8, 'Its leaves keep the Grove warm.', 'The First Promise'),
  species('pet.fox', 'Fox', 'rare', 'pet', 14, 'A quiet companion with bright eyes.', 'Wanderers'),
  species('tree.willow', 'Willow', 'epic', 'tree', 22, 'It remembers every promise made beneath it.', 'Wanderers'),
  species('pet.owl', 'Owl', 'legendary', 'pet', 30, 'It carries the Grove’s oldest stories.', 'The Long Night'),
  species('tree.void', 'Void Bloom', 'secret', 'tree', 0, 'A relic that only appears to the patient.', 'The Long Night'),
]

const BIOME: GardenBiome = {
  biome_key: 'rootbound',
  display_name: 'Rootbound Woods',
  tagline: 'Where the first promises took root.',
  description: 'Moss, lantern light and the smell of rain.',
  is_secret: false,
  sort_order: 0,
  center_position: [0, 0, 0],
  camera_focus: [0, 0, 0],
  unlock_moment_threshold: null,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
}

function freshState(): DemoState {
  return {
    exp: 0,
    points: 0,
    moments_today: 0,
    care_today: 0,
    streak_days: 0,
    streak_last_date: null,
    water: 10,
    food: 10,
    backpack_tier: 1,
    balance: 12,
    day: today(),
    owned: [],
    equipment: { tree: null, pet: null },
    ledger: [],
    next_id: 1,
  }
}

function loadState(): DemoState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return freshState()
    const state = { ...freshState(), ...(JSON.parse(raw) as Partial<DemoState>) }
    if (state.day !== today()) {
      state.day = today()
      state.moments_today = 0
      state.care_today = 0
      state.water = Math.max(state.water, 10)
      state.food = Math.max(state.food, 10)
    }
    return state
  } catch {
    return freshState()
  }
}

function saveState(state: DemoState): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
}

function expRequired(level: number): number {
  return 25 * (level - 1) * (level + 2)
}

/** Five species levels per growth stage: stage 1 is level 5, Elder is level 40. */
function speciesLevelFor(growthMoments: number): number {
  let stage = 1
  STAGE_THRESHOLDS.forEach((threshold, index) => {
    if (growthMoments >= threshold) stage = index + 1
  })
  return stage * 5
}

function levelFor(exp: number): number {
  let level = 1
  while (level < 200 && exp >= expRequired(level + 1)) level += 1
  return level
}

function titleFor(level: number): string {
  if (level >= 40) return 'Grovekeeper'
  if (level >= 25) return 'Lorekeeper'
  if (level >= 15) return 'Cultivator'
  if (level >= 8) return 'Gardener'
  if (level >= 3) return 'Sprout Tender'
  return 'Seedling'
}

function nextTitle(level: number): [number, string] | null {
  const titles: Array<[number, string]> = [
    [3, 'Sprout Tender'],
    [8, 'Gardener'],
    [15, 'Cultivator'],
    [25, 'Lorekeeper'],
    [40, 'Grovekeeper'],
  ]
  return titles.find(([at]) => at > level) ?? null
}

function progression(state: DemoState): GardenProgression {
  const level = levelFor(state.exp)
  const floor = expRequired(level)
  const next = expRequired(Math.min(level + 1, 200))
  const [, nextTitleName] = nextTitle(level) ?? [null, null]
  return {
    level,
    title: titleFor(level),
    exp: state.exp,
    exp_into_level: Math.max(state.exp - floor, 0),
    exp_for_level: Math.max(next - floor, 0),
    exp_to_next: Math.max(next - state.exp, 0),
    points: state.points,
    moments_total: state.balance,
    moments_today: state.moments_today,
    moments_cap: DAILY_MOMENTS,
    moments_available_today: Math.max(DAILY_MOMENTS - state.moments_today, 0),
    care_today: state.care_today,
    supplies: { water: state.water, food: state.food },
    backpack_tier: state.backpack_tier,
    backpack_capacity: 6 + state.backpack_tier * 6,
    streak_days: state.streak_days,
    streak_bonus_tomorrow: Math.min(1 + Math.floor(state.streak_days / 7), 5),
    secret_pity: 0,
    next_title: nextTitleName,
    next_title_level: nextTitle(level)?.[0] ?? null,
  }
}

function ownedRows(state: DemoState): GardenUserSpecies[] {
  return state.owned.map((row) => ({
    user_id: 0,
    species_asset_id: row.species_asset_id,
    acquisition_type: 'purchase',
    acquired_at: row.acquired_at,
    is_favorite: false,
    acquisition_data: {},
    species_level: speciesLevelFor(row.growth_moments),
    progress: {
      user_id: 0,
      species_asset_id: row.species_asset_id,
      growth_moments: row.growth_moments,
      last_grown_at: null,
      last_care_at: null,
      created_at: row.acquired_at,
      updated_at: row.acquired_at,
    },
  }))
}

function statePayload(state: DemoState): GardenState {
  return {
    profile: {
      user_id: 0,
      current_biome_key: BIOME.biome_key,
      exp: state.exp,
      points: state.points,
      moments_total: state.balance,
      moments_today: state.moments_today,
      care_today: state.care_today,
      streak_days: state.streak_days,
      secret_pity: 0,
      backpack_tier: state.backpack_tier,
      water: state.water,
      food: state.food,
      settings: {},
    },
    progression: progression(state),
    equipment: { ...state.equipment },
    moments_balance: state.balance,
    owned_species: ownedRows(state),
  }
}

function credit(state: DemoState, amount: number, source: string, description: string): void {
  state.balance += amount
  state.ledger.unshift({
    moment_transaction_id: state.next_id++,
    user_id: 0,
    todo_id: null,
    amount,
    source_type: source,
    idempotency_key: `demo-${state.next_id}`,
    description,
    metadata_json: {},
    created_at: new Date().toISOString(),
  })
}

function ownedBy(state: DemoState, assetId: string): DemoOwned | undefined {
  return state.owned.find((row) => row.species_asset_id === assetId)
}

// Mirrors the server: 10 species per UTC day, stable across refreshes.
const DAILY_SHOP_SIZE = 10

function dailyShopSelection<T extends { asset_id: string; unlock_level: number }>(
  rows: T[],
): T[] {
  if (rows.length <= DAILY_SHOP_SIZE) return rows
  const now = new Date()
  let seed =
    now.getUTCFullYear() * 10000 + (now.getUTCMonth() + 1) * 100 + now.getUTCDate()
  const random = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648
    return seed / 2147483648
  }
  const shuffled = [...rows]
  for (let index = shuffled.length - 1; index > 0; index -= 1) {
    const swap = Math.floor(random() * (index + 1))
    const current = shuffled[index]
    const target = shuffled[swap]
    if (current === undefined || target === undefined) continue
    shuffled[index] = target
    shuffled[swap] = current
  }
  return shuffled.slice(0, DAILY_SHOP_SIZE).sort((a, b) => a.unlock_level - b.unlock_level)
}

function shopItems(state: DemoState): GardenShopItem[] {
  const level = levelFor(state.exp)
  return dailyShopSelection(CATALOG.filter((row) => !row.is_secret)).map((row) => ({
    item_key: `seed.${row.asset_id.split('.')[1]}`,
    species_asset_id: row.asset_id,
    name: row.display_name,
    description: row.short_description,
    kind: row.category,
    rarity: row.rarity,
    price_moments: row.cost_moments,
    price_points: row.cost_points,
    unlock_level: row.unlock_level,
    unlocked: level >= row.unlock_level,
  }))
}

export async function handleGardenDemo(
  path: string,
  method: string,
  body: Record<string, unknown>,
  _query: URLSearchParams,
): Promise<unknown> {
  const state = loadState()
  const verb = method.toUpperCase()
  const route = path.replace(/^\/garden/, '')

  if (route === '/state' && verb === 'GET') {
    saveState(state)
    return statePayload(state)
  }
  if (route === '/state' && verb === 'PATCH') {
    saveState(state)
    return { profile: statePayload(state).profile, progression: progression(state) }
  }
  if (route === '/species' && verb === 'GET') {
    const level = levelFor(state.exp)
    return CATALOG.map((row) => ({
      ...row,
      unlocked: level >= row.unlock_level,
      owned: Boolean(ownedBy(state, row.asset_id)),
    }))
  }
  if (route === '/shop' && verb === 'GET') return shopItems(state)
  if (route === '/story' && verb === 'GET') {
    const chapters = new Map<string, GardenSpecies[]>()
    for (const row of CATALOG) {
      if (!row.story_chapter) continue
      chapters.set(row.story_chapter, [...(chapters.get(row.story_chapter) ?? []), row])
    }
    const biomeLookup = new Map<string, GardenBiome>()
    for (const row of CATALOG) {
      for (const link of row.biome_links) {
        if (!biomeLookup.has(link.biome_key)) {
          biomeLookup.set(link.biome_key, {
            biome_key: link.biome_key,
            display_name: link.biome_key.replace(/([a-z])([A-Z])/g, '$1 $2'),
            tagline: null,
            description: null,
            is_secret: false,
            sort_order: 0,
            center_position: [0, 0, 0],
            camera_focus: [0, 0, 0],
            unlock_moment_threshold: null,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          })
        }
      }
    }
    return {
      chapters: [...chapters.entries()].map(([title, members], index) => {
        const biomeKeys = [...new Set(members.flatMap((row) => row.biome_links.map((l) => l.biome_key)))]
        const biomes = biomeKeys
          .map((key) => biomeLookup.get(key))
          .filter((row): row is GardenBiome => row !== undefined)
        return {
          chapter_key: `chapter.${index + 1}`,
          chapter_number: index + 1,
          title,
          tag: 'rootbound',
          body: members[0]?.lore ?? title,
          unlocked: members.some((member) => ownedBy(state, member.asset_id)),
          read: false,
          species: members,
          biomes,
        }
      }),
    } satisfies GardenStory
  }
  if (route === '/world' && verb === 'GET') {
    const owned = new Set(state.owned.map((row) => row.species_asset_id))
    return {
      current_biome_key: BIOME.biome_key,
      biomes: [
        {
          biome: BIOME,
          species: CATALOG,
          characters: [],
          placements: [...owned]
            .filter((assetId) => CATALOG.some((row) => row.asset_id === assetId))
            .map((assetId, index) => ({
              placement_id: index + 1,
              species_asset_id: assetId,
              placement_slot: CATALOG.find((row) => row.asset_id === assetId)?.category ?? 'tree',
              position_x: index % 3,
              position_y: 0,
              position_z: Math.floor(index / 3),
              rotation_y: 0,
              scale: 1,
              sort_order: index,
            })),
        },
      ],
    } satisfies GardenWorld
  }
  if (route === '/moments' && verb === 'GET') return state.ledger
  if (route === '/items' && verb === 'POST') {
    const assetId = String(body.species_asset_id ?? '')
    const entry = CATALOG.find((row) => row.asset_id === assetId)
    if (!entry) throw new Error('Unknown species')
    const shelf = dailyShopSelection(CATALOG.filter((row) => !row.is_secret))
    if (!shelf.some((row) => row.asset_id === assetId)) {
      throw new Error("Not in today's shop")
    }
    if (ownedBy(state, assetId)) throw new Error('Species already owned')
    if (levelFor(state.exp) < entry.unlock_level) throw new Error('Level locked')
    if (state.balance < entry.cost_moments) throw new Error('Not enough Moments')
    state.balance -= entry.cost_moments
    state.owned.push({
      species_asset_id: assetId,
      growth_moments: 0,
      acquired_at: new Date().toISOString(),
    })
    saveState(state)
    return { purchased: true, species_asset_id: assetId, moments_spent: entry.cost_moments }
  }
  const careMatch = route.match(/^\/items\/([^/]+)\/care$/)
  if (careMatch && verb === 'POST') {
    const assetId = decodeURIComponent(careMatch[1] ?? '')
    const supply = String(body.supply ?? 'water') as GardenSupply
    const row = ownedBy(state, assetId)
    if (!row) throw new Error('Species not owned')
    if (supply === 'water' && state.water <= 0) throw new Error('No water left')
    if (supply === 'food' && state.food <= 0) throw new Error('No food left')
    if (supply === 'water') state.water -= 1
    else state.food -= 1
    state.care_today += 1
    const moments = state.moments_today < DAILY_MOMENTS ? 1 : 0
    state.moments_today += moments
    // Care EXP scales with the species' current level: 2 per species level.
    const speciesLevel = speciesLevelFor(row.growth_moments)
    const careExp = 2 * speciesLevel
    row.growth_moments += 6
    state.exp += careExp
    credit(state, moments, 'todo_completion', `Cared for ${assetId}`)
    saveState(state)
    return {
      applied: true,
      species_asset_id: assetId,
      supply,
      growth: 6,
      exp: careExp,
      species_level: speciesLevel,
      moments_awarded: moments,
      balance: state.balance,
    }
  }
  const sellMatch = route.match(/^\/items\/([^/]+)\/sell$/)
  if (sellMatch && verb === 'POST') {
    const assetId = decodeURIComponent(sellMatch[1] ?? '')
    const entry = CATALOG.find((row) => row.asset_id === assetId)
    if (!entry) throw new Error('Unknown species')
    if (entry.is_secret) throw new Error('Secret Relics cannot be sold')
    const index = state.owned.findIndex((row) => row.species_asset_id === assetId)
    if (index < 0) throw new Error('Species not owned')
    state.owned.splice(index, 1)
    credit(state, entry.sell_value, 'bonus', `Sold ${entry.display_name}`)
    saveState(state)
    return { sold: true, species_asset_id: assetId, moments_credited: entry.sell_value }
  }
  const unequipItemMatch = route.match(/^\/items\/([^/]+)\/unequip$/)
  if (unequipItemMatch && verb === 'POST') {
    const assetId = decodeURIComponent(unequipItemMatch[1] ?? '')
    if (state.equipment.tree === assetId) state.equipment.tree = null
    if (state.equipment.pet === assetId) state.equipment.pet = null
    saveState(state)
    return { unequipped: true, removed_placements: 0 }
  }
  if (route === '/supplies/restock' && verb === 'POST') {
    const supply = String(body.supply ?? 'water') as GardenSupply
    if (supply !== 'water' && supply !== 'food') throw new Error('Unknown supply')
    const currency = String(body.currency ?? 'moments')
    const cost = currency === 'points' ? 2 : 3
    if (currency === 'points' ? state.points < cost : state.balance < cost) {
      throw new Error('Not enough currency')
    }
    if (currency === 'points') state.points -= cost
    else state.balance -= cost
    state[supply] += 5
    saveState(state)
    return { restocked: true, supply, amount: 5, currency, cost, balance: state.balance }
  }
  if (route === '/backpack/upgrade' && verb === 'POST') {
    if (state.backpack_tier >= 4) throw new Error('Backpack already at max tier')
    const cost = state.backpack_tier * 5
    if (state.points < cost) throw new Error('Not enough Points')
    state.points -= cost
    state.backpack_tier += 1
    saveState(state)
    return { upgraded: true, backpack_tier: state.backpack_tier, cost }
  }
  if (route === '/equipment' && verb === 'PUT') {
    const slot = String(body.slot ?? 'tree')
    const assetId = String(body.species_asset_id ?? '')
    if (slot !== 'tree' && slot !== 'pet') throw new Error('Unknown slot')
    if (!ownedBy(state, assetId)) throw new Error('Species not owned')
    const entry = CATALOG.find((row) => row.asset_id === assetId)
    if (entry && entry.category !== slot) {
      throw new Error(`${entry.display_name} is a ${entry.category}; use the ${entry.category} slot`)
    }
    // A species may live in one slot only; clear the other one.
    if (slot === 'tree' && state.equipment.pet === assetId) state.equipment.pet = null
    if (slot === 'pet' && state.equipment.tree === assetId) state.equipment.tree = null
    state.equipment[slot] = assetId
    saveState(state)
    return { equipped_tree_asset_id: state.equipment.tree, equipped_pet_asset_id: state.equipment.pet }
  }
  const unequipSlotMatch = route.match(/^\/equipment\/(tree|pet)$/)
  if (unequipSlotMatch && verb === 'DELETE') {
    const slot = unequipSlotMatch[1] as 'tree' | 'pet'
    state.equipment[slot] = null
    saveState(state)
    return { equipped_tree_asset_id: state.equipment.tree, equipped_pet_asset_id: state.equipment.pet }
  }
  if (route === '/streak' && verb === 'POST') {
    if (state.streak_last_date === today()) {
      return { claimed: false, already_claimed: true, streak_days: state.streak_days }
    }
    state.streak_days += 1
    state.streak_last_date = today()
    const reward = Math.min(1 + Math.floor(state.streak_days / 7), 5)
    credit(state, reward, 'daily_streak', `Day ${state.streak_days} streak`)
    state.exp += 5
    saveState(state)
    return {
      claimed: true,
      streak_day: state.streak_days,
      streak_days: state.streak_days,
      moments_reward: reward,
      exp_reward: 5,
      progression: progression(state),
    }
  }

  throw new Error(`Demo Garden route not implemented: ${verb} ${path}`)
}

export { CATALOG as DEMO_GARDEN_SPECIES, MOMENT_CAP }
