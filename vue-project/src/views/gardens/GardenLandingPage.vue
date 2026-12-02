<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import QtMark from '../../components/QtMark.vue'
import QtIcon from '../../components/QtIcon.vue'
import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import GltfModelViewer from '../../components/garden/GltfModelViewer.vue'

interface CatalogSpecies {
  asset_id?: string
  display_name?: string
  category?: string
  rarity?: string
  model_path?: string
}

interface CatalogData {
  species_count?: number
  growth_model_count?: number
  zones?: Array<{ id?: string; name?: string }>
  species?: CatalogSpecies[]
}

const auth = useAuthStore()
const garden = useGardenStore()

// ---- Featured model for the hero (first available tree species) ----
const featured = ref<CatalogSpecies | null>(null)
const featuredModel = ref<string | null>(null)
const featuredError = ref(false)
const catalogData = ref<CatalogData | null>(null)

const catalogPromise = fetch('/garden/data/garden_catalog.json')
  .then((res) => (res.ok ? (res.json() as Promise<CatalogData>) : null))
  .catch(() => null)

async function loadFeatured(): Promise<void> {
  const catalog = await catalogPromise
  catalogData.value = catalog ?? null
  if (!catalog?.species?.length) {
    featuredError.value = true
    return
  }
  const showcase =
    catalog.species.find((item) => item.asset_id === 'character.aster') ??
    catalog.species.find((item) => item.category === 'tree')
  featured.value = showcase ?? null
  featuredModel.value = showcase?.model_path ?? null
  if (!featuredModel.value) featuredError.value = true
}

onMounted(() => {
  void loadFeatured()
})

// ---- Stat values (data-driven from the static catalog, with fallbacks) ----
const speciesCount = computed(() => catalogData.value?.species_count ?? 40)
const growthModelCount = computed(() => catalogData.value?.growth_model_count ?? 320)
const biomeCount = computed(() => catalogData.value?.zones?.length ?? 5)
const dailyMoments = 30

const feedStatus = computed(() =>
  featuredModel.value ? 'MODEL FEED' : featuredError.value ? 'FEED QUIET' : 'LOADING',
)
const featuredName = computed(() => featured.value?.display_name ?? 'The Living Grove')
const featuredCategory = computed(() => {
  const category = featured.value?.category
  if (category === 'pet') return 'COMPANION'
  if (category === 'tree') return 'TREE'
  if (category === 'character') return 'CHARACTER'
  return 'GROVE'
})
const featuredRarity = computed(() =>
  featured.value ? (featured.value.rarity ?? 'common').toUpperCase() : 'UNLISTED',
)
const featuredMeta = computed(() =>
  featured.value?.category === 'character'
    ? `${featuredCategory.value} / ${featuredRarity.value} / KEEPER`
    : `${featuredCategory.value} / ${featuredRarity.value} / 8 STAGES`,
)
const featuredBadge = computed(() =>
  featured.value?.category === 'character' ? 'Keeper' : 'Grow',
)

const primary =
  'inline-flex items-center justify-center gap-2 border-2 border-ink bg-lime px-4 py-2.5 font-mono text-[0.68rem] font-bold uppercase tracking-[0.08em] text-garden-scene shadow-[4px_4px_0_var(--color-ink)] transition hover:-translate-y-0.5 hover:bg-lime-deep active:translate-x-0.5 active:translate-y-0.5 active:shadow-none'
