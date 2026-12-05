<script setup lang="ts">
import { onMounted, onBeforeUnmount, computed, ref } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { rarityColor, categoryLabel } from '../../lib/garden-ui'
import GltfModelViewer from '../../components/garden/GltfModelViewer.vue'
import QtIcon from '../../components/QtIcon.vue'
import type { GardenStoryChapter } from '../../types/garden'

const auth = useAuthStore()
const garden = useGardenStore()

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const card = 'border-2 border-ink bg-surface shadow-pixel'

const selectedChapter = ref<GardenStoryChapter | null>(null)

onMounted(() => {
  if (auth.isAuthenticated) void garden.loadStory()
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') closeChapter()
}

const unlockedCount = computed(() =>
  (garden.story?.chapters ?? []).filter((chapter) => chapter.unlocked).length
)

/** Chapters grouped by story type (their Grove zone), in chapter order. */
const typeGroups = computed(() => {
  const groups = new Map<
    string,
    { key: string; label: string; chapters: GardenStoryChapter[]; discovered: number }
  >()

  const ordered = [...(garden.story?.chapters ?? [])].sort(
    (a, b) => a.chapter_number - b.chapter_number
  )

  for (const chapter of ordered) {
    const key = chapter.tag ?? 'uncharted'
    const group = groups.get(key)
    if (group) {
      group.chapters.push(chapter)
      if (chapter.unlocked) group.discovered += 1
    } else {
      groups.set(key, {
        key,
        label: typeLabel(chapter),
        chapters: [chapter],
        discovered: chapter.unlocked ? 1 : 0,
      })
    }
  }

  return [...groups.values()]
})

function typeLabel(chapter: GardenStoryChapter): string {
  if (chapter.tag) {
    const biome = chapter.biomes.find((row) => row.biome_key === chapter.tag)
    if (biome) return biome.display_name
    return chapter.tag
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (letter) => letter.toUpperCase())
  }
  return 'Uncharted Tales'
}

function openChapter(chapter: GardenStoryChapter): void {
  selectedChapter.value = chapter
}

function closeChapter(): void {
  selectedChapter.value = null
}

/** Chronicle biomes that have a seeded 3D model. The remaining biomes render
 *  as cards without a model until their GLB is added. */
const BIOME_MODELS: Record<string, string> = {
  frostveil_tundra: '/garden/models/biomes/biome.frostveil_tundra.glb',
  emberfall_caldera: '/garden/models/biomes/biome.emberfall_caldera.glb',
  sunken_archive: '/garden/models/biomes/biome.sunken_archive.glb',
  amber_dunes: '/garden/models/biomes/biome.amber_dunes.glb',
  mooncap_hollow: '/garden/models/biomes/biome.mooncap_hollow.glb',
  skywhisper_isles: '/garden/models/biomes/biome.skywhisper_isles.glb',
  thornveil_marsh: '/garden/models/biomes/biome.thornveil_marsh.glb',
  starfall_observatory: '/garden/models/biomes/biome.starfall_observatory.glb',
}

