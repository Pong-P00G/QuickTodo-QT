import axios from 'axios'
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { gardenApi, type GardenApiMode } from '../api/gardenApi'
import { useAuthStore } from './auth'
import type {
  GardenCurrency,
  GardenGrowthStage,
  GardenMomentTransaction,
  GardenShopItem,
  GardenSpecies,
  GardenState,
  GardenStory,
  GardenSupply,
  GardenUserSpecies,
  GardenWorld,
} from '../types/garden'

export interface GardenCareItem {
  item_key: 'water' | 'food'
  supply: GardenSupply
  label: string
  glyph: string
  amount: number
}

/** A owned species joined with its catalog row for display. */
export interface GardenOwnedPlant extends GardenUserSpecies {
  species: GardenSpecies
  progress_moments: number
}

function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)?.detail
    if (typeof detail === 'string') return detail
    return error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong in the Garden'
}

export const useGardenStore = defineStore('garden', () => {
  const auth = useAuthStore()

  const state = ref<GardenState | null>(null)
  const catalog = ref<GardenSpecies[]>([])
  const shop = ref<GardenShopItem[]>([])
  const world = ref<GardenWorld | null>(null)
  const story = ref<GardenStory | null>(null)
  const moments = ref<GardenMomentTransaction[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const busy = ref<string | null>(null)

  const mode = computed<GardenApiMode>(() => ({
    token: auth.accessToken,
    demo: auth.demoMode,
  }))

  const profile = computed(() => state.value?.profile ?? null)
  const progression = computed(() => state.value?.progression ?? null)
  const momentsAvailable = computed(() => state.value?.moments_balance ?? 0)
  const equipment = computed(
    () => state.value?.equipment ?? { tree: null, pet: null },
  )
  const equippedTree = computed(() => equipment.value.tree)
  const equippedPet = computed(() => equipment.value.pet)

  const speciesById = computed(() => {
    const map = new Map<string, GardenSpecies>()
    for (const row of catalog.value) map.set(row.asset_id, row)
    return map
  })

  const ownedSpecies = computed<GardenOwnedPlant[]>(() =>
    (state.value?.owned_species ?? [])
      .map((row) => {
        const species = speciesById.value.get(row.species_asset_id)
        return species
          ? {
              ...row,
              species,
              progress_moments: row.progress?.growth_moments ?? 0,
            }
          : null
      })
      .filter((row): row is GardenOwnedPlant => row !== null),
  )

  const trees = computed(() => ownedSpecies.value.filter((row) => row.species.category === 'tree'))
  const pets = computed(() => ownedSpecies.value.filter((row) => row.species.category === 'pet'))

  const supplies = computed(() => progression.value?.supplies ?? { water: 0, food: 0 })
  const careItems = computed<GardenCareItem[]>(() => [
    {
      item_key: 'water',
      supply: 'water',
      label: 'Spring water',
      glyph: '💧',
      amount: supplies.value.water ?? 0,
    },
    {
      item_key: 'food',
      supply: 'food',
      label: 'Compost',
      glyph: '🌾',
      amount: supplies.value.food ?? 0,
    },
  ])

  function speciesFor(assetId: string): GardenSpecies | null {
    return speciesById.value.get(assetId) ?? null
  }

  function stageAt(species: GardenSpecies | null, growthMoments: number): GardenGrowthStage | null {
    if (!species || !species.growth_stages.length) return null
    const stages = [...species.growth_stages].sort((a, b) => a.stage_index - b.stage_index)
    let current = stages[0] ?? null
    for (const stage of stages) {
      if (growthMoments >= stage.moment_threshold) current = stage
    }
    return current
  }

  function nextStageAt(
    species: GardenSpecies | null,
    growthMoments: number,
  ): GardenGrowthStage | null {
    if (!species) return null
    const stages = [...species.growth_stages].sort((a, b) => a.stage_index - b.stage_index)
    return stages.find((stage) => stage.moment_threshold > growthMoments) ?? null
  }

  function stageOf(assetId: string): GardenGrowthStage | null {
    const row = ownedSpecies.value.find((plant) => plant.species_asset_id === assetId)
    return stageAt(speciesFor(assetId), row?.progress_moments ?? 0)
  }

  /** Five species levels per growth stage; the server value wins when present. */
  const SPECIES_LEVELS_PER_STAGE = 5

  function speciesLevelOf(assetId: string): number {
    const row = ownedSpecies.value.find((plant) => plant.species_asset_id === assetId)
    if (row?.species_level) return row.species_level
    return (stageOf(assetId)?.stage_index ?? 1) * SPECIES_LEVELS_PER_STAGE
  }

  function nextStageOf(assetId: string): GardenGrowthStage | null {
    const row = ownedSpecies.value.find((plant) => plant.species_asset_id === assetId)
    return nextStageAt(speciesFor(assetId), row?.progress_moments ?? 0)
  }

  function isEquipped(assetId: string): boolean {
    return equipment.value.tree === assetId || equipment.value.pet === assetId
  }

  async function load(): Promise<void> {
    if (!auth.isAuthenticated) return
    loading.value = true
    error.value = null
    try {
      // Sequential on purpose: both routes lazily create the profile, and two
      // first-time requests can race on the primary key.
      state.value = await gardenApi.state(mode.value)
      catalog.value = await gardenApi.species(mode.value)
    } catch (cause) {
      error.value = errorMessage(cause)
    } finally {
      loading.value = false
    }
  }

  async function loadShop(): Promise<void> {
    if (!auth.isAuthenticated) return
    loading.value = true
    error.value = null
    try {
      shop.value = await gardenApi.shop(mode.value)
    } catch (cause) {
      error.value = errorMessage(cause)
    } finally {
      loading.value = false
    }
  }

  async function loadWorld(): Promise<void> {
    if (!auth.isAuthenticated) return
    loading.value = true
    error.value = null
    try {
      world.value = await gardenApi.world(mode.value)
    } catch (cause) {
      error.value = errorMessage(cause)
    } finally {
      loading.value = false
    }
  }

  async function loadStory(): Promise<void> {
    if (!auth.isAuthenticated) return
    loading.value = true
    error.value = null
    try {
      story.value = await gardenApi.story(mode.value)
    } catch (cause) {
      error.value = errorMessage(cause)
    } finally {
      loading.value = false
    }
  }

  async function loadMoments(): Promise<void> {
    if (!auth.isAuthenticated) return
    try {
      moments.value = await gardenApi.moments(mode.value)
    } catch (cause) {
      error.value = errorMessage(cause)
    }
  }

  async function run<T>(key: string, action: () => Promise<T>): Promise<T | null> {
    busy.value = key
    error.value = null
    try {
      const result = await action()
      await load()
      return result
    } catch (cause) {
      error.value = errorMessage(cause)
      return null
    } finally {
      busy.value = null
    }
  }

  async function buy(speciesAssetId: string) {
    return run(`buy-${speciesAssetId}`, () => gardenApi.buy(mode.value, speciesAssetId))
  }

  async function care(speciesAssetId: string, supply: GardenSupply = 'water') {
    return run(`care-${speciesAssetId}`, () => gardenApi.care(mode.value, speciesAssetId, supply))
  }

  async function tend(speciesAssetId: string) {
    return run('tend', () => gardenApi.care(mode.value, speciesAssetId, 'water'))
  }

  async function sell(speciesAssetId: string) {
    return run(`sell-${speciesAssetId}`, () => gardenApi.sell(mode.value, speciesAssetId))
  }

  async function equipSlot(slot: 'tree' | 'pet', speciesAssetId: string) {
    return run(`equip-${slot}`, () => gardenApi.equip(mode.value, slot, speciesAssetId))
  }

  async function unequipSlot(slot: 'tree' | 'pet') {
    return run(`equip-${slot}`, () => gardenApi.unequip(mode.value, slot))
  }

  async function restock(supply: GardenSupply, currency: GardenCurrency = 'moments') {
    return run(`restock-${supply}`, () => gardenApi.restock(mode.value, supply, currency))
  }

  async function upgradeBackpack() {
    return run('backpack', () => gardenApi.upgradeBackpack(mode.value))
  }

  async function claimStreak() {
    return run('streak', () => gardenApi.claimStreak(mode.value))
  }

  async function setBiome(biomeKey: string) {
    return run(`biome-${biomeKey}`, () =>
      gardenApi.updateState(mode.value, { current_biome_key: biomeKey }),
    )
  }

  return {
    state,
    catalog,
    shop,
    world,
    story,
    moments,
    loading,
    error,
    busy,
    profile,
    progression,
    momentsAvailable,
    equipment,
    equippedTree,
    equippedPet,
    ownedSpecies,
    trees,
    pets,
    supplies,
    careItems,
    speciesById,
    speciesFor,
    stageOf,
    nextStageOf,
    speciesLevelOf,
    stageAt,
    nextStageAt,
    isEquipped,
    load,
    loadShop,
    loadWorld,
    loadStory,
    loadMoments,
    buy,
    care,
    tend,
    sell,
    equipSlot,
    unequipSlot,
    restock,
    upgradeBackpack,
    claimStreak,
    setBiome,
  }
})