const secondary =
  'inline-flex items-center justify-center gap-2 border-2 border-ink bg-surface px-4 py-2.5 font-mono text-[0.68rem] font-bold uppercase tracking-[0.08em] text-ink shadow-[3px_3px_0_var(--color-ink)] transition hover:-translate-y-0.5 hover:bg-lime-wash active:translate-x-0.5 active:translate-y-0.5 active:shadow-none'
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 pb-12 pt-4 sm:px-6">
    <!-- Field note strip -->
    <div
      class="flex flex-wrap items-center gap-x-3 gap-y-1.5 border-b-2 border-ink pb-2.5 font-mono text-[0.55rem] font-semibold uppercase tracking-[0.14em] text-ink3 sm:text-[0.6rem]"
    >
      <span class="inline-flex items-center gap-2 text-ink">
        <span class="h-2 w-2 border border-ink bg-lime" aria-hidden="true"></span>
        Field note / 01
      </span>
      <span class="hidden h-3 w-px bg-ink/30 sm:block" aria-hidden="true"></span>
      <span>The Living Grove</span>
      <span class="ml-auto">Garden companion</span>
    </div>

    <!-- Hero sheet -->
    <div class="mt-4 border-2 border-ink bg-surface shadow-[7px_7px_0_var(--color-ink)]">
      <div class="grid lg:grid-cols-[1.06fr_0.94fr]">
        <div class="relative border-b-2 border-ink p-5 sm:p-8 lg:border-b-0 lg:border-r-2 lg:p-10">
          <div class="flex flex-wrap items-center gap-2">
            <span
              class="inline-flex items-center gap-1.5 border-2 border-ink bg-lime px-2.5 py-1.5 font-mono text-[0.58rem] font-bold uppercase tracking-[0.12em] text-garden-scene shadow-[2px_2px_0_var(--color-ink)]"
            >
              <QtMark :size="10" /> Living Grove
            </span>
            <span
              class="border-2 border-ink bg-surface px-2.5 py-1.5 font-mono text-[0.58rem] font-semibold uppercase tracking-[0.1em] text-ink3"
            >
              Meta-layer companion
            </span>
          </div>

          <h1
            class="mt-6 font-display text-[clamp(2.45rem,6.5vw,4.6rem)] font-extrabold leading-[0.9] tracking-[-0.06em] text-ink"
          >
            Grow what<br />
            you
            <span class="inline-block bg-lime px-1.5 text-garden-scene">finish.</span>
          </h1>

          <p class="mt-5 max-w-[48ch] text-[0.9rem] leading-relaxed text-ink3">
            Every completed task plants a
            <strong class="font-semibold text-ink">Moment</strong> into the Grove. Care for it and it
            becomes a tree or a companion; pace yourself, and the Grove keeps growing long after the
            list is empty.
          </p>

          <div class="mt-6 flex flex-wrap items-center gap-2.5">
            <RouterLink :to="auth.isAuthenticated ? '/garden/garden' : '/login'" :class="primary">
              Enter the Grove <span aria-hidden="true">→</span>
            </RouterLink>
            <RouterLink :class="secondary" to="/garden/browse">Browse species</RouterLink>
            <RouterLink
              class="inline-flex items-center gap-1 px-1 py-2 font-mono text-[0.65rem] font-bold uppercase tracking-[0.08em] text-ink underline decoration-lime-deep decoration-2 underline-offset-4 transition hover:text-lime-ink"
              to="/garden/world"
            >
              Visit the world <span aria-hidden="true">↗</span>
            </RouterLink>
          </div>

          <p
            class="mt-6 flex flex-wrap items-center gap-x-2 gap-y-1 border-t-2 border-line-soft pt-3 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
          >
            <QtIcon name="check" :size="12" class="text-lime-ink" />
            <span>Earned by finishing</span>
            <span aria-hidden="true">·</span>
            <span>Capped daily</span>
            <span aria-hidden="true">·</span>
            <span>No purchase needed</span>
          </p>
        </div>

        <!-- Specimen window -->
        <div class="bg-canvas-deep p-3 sm:p-4">
          <p
            class="mb-2 flex items-center justify-between gap-2 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.12em] text-ink3"
          >
            <span>Specimen window</span>
            <span>Grove / 001</span>
          </p>

          <div class="border-2 border-ink bg-surface shadow-[4px_4px_0_var(--color-ink)]">
            <div class="flex items-center justify-between gap-2 border-b-2 border-ink px-2.5 py-2">
              <span
                class="inline-flex items-center gap-1.5 font-pixel text-[0.4rem] leading-[1.9] text-ink"
              >
                <span class="h-1.5 w-1.5 border border-ink bg-lime" aria-hidden="true"></span>
                {{ feedStatus }}
              </span>
              <span
                class="font-mono text-[0.52rem] font-bold uppercase tracking-[0.12em] text-ink3"
              >
                No. 001
              </span>
            </div>

            <div class="relative overflow-hidden border-b-2 border-ink bg-garden-scene">
              <div class="absolute inset-0 garden-grid opacity-20" aria-hidden="true"></div>
              <div
                class="relative aspect-[4/5] min-h-[320px] sm:min-h-[400px] lg:min-h-[460px]"
              >
                <div v-if="featuredModel" class="absolute inset-0">
                  <GltfModelViewer
                    :src="featuredModel"
                    :auto-rotate="true"
                    :aria-label="`${featuredName} 3D model, auto-rotating`"
                    height="100%"
                  />
                </div>
                <div v-else class="absolute inset-0 flex items-center justify-center">
                  <div class="grid h-20 w-20 grid-cols-2 gap-2" aria-hidden="true">
                    <span class="bg-lime/80" />
                    <span class="bg-white/20" />
                    <span class="bg-white/20" />
                    <span class="bg-lime/80" />
                  </div>
                </div>
              </div>

              <span
                class="absolute left-2.5 top-2.5 z-20 border border-[#d6f36a]/50 bg-[#0e1b13]/85 px-1.5 py-0.5 font-mono text-[0.48rem] font-semibold uppercase tracking-[0.12em] text-[#d6f36a]"
              >
                {{ featuredCategory }}
              </span>
              <span
                class="absolute right-2.5 top-2.5 z-20 font-pixel text-[0.38rem] leading-[1.9] text-[#f4f0d9]/60"
              >
                360° SPIN
              </span>
              <span
                class="pointer-events-none absolute bottom-2.5 right-2.5 z-20 h-3 w-3 border-b border-r border-[#d6f36a]/70"
                aria-hidden="true"
              ></span>
            </div>

            <div class="flex items-end justify-between gap-3 bg-surface px-3 py-2.5">
              <div>
                <p class="font-pixel text-[0.43rem] leading-[1.9] text-lime-ink">
                  {{ featuredName.toUpperCase() }}
                </p>
                <p
                  class="mt-1 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
                >
                  {{ featuredMeta }}
                </p>
              </div>
              <span
                class="border-2 border-ink bg-lime px-1.5 py-0.5 font-mono text-[0.5rem] font-bold uppercase tracking-[0.12em] text-garden-scene"
              >
                {{ featuredBadge }}
              </span>
            </div>
          </div>

          <p
            class="mt-2 flex items-center justify-between gap-2 font-mono text-[0.54rem] uppercase tracking-[0.12em] text-ink3"
          >
            <span>The Living Grove</span>
            <span>Model {{ featuredModel ? 'ready' : 'offline' }}</span>
          </p>
        </div>
      </div>
    </div>

    <!-- Welcome back -->
    <div
      v-if="garden.progression"
      class="mt-4 grid gap-3 border-2 border-ink bg-ink p-3 text-canvas shadow-pixel sm:grid-cols-[1fr_auto] sm:items-center sm:p-4"
    >
      <div>
        <span
          class="inline-flex border-2 border-lime bg-lime px-1.5 py-0.5 font-pixel text-[0.4rem] leading-[1.9] text-garden-scene"
        >
          Returning gardener
        </span>
        <p class="mt-2 font-display text-lg font-bold tracking-tight">
          Level {{ garden.progression.level }} · {{ garden.progression.title }}
        </p>
        <p
          class="mt-1 font-mono text-[0.58rem] font-semibold uppercase tracking-[0.1em] opacity-70"
        >
          ✦ {{ garden.momentsAvailable }} Moments ready ·
          {{ garden.progression.streak_days }}-day streak
        </p>
      </div>
      <RouterLink
        to="/garden/garden"
        class="justify-self-start border-2 border-ink bg-lime px-3 py-2 font-mono text-[0.62rem] font-bold uppercase tracking-[0.08em] text-garden-scene shadow-[2px_2px_0_var(--color-canvas)] transition hover:-translate-y-0.5 sm:justify-self-end"
      >
        Open my Garden <span aria-hidden="true">→</span>
      </RouterLink>
    </div>

    <!-- Grove register -->
    <section class="mt-4" aria-labelledby="grove-register">
      <div class="flex flex-wrap items-end justify-between gap-2 border-b-2 border-ink pb-2">
        <h2 id="grove-register" class="font-pixel text-[0.46rem] leading-[1.9] text-ink">
          Grove register
        </h2>
        <p
          class="font-mono text-[0.55rem] font-semibold uppercase tracking-[0.12em] text-ink3"
        >
          Collection / world
        </p>
      </div>

      <dl
        class="mt-2 grid grid-cols-2 gap-px border-2 border-ink bg-ink shadow-pixel lg:grid-cols-4"
      >
        <div class="bg-surface p-4 sm:p-5">
          <dt
            class="flex items-center justify-between gap-2 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
          >
            <span>01 / Species</span>
            <span class="text-lime-ink">Trees + pets</span>
          </dt>
          <dd
            class="mt-3 font-display text-[2.15rem] font-extrabold leading-none tracking-[-0.04em] text-ink sm:text-4xl"
          >
            {{ speciesCount }}
          </dd>
          <p class="mt-1.5 font-mono text-[0.52rem] uppercase tracking-[0.1em] text-ink4">
            To collect
          </p>
        </div>

        <div class="bg-surface p-4 sm:p-5">
          <dt
            class="flex items-center justify-between gap-2 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
          >
            <span>02 / Growth</span>
            <span class="text-lime-ink">8 stages</span>
          </dt>
          <dd
            class="mt-3 font-display text-[2.15rem] font-extrabold leading-none tracking-[-0.04em] text-ink sm:text-4xl"
          >
            {{ growthModelCount }}
          </dd>
          <p class="mt-1.5 font-mono text-[0.52rem] uppercase tracking-[0.1em] text-ink4">
            Models in the catalog
          </p>
        </div>

        <div class="bg-surface p-4 sm:p-5">
          <dt
            class="flex items-center justify-between gap-2 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
          >
            <span>03 / Biomes</span>
            <span class="text-lime-ink">World map</span>
          </dt>
          <dd
            class="mt-3 font-display text-[2.15rem] font-extrabold leading-none tracking-[-0.04em] text-ink sm:text-4xl"
          >
            {{ biomeCount }}
          </dd>
          <p class="mt-1.5 font-mono text-[0.52rem] uppercase tracking-[0.1em] text-ink4">
            Places to visit
          </p>
        </div>

        <div class="bg-surface p-4 sm:p-5">
          <dt
            class="flex items-center justify-between gap-2 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.1em] text-ink3"
          >
            <span>04 / Moments</span>
            <span class="text-lime-ink">Daily cap</span>
          </dt>
          <dd
            class="mt-3 font-display text-[2.15rem] font-extrabold leading-none tracking-[-0.04em] text-ink sm:text-4xl"
          >
            {{ dailyMoments }}
          </dd>
          <p class="mt-1.5 font-mono text-[0.52rem] uppercase tracking-[0.1em] text-ink4">
            Earned by finishing
          </p>
        </div>
      </dl>
    </section>

    <!-- Daily loop -->
    <section class="mt-4 border-2 border-ink bg-surface shadow-pixel" aria-labelledby="daily-loop">
      <div
        class="flex flex-wrap items-end justify-between gap-2 border-b-2 border-ink px-4 py-3 sm:px-5"
      >
        <div>
          <h2 id="daily-loop" class="font-pixel text-[0.46rem] leading-[1.9] text-ink">
            The daily loop
          </h2>
          <p class="mt-2 font-display text-lg font-bold tracking-tight text-ink">
            Three small moves.
          </p>
        </div>
        <p class="font-mono text-[0.54rem] font-semibold uppercase tracking-[0.12em] text-ink3">
          Read → tend → remember
        </p>
      </div>

      <div class="grid gap-px bg-ink sm:grid-cols-3">
        <article class="bg-surface p-4 sm:p-5">
          <div class="flex items-center justify-between gap-2">
            <span class="font-pixel text-[0.55rem] leading-[1.9] text-lime-ink">01</span>
            <span class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink4">
              Capture
            </span>
          </div>
          <h3 class="mt-3 font-display text-lg font-bold tracking-tight text-ink">Capture</h3>
          <p class="mt-2 text-[0.8rem] leading-relaxed text-ink3">
            A tap is enough: title, save, done. No project, date or form to fill.
          </p>
          <p
            class="mt-4 border-t-2 border-dashed border-line/40 pt-2 font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink4"
          >
            Title → save → Moment
          </p>
        </article>

        <article class="bg-surface p-4 sm:p-5">
          <div class="flex items-center justify-between gap-2">
            <span class="font-pixel text-[0.55rem] leading-[1.9] text-lime-ink">02</span>
            <span class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink4">
              Grow
            </span>
          </div>
          <h3 class="mt-3 font-display text-lg font-bold tracking-tight text-ink">Grow</h3>
          <p class="mt-2 text-[0.8rem] leading-relaxed text-ink3">
            Water and food move a species through eight stages. Care also earns Moments.
          </p>
          <p
            class="mt-4 border-t-2 border-dashed border-line/40 pt-2 font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink4"
          >
            8 stages / care boost
          </p>
        </article>

        <article class="bg-surface p-4 sm:p-5">
          <div class="flex items-center justify-between gap-2">
            <span class="font-pixel text-[0.55rem] leading-[1.9] text-lime-ink">03</span>
            <span class="font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink4">
              Remember
            </span>
          </div>
          <h3 class="mt-3 font-display text-lg font-bold tracking-tight text-ink">Remember</h3>
          <p class="mt-2 text-[0.8rem] leading-relaxed text-ink3">
            Raised species open Chronicle chapters and equip the tree or companion that follows you
            between biomes.
          </p>
          <p
            class="mt-4 border-t-2 border-dashed border-line/40 pt-2 font-mono text-[0.5rem] font-semibold uppercase tracking-[0.12em] text-ink4"
          >
            Chronicle / equipment
          </p>
        </article>
      </div>
    </section>
  </section>
</template>
