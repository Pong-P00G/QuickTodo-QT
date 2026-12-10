<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import Navbar from './Navbar.vue'
import ShortcutHelp from './ShortcutHelp.vue'
import WorkspaceNavbar from './WorkspaceNavbar.vue'
import type { IconName } from '../lib/icons'
import QtIcon from './QtIcon.vue'
import QtMark from './QtMark.vue'
import { useAuthStore } from '../stores/auth'
import { useInsightsStore } from '../stores/insights'
import { useProjectStore } from '../stores/projects'
import { useReminderStore } from '../stores/reminders'
import { useTagStore } from '../stores/tags'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage, initials } from '../lib/format'
import { ShortcutRegistry, isTypingContext } from '../lib/shortcuts'

const auth = useAuthStore()
const ui = useUiStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const reminderStore = useReminderStore()
const tags = useTagStore()
const insights = useInsightsStore()
const route = useRoute()
const router = useRouter()

const nav: { name: string; to: string; label: string; icon: IconName }[] = [
  { name: 'home', to: '/home', label: 'Today', icon: 'home' },
  { name: 'calendar', to: '/calendar', label: 'Calendar', icon: 'calendar' },
  { name: 'habits', to: '/habits', label: 'Habits', icon: 'habit' },
  { name: 'templates', to: '/templates', label: 'Templates', icon: 'template' },
  { name: 'insights', to: '/insights', label: 'Insights', icon: 'chart' },
  { name: 'reminders', to: '/reminders', label: 'Reminders', icon: 'alarm' },
  { name: 'garden-landing', to: '/garden', label: 'The Garden', icon: 'garden' },
  { name: 'inbox', to: '/inbox', label: 'Inbox', icon: 'inbox' },
  { name: 'profile', to: '/profile', label: 'Profile', icon: 'user' },
]

function isActive(name: string, to: string): boolean {
  if (to === '/garden') return route.path.startsWith('/garden')
  return route.name === name
}

const projectRows = computed(() =>
  [...projects.projects]
    .filter((project) => !project.archived_at)
    .sort((a, b) => a.position - b.position)
    .map((project) => ({
      ...project,
      open: tasks.tasks.filter(
        (task) => task.project_id === project.project_id && !task.is_completed,
      ).length,
    })),
)

const openCount = computed(() => tasks.tasks.filter((task) => !task.is_completed).length)

function projectActive(projectId: number): boolean {
  return route.path === '/projects' && Number(route.query.project) === projectId
}

// The sidebar shows live counts, so it needs the same data the page displays.
onMounted(() => {
  if (!auth.isAuthenticated) return
  if (!tasks.loaded) void tasks.fetchTasks().catch(() => undefined)
  if (!projects.loaded) void projects.fetchProjects().catch(() => undefined)
  // Reminder alerts follow the user across every page of the workspace.
  reminderStore.startAlertPolling()
})

onBeforeUnmount(() => reminderStore.stopAlertPolling())

const avatarLabel = computed(() =>
  initials(auth.user?.username || auth.user?.email || 'QuickTodo'),
)

const inboxCount = computed(
  () => tasks.tasks.filter((task) => task.project_id === null && !task.is_completed).length,
)

const snoozeMinutes = [5, 15, 60]

async function snoozeReminder(reminderId: number, minutes: number): Promise<void> {
  try {
    await reminderStore.snoozeAlert(reminderId, minutes)
    ui.notify(`Snoozed for ${minutes} minutes`, 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not snooze the reminder'), 'error')
  }
}

async function signOut(): Promise<void> {
  await auth.logout()
  tasks.clearTasks()
  projects.clearProjects()
  reminderStore.clearReminders()
  tags.clearTags()
  insights.reset()
  ui.notify('Signed out', 'info')
  await router.push('/')
}

// ── Global keyboard shortcuts ──────────────────────────────────────────────
// Registered once here so they work on every workspace page. Multi-key
// sequences ("g h") live in the registry; page-local chords (f, j/k on the
// task list) stay with their pages.
const shortcuts = new ShortcutRegistry()

function go(path: string): (event: KeyboardEvent) => void {
  return (event) => {
    event.preventDefault()
    void router.push(path)
  }
}

shortcuts.register(
  { chord: 'g h', handler: go('/home') },
  { chord: 'g p', handler: go('/projects') },
  { chord: 'g c', handler: go('/calendar') },
  { chord: 'g i', handler: go('/inbox') },
  { chord: 'g t', handler: go('/templates') },
  { chord: 'g g', handler: go('/garden/garden') },
  { chord: '/', handler: (event) => { event.preventDefault(); ui.requestSearchFocus() } },
  { chord: 'mod+k', handler: (event) => { event.preventDefault(); ui.requestSearchFocus() } },
  { chord: 'n', handler: (event) => { event.preventDefault(); ui.openCreate() } },
  { chord: '?', handler: (event) => { event.preventDefault(); ui.toggleShortcutsHelp() } },
  {
    chord: 'escape',
    handler: () => {
      if (ui.shortcutsHelpOpen) ui.toggleShortcutsHelp()
    },
  },
)

function onKeydown(event: KeyboardEvent): void {
  shortcuts.handleKeydown(event, isTypingContext(event.target))
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  shortcuts.reset()
})
</script>

