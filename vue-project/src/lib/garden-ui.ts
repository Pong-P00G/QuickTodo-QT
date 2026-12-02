import type { GardenCategory, GardenRarity } from '../types/garden'

const RARITY_COLORS: Record<GardenRarity, string> = {
  common: '#8f9a7a',
  uncommon: '#4f9d69',
  rare: '#3b82f6',
  epic: '#8b5cf6',
  legendary: '#d97706',
  secret: '#e11d48',
}

export function rarityColor(rarity: string): string {
  return RARITY_COLORS[rarity as GardenRarity] ?? RARITY_COLORS.common
}

export function rarityLabel(rarity: string): string {
  return rarity.charAt(0).toUpperCase() + rarity.slice(1)
}

export function categoryLabel(category: GardenCategory): string {
  return category === 'pet' ? 'Companion' : 'Tree'
}

export function careGlyph(supply: 'water' | 'food'): string {
  return supply === 'water' ? '💧' : '🌾'
}

export function careVerb(supply: 'water' | 'food'): string {
  return supply === 'water' ? 'Water' : 'Feed'
}

export function formatMomentDate(value: string): string {
  return new Date(value).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function seasonGreeting(date = new Date()): string {
  const month = date.getMonth()
  if (month <= 1 || month === 11) return 'A quiet winter in the Grove'
  if (month <= 4) return 'New growth everywhere'
  if (month <= 7) return 'The Grove is in full bloom'
  return 'Harvest light and falling leaves'
}
