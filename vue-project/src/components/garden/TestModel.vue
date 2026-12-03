<script setup lang="ts">
import GardenModelThumb from './GardenModelThumb.vue'

const treeSrc = '/models/trees/tree_secret_rootbound.glb'
const petSrc = '/models/pets/pet_secret_meadow.glb'
</script>

<template>
  <div class="grid grid-cols-2 gap-4">
    <div class="relative aspect-square">
      <GardenModelThumb :src="treeSrc" alt="Rootbound tree" />
    </div>
    <div class="relative aspect-square">
      <GardenModelThumb :src="petSrc" alt="Meadow pet" />
    </div>
  </div>
</template>
