<script setup lang="ts">
import type { GardenSpecies } from '@/types/garden'
import GardenModelThumb from './GardenModelThumb.vue'

defineProps<{ species: GardenSpecies; selected?: boolean }>()
const emit = defineEmits<{ select: [species: GardenSpecies] }>()
const iconFor = (species: GardenSpecies) => species.category === 'tree' ? '✦' : '◆'
</script>

<template>
  <button class="species-card" :class="[`rarity-${species.rarity}`, { selected }]" @click="emit('select', species)">
    <span class="species-card__top"><span class="species-card__symbol">{{ iconFor(species) }}</span><span class="rarity-label">{{ species.rarity }}</span></span>
    <span class="species-card__name">{{ species.display_name }}</span>
    <span class="species-card__desc">{{ species.short_description }}</span>
    <span class="species-card__bottom"><span>{{ species.category === 'tree' ? 'TREE' : 'COMPANION' }}</span><span>VIEW MODEL ↗</span></span>
    <GardenModelThumb :src="species.model_path" :alt="species.display_name" class="species-card__model" />
  </button>
</template>

<style scoped>
.species-card__model {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
</style>
