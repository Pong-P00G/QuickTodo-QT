<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { formatMomentDate, rarityColor } from '../../lib/garden-ui'
import GardenModelThumb from '../../components/garden/GardenModelThumb.vue'

const auth = useAuthStore()
const garden = useGardenStore()

const filter = ref<'all' | 'tree' | 'pet'>('all')
const notice = ref<string | null>(null)

const rows = computed(() =>
  filter.value === 'all'
    ? garden.ownedSpecies
    : garden.ownedSpecies.filter((row) => row.species.category === filter.value),
)

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const card = 'border-2 border-ink bg-surface p-4 shadow-pixel'
const chip =
  'inline-flex items-center border-2 border-ink bg-surface px-3 py-1.5 text-[0.72rem] font-bold capitalize text-ink shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-y-px hover:bg-lime-wash disabled:opacity-45'

onMounted(() => {
  if (!auth.isAuthenticated) return
  void Promise.all([garden.load(), garden.loadMoments()])
})

async function sell(assetId: string, name: string) {
  const result = await garden.sell(assetId)
  notice.value = result ? `Sold ${name} for ${result.moments_credited ?? 0} Moments.` : null
}

async function upgrade() {
  const result = await garden.upgradeBackpack()
  notice.value = result ? `Backpack upgraded to tier ${result.backpack_tier}.` : null
}
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 py-6 sm:px-6">
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p :class="overline">Inventory</p>
        <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
          Your collection and ledger
        </h1>
        <p v-if="garden.progression" class="mt-1 text-[0.8rem] text-ink3">
          Backpack tier {{ garden.progression.backpack_tier }} ·
          {{ garden.progression.backpack_capacity }} slots
        </p>
      </div>
      <button :class="chip" :disabled="garden.busy === 'backpack'" @click="upgrade">
        Upgrade backpack
      </button>
    </header>

    <p v-if="!auth.isAuthenticated" class="mt-6 border-2 border-ink bg-surface p-4 text-sm">
      <RouterLink class="font-semibold underline decoration-2 underline-offset-2" to="/login">
        Sign in
      </RouterLink>
      to see your collection.
    </p>
    <p
      v-else-if="garden.error"
      class="mt-4 border-2 border-danger bg-danger-wash p-3 text-sm text-danger"
    >
      {{ garden.error }}
    </p>
    <p v-else-if="notice" class="mt-4 border-2 border-lime-deep bg-lime-wash p-3 text-sm text-lime-ink">
      {{ notice }}
    </p>

    <div v-if="auth.isAuthenticated" class="mt-4 flex flex-wrap gap-2">
      <button
        v-for="option in (['all', 'tree', 'pet'] as const)"
        :key="option"
        type="button"
        :class="[chip, filter === option ? 'bg-lime shadow-[3px_3px_0_var(--color-ink)]' : '']"
        :aria-pressed="filter === option"
        @click="filter = option"
      >
        {{ option }} ({{
          option === 'all'
            ? garden.ownedSpecies.length
            : garden[option === 'tree' ? 'trees' : 'pets'].length
        }})
      </button>
    </div>

    <ul v-if="auth.isAuthenticated" class="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <li v-for="row in rows" :key="row.species_asset_id" :class="card">
        <div
          class="relative -mx-4 -mt-4 mb-3 aspect-[4/3] overflow-hidden border-b-2 border-ink"
          :class="row.species.rarity === 'secret' ? 'garden-grid-secret' : 'garden-grid'"
        >
          <GardenModelThumb
            :src="garden.stageAt(row.species, row.progress_moments)?.model_path ?? row.species.model_path"
            :alt="row.species.display_name"
          />
          <span
            class="absolute right-2 top-2 z-10 h-3.5 w-3.5 border-2 border-ink"
            :style="{ background: rarityColor(row.species.rarity) }"
            aria-hidden="true"
          />
        </div>
        <p :class="overline">{{ row.species.category }} · {{ row.species.rarity }}</p>
        <h2
          class="mt-1 font-display text-lg font-bold tracking-tight"
          :style="{ color: rarityColor(row.species.rarity) }"
        >
          {{ row.species.display_name }}
        </h2>
        <p class="mt-1 text-[0.8rem] text-ink3">
          LV {{ garden.speciesLevelOf(row.species_asset_id) }} ·
          {{ garden.stageAt(row.species, row.progress_moments)?.display_name ?? 'Seed' }} ·
          {{ row.progress_moments }} growth
        </p>
        <div class="mt-3 flex gap-2">
          <button
            :class="chip"
            :disabled="garden.busy === `equip-${row.species.category}`"
            @click="garden.equipSlot(row.species.category, row.species_asset_id)"
          >
            Equip
          </button>
          <button
            :class="chip"
            :disabled="row.species.is_secret || garden.busy === `sell-${row.species_asset_id}`"
            @click="sell(row.species_asset_id, row.species.display_name)"
          >
            Sell ({{ row.species.sell_value }}✦)
          </button>
        </div>
      </li>
    </ul>

    <div v-if="auth.isAuthenticated" class="mt-8">
      <h2 :class="overline">Moments ledger</h2>
      <p v-if="!garden.moments.length" class="mt-1 text-[0.8rem] text-ink3">
        No Moments booked yet.
      </p>
      <ul v-else class="mt-2 divide-y-2 divide-line/30 border-y-2 border-line/30">
        <li
          v-for="entry in garden.moments.slice(0, 20)"
          :key="entry.moment_transaction_id"
          class="flex justify-between gap-3 py-2 text-sm"
        >
          <span class="text-ink2">{{ entry.description || entry.source_type }}</span>
          <span class="font-mono font-semibold text-ink">
            {{ entry.amount > 0 ? '+' : '' }}{{ entry.amount }}✦
          </span>
          <span class="text-ink3">{{ formatMomentDate(entry.created_at) }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>
