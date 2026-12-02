<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { DEMO_GARDEN_SPECIES } from '../../lib/garden-demo'
import { rarityColor, rarityLabel } from '../../lib/garden-ui'
import GardenModelThumb from '../../components/garden/GardenModelThumb.vue'
import ModelInspector from '../../components/garden/ModelInspector.vue'
import type { GardenRarity, GardenSpecies } from '../../types/garden'

const auth = useAuthStore()
const garden = useGardenStore()

const RARITY_ORDER: GardenRarity[] = [
  'common',
  'uncommon',
  'rare',
  'epic',
  'legendary',
  'secret',
]

const kind = ref<'all' | 'tree' | 'pet'>('all')
const rarity = ref<'all' | GardenRarity>('all')
const selected = ref<GardenSpecies | null>(null)

const species = computed(() =>
  auth.isAuthenticated && garden.catalog.length ? garden.catalog : DEMO_GARDEN_SPECIES,
)

const rows = computed(() =>
  species.value.filter(
    (row) =>
      (kind.value === 'all' || row.category === kind.value) &&
      (rarity.value === 'all' || row.rarity === rarity.value),
  ),
)

function toggleRarity(value: GardenRarity) {
  rarity.value = rarity.value === value ? 'all' : value
}

onMounted(() => {
  if (auth.isAuthenticated) void garden.load()
})

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const chip =
  'inline-flex items-center border-2 border-ink bg-surface px-3 py-1.5 text-[0.72rem] font-bold text-ink shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-y-px hover:bg-lime-wash hover:shadow-[3px_3px_0_var(--color-ink)]'
const activeChip = 'bg-lime shadow-[3px_3px_0_var(--color-ink)]'
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 py-6 sm:px-6">
    <header>
      <p :class="overline">The Bestiary</p>
      <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
        Every species in the Grove
      </h1>
      <p class="mt-1 max-w-2xl text-[0.82rem] leading-relaxed text-ink3">
        Tap a model to open the inspector. Prices, levels and stages come from the server catalog.
      </p>
    </header>

    <div
      class="mt-5 flex flex-wrap items-center justify-between gap-3 border-2 border-ink bg-surface p-2.5 shadow-[3px_3px_0_rgba(29,48,45,0.18)]"
    >
      <div class="flex flex-wrap items-center gap-2">
        <button
          v-for="option in (['all', 'tree', 'pet'] as const)"
          :key="option"
          type="button"
          :class="[chip, kind === option ? activeChip : '']"
          :aria-pressed="kind === option"
          @click="kind = option"
        >
          {{ option === 'all' ? 'All models' : option === 'tree' ? 'Trees' : 'Pets' }}
        </button>
        <span class="mx-1 hidden h-7 w-0.5 self-stretch bg-line/30 sm:block" aria-hidden="true" />
        <button
          v-for="option in RARITY_ORDER"
          :key="option"
          type="button"
          :class="[chip, rarity === option ? activeChip : '']"
          :aria-pressed="rarity === option"
          @click="toggleRarity(option)"
        >
          {{ rarityLabel(option) }}
        </button>
      </div>
      <p :class="[overline, 'ml-auto pr-1']">{{ rows.length }} models</p>
    </div>

    <p
      v-if="!auth.isAuthenticated"
      class="mt-4 border-2 border-lime-deep bg-lime-wash p-3 text-[0.8rem] text-lime-ink"
    >
      Showing the demo catalog.
      <RouterLink class="font-semibold underline decoration-2 underline-offset-2" to="/login">
        Sign in
      </RouterLink>
      to see unlocks and your collection.
    </p>

    <ul v-if="rows.length" class="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      <li v-for="row in rows" :key="row.asset_id">
        <button
          type="button"
          class="group flex h-full w-full flex-col overflow-hidden border-2 border-ink bg-surface text-left shadow-pixel transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:shadow-pixel-lg"
          @click="selected = row"
        >
          <span
            class="relative block aspect-[4/3] w-full overflow-hidden border-b-2 border-ink"
            :class="row.rarity === 'secret' ? 'garden-grid-secret' : 'garden-grid'"
          >
            <span
              class="absolute left-2 top-2 z-10 border-2 border-ink bg-surface px-1.5 py-0.5 font-mono text-[0.54rem] font-bold uppercase leading-none tracking-[0.1em] text-ink"
            >
              {{ row.category === 'tree' ? 'Tree' : 'Pet' }}
            </span>
            <span
              class="absolute right-2 top-2 z-10 h-3.5 w-3.5 border-2 border-ink"
              :style="{ background: rarityColor(row.rarity) }"
              aria-hidden="true"
            />
            <GardenModelThumb :src="row.model_path" :alt="row.display_name" />
          </span>
          <span class="flex flex-1 flex-col gap-1 p-3">
            <span class="flex items-baseline justify-between gap-2">
              <span class="font-display text-base font-bold tracking-tight text-ink">
                {{ row.display_name }}
              </span>
              <span
                class="shrink-0 font-mono text-[0.58rem] font-bold uppercase tracking-[0.05em]"
                :style="{ color: rarityColor(row.rarity) }"
              >
                {{ rarityLabel(row.rarity) }}
              </span>
            </span>
            <span class="line-clamp-2 text-[0.74rem] leading-snug text-ink2">
              {{ row.short_description }}
            </span>
            <span class="mt-auto flex flex-wrap items-center gap-2 pt-2">
              <span
                class="inline-flex border-2 border-ink bg-canvas px-1.5 py-0.5 font-mono text-[0.52rem] tracking-[0.04em] text-ink3"
              >
                {{ row.asset_id }}
              </span>
              <span
                v-if="row.owned"
                class="border-2 border-ink bg-lime px-1.5 py-0.5 font-mono text-[0.52rem] font-bold uppercase leading-none tracking-[0.1em] text-ink"
              >
                Owned
              </span>
              <span v-else-if="row.unlocked === false" :class="overline">LV {{ row.unlock_level }}</span>
            </span>
          </span>
        </button>
      </li>
    </ul>

    <p v-else class="mt-8 text-[0.85rem] text-ink3">No models match these filters yet.</p>

    <ModelInspector
      v-if="selected"
      :key="selected.asset_id"
      :species="selected"
      @close="selected = null"
    />
  </section>
</template>
