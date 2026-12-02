<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'

import { useAuthStore } from '../../stores/auth'
import { useGardenStore } from '../../stores/garden'
import { useGardenTheme } from '../../lib/garden-theme'

const auth = useAuthStore()
const garden = useGardenStore()
const route = useRoute()
const { dark, toggle } = useGardenTheme()

const links = [
  { name: 'garden-world', to: '/garden/world', label: 'The World' },
  { name: 'garden-home', to: '/garden/garden', label: 'Garden' },
  { name: 'garden-browse', to: '/garden/browse', label: 'Browse' },
  { name: 'garden-inventory', to: '/garden/inventory', label: 'Inventory' },
  { name: 'garden-shop', to: '/garden/shop', label: 'Shop' },
  { name: 'garden-story', to: '/garden/story', label: 'Story' },
]

const chipClass =
  'inline-flex items-center gap-1.5 border-2 border-ink bg-surface px-3 py-1.5 text-[0.72rem] font-bold text-ink shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-x-px hover:-translate-y-px hover:bg-lime-wash hover:shadow-[3px_3px_0_var(--color-ink)]'

const activeName = computed(() => String(route.name ?? ''))
const isLanding = computed(() => route.name === 'garden-landing')

onMounted(() => {
  if (auth.isAuthenticated && !garden.state) void garden.load()
})
</script>

<template>
  <header class="sticky top-0 z-40 border-b-2 border-ink bg-canvas">
    <div class="mx-auto flex h-16 w-full max-w-[1190px] items-center gap-3 px-4 sm:px-6">
      <router-link to="/garden" class="flex items-center gap-2.5" aria-label="The Garden home">
        <span
          class="grid h-9 w-9 grid-cols-2 gap-[3px] border-2 border-ink bg-ink p-[5px] shadow-[3px_3px_0_var(--color-ink)]"
          aria-hidden="true"
        >
          <span class="bg-lime" />
          <span class="bg-white/25" />
          <span class="bg-white/25" />
          <span class="bg-lime" />
        </span>
        <span class="font-display text-[1.05rem] font-bold tracking-[-0.04em] text-ink">
          The <span class="text-lime-ink">Garden</span>
        </span>
        <span
          class="hidden border-2 border-ink bg-surface px-2 py-0.5 font-pixel text-[0.42rem] leading-[1.9] text-ink3 sm:inline"
        >
          GROVE
        </span>
      </router-link>

      <nav class="ml-auto hidden items-center gap-1.5 lg:flex" aria-label="The Garden">
        <router-link
          v-for="link in links"
          :key="link.name"
          :to="link.to"
          :class="[chipClass, activeName === link.name ? 'bg-lime shadow-[3px_3px_0_var(--color-ink)]' : '']"
          :aria-current="activeName === link.name ? 'page' : undefined"
        >
          {{ link.label }}
        </router-link>
      </nav>

      <div class="ml-auto flex items-center gap-2 lg:ml-3">
        <router-link
          v-if="auth.isAuthenticated && garden.progression"
          to="/garden/garden"
          class="hidden items-center gap-1.5 border-2 border-ink bg-surface px-2.5 py-1.5 transition hover:-translate-y-0.5 hover:shadow-[2px_2px_0_var(--color-ink)] sm:inline-flex"
          :aria-label="`Level ${garden.progression.level}, ${garden.progression.title}`"
        >
          <span class="font-pixel text-[0.42rem] leading-[1.9] text-lime-ink">
            LV {{ garden.progression.level }}
          </span>
          <span class="text-[0.66rem] font-bold text-ink3">
            {{ garden.progression.title }}
          </span>
        </router-link>
        <router-link
          v-if="auth.isAuthenticated"
          to="/garden/shop"
          class="inline-flex items-center gap-1.5 border-2 border-ink bg-lime px-2.5 py-1.5 font-mono text-[0.6rem] font-bold uppercase tracking-[0.08em] text-ink shadow-[2px_2px_0_var(--color-ink)] transition hover:-translate-y-0.5"
          :aria-label="`${garden.momentsAvailable} Moments available`"
        >
          <span aria-hidden="true">✦</span>
          {{ garden.momentsAvailable }} Moments
        </router-link>
        <router-link
          v-if="!auth.isAuthenticated"
          :to="isLanding ? '/auth?next=/garden/world' : '/auth'"
          :class="[chipClass, 'max-sm:hidden bg-lime shadow-[3px_3px_0_var(--color-ink)]']"
        >
          Enter the Grove
        </router-link>
        <router-link v-else to="/home" :class="[chipClass, 'max-sm:hidden']">
          QuickTodo
        </router-link>
        <button
          type="button"
          class="inline-flex h-[2.35rem] w-[2.35rem] items-center justify-center border-2 border-ink bg-surface text-sm font-bold text-ink2 shadow-[2px_2px_0_rgba(29,48,45,0.18)] transition hover:-translate-y-px hover:bg-lime hover:text-ink hover:shadow-[3px_3px_0_var(--color-ink)]"
          :aria-pressed="dark"
          :aria-label="dark ? 'Switch to light theme' : 'Switch to dark theme'"
          :title="dark ? 'Light theme' : 'Dark theme'"
          @click="toggle"
        >
          ◐
        </button>
      </div>
    </div>

    <nav
      class="no-scrollbar flex gap-1 overflow-x-auto border-t-2 border-ink bg-canvas px-3 py-2 lg:hidden"
      aria-label="The Garden"
    >
      <router-link
        v-for="link in links"
        :key="link.name"
        :to="link.to"
        :class="[
          chipClass,
          'flex-none',
          activeName === link.name ? 'bg-lime shadow-[3px_3px_0_var(--color-ink)]' : '',
        ]"
        :aria-current="activeName === link.name ? 'page' : undefined"
      >
        {{ link.label }}
      </router-link>
    </nav>
  </header>
</template>