<template>
  <div class="min-h-screen lg:pl-62">
    <aside
      class="fixed inset-y-0 left-0 z-30 hidden w-62 flex-col border-r border-line bg-surface px-3 py-5 lg:flex"
    >
      <router-link
        to="/home"
        class="flex items-center gap-2.5 px-2 pb-1"
        aria-label="QuickTodo home"
      >
        <QtMark :size="28" />
        <span class="font-display text-[1.06rem] font-semibold tracking-[-0.04em]">
          Quick<span class="text-lime-ink">Todo</span>
        </span>
      </router-link>

      <div class="mt-5 flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto pb-2 no-scrollbar">
        <nav class="flex flex-col gap-0.75" aria-label="Main">
          <router-link
            v-for="item in nav"
            :key="item.name"
            :to="item.to"
            class="flex items-center gap-2.5 rounded-[10px] px-2.5 py-2 text-[0.82rem] font-medium transition"
            :class="
              isActive(item.name, item.to)
                ? 'bg-canvas font-semibold text-ink'
                : 'text-ink3 hover:bg-canvas hover:text-ink'
            "
            :aria-current="isActive(item.name, item.to) ? 'page' : undefined"
          >
            <QtIcon :name="item.icon" :size="16" />
            {{ item.label }}
            <span
              v-if="item.name === 'home' && openCount"
              class="ml-auto font-mono text-[0.6rem] text-ink4"
            >
              {{ openCount }}
            </span>
            <span
              v-else-if="item.name === 'inbox' && inboxCount"
              class="ml-auto font-mono text-[0.6rem] text-ink4"
            >
              {{ inboxCount }}
            </span>
          </router-link>
        </nav>

        <div>
          <div class="flex items-center justify-between px-2.5 pb-0.5">
            <p class="font-mono text-[0.58rem] uppercase tracking-widest text-ink4">
              Projects
            </p>
            <router-link
              to="/projects"
              class="text-[0.64rem] font-medium text-ink4 transition hover:text-ink"
            >
              All
            </router-link>
          </div>
          <div v-if="projectRows.length" class="flex flex-col gap-0.5">
            <router-link
              v-for="project in projectRows"
              :key="project.project_id"
              :to="{ path: '/projects', query: { project: project.project_id } }"
              class="flex items-center gap-2.5 rounded-[9px] px-2.5 py-1.5 text-[0.8rem] transition"
              :class="
                projectActive(project.project_id)
                  ? 'bg-canvas font-semibold text-ink'
                  : 'text-ink3 hover:bg-canvas hover:text-ink'
              "
            >
              <span
                class="h-1.5 w-1.5 flex-none rounded-xs"
                :style="{ backgroundColor: project.color }"
                aria-hidden="true"
              />
              <span class="min-w-0 flex-1 truncate">{{ project.project_name }}</span>
              <span class="font-mono text-[0.58rem] text-ink4">{{ project.open }}</span>
            </router-link>
          </div>
          <p v-else class="px-2.5 text-[0.72rem] leading-relaxed text-ink4">No projects yet.</p>
        </div>
      </div>

      <div class="mt-3 rounded-xl bg-canvas p-3">
        <p class="font-display text-[0.78rem] font-semibold text-ink">Since you are here</p>
        <p class="mt-0.5 text-[0.68rem] leading-relaxed text-ink3">
          Capture first, organise later. Every task is three seconds away.
        </p>
        <button
          type="button"
          class="mt-1.5 inline-flex items-center gap-1 text-[0.68rem] font-semibold text-ink underline decoration-lime-deep decoration-2 underline-offset-4"
          @click="ui.openCreate()"
        >
          Add a task
          <QtIcon name="arrow-right" :size="12" />
        </button>
      </div>

      <div class="mt-auto flex items-center gap-2.5 border-t border-line px-1 pt-3">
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
            class="grid h-9 w-9 place-items-center rounded-[9px] bg-ink font-display text-[0.7rem] font-semibold text-white"
          >
            {{ avatarLabel }}
          </div>
        </router-link>
        <div class="min-w-0 flex-1">
          <p class="truncate text-[0.78rem] font-semibold text-ink">
            {{ auth.displayName }}
          </p>
          <p class="truncate text-[0.64rem] text-ink3">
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
      <WorkspaceNavbar />
      <slot />
    </main>

    <Navbar />

    <ShortcutHelp />

    <!-- Alerts released by /reminders/due; acknowledged ones are done. -->
    <div
      v-if="reminderStore.alerts.length"
      class="fixed right-4 top-4 z-50 flex w-[min(22rem,calc(100vw-2rem))] flex-col gap-2"
      aria-live="assertive"
      aria-label="Reminders"
    >
      <article
        v-for="alert in reminderStore.alerts"
        :key="alert.reminder_id"
        class="rounded-2xl border border-line bg-white p-4 shadow-lg"
      >
        <p class="flex items-center gap-1.5 font-mono text-[0.58rem] uppercase tracking-widest text-ink4">
          <QtIcon name="alarm" :size="12" />
          Reminder · {{ alert.project_id ? 'Project' : 'Task' }}
          <span v-if="alert.is_daily">· Daily</span>
        </p>
        <h2 class="mt-1 font-display text-sm font-semibold text-ink">{{ alert.title }}</h2>
        <p v-if="alert.message" class="mt-1 text-[0.76rem] leading-relaxed text-ink3">
          {{ alert.message }}
        </p>
        <div class="mt-3 flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            class="qt-btn qt-btn-ink h-8 px-3 text-[0.72rem]"
            @click="reminderStore.dismissAlert(alert.reminder_id)"
          >
            Got it
          </button>
          <button
            v-for="minutes in snoozeMinutes"
            :key="minutes"
            type="button"
            class="qt-btn qt-btn-outline h-8 px-2.5 text-[0.7rem]"
            @click="snoozeReminder(alert.reminder_id, minutes)"
          >
            Snooze {{ minutes }}m
          </button>
        </div>
      </article>
    </div>
  </div>
</template>