function modelForBiome(biomeKey: string): string | null {
  return BIOME_MODELS[biomeKey] ?? null
}
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 py-6 sm:px-6">
    <header>
      <p :class="overline">The Chronicle</p>
      <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
        Stories of the Grove
      </h1>
      <p class="mt-2 max-w-2xl text-[0.82rem] leading-relaxed text-ink3">
        Chapters unlock when you plant a species that belongs to them.
        {{ unlockedCount }} of
        {{ garden.story?.chapters.length ?? 0 }} discovered.
      </p>
    </header>

    <p v-if="!auth.isAuthenticated" class="mt-6 border-2 border-ink bg-surface p-4 text-sm">
      <RouterLink class="font-semibold underline decoration-2 underline-offset-2" to="/login">
        Sign in
      </RouterLink>
      to open the Chronicle.
    </p>

    <p
      v-else-if="garden.error"
      class="mt-4 border-2 border-danger bg-danger-wash p-3 text-sm text-danger"
    >
      {{ garden.error }}
    </p>

    <div v-if="auth.isAuthenticated && garden.story" class="mt-6">
      <section v-for="group in typeGroups" :key="group.key" class="mt-7 first:mt-0">
        <div class="flex flex-wrap items-baseline justify-between gap-2 border-b-2 border-ink pb-2">
          <h2 class="font-display text-lg font-bold tracking-tight text-ink">
            {{ group.label }}
          </h2>
          <p class="font-mono text-[0.6rem] uppercase tracking-[0.12em] text-ink4">
            {{ group.discovered }}/{{ group.chapters.length }} discovered
          </p>
        </div>

        <div class="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <button
            v-for="chapter in group.chapters"
            :key="chapter.chapter_key"
            type="button"
            :class="[
              card,
              'group flex h-full flex-col p-3.5 text-left transition',
              chapter.unlocked
                ? 'hover:-translate-y-0.5 hover:bg-lime-wash'
                : 'opacity-60 hover:opacity-80',
            ]"
            :aria-label="`Open chapter ${chapter.chapter_number}: ${chapter.title}${
              chapter.unlocked ? '' : ' (locked)'
            }`"
            @click="openChapter(chapter)"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.14em] text-ink4">
                Chapter {{ chapter.chapter_number }}
              </span>
              <span
                class="inline-flex items-center gap-1 rounded-full border px-1.5 py-[1px] font-mono text-[0.52rem] font-semibold uppercase tracking-[0.06em]"
                :class="
                  chapter.unlocked
                    ? 'border-lime-deep bg-lime-wash text-lime-ink'
                    : 'border-line bg-canvas text-ink4'
                "
              >
                {{ chapter.unlocked ? (chapter.read ? 'Read' : 'Unread') : 'Locked' }}
              </span>
            </div>

            <h3 class="mt-1.5 font-display text-[1.02rem] font-bold leading-snug tracking-tight text-ink">
              {{ chapter.title }}
            </h3>
            <p class="mt-1 line-clamp-2 text-[0.76rem] leading-relaxed text-ink3">
              {{ chapter.body }}
            </p>

            <div class="mt-auto flex items-center justify-between gap-2 pt-3">
              <span class="font-mono text-[0.56rem] text-ink4">
                {{ chapter.species.length }} species · {{ chapter.biomes.length }} biomes
              </span>
              <span
                class="inline-flex items-center gap-1 font-mono text-[0.56rem] font-semibold uppercase tracking-[0.08em] text-ink3 transition group-hover:text-lime-ink"
              >
                Open
                <QtIcon name="arrow-right" :size="10" />
              </span>
            </div>
          </button>
        </div>
      </section>
    </div>

    <p
      v-if="auth.isAuthenticated && garden.story && !garden.story.chapters.length"
      class="mt-4 text-[0.8rem] text-ink3"
    >
      The catalog has no chapters yet. Seed the Garden catalog to fill the Chronicle.
    </p>

    <!-- Chapter detail -->
    <div
      v-if="selectedChapter"
      class="fixed inset-0 z-50 flex items-end justify-center bg-ink/50 sm:items-center sm:p-6"
      role="dialog"
      aria-modal="true"
      :aria-label="`Chapter ${selectedChapter.chapter_number}: ${selectedChapter.title}`"
      @click.self="closeChapter"
    >
      <article
        :class="[
          card,
          'flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden sm:max-h-[85vh]',
        ]"
      >
        <header class="flex items-start justify-between gap-3 border-b-2 border-ink px-4 py-3 sm:px-5">
          <div class="min-w-0">
            <p class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.14em] text-ink4">
              Chapter {{ selectedChapter.chapter_number }} ·
              {{ typeLabel(selectedChapter) }}
            </p>
            <h2 class="mt-0.5 font-display text-xl font-bold tracking-tight text-ink">
              {{ selectedChapter.title }}
            </h2>
          </div>
          <button
            type="button"
            class="flex-none rounded-md border-2 border-ink bg-surface p-1.5 text-ink transition hover:bg-lime-wash"
            aria-label="Close chapter"
            @click="closeChapter"
          >
            <QtIcon name="x" :size="14" />
          </button>
        </header>

        <div class="min-h-0 flex-1 overflow-y-auto px-4 py-4 sm:px-5">
          <div class="flex flex-wrap items-center gap-2">
            <span
              class="rounded-full border px-2 py-0.5 text-[0.6rem] font-semibold uppercase tracking-[0.06em]"
              :class="
                selectedChapter.unlocked
                  ? 'border-lime-deep bg-lime-wash text-lime-ink'
                  : 'border-line bg-canvas text-ink4'
              "
            >
              {{ selectedChapter.unlocked ? 'Discovered' : 'Locked' }}
            </span>
            <span
              v-if="selectedChapter.unlocked"
              class="rounded-full border border-line bg-canvas px-2 py-0.5 text-[0.6rem] font-medium text-ink3"
            >
              {{ selectedChapter.read ? 'Read' : 'Unread' }}
            </span>
            <span class="font-mono text-[0.58rem] text-ink4">
              {{ selectedChapter.species.length }} species ·
              {{ selectedChapter.biomes.length }} biomes
            </span>
          </div>

          <p
            v-if="selectedChapter.unlocked"
            class="mt-4 whitespace-pre-wrap text-[0.86rem] leading-relaxed text-ink2"
          >
            {{ selectedChapter.body }}
          </p>
          <div
            v-else
            class="mt-4 border-2 border-dashed border-line bg-canvas px-3 py-3 text-[0.8rem] leading-relaxed text-ink3"
          >
            <p class="font-display text-sm font-semibold text-ink">This page is still sealed</p>
            <p class="mt-1">
              Plant a species from {{ typeLabel(selectedChapter) }} to reveal what the Grove
              remembers.
            </p>
          </div>

          <div v-if="selectedChapter.species.length" class="mt-5">
            <p class="mb-2 font-mono text-[0.58rem] uppercase tracking-widest text-ink4">
              Species in this chapter
            </p>
            <ul class="grid gap-2 sm:grid-cols-2">
              <li
                v-for="row in selectedChapter.species"
                :key="row.asset_id"
                class="flex items-center gap-2 rounded-md border border-line bg-canvas px-3 py-2"
              >
                <span
                  class="h-2 w-2 flex-shrink-0 rounded-full"
                  :style="{ backgroundColor: rarityColor(row.rarity) }"
                  aria-hidden="true"
                />
                <span class="truncate text-[0.8rem] font-medium">{{ row.display_name }}</span>
                <span
                  class="ml-auto inline-flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[0.58rem] font-semibold"
                  :style="{ color: rarityColor(row.rarity), borderColor: rarityColor(row.rarity) }"
                >
                  {{ categoryLabel(row.category) }}
                </span>
              </li>
            </ul>
          </div>

          <div v-if="selectedChapter.biomes.length" class="mt-5">
            <p class="mb-2 font-mono text-[0.58rem] uppercase tracking-widest text-ink4">
              Biomes in this chapter
            </p>
            <div class="grid gap-2 sm:grid-cols-2">
              <div
                v-for="biome in selectedChapter.biomes"
                :key="biome.biome_key"
                class="rounded-md border border-line bg-canvas px-3 py-2"
              >
                <p class="text-[0.8rem] font-medium text-ink">{{ biome.display_name }}</p>
                <p v-if="biome.tagline" class="mt-0.5 text-[0.7rem] leading-relaxed text-ink3">
                  {{ biome.tagline }}
                </p>
                <div
                  v-if="modelForBiome(biome.biome_key)"
                  class="mt-2 flex items-center justify-center"
                >
                  <GltfModelViewer
                    :src="String(modelForBiome(biome.biome_key))"
                    :auto-rotate="true"
                    :aria-label="`3D model of ${biome.display_name}`"
                    height="150"
                    :show-loading="false"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>
