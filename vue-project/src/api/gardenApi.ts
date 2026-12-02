import axios from 'axios'

import { API_BASE_URL } from '../lib/http'
import { handleGardenDemo } from '../lib/garden-demo'
import type {
  GardenCareResult,
  GardenCurrency,
  GardenEquipmentResponse,
  GardenMomentTransaction,
  GardenProfilePatch,
  GardenPurchaseResult,
  GardenRestockResult,
  GardenSellResult,
  GardenShopItem,
  GardenSpecies,
  GardenState,
  GardenStreakResult,
  GardenStory,
  GardenSupply,
  GardenUserSpecies,
  GardenWorld,
} from '../types/garden'

export interface GardenApiMode {
  token?: string | null
  demo?: boolean
}

// Test/staging seam: the smoke test points the client at a local server.
let baseUrlOverride: string | null = null

export function setGardenBaseUrl(url: string | null): void {
  baseUrlOverride = url
}

type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

async function request<T>(
  mode: GardenApiMode,
  method: Method,
  path: string,
  body?: object,
): Promise<T> {
  if (mode.demo) {
    return (await handleGardenDemo(
      `/garden${path}`,
      method,
      (body ?? {}) as Record<string, unknown>,
      new URLSearchParams(),
    )) as T
  }

  const response = await axios.request<T>({
    baseURL: `${baseUrlOverride ?? API_BASE_URL}/garden`,
    url: path,
    method,
    data: body,
    timeout: 15000,
    headers:
      mode.token && !mode.demo
        ? { Authorization: `Bearer ${mode.token}` }
        : undefined,
  })
  return response.data
}

export const gardenApi = {
  state: (mode: GardenApiMode) => request<GardenState>(mode, 'GET', '/state'),
  updateState: (mode: GardenApiMode, patch: GardenProfilePatch) =>
    request<{ profile: GardenState['profile']; progression: GardenState['progression'] }>(
      mode,
      'PATCH',
      '/state',
      patch,
    ),
  species: (mode: GardenApiMode) => request<GardenSpecies[]>(mode, 'GET', '/species'),
  shop: (mode: GardenApiMode) => request<GardenShopItem[]>(mode, 'GET', '/shop'),
  world: (mode: GardenApiMode) => request<GardenWorld>(mode, 'GET', '/world'),
  story: (mode: GardenApiMode) => request<GardenStory>(mode, 'GET', '/story'),
  moments: (mode: GardenApiMode) =>
    request<GardenMomentTransaction[]>(mode, 'GET', '/moments'),

  buy: (mode: GardenApiMode, speciesAssetId: string) =>
    request<GardenPurchaseResult>(mode, 'POST', '/items', {
      species_asset_id: speciesAssetId,
    }),
  care: (mode: GardenApiMode, speciesAssetId: string, supply: GardenSupply) =>
    request<GardenCareResult>(mode, 'POST', `/items/${speciesAssetId}/care`, { supply }),
  sell: (mode: GardenApiMode, speciesAssetId: string) =>
    request<GardenSellResult>(mode, 'POST', `/items/${speciesAssetId}/sell`),
  unequipItem: (mode: GardenApiMode, speciesAssetId: string) =>
    request<{ unequipped: boolean; removed_placements: number }>(
      mode,
      'POST',
      `/items/${speciesAssetId}/unequip`,
    ),

  restock: (mode: GardenApiMode, supply: GardenSupply, currency: GardenCurrency) =>
    request<GardenRestockResult>(mode, 'POST', '/supplies/restock', { supply, currency }),
  upgradeBackpack: (mode: GardenApiMode) =>
    request<{ upgraded: boolean; backpack_tier?: number; cost?: number; reason?: string }>(
      mode,
      'POST',
      '/backpack/upgrade',
    ),

  equip: (mode: GardenApiMode, slot: 'tree' | 'pet', speciesAssetId: string) =>
    request<GardenEquipmentResponse>(mode, 'PUT', '/equipment', {
      slot,
      species_asset_id: speciesAssetId,
    }),
  unequip: (mode: GardenApiMode, slot: 'tree' | 'pet') =>
    request<GardenEquipmentResponse>(mode, 'DELETE', `/equipment/${slot}`),

  claimStreak: (mode: GardenApiMode) => request<GardenStreakResult>(mode, 'POST', '/streak'),
}

export type GardenApi = typeof gardenApi

export type { GardenUserSpecies }
