<script setup lang="ts">
import { computed, onMounted } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { rarityColor, rarityLabel, seasonGreeting } from '../../lib/garden-ui'
import GltfModelViewer from '../../components/garden/GltfModelViewer.vue'

const auth = useAuthStore()
const garden = useGardenStore()

const biomes = computed(() => garden.world?.biomes ?? [])

const current = computed(() => {
  const key = garden.world?.current_biome_key
  return garden.world?.biomes.find((row) => row.biome.biome_key === key) ?? garden.world?.biomes[0] ?? null
})

const currentIndex = computed(() => {
  if (!biomes.value.length) return 0
  const index = biomes.value.findIndex(
    (row) => row.biome.biome_key === garden.world?.current_biome_key,
  )
  return index >= 0 ? index : 0
})

const regionNumber = computed(() => String(currentIndex.value + 1).padStart(2, '0'))
const regionTotal = computed(() => String(biomes.value.length).padStart(2, '0'))

const placements = computed(() =>
  (current.value?.placements ?? []).map((placement) => ({
    ...placement,
    species: garden.speciesFor(placement.species_asset_id),
  })),
)

/** One GLB preview: the first planted species at its current form, else a character. */
const worldModel = computed(() => {
  const placement = placements.value.find((row) => row.species)
  const species = placement?.species
  if (species) {
    const owned = garden.ownedSpecies.find((row) => row.species_asset_id === species.asset_id)
    const stage = garden.stageAt(species, owned?.progress_moments ?? 0)
    return {
      src: stage?.model_path ?? species.model_path,
      label: species.display_name,
      kind: 'species' as const,
      detail: stage?.display_name ?? 'Base form',
    }
  }
  const character = current.value?.characters[0]
  return character
    ? {
        src: character.model_path,
        label: character.display_name,
        kind: 'character' as const,
        detail: character.character_role,
      }
    : null
})

const specimenKind = computed(() => {
  if (!worldModel.value) return 'No specimen'
  return worldModel.value.kind === 'character' ? 'Grove character' : 'Planted species'
})

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

function coordinateLabel(position: number[] | null | undefined): string {
  if (!position || position.length < 3) return 'X — / Z —'
  const x = position[0] ?? 0
  const z = position[2] ?? 0
  const format = (value: number) => `${value > 0 ? '+' : ''}${value}`
  return `X ${format(x)} / Z ${format(z)}`
}

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const panel = 'border-2 border-ink bg-surface p-4 shadow-pixel'

