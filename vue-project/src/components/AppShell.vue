<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import Navbar from './Navbar.vue'
import type { IconName } from '../lib/icons'
import QtIcon from './QtIcon.vue'
import QtMark from './QtMark.vue'
import { useAuthStore } from '../stores/auth'
import { useInsightsStore } from '../stores/insights'
import { useProjectStore } from '../stores/projects'
import { useTagStore } from '../stores/tags'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { initials } from '../lib/format'

const auth = useAuthStore()
const ui = useUiStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const tags = useTagStore()
const insights = useInsightsStore()
const route = useRoute()
const router = useRouter()

const nav: { name: string; to: string; label: string; icon: IconName }[] = [
  { name: 'home', to: '/home', label: 'Today', icon: 'home' },
  { name: 'insights', to: '/insights', label: 'Insights', icon: 'chart' },
  { name: 'profile', to: '/profile', label: 'Profile', icon: 'user' },
]

const avatarLabel = computed(() =>
  initials(auth.user?.username || auth.user?.email || 'QuickTodo'),
)

async function signOut(): Promise<void> {
  await auth.logout()
  tasks.clearTasks()
  projects.clearProjects()
  tags.clearTags()
  insights.reset()
  ui.notify('Signed out', 'info')
  await router.push('/')
}
</script>

<template>
  <div class="min-h-screen lg:pl-[248px]">
    <aside
      class="fixed inset-y-0 left-0 z-30 hidden w-[248px] flex-col border-r border-line bg-surface px-5 py-7 lg:flex"
    >
      <router-link to="/home" class="flex items-center gap-2.5" aria-label="QuickTodo home">
        <QtMark :size="30" />
        <span class="font-display text-xl font-semibold tracking-[-0.04em]">
          Quick<span class="text-lime-ink">Todo</span>
        </span>
      </router-link>

      <button
        type="button"
        class="qt-btn qt-btn-lime mt-7 w-full"
        @click="ui.openCreate()"
      >
        <QtIcon name="plus" :size="16" />
        New task
      </button>

      <nav class="mt-7 flex flex-col gap-0.5" aria-label="Main">
        <router-link
          v-for="item in nav"
          :key="item.name"
          :to="item.to"
          class="flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition"
          :class="
            route.name === item.name
              ? 'bg-canvas font-semibold text-ink'
              : 'text-ink3 hover:bg-canvas hover:text-ink'
          "
          :aria-current="route.name === item.name ? 'page' : undefined"
        >
          <QtIcon :name="item.icon" :size="17" />
          {{ item.label }}
          <span
            v-if="item.name === 'home' && tasks.tasks.length"
            class="ml-auto rounded-full bg-white px-2 py-0.5 font-mono text-[0.63rem] text-ink3"
          >
            {{ tasks.tasks.filter((task) => !task.is_completed).length }}
          </span>
        </router-link>
      </nav>

      <div class="mt-8 rounded-2xl bg-canvas p-3.5">
        <p class="font-display text-[0.82rem] font-semibold text-ink">Since you are here</p>
        <p class="mt-1 text-[0.72rem] leading-relaxed text-ink3">
          Capture first, organise later. Every task is three seconds away.
        </p>
        <button
          type="button"
          class="mt-2.5 inline-flex items-center gap-1 text-[0.72rem] font-semibold text-ink underline decoration-lime-deep decoration-2 underline-offset-4"
          @click="ui.openCreate()"
        >
          Add a task
          <QtIcon name="arrow-right" :size="13" />
        </button>
      </div>

      <div class="mt-auto flex items-center gap-2.5 border-t border-line pt-4">
        <router-link
          to="/profile"
          class="flex-none rounded-xl transition hover:opacity-85"
          aria-label="Open your profile"
        >
          <img
            v-if="auth.user?.photo_url"
            :src="auth.user.photo_url"
            :alt="auth.displayName"
            class="h-9 w-9 rounded-xl object-cover"
            referrerpolicy="no-referrer"
          />
          <div
            v-else
            class="grid h-9 w-9 place-items-center rounded-xl bg-ink font-display text-xs font-semibold text-white"
          >
            {{ avatarLabel }}
          </div>
        </router-link>
        <div class="min-w-0 flex-1">
          <p class="truncate text-[0.8rem] font-semibold text-ink">
            {{ auth.displayName }}
          </p>
          <p class="truncate text-[0.67rem] text-ink3">
            {{ auth.demoMode ? 'Demo workspace' : auth.user?.email }}
          </p>
        </div>
        <button
          type="button"
          class="rounded-lg p-1.5 text-ink3 transition hover:bg-canvas hover:text-ink"
          aria-label="Sign out"
          @click="signOut"
        >
          <QtIcon name="logout" :size="16" />
        </button>
      </div>
    </aside>

    <main class="min-h-screen pb-28 lg:pb-0">
      <slot />
    </main>

    <Navbar />
  </div>
</template>
