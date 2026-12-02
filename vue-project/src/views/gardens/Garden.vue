<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { rarityColor } from '../../lib/garden-ui'
import GardenPersonalPlot from '../../components/garden/GardenPersonalPlot.vue'
import GltfModelViewer from '../../components/garden/GltfModelViewer.vue'
import type { GardenSupply } from '../../types/garden'

const auth = useAuthStore()
const garden = useGardenStore()

const selectedId = ref<string | null>(null)
const notice = ref<string | null>(null)
const plotError = ref<string | null>(null)

const selected = computed(
  () =>
    garden.ownedSpecies.find((row) => row.species_asset_id === selectedId.value) ??
    garden.ownedSpecies[0] ??
    null,
)
const selectedStage = computed(() =>
  selected.value ? garden.stageAt(selected.value.species, selected.value.progress_moments) : null,
)
const nextStage = computed(() =>
  selected.value
    ? garden.nextStageAt(selected.value.species, selected.value.progress_moments)
    : null,
)
const stageProgress = computed(() => {
  if (!selected.value || !selectedStage.value || !nextStage.value) return 100
  const span = nextStage.value.moment_threshold - selectedStage.value.moment_threshold
  if (span <= 0) return 100
  const into = selected.value.progress_moments - selectedStage.value.moment_threshold
  return Math.min(Math.max((into / span) * 100, 0), 100)
})

/** GLB for an equipped species at its current form. */
function equippedModel(assetId: string | null): string {
  if (!assetId) return ''
  const plant = garden.ownedSpecies.find((row) => row.species_asset_id === assetId)
  if (!plant) return ''
  return garden.stageAt(plant.species, plant.progress_moments)?.model_path ?? plant.species.model_path
}

const treeModel = computed(() => equippedModel(garden.equippedTree))
const petModel = computed(() => equippedModel(garden.equippedPet))

const currentBiome = computed(() => {
  const key = garden.world?.current_biome_key
  return garden.world?.biomes.find((row) => row.biome.biome_key === key) ?? garden.world?.biomes[0] ?? null
})

const biomePosition = computed(() => {
  const rows = garden.world?.biomes ?? []
  if (!rows.length) return '—'
  const index = rows.findIndex((row) => row.biome.biome_key === garden.world?.current_biome_key)
  return `${String((index >= 0 ? index : 0) + 1).padStart(2, '0')} / ${String(rows.length).padStart(2, '0')}`
})

const biomeResidents = computed(
  () => currentBiome.value?.characters.map((character) => character.display_name).join(' · ') ?? '',
)
const traveling = computed(() => garden.busy?.startsWith('biome-') ?? false)

const equippedTreePlant = computed(
  () => garden.ownedSpecies.find((row) => row.species_asset_id === garden.equippedTree) ?? null,
)
const equippedPetPlant = computed(
  () => garden.ownedSpecies.find((row) => row.species_asset_id === garden.equippedPet) ?? null,
)
const equippedTreeStage = computed(() =>
  equippedTreePlant.value
    ? garden.stageAt(equippedTreePlant.value.species, equippedTreePlant.value.progress_moments)
    : null,
)
const equippedPetStage = computed(() =>
  equippedPetPlant.value
    ? garden.stageAt(equippedPetPlant.value.species, equippedPetPlant.value.progress_moments)
    : null,
)

watch(
  () => garden.ownedSpecies.map((row) => row.species_asset_id).join(','),
  () => {
    if (!garden.ownedSpecies.length) selectedId.value = null
    else if (!garden.ownedSpecies.some((row) => row.species_asset_id === selectedId.value)) {
      selectedId.value = garden.ownedSpecies[0]?.species_asset_id ?? null
    }
  },
  { immediate: true },
)

onMounted(() => {
  if (!auth.isAuthenticated) return
  void Promise.all([garden.load(), garden.loadWorld()])
})

async function care(supply: GardenSupply) {
  if (!selected.value) return
  const result = await garden.care(selected.value.species_asset_id, supply)
  if (!result) {
    notice.value = null
    return
  }
  const gained = [
    result.growth ? `+${result.growth} growth` : null,
    result.exp ? `+${result.exp} EXP` : null,
  ].filter(Boolean)
  const verb = result.supply === 'water' ? 'Watered' : 'Fed'
  notice.value = `${verb} ${selected.value.species.display_name}: ${gained.join(', ') || 'no change'}.`
}

