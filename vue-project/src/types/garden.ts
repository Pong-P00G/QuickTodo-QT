/** Wire types for the Garden API (`server/src/api/v1/garden.py`). */

export type GardenCategory = 'tree' | 'pet'
export type GardenRarity = 'common' | 'uncommon' | 'rare' | 'epic' | 'legendary' | 'secret'
export type GardenSupply = 'water' | 'food'
export type GardenCurrency = 'moments' | 'points'

export interface GardenGrowthStage {
  asset_id: string
  species_asset_id: string
  stage_index: number
  stage_key: string
  display_name: string
  moment_threshold: number
  model_path: string
  short_description: string | null
  lore: string | null
  voxel_count: number | null
  vertex_count: number | null
  face_count: number | null
  dimensions: number[]
  secret_design: boolean
  metadata_json: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface GardenSpeciesBiomeLink {
  biome_key: string
  species_asset_id: string
  is_primary: boolean
  sort_order: number
  created_at: string
}

export interface GardenSpecies {
  asset_id: string
  display_name: string
  category: GardenCategory
  rarity: GardenRarity
  is_secret: boolean
  is_starter: boolean
  short_description: string | null
  lore: string | null
  story_chapter: string | null
  model_path: string
  default_world_x: number | null
  default_world_y: number | null
  default_world_z: number | null
  voxel_count: number | null
  unlock_level: number
  cost_moments: number
  cost_points: number
  sell_value: number
  metadata_json: Record<string, unknown>
  is_enabled: boolean
  sort_order: number
  growth_stages: GardenGrowthStage[]
  biome_links: GardenSpeciesBiomeLink[]
  created_at: string
  updated_at: string
  /** Only on `GET /garden/species`. */
  unlocked?: boolean
  owned?: boolean
}

export interface GardenSpeciesProgress {
  user_id: number
  species_asset_id: string
  growth_moments: number
  last_grown_at: string | null
  last_care_at: string | null
  created_at: string
  updated_at: string
}

export interface GardenUserSpecies {
  user_id: number
  species_asset_id: string
  acquisition_type: string
  acquired_at: string
  is_favorite: boolean
  acquisition_data: Record<string, unknown>
  progress: GardenSpeciesProgress | null
  /** Species level: 5 per growth stage (stage 1 = 5, Elder = 40). */
  species_level?: number
}

export interface GardenSupplies {
  water: number
  food: number
  [key: string]: number
}

export interface GardenProgression {
  level: number
  title: string
  exp: number
  exp_into_level: number
  exp_for_level: number
  exp_to_next: number
  points: number
  moments_total: number
  moments_today: number
  moments_cap: number
  moments_available_today: number
  care_today: number
  supplies: GardenSupplies
  backpack_tier: number
  backpack_capacity: number
  streak_days: number
  streak_bonus_tomorrow: number
  secret_pity: number
  next_title: string | null
  next_title_level: number | null
}

export interface GardenProfile {
  user_id: number
  current_biome_key: string
  exp: number
  points: number
  moments_total: number
  moments_today: number
  care_today: number
  streak_days: number
  secret_pity: number
  backpack_tier: number
  water: number
  food: number
  settings: Record<string, unknown>
  display_name?: string
  [key: string]: unknown
}

export interface GardenEquipment {
  tree: string | null
  pet: string | null
}

export interface GardenState {
  profile: GardenProfile
  progression: GardenProgression
  equipment: GardenEquipment
  moments_balance: number
  owned_species: GardenUserSpecies[]
}

export interface GardenShopItem {
  item_key: string
  species_asset_id: string
  name: string
  description: string | null
  kind: GardenCategory
  rarity: GardenRarity
  price_moments: number
  price_points: number
  unlock_level: number
  unlocked: boolean
}

export interface GardenBiome {
  biome_key: string
  display_name: string
  tagline: string | null
  description: string | null
  is_secret: boolean
  sort_order: number
  center_position: number[]
  camera_focus: number[]
  unlock_moment_threshold: number | null
  created_at: string
  updated_at: string
}

export interface GardenCharacter {
  character_id: string
  display_name: string
  character_role: string
  short_description: string | null
  lore: string | null
  model_path: string
  default_biome_key: string | null
  default_world_position: number[]
  is_active: boolean
  metadata_json: Record<string, unknown>
}

export interface GardenWorldPlacement {
  placement_id: number
  species_asset_id: string
  placement_slot: GardenCategory
  position_x: number
  position_y: number
  position_z: number
  rotation_y: number
  scale: number
  sort_order: number
}

export interface GardenWorldBiome {
  biome: GardenBiome
  species: GardenSpecies[]
  characters: GardenCharacter[]
  placements: GardenWorldPlacement[]
}

export interface GardenWorld {
  current_biome_key: string
  biomes: GardenWorldBiome[]
}

export interface GardenStoryChapter {
  chapter_key: string
  chapter_number: number
  title: string
  tag: string | null
  body: string
  unlocked: boolean
  read: boolean
  species: GardenSpecies[]
  biomes: GardenBiome[]
}

export interface GardenStory {
  chapters: GardenStoryChapter[]
}

export interface GardenMomentTransaction {
  moment_transaction_id: number
  user_id: number
  todo_id: number | null
  amount: number
  source_type: string
  idempotency_key: string
  description: string | null
  metadata_json: Record<string, unknown>
  created_at: string
}

export interface GardenPurchaseResult {
  purchased: boolean
  species_asset_id: string
  moments_spent?: number
  points_spent?: number
  reason?: string
  unlock_level?: number
  balance?: number
}

export interface GardenCareResult {
  applied: boolean
  species_asset_id: string
  supply: GardenSupply
  growth?: number
  exp?: number
  species_level?: number
  moments_awarded?: number
  stage_index?: number
  balance?: number
  reason?: string
  no_supply?: boolean
}

export interface GardenSellResult {
  sold: boolean
  species_asset_id: string
  moments_credited?: number
  reason?: string
}

export interface GardenRestockResult {
  restocked: boolean
  supply: GardenSupply
  amount?: number
  currency?: GardenCurrency
  cost?: number
  balance?: number
  reason?: string
}

export interface GardenEquipmentResponse {
  equipped_tree_asset_id: string | null
  equipped_pet_asset_id: string | null
}

export interface GardenStreakResult {
  claimed: boolean
  already_claimed?: boolean
  streak_days?: number
  streak_day?: number
  moments_reward?: number
  exp_reward?: number
  progression?: GardenProgression
}

export interface GardenProfilePatch {
  current_biome_key?: string
  settings?: Record<string, unknown>
}
