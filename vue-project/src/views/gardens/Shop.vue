<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { rarityColor } from '../../lib/garden-ui'
import GardenModelThumb from '../../components/garden/GardenModelThumb.vue'

const auth = useAuthStore()
const garden = useGardenStore()

const filter = ref<'all' | 'tree' | 'pet'>('all')
const notice = ref<string | null>(null)

const items = computed(() =>
  (filter.value === 'all' ? garden.shop : garden.shop.filter((item) => item.kind === filter.value)).map(
    (item) => ({
      ...item,
      species: garden.speciesFor(item.species_asset_id),
    }),
  ),
)

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const card = 'flex flex-col border-2 border-ink bg-surface p-4 shadow-pixel'
const chip =
  'inline-flex items-center border-2 border-ink bg-surface px-3 py-1.5 text-[0.72rem] font-bold capitalize text-ink shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-y-px hover:bg-lime-wash disabled:opacity-45'
const primary =
  'inline-flex w-full items-center justify-center border-2 border-ink bg-lime px-3 py-2 text-[0.76rem] font-bold text-ink shadow-[2px_2px_0_var(--color-ink)] transition hover:-translate-y-px hover:bg-lime-deep disabled:opacity-45 disabled:hover:translate-y-0'

onMounted(() => {
  if (!auth.isAuthenticated) return
  void Promise.all([garden.load(), garden.loadShop()])
})

function canAfford(price: number): boolean {
  return garden.momentsAvailable >= price
}

async function buy(speciesAssetId: string, name: string) {
  const result = await garden.buy(speciesAssetId)
  notice.value = result ? `${name} planted in your Garden.` : null
}
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 py-6 sm:px-6">
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p :class="overline">Seed shop · daily rotation</p>
        <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
          Ten seeds, fresh every day
        </h1>
        <p v-if="garden.progression" class="mt-1 text-[0.8rem] text-ink3">
          Level {{ garden.progression.level }} · {{ garden.progression.title }} · ✦
          {{ garden.momentsAvailable }}
        </p>
        <p class="mt-1 text-[0.76rem] text-ink4">
          The Grove stocks {{ garden.shop.length }} seeds today. The shelf rotates at midnight
          UTC, so plant what catches your eye before it changes.
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="option in (['all', 'tree', 'pet'] as const)"
          :key="option"
          type="button"
          :class="[chip, filter === option ? 'bg-lime shadow-[3px_3px_0_var(--color-ink)]' : '']"
          :aria-pressed="filter === option"
          @click="filter = option"
        >
          {{ option }}
        </button>
      </div>
    </header>

    <p v-if="!auth.isAuthenticated" class="mt-6 border-2 border-ink bg-surface p-4 text-sm">
      <RouterLink class="font-semibold underline decoration-2 underline-offset-2" to="/login">
        Sign in
      </RouterLink>
      to buy seeds.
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

    <ul
      v-if="auth.isAuthenticated"
      class="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3"
    >
      <li v-for="item in items" :key="item.item_key" :class="card">
        <div
          v-if="item.species"
          class="relative -mx-4 -mt-4 mb-3 aspect-[4/3] overflow-hidden border-b-2 border-ink"
          :class="item.species.rarity === 'secret' ? 'garden-grid-secret' : 'garden-grid'"
        >
          <GardenModelThumb :src="item.species.model_path" :alt="item.name" />
          <span
            class="absolute left-2 top-2 z-10 border-2 border-ink bg-surface px-1.5 py-0.5 font-mono text-[0.54rem] font-bold uppercase leading-none tracking-[0.1em] text-ink"
          >
            {{ item.kind === 'tree' ? 'Tree' : 'Pet' }}
          </span>
          <span
            class="absolute right-2 top-2 z-10 h-3.5 w-3.5 border-2 border-ink"
            :style="{ background: rarityColor(item.rarity) }"
            aria-hidden="true"
          />
        </div>
        <div
          v-else
          class="relative -mx-4 -mt-4 mb-3 flex aspect-[4/3] items-center justify-center border-b-2 border-ink bg-canvas"
        >
          <span class="font-pixel text-2xl leading-none text-ink/30" aria-hidden="true">
            {{ item.name.charAt(0) }}
          </span>
        </div>
        <div class="flex items-start justify-between gap-2">
          <div>
            <p :class="overline">{{ item.kind }} · {{ item.rarity }}</p>
            <h2
              class="mt-1 font-display text-lg font-bold tracking-tight"
              :style="{ color: rarityColor(item.rarity) }"
            >
              {{ item.name }}
            </h2>
          </div>
          <p class="font-mono text-sm font-semibold text-ink">✦ {{ item.price_moments }}</p>
        </div>
        <p class="mt-1 min-h-10 text-[0.8rem] leading-relaxed text-ink3">{{ item.description }}</p>
        <button
          :class="[primary, 'mt-3']"
          :disabled="!item.unlocked || !canAfford(item.price_moments) || garden.busy === `buy-${item.species_asset_id}`"
          @click="buy(item.species_asset_id, item.name)"
        >
          {{
            item.unlocked
              ? canAfford(item.price_moments)
                ? 'Plant it'
                : `Need ${item.price_moments - garden.momentsAvailable} more`
              : `Level ${item.unlock_level} required`
          }}
        </button>
      </li>
    </ul>
  </section>
</template>
