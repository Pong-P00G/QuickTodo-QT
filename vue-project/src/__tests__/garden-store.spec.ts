/**
 * Smoke test: drives the real Pinia garden store and the axios client against
 * a running HTTP server (node:http) that mirrors `/garden/*` responses.
 *
 * It verifies the wiring, not the server's game rules: bearer auth is sent on
 * every call, state/catalog/shop/world/story load, and mutating actions
 * (buy, care, equip, streak) round-trip and refresh the store.
 */
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http'
import type { AddressInfo } from 'node:net'

import { createPinia, setActivePinia } from 'pinia'
import { afterAll, beforeAll, expect, it } from 'vitest'

import { setGardenBaseUrl } from '../api/gardenApi'
import { useAuthStore } from '../stores/auth'
import type { AuthUser } from '../lib/types'
import { useGardenStore } from '../stores/garden'
import type {
  GardenGrowthStage,
  GardenSpecies,
  GardenState,
  GardenStory,
  GardenWorld,
} from '../types/garden'

const TOKEN = 'smoke-token'
const NOW = '2026-11-29T12:00:00Z'

function stage(
  speciesAssetId: string,
  index: number,
  threshold: number,
  name: string,
): GardenGrowthStage {
  return {
    asset_id: `growth.${speciesAssetId}.${index}`,
    species_asset_id: speciesAssetId,
    stage_index: index,
    stage_key: name.toLowerCase(),
    display_name: name,
    moment_threshold: threshold,
    model_path: `/garden/models/growth/${speciesAssetId.replace('.', '_')}_${index}.glb`,
    short_description: null,
    lore: null,
    voxel_count: null,
    vertex_count: null,
    face_count: null,
    dimensions: [],
    secret_design: false,
    metadata_json: {},
    created_at: NOW,
    updated_at: NOW,
  }
}

function makeSpecies(
  assetId: string,
  name: string,
  category: 'tree' | 'pet',
  cost: number,
): GardenSpecies {
  return {
    asset_id: assetId,
    display_name: name,
    category,
    rarity: 'common',
    is_secret: false,
    is_starter: true,
    short_description: `${name} for the smoke test.`,
    lore: null,
    story_chapter: 'Smoke Chapter',
    model_path: `/garden/models/species/${assetId.replace('.', '_')}.glb`,
    default_world_x: null,
    default_world_y: null,
    default_world_z: null,
    voxel_count: null,
    unlock_level: 1,
    cost_moments: cost,
    cost_points: 0,
    sell_value: Math.floor(cost / 2),
    metadata_json: {},
    is_enabled: true,
    sort_order: 0,
    growth_stages: [stage(assetId, 1, 0, `${name} Seed`), stage(assetId, 2, 30, `${name} Elder`)],
    biome_links: [
      {
        biome_key: 'rootbound',
        species_asset_id: assetId,
        is_primary: true,
        sort_order: 0,
        created_at: NOW,
      },
    ],
    created_at: NOW,
    updated_at: NOW,
  }
}

const CATALOG = [
  makeSpecies('tree.pine', 'Pine', 'tree', 5),
  makeSpecies('pet.fox', 'Fox', 'pet', 9),
]

const authorized: string[] = []
const calls: Array<{ method: string; path: string }> = []

function send(response: ServerResponse, status: number, body: unknown): void {
  response.writeHead(status, {
    'content-type': 'application/json',
    // jsdom runs the requests through XHR, so the smoke server answers CORS.
    'access-control-allow-origin': '*',
    'access-control-allow-headers': 'authorization, content-type',
    'access-control-allow-methods': 'GET,POST,PUT,PATCH,DELETE,OPTIONS',
  })
  response.end(JSON.stringify(body))
}

async function readBody(request: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = []
  for await (const chunk of request) chunks.push(chunk as Buffer)
  if (!chunks.length) return {}
  return JSON.parse(Buffer.concat(chunks).toString('utf8')) as Record<string, unknown>
}

function progression() {
  return {
    level: 1,
    title: 'Seedling',
    exp: 0,
    exp_into_level: 0,
    exp_for_level: 75,
    exp_to_next: 75,
    points: 0,
    moments_total: 0,
    moments_today: 0,
    moments_cap: 8,
    moments_available_today: 8,
    care_today: 0,
    supplies: { water: 10, food: 10 },
    backpack_tier: 1,
    backpack_capacity: 12,
    streak_days: 0,
    streak_bonus_tomorrow: 1,
    secret_pity: 0,
    next_title: 'Sprout Tender',
    next_title_level: 3,
  }
}

