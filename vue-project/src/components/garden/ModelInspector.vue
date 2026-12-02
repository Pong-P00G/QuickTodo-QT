<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import GltfModelViewer from './GltfModelViewer.vue'
import type { GardenGrowthStage, GardenSpecies } from '../../types/garden'
import { rarityColor, rarityLabel } from '../../lib/garden-ui'

const props = defineProps<{ species: GardenSpecies }>()
const emit = defineEmits<{ close: [] }>()

const spinning = ref(true)
const viewer = ref<InstanceType<typeof GltfModelViewer> | null>(null)

const stages = computed(() =>
  [...props.species.growth_stages].sort((a, b) => a.stage_index - b.stage_index),
)

const activeStage = ref<GardenGrowthStage | null>(null)
const viewerSrc = computed(() => activeStage.value?.model_path ?? props.species.model_path)

const specs = computed(() => {
  const voxels = props.species.voxel_count
  const stageVoxels = stages.value
    .map((stage) => stage.voxel_count)
    .filter((count): count is number => count != null)
  const peakVoxels = stageVoxels.length ? Math.max(...stageVoxels) : null
  return [
    {
      label: 'Collection',
      value: props.species.category === 'tree' ? 'Tree species' : 'Companion species',
    },
    { label: 'Base voxels', value: voxels != null ? voxels.toLocaleString('en-US') : '—' },
    {
      label: 'Peak stage voxels',
      value: peakVoxels != null ? peakVoxels.toLocaleString('en-US') : '—',
    },
    { label: 'Growth forms', value: String(stages.value.length) },
    { label: 'Geometry', value: 'Solid volumetric voxel mesh' },
    { label: 'View mode', value: '360° spin' },
  ]
})

function stageLabel(stage: GardenGrowthStage): string {
  return stage.stage_key.replace(/-/g, ' ')
}

function stageThreshold(stage: GardenGrowthStage): string {
  return stage.moment_threshold === 0 ? 'Starter form' : `✦ ${stage.moment_threshold} moments`
}

function pickStage(stage: GardenGrowthStage) {
  activeStage.value = activeStage.value?.asset_id === stage.asset_id ? null : stage
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') emit('close')
}

let previousOverflow = ''

onMounted(() => {
  previousOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  document.body.style.overflow = previousOverflow
  window.removeEventListener('keydown', onKeydown)
})

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const control =
  'inline-flex items-center gap-1.5 border-2 border-ink bg-surface px-3 py-1.5 text-[0.72rem] font-bold text-ink shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-y-px hover:bg-lime-wash'
</script>