async function equip(slot: 'tree' | 'pet') {
  if (!selected.value) return
  const result = await garden.equipSlot(slot, selected.value.species_asset_id)
  notice.value = result ? `${selected.value.species.display_name} is now your ${slot}.` : null
}

async function sell() {
  if (!selected.value) return
  const name = selected.value.species.display_name
  const result = await garden.sell(selected.value.species_asset_id)
  notice.value = result ? `Sold ${name} for ${result.moments_credited ?? 0} Moments.` : null
}

async function switchBiome(event: Event) {
  const select = event.target as HTMLSelectElement
  const key = select.value
  if (!key || key === garden.world?.current_biome_key) return
  const result = await garden.setBiome(key)
  if (!result) {
    select.value = garden.world?.current_biome_key ?? ''
    return
  }
  await garden.loadWorld()
}

async function claimStreak() {
  const result = await garden.claimStreak()
  notice.value = result
    ? result.claimed
      ? `Day ${result.streak_day ?? 1} streak: +${result.moments_reward ?? 0} Moments.`
      : 'Already claimed today — come back tomorrow.'
    : null
}

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const card = 'border-2 border-ink bg-surface p-4 shadow-pixel'
const chip =
  'inline-flex items-center gap-1.5 border-2 border-ink bg-surface px-3 py-1.5 text-[0.72rem] font-bold text-ink shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-y-px hover:bg-lime-wash disabled:opacity-45'
const secondary =
  'inline-flex items-center justify-center border-2 border-ink bg-surface px-3 py-1.5 text-[0.74rem] font-bold text-ink shadow-[2px_2px_0_var(--color-ink)] transition hover:-translate-y-px hover:bg-lime-wash disabled:opacity-45'