function stateSnapshot(): GardenState {
  return {
    profile: {
      user_id: 1,
      current_biome_key: 'rootbound',
      exp: 0,
      points: 0,
      moments_total: 0,
      moments_today: 0,
      care_today: 0,
      streak_days: 0,
      secret_pity: 0,
      backpack_tier: 1,
      water: 10,
      food: 10,
      settings: {},
      display_name: 'Smoke Gardener',
    },
    progression: progression(),
    equipment: { ...equipment },
    moments_balance: balance,
    owned_species: owned.map((row) => ({
      user_id: 1,
      species_asset_id: row.species_asset_id,
      acquisition_type: 'purchase',
      acquired_at: NOW,
      is_favorite: false,
      acquisition_data: {},
      progress: {
        user_id: 1,
        species_asset_id: row.species_asset_id,
        growth_moments: row.growth_moments,
        last_grown_at: null,
        last_care_at: null,
        created_at: NOW,
        updated_at: NOW,
      },
    })),
  }
}

let balance = 20
let owned: Array<{ species_asset_id: string; growth_moments: number }> = []
let equipment: { tree: string | null; pet: string | null } = { tree: null, pet: null }

async function handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
  const method = (request.method ?? 'GET').toUpperCase()
  const path = (request.url ?? '/').split('?')[0] ?? '/'

  if (method === 'OPTIONS') {
    send(response, 204, {})
    return
  }

  if (request.headers.authorization !== `Bearer ${TOKEN}`) {
    send(response, 401, { detail: 'Not authenticated' })
    return
  }
  authorized.push(request.headers.authorization)
  calls.push({ method, path })

  if (method === 'GET' && path === '/garden/state') return send(response, 200, stateSnapshot())

  if (method === 'GET' && path === '/garden/species') {
    return send(
      response,
      200,
      CATALOG.map((row) => ({
        ...row,
        unlocked: true,
        owned: owned.some((entry) => entry.species_asset_id === row.asset_id),
      })),
    )
  }

  if (method === 'GET' && path === '/garden/shop') {
    return send(
      response,
      200,
      CATALOG.map((row) => ({
        item_key: `seed.${row.asset_id.split('.')[1]}`,
        species_asset_id: row.asset_id,
        name: row.display_name,
        description: row.short_description,
        kind: row.category,
        rarity: row.rarity,
        price_moments: row.cost_moments,
        price_points: 0,
        unlock_level: 1,
        unlocked: true,
      })),
    )
  }

  if (method === 'GET' && path === '/garden/world') {
    const world: GardenWorld = {
      current_biome_key: 'rootbound',
      biomes: [
        {
          biome: {
            biome_key: 'rootbound',
            display_name: 'Rootbound Woods',
            tagline: null,
            description: null,
            is_secret: false,
            sort_order: 0,
            center_position: [0, 0, 0],
            camera_focus: [0, 0, 0],
            unlock_moment_threshold: null,
            created_at: NOW,
            updated_at: NOW,
          },
          species: CATALOG,
          characters: [],
          placements: owned.map((row, index) => ({
            placement_id: index + 1,
            species_asset_id: row.species_asset_id,
            placement_slot: row.species_asset_id.startsWith('pet.') ? 'pet' : 'tree',
            position_x: index,
            position_y: 0,
            position_z: 0,
            rotation_y: 0,
            scale: 1,
            sort_order: index,
          })),
        },
      ],
    }
    return send(response, 200, world)
  }

  if (method === 'GET' && path === '/garden/story') {
    const story: GardenStory = {
      chapters: [
        {
          chapter_key: 'chapter.smoke',
          chapter_number: 1,
          title: 'Smoke Chapter',
          tag: 'rootbound',
          body: 'A chapter for the smoke test.',
          unlocked: owned.length > 0,
          read: false,
          species: CATALOG,
          biomes: [
            {
              biome_key: 'rootbound',
              display_name: 'Rootbound Woods',
              tagline: null,
              description: null,
              is_secret: false,
              sort_order: 0,
              center_position: [0, 0, 0],
              camera_focus: [0, 0, 0],
              unlock_moment_threshold: null,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
          ],
        },
      ],
    }
    return send(response, 200, story)
  }

  if (method === 'GET' && path === '/garden/moments') return send(response, 200, [])

  if (method === 'POST' && path === '/garden/items') {
    const body = await readBody(request)
    const assetId = String(body.species_asset_id ?? '')
    const entry = CATALOG.find((row) => row.asset_id === assetId)
    if (!entry) return send(response, 404, { detail: 'Unknown species' })
    if (owned.some((row) => row.species_asset_id === assetId)) {
      return send(response, 409, { detail: 'Species already owned' })
    }
    if (balance < entry.cost_moments) return send(response, 400, { detail: 'Not enough Moments' })
    balance -= entry.cost_moments
    owned = [...owned, { species_asset_id: assetId, growth_moments: 0 }]
    return send(response, 200, {
      purchased: true,
      species_asset_id: assetId,
      moments_spent: entry.cost_moments,
    })
  }

  const care = path.match(/^\/garden\/items\/([^/]+)\/care$/)
  if (method === 'POST' && care) {
    const assetId = decodeURIComponent(care[1] ?? '')
    const row = owned.find((entry) => entry.species_asset_id === assetId)
    if (!row) return send(response, 404, { detail: 'Species not owned' })
    const body = await readBody(request)
    row.growth_moments += 6
    balance += 1
    return send(response, 200, {
      applied: true,
      species_asset_id: assetId,
      supply: body.supply ?? 'water',
      growth: 6,
      moments_awarded: 1,
      balance,
    })
  }

  if (method === 'PUT' && path === '/garden/equipment') {
    const body = await readBody(request)
    const slot = String(body.slot ?? 'tree') as 'tree' | 'pet'
    const assetId = String(body.species_asset_id ?? '')
    if (!owned.some((row) => row.species_asset_id === assetId)) {
      return send(response, 404, { detail: 'Species not owned' })
    }
    equipment = { ...equipment, [slot]: assetId }
    return send(response, 200, {
      equipped_tree_asset_id: equipment.tree,
      equipped_pet_asset_id: equipment.pet,
    })
  }

  if (method === 'POST' && path === '/garden/streak') {
    return send(response, 200, {
      claimed: true,
      streak_day: 1,
      streak_days: 1,
      moments_reward: 1,
      exp_reward: 5,
      progression: progression(),
    })
  }

  send(response, 404, { detail: `Unhandled ${method} ${path}` })
}

