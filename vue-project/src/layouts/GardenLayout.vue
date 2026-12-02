<script setup lang="ts">
import GardenFooter from '../components/garden/GardenFooter.vue'
import GardenNavbar from '../components/garden/GardenNavbar.vue'
import { useGardenTheme } from '../lib/garden-theme'

const { dark } = useGardenTheme()
</script>

<template>
  <div class="garden-shell min-h-screen bg-canvas font-ui text-ink" :class="{ dark }">
    <a
      href="#garden-main"
      class="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:border-2 focus:border-ink focus:bg-lime focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-ink"
    >
      Skip to content
    </a>
    <GardenNavbar />
    <main id="garden-main" class="flex-1">
      <router-view />
    </main>
    <GardenFooter />
  </div>
</template>
