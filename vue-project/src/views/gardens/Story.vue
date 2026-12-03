<script setup lang="ts">
import { onMounted, computed } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { rarityColor, categoryLabel } from '../../lib/garden-ui'
import GltfModelViewer from '../../components/garden/GltfModelViewer.vue'
import type { GardenStoryChapter } from '../../types/garden'

const auth = useAuthStore()
const garden = useGardenStore()

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const card = 'border-2 border-ink bg-surface p-4 shadow-pixel'

onMounted(() => {
  if (auth.isAuthenticated) void garden.loadStory()
})

const unlockedCount = computed(() =>
  (garden.story?.chapters ?? []).filter((chapter) => chapter.unlocked).length
)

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

    <div v-if="auth.isAuthenticated && garden.story" class="mt-8 grid gap-4 lg:grid-cols-2">
      <template v-for="chapter in garden.story.chapters" :key="chapter.chapter_key">
        <article
          :class="[
            card,
            chapter.unlocked ? 'text-ink' : 'opacity-50 text-ink3',
          ]"
        >
          <div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            <p :class="overline">
              Chapter {{ chapter.chapter_number }}
              <span
                v-if="chapter.tag"
                class="ml-1 rounded-full border border-line px-1.5 py-[1px] text-[0.55rem] font-mono text-ink4"
              >
                {{ chapter.tag }}
              </span>
            </p>
            <p class="font-mono text-[0.6rem] text-ink3">
              {{ chapter.species.length }} species ·
              {{ chapter.biomes.length }} biomes
            </p>
          </div>
          <h2 class="mt-1 font-display text-xl font-bold tracking-tight text-ink truncate">
            {{ chapter.title }}
          </h2>
          <p class="mt-1 text-[0.82rem] leading-relaxed text-ink2 whitespace-pre-wrap">
            {{ chapter.body }}
          </p>

          <!-- Progress chips -->
          <div class="mt-3 flex items-center gap-2">
            <span
              class="rounded-full border border-line px-2 py-0.5 text-[0.6rem] font-medium"
              :class="
                chapter.read
                  ? 'bg-lime-wash text-lime-ink border-lime-deep'
                  : 'bg-canvas text-ink3 border-line'
              "
            >
              {{ chapter.read ? 'Read' : 'Unread' }}
            </span>
            <span
              class="rounded-full border border-line px-2 py-0.5 text-[0.6rem] font-medium"
              :class="
                chapter.unlocked
                  ? 'bg-canvas text-ink border-line'
                  : 'bg-canvas-deep text-ink4 border-line-deep'
              "
            >
              {{ chapter.unlocked ? 'Discovered' : 'Locked' }}
            </span>
          </div>

          <!-- Species -->
          <div v-if="chapter.species.length" class="mt-3">
            <p class="mb-2 font-mono text-[0.6rem] uppercase tracking-widest text-ink4">
              Species in this chapter
            </p>
            <ul class="grid gap-2 sm:grid-cols-2">
              <li
                v-for="row in chapter.species"
                :key="row.asset_id"
                class="flex items-center gap-2 rounded-md border border-line px-3 py-2 bg-canvas"
              >
                <span
                  class="flex-shrink-0 h-2 w-2 rounded-full"
                  :style="{ backgroundColor: rarityColor(row.rarity) }"
                  aria-hidden="true"
                />
                <span class="text-[0.8rem] font-medium truncate">{{ row.display_name }}</span>
                <span
                  class="ml-auto inline-flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[0.58rem] font-semibold"
                  :style="{ color: rarityColor(row.rarity), borderColor: rarityColor(row.rarity) }"
                >
                  {{ categoryLabel(row.category) }}
                </span>
              </li>
            </ul>
          </div>

          <!-- Biomes -->
          <div v-if="chapter.biomes.length" class="mt-3 grid gap-3 sm:grid-cols-2">
            <div>
              <p class="mb-2 font-mono text-[0.6rem] uppercase tracking-widest text-ink4">
                Biomes in this chapter
              </p>
              <div class="grid gap-2 sm:grid-cols-2">
                <template v-for="biome in chapter.biomes" :key="biome.biome_key">
                  <div
                    class="rounded-md border border-line px-3 py-2 bg-canvas text-[0.8rem] font-medium text-ink"
                  >
                    {{ biome.display_name }}
                  </div>
                </template>
              </div>
            </div>
            <div class="relative min-h-[160px]">
              <template v-for="biome in chapter.biomes" :key="biome.biome_key">
                <div
                  v-if="modelForBiome(biome.biome_key)"
                  class="absolute inset-0 flex items-center justify-center p-2"
                >
                  <GltfModelViewer
                    :src="String(modelForBiome(biome.biome_key))"
                    :auto-rotate="true"
                    :aria-label="`3D model of ${biome.display_name}`"
                    height="160"
                    :show-loading="false"
                  />
                </div>
              </template>
            </div>
          </div>

          <div
            v-if="!chapter.unlocked"
            class="mt-3 rounded-lg border border-dashed border-line bg-white/60 px-3 py-2 text-[0.72rem] text-ink3"
          >
            Plant one of these to unlock:
            {{ chapter.species.map((row) => row.display_name).join(', ') }}
          </div>
        </article>
      </template>
    </div>

    <p
      v-if="auth.isAuthenticated && garden.story && !garden.story.chapters.length"
      class="mt-4 text-[0.8rem] text-ink3"
    >
      The catalog has no chapters yet. Seed the Garden catalog to fill the Chronicle.
    </p>
  </section>
</template>