onMounted(() => {
  if (!auth.isAuthenticated) return
  void Promise.all([garden.load(), garden.loadWorld()])
})
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 pb-12 pt-4 sm:px-6">
    <!-- Field note strip -->
    <div
      class="flex flex-wrap items-center gap-x-3 gap-y-1.5 border-b-2 border-ink pb-2.5 font-mono text-[0.55rem] font-semibold uppercase tracking-[0.14em] text-ink3 sm:text-[0.6rem]"
    >
      <span class="inline-flex items-center gap-2 text-ink">
        <span class="h-2 w-2 border border-ink bg-lime" aria-hidden="true"></span>
        Field atlas / 01
      </span>
      <span class="hidden h-3 w-px bg-ink/30 sm:block" aria-hidden="true"></span>
      <span>The World</span>
      <span class="ml-auto">{{ regionTotal }} regions mapped</span>
    </div>

    <header class="mt-4 flex flex-wrap items-end justify-between gap-4 border-b-2 border-ink pb-4">
      <div>
        <p :class="overline">The World</p>
        <h1
          class="mt-1 font-display text-[clamp(2rem,4.5vw,3.4rem)] font-extrabold leading-[0.95] tracking-[-0.055em] text-ink"
        >
          The Grove, mapped
        </h1>
        <p class="mt-2 max-w-2xl text-[0.82rem] leading-relaxed text-ink3">
          A living index of the Grove's {{ regionTotal }} regions · {{ seasonGreeting() }}. Choose a
          biome to travel; the dossier, specimen and field lists follow the current ground.
        </p>
      </div>
      <div v-if="garden.progression" class="flex flex-wrap gap-2">
        <div
          class="min-w-[8.25rem] border-2 border-ink bg-surface px-3 py-2 shadow-[3px_3px_0_rgba(29,48,45,0.18)]"
        >
          <p class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink3">
            Gardener level
          </p>
          <p class="mt-1 font-display text-xl font-bold leading-none text-ink">
            LV {{ garden.progression.level }}
          </p>
        </div>
        <div
          class="min-w-[8.25rem] border-2 border-ink bg-lime px-3 py-2 shadow-[3px_3px_0_var(--color-ink)]"
        >
          <p
            class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-garden-scene/70"
          >
            Moments ready
          </p>
          <p class="mt-1 font-display text-xl font-bold leading-none text-garden-scene">
            ✦ {{ garden.momentsAvailable }}
          </p>
        </div>
      </div>
    </header>

    <div
      v-if="!auth.isAuthenticated"
      class="mt-4 flex flex-wrap items-center justify-between gap-4 border-2 border-ink bg-surface p-4 shadow-pixel"
    >
      <div>
        <p :class="overline">Atlas locked</p>
        <p class="mt-1 text-[0.82rem] text-ink3">
          Sign in to open the region map and explore the Grove.
        </p>
      </div>
      <RouterLink
        to="/login"
        class="inline-flex items-center justify-center border-2 border-ink bg-lime px-3 py-2 font-mono text-[0.62rem] font-bold uppercase tracking-[0.08em] text-garden-scene shadow-[3px_3px_0_var(--color-ink)] transition hover:-translate-y-0.5 hover:bg-lime-deep"
      >
        Sign in <span class="ml-2" aria-hidden="true">→</span>
      </RouterLink>
    </div>

    <div
      v-else-if="garden.error"
      class="mt-4 border-2 border-danger bg-danger-wash p-4 text-danger"
    >
      <p class="font-mono text-[0.55rem] font-bold uppercase tracking-[0.14em]">
        Atlas interrupted
      </p>
      <p class="mt-1 text-sm">{{ garden.error }}</p>
    </div>

    <div
      v-else-if="!garden.world"
      class="mt-4 border-2 border-dashed border-ink bg-surface p-5 shadow-[3px_3px_0_rgba(29,48,45,0.14)]"
    >
      <p class="font-pixel text-[0.43rem] leading-[1.9] text-lime-ink">MAPPING THE GROVE</p>
      <p class="mt-2 text-[0.82rem] text-ink3">The atlas is opening…</p>
    </div>

    <template v-if="auth.isAuthenticated && garden.world">
      <!-- Atlas spread: region dossier + living specimen -->
      <div class="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1.08fr)_minmax(19rem,0.92fr)]">
        <section
          class="relative flex min-h-[30rem] flex-col overflow-hidden border-2 border-ink bg-garden-scene text-canvas shadow-[7px_7px_0_var(--color-ink)]"
        >
          <div class="absolute inset-0 garden-grid opacity-[0.14]" aria-hidden="true"></div>
          <div
            class="pointer-events-none absolute inset-x-0 top-1/2 h-px bg-canvas/10"
            aria-hidden="true"
          ></div>
          <div
            class="pointer-events-none absolute inset-y-0 left-1/2 w-px bg-canvas/10"
            aria-hidden="true"
          ></div>

          <div class="relative flex flex-1 flex-col p-5 sm:p-7">
            <div
              class="flex flex-wrap items-center justify-between gap-2 font-mono text-[0.56rem] font-semibold uppercase tracking-[0.14em] text-canvas/55"
            >
              <span>Region dossier / {{ regionNumber }}</span>
              <span>{{ coordinateLabel(current?.biome.center_position) }}</span>
            </div>

            <div class="my-auto max-w-[42rem] py-10">
              <div class="flex flex-wrap items-center gap-2">
                <span
                  class="inline-flex border border-[#d6f36a]/50 bg-[#0e1b13]/80 px-2 py-1 font-pixel text-[0.4rem] leading-[1.9] text-[#d6f36a]"
                >
                  BIOME {{ regionNumber }}
                </span>
                <span
                  v-if="current?.biome.is_secret"
                  class="border border-canvas/30 px-2 py-1 font-mono text-[0.5rem] font-bold uppercase tracking-[0.1em] text-canvas/70"
                >
                  Secret region
                </span>
                <span
                  v-if="current?.biome.unlock_moment_threshold != null"
                  class="border border-canvas/30 px-2 py-1 font-mono text-[0.5rem] font-bold uppercase tracking-[0.1em] text-canvas/70"
                >
                  ✦ {{ current.biome.unlock_moment_threshold }} to enter
                </span>
              </div>

              <h2
                class="mt-4 font-display text-[clamp(2.6rem,6vw,4.8rem)] font-extrabold leading-[0.92] tracking-[-0.06em] text-canvas"
              >
                {{ current?.biome.display_name ?? 'The Grove' }}
              </h2>
              <p
                class="mt-3 font-mono text-[0.66rem] font-semibold uppercase tracking-[0.1em] text-[#d6f36a]"
              >
                {{ current?.biome.tagline ?? 'An unmapped region of the Grove.' }}
              </p>
              <p class="mt-4 max-w-[54ch] text-[0.88rem] leading-relaxed text-canvas/65">
                {{
                  current?.biome.description ??
                  'The field notes for this region have not been written yet.'
                }}
              </p>
            </div>

            <dl class="grid grid-cols-3 border-t border-canvas/20 pt-3">
              <div>
                <dt
                  class="font-mono text-[0.52rem] font-semibold uppercase tracking-[0.12em] text-canvas/50"
                >
                  Native species
                </dt>
                <dd class="mt-1 font-display text-2xl font-bold leading-none text-canvas">
                  {{ current?.species.length ?? 0 }}
                </dd>
              </div>
              <div class="border-l border-canvas/20 pl-3">
                <dt
                  class="font-mono text-[0.52rem] font-semibold uppercase tracking-[0.12em] text-canvas/50"
                >
                  Characters
                </dt>
                <dd class="mt-1 font-display text-2xl font-bold leading-none text-canvas">
                  {{ current?.characters.length ?? 0 }}
                </dd>
              </div>
              <div class="border-l border-canvas/20 pl-3">
                <dt
                  class="font-mono text-[0.52rem] font-semibold uppercase tracking-[0.12em] text-canvas/50"
                >
                  Planted here
                </dt>
                <dd class="mt-1 font-display text-2xl font-bold leading-none text-canvas">
                  {{ placements.length }}
                </dd>
              </div>
            </dl>
          </div>
        </section>

        <aside class="flex h-full min-h-[30rem] flex-col border-2 border-ink bg-canvas-deep p-3 shadow-pixel">
          <div
            class="flex items-center justify-between gap-2 px-0.5 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.12em] text-ink3"
          >
            <span>Specimen window</span>
            <span>{{ worldModel ? 'Model feed / live' : 'Awaiting specimen' }}</span>
          </div>

          <div class="relative mt-2 flex-1 overflow-hidden border-2 border-ink bg-garden-scene">
            <div class="absolute inset-0 garden-grid opacity-15" aria-hidden="true"></div>
            <div class="relative h-full min-h-[22rem]">
              <div v-if="worldModel" class="absolute inset-0">
                <GltfModelViewer
                  :src="worldModel.src"
                  :auto-rotate="true"
                  :aria-label="`${worldModel.label} 3D model, auto-rotating`"
                  height="100%"
                />
              </div>
              <div
                v-else
                class="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center"
              >
                <div class="grid h-16 w-16 grid-cols-2 gap-1.5" aria-hidden="true">
                  <span class="bg-lime/70" />
                  <span class="bg-canvas/15" />
                  <span class="bg-canvas/15" />
                  <span class="bg-lime/70" />
                </div>
                <p class="font-pixel text-[0.42rem] leading-[1.9] text-canvas/60">EMPTY PLOT</p>
                <p
                  class="max-w-[24ch] font-mono text-[0.58rem] uppercase tracking-[0.08em] text-canvas/45"
                >
                  Equip a tree or pet to wake this window.
                </p>
              </div>
            </div>

            <span
              class="pointer-events-none absolute left-2.5 top-2.5 z-20 border border-[#d6f36a]/50 bg-[#0e1b13]/85 px-1.5 py-0.5 font-mono text-[0.48rem] font-semibold uppercase tracking-[0.12em] text-[#d6f36a]"
            >
              360°
            </span>
            <span
              class="pointer-events-none absolute bottom-2.5 right-2.5 z-20 font-pixel text-[0.38rem] leading-[1.9] text-canvas/55"
            >
              LIVE
            </span>
          </div>

          <div class="mt-2 border-2 border-ink bg-surface px-3 py-2.5">
            <div class="flex items-end justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate font-pixel text-[0.43rem] leading-[1.9] text-lime-ink">
                  {{ worldModel?.label?.toUpperCase() ?? 'UNPLOTTED' }}
                </p>
                <p
                  class="mt-1 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
                >
                  {{ specimenKind }}
                </p>
              </div>
              <p
                class="max-w-[9rem] text-right font-mono text-[0.58rem] font-semibold leading-snug text-ink2"
              >
                {{ worldModel?.detail ?? '—' }}
              </p>
            </div>
          </div>
        </aside>
      </div>

      <!-- Biome index -->
      <section class="mt-6">
        <div class="flex flex-wrap items-end justify-between gap-2 border-b-2 border-ink pb-2">
          <div>
            <p :class="overline">Region index</p>
            <h2 class="mt-1 font-display text-xl font-bold tracking-tight text-ink">
              Choose where to travel
            </h2>
          </div>
          <p class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.12em] text-ink3">
            {{ regionTotal }} mapped regions
          </p>
        </div>

        <div class="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          <button
            v-for="(entry, index) in biomes"
            :key="entry.biome.biome_key"
            type="button"
            class="group flex min-h-[10.5rem] flex-col border-2 border-ink p-3 text-left shadow-pixel transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:bg-lime-wash hover:shadow-pixel-lg disabled:pointer-events-none disabled:opacity-45"
            :class="
              entry.biome.biome_key === garden.world.current_biome_key
                ? 'bg-lime/15'
                : 'bg-surface'
            "
            :aria-pressed="entry.biome.biome_key === garden.world.current_biome_key"
            :disabled="garden.busy === `biome-${entry.biome.biome_key}`"
            @click="garden.setBiome(entry.biome.biome_key)"
          >
            <span
              class="flex items-center justify-between gap-2 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.12em] text-ink3"
            >
              <span>{{ pad(index + 1) }}</span>
              <span
                v-if="entry.biome.biome_key === garden.world.current_biome_key"
                class="border border-ink bg-lime px-1.5 py-0.5 text-[0.48rem] font-bold text-ink"
              >
                Here
              </span>
              <span v-else class="text-ink3 transition group-hover:text-lime-ink" aria-hidden="true">
                ↗
              </span>
            </span>
            <span
              class="mt-2 font-display text-[1.05rem] font-bold leading-tight tracking-tight text-ink"
            >
              {{ entry.biome.display_name }}
            </span>
            <span class="mt-1 text-[0.7rem] leading-snug text-ink3">
              {{ entry.biome.tagline ?? 'No field note yet.' }}
            </span>
            <span
              class="mt-auto flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-t-2 border-line/30 pt-2 font-mono text-[0.5rem] font-semibold uppercase tracking-[0.08em] text-ink3"
            >
              <span>{{ entry.species.length }} SP · {{ entry.characters.length }} CH</span>
              <span>{{ coordinateLabel(entry.biome.center_position) }}</span>
            </span>
          </button>
        </div>
      </section>

      <!-- Current ground -->
      <div class="mt-6 grid gap-4 lg:grid-cols-2">
        <section :class="panel">
          <div class="flex items-start justify-between gap-3 border-b-2 border-ink pb-2.5">
            <div>
              <p :class="overline">Your plot</p>
              <h2 class="mt-1 font-display text-xl font-bold tracking-tight text-ink">
                {{ current?.biome.display_name ?? 'Current region' }}
              </h2>
            </div>
            <span
              class="border-2 border-ink bg-canvas px-2 py-1 font-mono text-[0.62rem] font-bold text-ink"
            >
              {{ placements.length }}
            </span>
          </div>

          <div
            v-if="!placements.length"
            class="mt-3 border-2 border-dashed border-line/70 bg-canvas/60 p-4"
          >
            <p class="font-pixel text-[0.4rem] leading-[1.9] text-ink3">PLOT EMPTY</p>
            <p class="mt-2 text-[0.8rem] leading-relaxed text-ink3">
              Your equipment appears here. Equip a tree or pet from the Garden page.
            </p>
          </div>
          <ul v-else class="mt-1">
            <li
              v-for="(placement, index) in placements"
              :key="placement.placement_id"
              class="grid grid-cols-[2rem_1fr_auto] items-center gap-3 border-b-2 border-line/20 py-2.5 first:pt-1 last:border-0 last:pb-0"
            >
              <span class="font-pixel text-[0.4rem] leading-[1.9] text-ink3">
                {{ pad(index + 1) }}
              </span>
              <div class="min-w-0">
                <p
                  class="truncate font-semibold"
                  :style="{
                    color: placement.species ? rarityColor(placement.species.rarity) : undefined,
                  }"
                >
                  {{ placement.species?.display_name ?? placement.species_asset_id }}
                </p>
                <p
                  class="mt-0.5 font-mono text-[0.55rem] uppercase tracking-[0.08em] text-ink3"
                >
                  {{ placement.placement_slot }} · X {{ placement.position_x }} / Z
                  {{ placement.position_z }}
                </p>
              </div>
              <span
                class="border border-ink bg-canvas px-1.5 py-0.5 font-mono text-[0.5rem] font-bold uppercase tracking-[0.08em] text-ink3"
              >
                {{ placement.species?.category ?? 'item' }}
              </span>
            </li>
          </ul>
        </section>

        <section :class="panel">
          <div class="flex items-start justify-between gap-3 border-b-2 border-ink pb-2.5">
            <div>
              <p :class="overline">Grove residents</p>
              <h2 class="mt-1 font-display text-xl font-bold tracking-tight text-ink">
                Who is here
              </h2>
            </div>
            <span
              class="border-2 border-ink bg-canvas px-2 py-1 font-mono text-[0.62rem] font-bold text-ink"
            >
              {{ current?.characters.length ?? 0 }}
            </span>
          </div>

          <p v-if="!current?.characters.length" class="mt-3 text-[0.8rem] text-ink3">
            No one else is here right now.
          </p>
          <ul v-else class="mt-1">
            <li
              v-for="character in current.characters"
              :key="character.character_id"
              class="border-b-2 border-line/20 py-3 first:pt-1 last:border-0 last:pb-0"
            >
              <div class="flex flex-wrap items-baseline justify-between gap-2">
                <p class="font-display text-[1rem] font-bold text-ink">
                  {{ character.display_name }}
                </p>
                <span
                  class="border border-ink bg-lime-wash px-1.5 py-0.5 font-mono text-[0.5rem] font-bold uppercase tracking-[0.08em] text-lime-ink"
                >
                  {{ character.character_role }}
                </span>
              </div>
              <p
                v-if="character.short_description"
                class="mt-1 text-[0.78rem] leading-relaxed text-ink3"
              >
                {{ character.short_description }}
              </p>
            </li>
          </ul>
        </section>
      </div>

      <!-- Native species -->
      <section class="mt-7 border-t-2 border-ink pt-4">
        <div class="flex flex-wrap items-end justify-between gap-2">
          <div>
            <p :class="overline">Field list</p>
            <h2 class="mt-1 font-display text-xl font-bold tracking-tight text-ink">
              Species native to {{ current?.biome.display_name ?? 'this region' }}
            </h2>
          </div>
          <p class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.12em] text-ink3">
            {{ current?.species.length ?? 0 }} entries
          </p>
        </div>

        <p
          v-if="!current?.species.length"
          class="mt-3 border-2 border-dashed border-line/70 bg-canvas/60 p-4 text-[0.8rem] text-ink3"
        >
          No species catalogued here yet.
        </p>
        <ul v-else class="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <li
            v-for="entry in current.species"
            :key="entry.asset_id"
            class="group flex items-start justify-between gap-3 border-2 border-ink bg-surface p-3 shadow-[2px_2px_0_rgba(29,48,45,0.14)] transition hover:-translate-y-0.5 hover:bg-lime-wash"
          >
            <div class="min-w-0">
              <p class="font-mono text-[0.52rem] font-semibold uppercase tracking-[0.12em] text-ink3">
                {{ entry.category }}
              </p>
              <p
                class="mt-1 truncate font-display text-[0.98rem] font-bold leading-tight"
                :style="{ color: rarityColor(entry.rarity) }"
              >
                {{ entry.display_name }}
              </p>
              <p
                class="mt-1 font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3"
              >
                {{ rarityLabel(entry.rarity) }} · LV {{ entry.unlock_level }}
              </p>
            </div>
            <span
              class="mt-0.5 h-2.5 w-2.5 flex-none border border-ink"
              :style="{ background: rarityColor(entry.rarity) }"
              aria-hidden="true"
            ></span>
          </li>
        </ul>
      </section>
    </template>
  </section>
</template>