<template>
  <div
    class="fixed inset-0 z-50 overflow-y-auto bg-[#0f1a17]/65 p-3"
    role="dialog"
    aria-modal="true"
    :aria-label="`${species.display_name} model inspector`"
    @click.self="emit('close')"
  >
    <div
      class="mx-auto w-full max-w-304 border-[3px] border-ink bg-surface shadow-[10px_10px_0_rgba(29,48,45,0.28)]"
    >
      <header class="flex items-center justify-between gap-4 border-b-[3px] border-ink px-4 py-2.5">
        <p class="font-mono text-[0.62rem] font-bold uppercase tracking-[0.14em] text-ink3">
          QuickTodo / 3D Model Inspector
        </p>
        <button
          type="button"
          class="inline-flex h-9 w-9 items-center justify-center border-2 border-ink bg-lime font-pixel text-[0.55rem] font-bold text-ink shadow-[3px_3px_0_var(--color-ink)] transition hover:-translate-x-px hover:-translate-y-px hover:bg-lime-deep"
          aria-label="Close model inspector"
          @click="emit('close')"
        >
          X
        </button>
      </header>

      <div class="grid lg:grid-cols-[minmax(0,1.3fr)_minmax(21rem,0.9fr)]">
        <section class="border-b-[3px] border-ink p-4 lg:border-b-0 lg:border-r-[3px]">
          <div
            class="relative h-[clamp(20rem,56vh,34rem)] overflow-hidden border-2 border-ink bg-[#e7e4d5] bg-[conic-gradient(#dad6c4_25%,transparent_0_50%,#dad6c4_0_75%,transparent_0)] bg-position-[24px_24px]"
          >
            <span
              class="absolute left-2.5 top-2.5 z-10 border-2 border-ink bg-surface px-1.5 py-0.5 font-mono text-[0.54rem] font-bold uppercase leading-none tracking-widest text-ink"
            >
              Transparent canvas
            </span>
            <GltfModelViewer
              ref="viewer"
              :src="viewerSrc"
              :auto-rotate="spinning"
              height="100%"
            />
          </div>
          <div class="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              :class="[control, spinning ? 'bg-lime shadow-[3px_3px_0_var(--color-ink)]' : '']"
              :aria-pressed="spinning"
              @click="spinning = !spinning"
            >
              ▶ Play spin
            </button>
            <button type="button" :class="control" @click="viewer?.resetView()">⟲ Reset view</button>
          </div>
        </section>

        <aside class="p-4 lg:max-h-[calc(100vh-9rem)] lg:overflow-y-auto lg:overscroll-contain">
          <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h1 class="font-display text-[2rem] font-bold leading-[1.05] text-ink">
              {{ species.display_name }}
            </h1>
            <span
              class="inline-flex items-center gap-1.5 border-2 border-ink bg-surface px-1.5 py-0.5 font-mono text-[0.54rem] font-bold uppercase leading-none tracking-widest text-ink"
            >
              <span
                class="inline-block h-2.5 w-2.5 border border-ink"
                :style="{ background: rarityColor(species.rarity) }"
              />
              {{ rarityLabel(species.rarity) }}
            </span>
          </div>

          <p v-if="species.short_description" class="text-[0.85rem] leading-relaxed text-ink2">
            {{ species.short_description }}
          </p>

          <div
            v-if="species.lore || species.story_chapter"
            class="mt-4 border-2 border-l-[7px] border-lime-deep bg-lime-wash p-3.5 text-lime-ink"
          >
            <p :class="overline">From the Grove Chronicle</p>
            <p
              v-if="species.story_chapter"
              class="mt-0.5 font-mono text-[0.68rem] font-bold uppercase tracking-[0.08em]"
            >
              {{ species.story_chapter }}
            </p>
            <p v-if="species.lore" class="mt-1 text-[0.8rem] leading-relaxed">
              {{ species.lore }}
            </p>
          </div>

          <h2 :class="[overline, 'mb-2 mt-5']">Model specifications</h2>
          <dl class="grid grid-cols-2 gap-2">
            <div v-for="spec in specs" :key="spec.label" class="border-2 border-ink bg-surface p-2.5">
              <dt
                class="font-pixel text-[0.42rem] uppercase leading-[1.9] text-lime-ink"
              >
                {{ spec.label }}
              </dt>
              <dd class="mt-1 font-mono text-[0.78rem] font-semibold text-ink">{{ spec.value }}</dd>
            </div>
          </dl>

          <h2 :class="[overline, 'mb-2 mt-5']">Growth stages</h2>
          <p class="mb-2 text-[0.7rem] leading-relaxed text-ink3">
            Select a stage to preview that form in the viewer.
            <span v-if="activeStage">Showing {{ activeStage.display_name }}.</span>
            <span v-else>Showing the base model.</span>
          </p>
          <div class="grid grid-cols-2 gap-2">
            <button
              v-for="stage in stages"
              :key="stage.asset_id"
              type="button"
              class="flex flex-col gap-0.5 border-2 border-ink px-2 py-1.5 text-left transition hover:bg-lime-wash"
              :class="
                activeStage?.asset_id === stage.asset_id
                  ? 'bg-lime shadow-[3px_3px_0_var(--color-ink)]'
                  : 'bg-surface'
              "
              :aria-pressed="activeStage?.asset_id === stage.asset_id"
              @click="pickStage(stage)"
            >
              <span
                class="font-mono text-[0.52rem] font-bold uppercase tracking-widest text-ink3"
              >
                Stage {{ stage.stage_index }}
              </span>
              <span class="text-[0.74rem] font-semibold capitalize leading-tight text-ink">
                {{ stageLabel(stage) }}
              </span>
              <span class="font-mono text-[0.6rem] text-ink2">{{ stageThreshold(stage) }}</span>
            </button>
          </div>

          <div class="mt-4 border-2 border-dashed border-ink p-2.5">
            <p :class="overline">Asset identifier</p>
            <p class="mt-0.5 font-mono text-[0.72rem] text-ink2">{{ species.asset_id }}</p>
          </div>

          <p class="mt-4 text-[0.7rem] leading-relaxed text-ink3">
            The viewer canvas is transparent, so the checkerboard shows the model's silhouette and
            edges. Drag to orbit, scroll to zoom.
          </p>
        </aside>
      </div>
    </div>
  </div>
</template>