const primary =
  'inline-flex items-center justify-center border-2 border-ink bg-lime px-3.5 py-1.5 text-[0.78rem] font-bold text-ink shadow-[2px_2px_0_var(--color-ink)] transition hover:-translate-y-px hover:bg-lime-deep'
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 py-6 sm:px-6">
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p :class="overline">Your Garden</p>
        <h1 class="mt-1 font-display text-3xl font-bold leading-[1.05] tracking-tight text-ink">
          {{ garden.progression?.title || 'Seedling' }}
        </h1>
        <p class="mt-1 text-[0.8rem] text-ink3">
          Everything here is server-owned: growth, caps, prices.
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink :class="secondary" to="/garden/shop">Shop</RouterLink>
        <RouterLink :class="primary" to="/garden/browse">Browse species</RouterLink>
      </div>
    </header>

    <p v-if="!auth.isAuthenticated" class="mt-6 border-2 border-ink bg-surface p-4 text-sm">
      Sign in to plant your garden.
      <RouterLink class="font-semibold underline decoration-2 underline-offset-2" to="/login">
        Go to sign in
      </RouterLink>
    </p>

    <template v-else>
      <div v-if="garden.progression" class="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div :class="card">
          <p :class="overline">Level {{ garden.progression.level }}</p>
          <p class="mt-1 font-display text-2xl font-bold text-ink">
            {{ garden.progression.exp }} EXP
          </p>
          <p class="text-[0.76rem] text-ink3">
            {{ garden.progression.exp_to_next }} to level {{ garden.progression.level + 1 }}
          </p>
          <div class="mt-2 h-2 border-2 border-ink bg-canvas-deep">
            <div
              class="h-full bg-lime"
              :style="{
                width: `${Math.min(
                  (garden.progression.exp_into_level / (garden.progression.exp_for_level || 1)) * 100,
                  100,
                )}%`,
              }"
            />
          </div>
        </div>
        <div :class="card">
          <p :class="overline">Moments</p>
          <p class="mt-1 font-display text-2xl font-bold text-ink">✦ {{ garden.momentsAvailable }}</p>
          <p class="text-[0.76rem] text-ink3">
            {{ garden.progression.moments_today }}/{{ garden.progression.moments_cap }} earned today
          </p>
        </div>
        <div :class="card">
          <p :class="overline">Care today</p>
          <p class="mt-1 font-display text-2xl font-bold text-ink">
            {{ garden.progression.care_today }}
          </p>
          <p class="text-[0.76rem] text-ink3">
            {{ garden.progression.points }} Points · no daily limit
          </p>
        </div>
        <div :class="card">
          <p :class="overline">Streak</p>
          <p class="mt-1 font-display text-2xl font-bold text-ink">
            {{ garden.progression.streak_days }} days
          </p>
          <button
            :class="[secondary, 'mt-2']"
            :disabled="garden.busy === 'streak'"
            @click="claimStreak"
          >
            Claim today
          </button>
        </div>
      </div>

      <section class="mt-4 border-2 border-ink bg-surface shadow-[6px_6px_0_var(--color-ink)]">
        <div
          class="flex flex-wrap items-center justify-between gap-2 border-b-2 border-ink bg-ink px-3 py-2 text-canvas"
        >
          <div
            class="flex items-center gap-2 font-mono text-[0.55rem] font-semibold uppercase tracking-[0.14em]"
          >
            <span class="h-2 w-2 border border-canvas/40 bg-lime" aria-hidden="true"></span>
            <span>Current biome</span>
            <span
              class="border border-canvas/25 px-1.5 py-0.5 text-[0.5rem] text-canvas/65"
            >
              {{ biomePosition }}
            </span>
          </div>
          <RouterLink
            to="/garden/world"
            class="inline-flex items-center gap-1 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.12em] text-[#d6f36a] transition hover:text-lime"
          >
            World atlas <span aria-hidden="true">↗</span>
          </RouterLink>
        </div>

        <div class="grid lg:grid-cols-[minmax(0,1fr)_20rem]">
          <div class="relative bg-canvas-deep p-2 sm:p-3">
            <GardenPersonalPlot
              :tree-src="treeModel"
              :pet-src="petModel"
              :caption="currentBiome?.biome.display_name ?? 'The Grove'"
              @error="plotError = $event"
            />
            <p v-if="plotError" class="mt-1 text-[0.78rem] text-danger">{{ plotError }}</p>
          </div>

          <aside class="border-t-2 border-ink p-4 lg:border-l-2 lg:border-t-0">
            <p :class="overline">Biome dossier</p>
            <h2
              class="mt-1 font-display text-2xl font-bold leading-tight tracking-tight text-ink"
            >
              {{ currentBiome?.biome.display_name ?? 'The Grove' }}
            </h2>
            <p
              class="mt-1 font-mono text-[0.58rem] font-semibold uppercase leading-relaxed tracking-[0.08em] text-lime-ink"
            >
              {{ currentBiome?.biome.tagline ?? 'Your current corner of the Grove.' }}
            </p>
            <p
              v-if="currentBiome?.biome.description"
              class="mt-3 text-[0.8rem] leading-relaxed text-ink3"
            >
              {{ currentBiome?.biome.description }}
            </p>

            <div class="mt-3 flex items-center gap-2 border-2 border-ink bg-canvas px-2 py-1.5">
              <span
                class="flex-none font-mono text-[0.5rem] font-semibold uppercase tracking-[0.1em] text-ink3"
              >
                {{ traveling ? 'Traveling…' : 'Travel' }}
              </span>
              <div class="relative min-w-0 flex-1">
                <select
                  :value="garden.world?.current_biome_key ?? ''"
                  class="w-full appearance-none bg-transparent py-0.5 pr-5 font-mono text-[0.62rem] font-bold uppercase tracking-[0.04em] text-ink outline-none disabled:cursor-not-allowed disabled:opacity-50"
                  :disabled="!garden.world?.biomes.length || traveling"
                  aria-label="Switch biome"
                  @change="switchBiome"
                >
                  <option
                    v-for="(entry, index) in garden.world?.biomes ?? []"
                    :key="entry.biome.biome_key"
                    :value="entry.biome.biome_key"
                  >
                    {{ String(index + 1).padStart(2, '0') }} · {{ entry.biome.display_name }}
                  </option>
                </select>
                <span
                  class="pointer-events-none absolute right-1 top-1/2 h-1.5 w-1.5 -translate-y-1/2 rotate-45 border-b-2 border-r-2 border-ink3"
                  aria-hidden="true"
                ></span>
              </div>
            </div>

            <dl class="mt-4 grid grid-cols-2 gap-2">
              <div class="border-2 border-ink bg-canvas p-2.5">
                <dt
                  class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.1em] text-ink3"
                >
                  Native species
                </dt>
                <dd class="mt-1 font-display text-xl font-bold leading-none text-ink">
                  {{ currentBiome?.species.length ?? 0 }}
                </dd>
              </div>
              <div class="border-2 border-ink bg-canvas p-2.5">
                <dt
                  class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.1em] text-ink3"
                >
                  Residents
                </dt>
                <dd class="mt-1 font-display text-xl font-bold leading-none text-ink">
                  {{ currentBiome?.characters.length ?? 0 }}
                </dd>
              </div>
            </dl>

            <div class="mt-3 border-2 border-ink bg-canvas p-3">
              <div class="flex items-center justify-between gap-2">
                <p :class="overline">Equipped planting</p>
                <RouterLink
                  to="/garden/inventory"
                  class="font-mono text-[0.52rem] font-semibold uppercase tracking-[0.1em] text-ink3 underline decoration-lime-deep decoration-2 underline-offset-4 transition hover:text-lime-ink"
                >
                  Manage
                </RouterLink>
              </div>

              <ul v-if="equippedTreePlant || equippedPetPlant" class="mt-2 space-y-2">
                <li v-if="equippedTreePlant" class="flex items-start gap-2">
                  <span
                    class="mt-0.5 flex-none border border-ink bg-surface px-1.5 py-0.5 font-mono text-[0.48rem] font-bold uppercase tracking-[0.08em] text-ink3"
                  >
                    Tree
                  </span>
                  <span class="min-w-0">
                    <span
                      class="block truncate text-[0.78rem] font-semibold"
                      :style="{ color: rarityColor(equippedTreePlant.species.rarity) }"
                    >
                      {{ equippedTreePlant.species.display_name }}
                    </span>
                    <span
                      class="block font-mono text-[0.52rem] uppercase tracking-[0.06em] text-ink3"
                    >
                      {{ equippedTreeStage?.display_name ?? 'Seed' }} · LV
                      {{ garden.speciesLevelOf(equippedTreePlant.species_asset_id) }}
                    </span>
                  </span>
                </li>
                <li v-if="equippedPetPlant" class="flex items-start gap-2">
                  <span
                    class="mt-0.5 flex-none border border-ink bg-surface px-1.5 py-0.5 font-mono text-[0.48rem] font-bold uppercase tracking-[0.08em] text-ink3"
                  >
                    Pet
                  </span>
                  <span class="min-w-0">
                    <span
                      class="block truncate text-[0.78rem] font-semibold"
                      :style="{ color: rarityColor(equippedPetPlant.species.rarity) }"
                    >
                      {{ equippedPetPlant.species.display_name }}
                    </span>
                    <span
                      class="block font-mono text-[0.52rem] uppercase tracking-[0.06em] text-ink3"
                    >
                      {{ equippedPetStage?.display_name ?? 'Seed' }} · LV
                      {{ garden.speciesLevelOf(equippedPetPlant.species_asset_id) }}
                    </span>
                  </span>
                </li>
              </ul>
              <p v-else class="mt-2 text-[0.76rem] leading-relaxed text-ink3">
                No species equipped. Open Inventory to plant a tree or companion here.
              </p>
            </div>

            <p
              v-if="biomeResidents"
              class="mt-3 font-mono text-[0.54rem] font-semibold uppercase leading-relaxed tracking-[0.06em] text-ink3"
            >
              In residence · <span class="text-ink2">{{ biomeResidents }}</span>
            </p>
          </aside>
        </div>
      </section>

      <div class="mt-4 flex flex-wrap gap-2">
        <button
          v-for="item in garden.careItems"
          :key="item.item_key"
          type="button"
          :class="chip"
          :disabled="!selected || garden.busy?.startsWith('care-')"
          @click="care(item.supply)"
        >
          {{ item.glyph }} {{ item.label }} · {{ item.amount }}
        </button>
        <button
          type="button"
          :class="chip"
          :disabled="garden.busy === 'restock-water'"
          @click="garden.restock('water', 'moments')"
        >
          Restock water (3✦)
        </button>
        <button
          type="button"
          :class="chip"
          :disabled="garden.busy === 'restock-food'"
          @click="garden.restock('food', 'moments')"
        >
          Restock compost (3✦)
        </button>
      </div>

      <p
        v-if="garden.error"
        class="mt-4 border-2 border-danger bg-danger-wash p-3 text-sm text-danger"
      >
        {{ garden.error }}
      </p>
      <p v-else-if="notice" class="mt-4 border-2 border-lime-deep bg-lime-wash p-3 text-sm text-lime-ink">
        {{ notice }}
      </p>

      <div class="mt-6 grid gap-4 lg:grid-cols-[320px_1fr]">
        <div :class="card">
          <div class="flex items-center justify-between">
            <p :class="overline">Owned species</p>
            <span class="font-mono text-xs font-semibold text-ink3">
              {{ garden.ownedSpecies.length }}
            </span>
          </div>
          <p v-if="!garden.ownedSpecies.length" class="mt-2 text-[0.8rem] text-ink3">
            Nothing planted yet.
            <RouterLink class="font-semibold underline decoration-2 underline-offset-2" to="/garden/shop">
              Buy your first seed.
            </RouterLink>
          </p>
          <ul v-else class="mt-2 space-y-1">
            <li v-for="plant in garden.ownedSpecies" :key="plant.species_asset_id">
              <button
                type="button"
                class="flex w-full items-center justify-between gap-2 border-2 px-2 py-1.5 text-left text-sm transition"
                :class="
                  plant.species_asset_id === selected?.species_asset_id
                    ? 'border-ink bg-ink text-canvas'
                    : 'border-transparent hover:border-ink hover:bg-lime-wash'
                "
                @click="selectedId = plant.species_asset_id"
              >
                <span>{{ plant.species.display_name }}</span>
                <span class="font-mono text-[0.65rem] opacity-70">
                  LV {{ garden.speciesLevelOf(plant.species_asset_id) }} ·
                  {{ garden.stageAt(plant.species, plant.progress_moments)?.display_name ?? 'Seed' }}
                </span>
              </button>
            </li>
          </ul>
        </div>

        <div v-if="selected" :class="card">
          <div class="flex flex-wrap items-start justify-between gap-2">
            <div>
              <p :class="overline">
                {{ selected.species.category }} · {{ selected.species.rarity }} · LV
                {{ garden.speciesLevelOf(selected.species_asset_id) }}
              </p>
              <h2
                class="mt-1 font-display text-2xl font-bold tracking-tight"
                :style="{ color: rarityColor(selected.species.rarity) }"
              >
                {{ selected.species.display_name }}
              </h2>
              <p class="mt-1 text-[0.8rem] text-ink3">{{ selected.species.short_description }}</p>
            </div>
            <div class="flex flex-wrap gap-2">
              <button
                type="button"
                :class="secondary"
                :disabled="garden.busy === `equip-${selected.species.category}`"
                @click="equip(selected.species.category)"
              >
                Equip {{ selected.species.category }}
              </button>
              <button
                type="button"
                :class="secondary"
                :disabled="garden.busy === `sell-${selected.species_asset_id}`"
                @click="sell"
              >
                Sell ({{ selected.species.sell_value }}✦)
              </button>
            </div>
          </div>

          <div class="mt-4 grid gap-3 sm:grid-cols-2">
            <div>
              <p :class="overline">Current form</p>
              <p class="mt-1 font-display text-lg font-bold text-ink">
                {{ selectedStage?.display_name ?? 'Seed' }}
              </p>
              <p class="text-[0.78rem] text-ink3">{{ selectedStage?.short_description }}</p>
            </div>
            <div>
              <p :class="overline">Next form</p>
              <p class="mt-1 font-display text-lg font-bold text-ink">
                {{ nextStage?.display_name ?? 'Fully grown' }}
              </p>
              <p class="text-[0.78rem] text-ink3">
                {{ selected.progress_moments }} /
                {{ nextStage?.moment_threshold ?? selected.progress_moments }} growth
              </p>
            </div>
          </div>
          <div class="mt-3 h-2 border-2 border-ink bg-canvas-deep">
            <div class="h-full bg-lime" :style="{ width: `${stageProgress}%` }" />
          </div>

          <GltfModelViewer
            v-if="selectedStage"
            :src="selectedStage.model_path"
            :height="300"
            class="mt-4"
          />

          <ol class="mt-4 grid gap-2 sm:grid-cols-4">
            <li
              v-for="stage in selected.species.growth_stages"
              :key="stage.asset_id"
              class="border-2 p-2 text-xs"
              :class="
                stage.asset_id === selectedStage?.asset_id
                  ? 'border-ink bg-lime/20'
                  : 'border-line/25'
              "
            >
              <p class="font-mono text-ink3">{{ stage.stage_index }}</p>
              <p class="font-semibold text-ink">{{ stage.display_name }}</p>
              <p class="text-ink3">✦ {{ stage.moment_threshold }}</p>
            </li>
          </ol>
        </div>
        <div v-else :class="card">
          <p class="text-[0.8rem] text-ink3">Select a species to care for it.</p>
        </div>
      </div>
    </template>
  </section>
</template>
