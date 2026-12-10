<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import QtIcon from './QtIcon.vue'
import { useAuthStore } from '../stores/auth'
import { useGardenStore } from '../stores/garden'
import { useTaskStore } from '../stores/task'
import { useThemeStore } from '../stores/theme'
import { useUiStore } from '../stores/ui'
import { formatDue } from '../lib/format'

const route = useRoute()
const tasks = useTaskStore()
const ui = useUiStore()
const garden = useGardenStore()
const theme = useThemeStore()
const auth = useAuthStore()

const onToday = computed(() => route.name === 'home')
const boardActive = computed(() => ui.taskView === 'board')

const query = ref('')
const open = ref(false)
const input = ref<HTMLInputElement | null>(null)

const results = computed(() => {
  const needle = query.value.trim().toLowerCase()
  if (!needle) return []
  return tasks.tasks
    .filter(
      (task) =>
        task.title.toLowerCase().includes(needle) ||
        (task.description ?? '').toLowerCase().includes(needle),
    )
    .slice(0, 6)
})

function pick(todoId: number): void {
  ui.openDetail(todoId)
  query.value = ''
  open.value = false
}

function focusSearch(): void {
  input.value?.focus()
  open.value = true
}

// "/" and ⌘K anywhere in the workspace land here via the ui store.
watch(
  () => ui.searchFocusTick,
  (tick) => {
    if (tick > 0) focusSearch()
  },
)

onMounted(() => {
  if (!garden.state) void garden.load()
})
</script>

<template>
  <header class="sticky top-0 z-30 border-b border-line bg-surface/95 backdrop-blur">
    <div class="flex h-12 items-center gap-3 px-4 sm:h-14 sm:px-6 lg:px-9">
      <div class="relative min-w-0 flex-1 sm:max-w-[30rem]">
        <QtIcon
          name="search"
          :size="14"
          class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink3"
        />
        <input
          ref="input"
          v-model="query"
          type="search"
          class="h-9 w-full rounded-[10px] border border-transparent bg-canvas pl-9 pr-14 text-[0.8rem] text-ink outline-none transition placeholder:text-ink4 focus:border-lime-deep focus:bg-surface focus:shadow-[0_0_0_3px_var(--color-lime-wash)]"
          placeholder="Search tasks, projects, notes…"
          aria-label="Search tasks"
          @focus="open = true"
          @input="open = true"
          @keydown.escape="open = false"
        />
        <kbd
          class="pointer-events-none absolute right-2.5 top-1/2 hidden -translate-y-1/2 rounded border border-line bg-surface px-1 py-px font-mono text-[0.6rem] text-ink4 sm:block"
        >
          ⌘K
        </kbd>

        <div
          v-if="open && query.trim()"
          class="absolute left-0 right-0 top-11 z-40 overflow-hidden rounded-xl border border-line bg-surface shadow-3"
        >
          <button
            v-for="task in results"
            :key="task.todo_id"
            type="button"
            class="flex w-full items-center gap-2.5 px-3 py-2 text-left transition hover:bg-canvas"
            @mousedown.prevent="pick(task.todo_id)"
          >
            <span
              class="grid h-4 w-4 flex-none place-items-center rounded-[5px] border"
              :class="
                task.is_completed ? 'border-ink bg-ink text-lime' : 'border-ink4 text-transparent'
              "
            >
              <QtIcon name="check" :size="9" />
            </span>
            <span class="min-w-0 flex-1">
              <span
                class="block truncate text-[0.8rem] font-medium"
                :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink2'"
              >
                {{ task.title }}
              </span>
              <span class="block text-[0.64rem] text-ink3">{{ formatDue(task.due_date) }}</span>
            </span>
          </button>
          <p v-if="!results.length" class="px-3 py-3 text-[0.75rem] text-ink3">
            No matching tasks.
          </p>
        </div>
      </div>

      <div class="ml-auto flex flex-none items-center gap-2">
        <router-link
          v-if="auth.user?.role === 'admin'"
          to="/admin"
          class="hidden items-center gap-1.5 rounded-full border border-line bg-surface px-2.5 py-1 font-mono text-[0.58rem] uppercase tracking-[0.06em] text-ink3 transition hover:border-ink4 hover:text-ink md:inline-flex"
          aria-label="Open the Admin dashboard"
        >
          Admin
        </router-link>
        <router-link
          to="/garden/garden"
          class="hidden items-center gap-1.5 rounded-full border border-line bg-surface px-2.5 py-1 font-mono text-[0.58rem] uppercase tracking-[0.06em] text-ink3 transition hover:border-ink4 hover:text-ink md:inline-flex"
          :aria-label="
            garden.progression
              ? `Garden level ${garden.progression.level}, ${garden.progression.points} points`
              : 'Open the Garden'
          "
        >
          <template v-if="garden.progression">
            Lv {{ garden.progression.level }} · {{ garden.progression.points }} pt
          </template>
          <template v-else>Garden</template>
        </router-link>
        <button
          v-if="onToday"
          type="button"
          class="hidden h-9 w-9 flex-none place-items-center rounded-[10px] border border-line bg-surface transition md:grid"
          :class="
            boardActive
              ? 'border-lime-deep bg-lime-wash text-ink ring-2 ring-lime hover:bg-lime-wash'
              : 'text-ink2 hover:border-ink4'
          "
          :aria-pressed="boardActive"
          :title="boardActive ? 'Show the list view' : 'Show the board view'"
          aria-label="Toggle board view"
          @click="ui.toggleTaskView()"
        >
          <QtIcon name="board" :size="15" />
        </button>
        <button
          type="button"
          class="grid h-9 w-9 flex-none place-items-center rounded-[10px] border border-line bg-surface text-ink2 transition hover:border-ink4 hover:text-ink"
          :aria-pressed="theme.dark"
          :aria-label="theme.dark ? 'Switch to light theme' : 'Switch to dark theme'"
          :title="theme.dark ? 'Light theme' : 'Dark theme'"
          @click="theme.toggle()"
        >
          <QtIcon :name="theme.dark ? 'sun' : 'moon'" :size="15" />
        </button>
        <button
          type="button"
          class="qt-btn qt-btn-ink h-9 px-3.5 text-[0.78rem]"
          @click="ui.openCreate()"
        >
          <QtIcon name="plus" :size="14" />
          <span class="hidden sm:inline">New task</span>
          <span class="sm:hidden">New</span>
        </button>
      </div>
    </div>
  </header>
</template>
