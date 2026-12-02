<script setup lang="ts">
import { onMounted } from 'vue'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { rarityColor } from '../../lib/garden-ui'

const auth = useAuthStore()
const garden = useGardenStore()

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
const card = 'border-2 border-ink bg-surface p-4 shadow-pixel'

onMounted(() => {
  if (auth.isAuthenticated) void garden.loadStory()
})
</script>

<template>
  <section class="mx-auto w-full max-w-[1190px] px-4 py-6 sm:px-6">
    <header>
      <p :class="overline">The Chronicle</p>
      <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
        Stories of the Grove
      </h1>
      <p class="mt-2 max-w-2xl text-[0.82rem] leading-relaxed text-ink3">
        Chapters unlock when you plant a species that belongs to them. The server tracks what you
        have read.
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

    <ol v-if="auth.isAuthenticated" class="mt-6 space-y-3">
      <li
        v-for="chapter in garden.story?.chapters ?? []"
        :key="chapter.chapter_key"
        :class="[card, chapter.unlocked ? '' : 'opacity-60']"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <p :class="overline">
            Chapter {{ chapter.chapter_number }} ·
            {{ chapter.unlocked ? 'Unlocked' : 'Locked' }}
          </p>
          <p class="font-mono text-[0.6rem] text-ink3">{{ chapter.species.length }} species</p>
        </div>
        <h2 class="mt-1 font-display text-xl font-bold tracking-tight text-ink">
          {{ chapter.title }}
        </h2>
        <p class="mt-1 text-[0.82rem] leading-relaxed text-ink2">{{ chapter.body }}</p>
        <p v-if="!chapter.unlocked" class="mt-2 font-mono text-[0.68rem] text-ink3">
          Plant one of these to unlock:
          {{ chapter.species.map((row) => row.display_name).join(', ') }}
        </p>
        <ul v-else class="mt-3 flex flex-wrap gap-2">
          <li
            v-for="row in chapter.species"
            :key="row.asset_id"
            class="border-2 border-line/30 bg-canvas px-2 py-1 text-xs font-semibold"
            :style="{ color: rarityColor(row.rarity) }"
          >
            {{ row.display_name }}
          </li>
        </ul>
      </li>
    </ol>

    <p
      v-if="auth.isAuthenticated && garden.story && !garden.story.chapters.length"
      class="mt-4 text-[0.8rem] text-ink3"
    >
      The catalog has no chapters yet. Seed the Garden catalog to fill the Chronicle.
    </p>
  </section>
</template>