let server: Server

beforeAll(async () => {
  server = createServer((request, response) => {
    void handle(request, response).catch((error: unknown) => {
      send(response, 500, { detail: error instanceof Error ? error.message : 'Server error' })
    })
  })
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
  const address = server.address() as AddressInfo
  setGardenBaseUrl(`http://127.0.0.1:${address.port}`)
})

afterAll(async () => {
  setGardenBaseUrl(null)
  await new Promise<void>((resolve, reject) =>
    server.close((error) => (error ? reject(error) : resolve())),
  )
})

it('drives the garden store against a running garden API', async () => {
  setActivePinia(createPinia())
  const auth = useAuthStore()
  const user: AuthUser = {
    user_id: 1,
    email: 'smoke@example.com',
    username: 'smoke',
    photo_url: null,
    role: 'user',
    is_active: true,
    is_verified: true,
    last_login: null,
    created_at: NOW,
    updated_at: NOW,
  }
  auth.user = user
  auth.accessToken = TOKEN
  auth.demoMode = false

  const garden = useGardenStore()

  await garden.load()
  expect(garden.error).toBeNull()
  expect(garden.progression?.level).toBe(1)
  expect(garden.catalog.map((row) => row.asset_id)).toEqual(['tree.pine', 'pet.fox'])
  expect(garden.momentsAvailable).toBe(20)

  await garden.loadShop()
  expect(garden.shop.map((item) => item.item_key)).toEqual(['seed.pine', 'seed.fox'])

  const purchase = await garden.buy('tree.pine')
  expect(purchase?.purchased).toBe(true)
  expect(garden.momentsAvailable).toBe(15)
  expect(garden.ownedSpecies).toHaveLength(1)
  expect(garden.ownedSpecies[0]?.species.display_name).toBe('Pine')

  const careResult = await garden.care('tree.pine', 'water')
  expect(careResult?.applied).toBe(true)
  expect(garden.ownedSpecies[0]?.progress_moments).toBe(6)
  expect(garden.stageOf('tree.pine')?.display_name).toBe('Pine Seed')

  await garden.equipSlot('tree', 'tree.pine')
  expect(garden.state?.equipment.tree).toBe('tree.pine')
  expect(garden.isEquipped('tree.pine')).toBe(true)

  await garden.loadWorld()
  expect(garden.world?.biomes[0]?.placements[0]?.species_asset_id).toBe('tree.pine')

  await garden.loadStory()
  expect(garden.story?.chapters[0]?.unlocked).toBe(true)

  const streak = await garden.claimStreak()
  expect(streak?.claimed).toBe(true)

  const failure = await garden.buy('tree.missing')
  expect(failure).toBeNull()
  expect(garden.error).toBe('Unknown species')

  expect(authorized.length).toBeGreaterThan(0)
  expect(authorized.every((value) => value === `Bearer ${TOKEN}`)).toBe(true)
  expect(calls).toContainEqual({ method: 'POST', path: '/garden/items' })
  expect(calls).toContainEqual({ method: 'PUT', path: '/garden/equipment' })
})
