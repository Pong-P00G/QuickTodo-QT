<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import AppShell from '../components/AppShell.vue'
import EmptyState from '../components/EmptyState.vue'
import HomeTaskCard from '../components/HomeTaskCard.vue'
import ProgressRing from '../components/ProgressRing.vue'
import QtIcon from '../components/QtIcon.vue'
import StatusTabs from '../components/StatusTabs.vue'
import WeekStrip from '../components/WeekStrip.vue'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/projects'
import { useReminderStore } from '../stores/reminders'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { dayKey, errorMessage, formatDue, formatShortDate, isOverdue, todayKey } from '../lib/format'
import { completionRate, completionStreak } from '../lib/stats'
import type { Reminder, StatusFilter, Todo } from '../lib/types'

interface TaskGroup {
  id: number | null
  name: string
  color: string
  tasks: Todo[]
}

const auth = useAuthStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const reminderStore = useReminderStore()
const ui = useUiStore()

const today = todayKey()
const selectedDay = ref(today)
const status = ref<StatusFilter>('todo')
const view = computed<'list' | 'board'>({
  get: () => ui.taskView,
  set: (value) => ui.setTaskView(value),
})
const sortMode = ref<'group' | 'priority'>('group')
const loadError = ref<string | null>(null)

const selectedDayDate = computed(() => {
  const date = new Date(`${selectedDay.value}T00:00:00`)
  return Number.isNaN(date.getTime()) ? new Date() : date
})

const selectedDayLabel = computed(() =>
  selectedDayDate.value.toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  }),
)

const selectedDayWeekday = computed(() =>
  selectedDayDate.value.toLocaleDateString('en-US', { weekday: 'long' }),
)

const selectedDayIsToday = computed(() => selectedDay.value === today)
const pendingTasks = computed(() => tasks.tasks.filter((task) => isOverdue(task)))
const pendingCount = computed(() => pendingTasks.value.length)

const tasksForSelectedDay = computed(() =>
  tasks.tasks.filter((task) => {
    if (!task.due_date) return selectedDayIsToday.value
    return dayKey(task.due_date) === selectedDay.value
  }),
)

const todoForDay = computed(() => {
  const byDay = tasksForSelectedDay.value.filter((task) => !task.is_completed)
  if (!selectedDayIsToday.value) return byDay

  const seen = new Set(byDay.map((task) => task.todo_id))
  const heldOver = tasks.tasks.filter(
    (task) => !task.is_completed && isOverdue(task) && !seen.has(task.todo_id),
  )
  return [...heldOver, ...byDay]
})

const completedForDay = computed(() =>
  tasks.tasks.filter(
    (task) =>
      task.is_completed && dayKey(task.completed_at ?? task.updated_at) === selectedDay.value,
  ),
)

const visibleTasks = computed(() => {
  if (status.value === 'pending') return pendingTasks.value
  if (status.value === 'completed') return completedForDay.value
  return todoForDay.value
})

function orderedRows(rows: Todo[]): Todo[] {
  if (sortMode.value !== 'priority') return rows
  return [...rows].sort(
    (a, b) => a.priority - b.priority || (a.due_date ?? '').localeCompare(b.due_date ?? ''),
  )
}

const groups = computed<TaskGroup[]>(() => {
  const buckets = new Map<number | null, Todo[]>()
  for (const task of visibleTasks.value) {
    const key = task.project_id ?? null
    const rows = buckets.get(key) ?? []
    rows.push(task)
    buckets.set(key, rows)
  }

  const result: TaskGroup[] = []
  const ordered = [...projects.projects].sort((a, b) => a.position - b.position)
  for (const project of ordered) {
    const rows = buckets.get(project.project_id)
    if (rows && rows.length) {
      result.push({
        id: project.project_id,
        name: project.project_name,
        color: project.color,
        tasks: orderedRows(rows),
      })
      buckets.delete(project.project_id)
    }
  }

  const inbox = buckets.get(null)
  if (inbox && inbox.length) {
    result.push({ id: null, name: 'Inbox', color: '#A1A1AA', tasks: orderedRows(inbox) })
    buckets.delete(null)
  }

  for (const [key, rows] of buckets) {
    if (key === null || !rows.length) continue
    result.push({ id: key, name: `Project #${key}`, color: '#A1A1AA', tasks: orderedRows(rows) })
  }
  return result
})

const priorityTasks = computed(() =>
  [...visibleTasks.value].sort(
    (a, b) => a.priority - b.priority || (a.due_date ?? '').localeCompare(b.due_date ?? ''),
  ),
)

const boardTasks = computed(() =>
  sortMode.value === 'group' ? groups.value.flatMap((group) => group.tasks) : priorityTasks.value,
)

const subtaskCounts = computed<Record<number, { done: number; total: number }>>(() => {
  const counts: Record<number, { done: number; total: number }> = {}
  for (const task of tasks.tasks) {
    const rows = tasks.subtasksFor(task.todo_id)
    if (!rows.length) continue
    counts[task.todo_id] = {
      done: rows.filter((row) => row.is_completed).length,
      total: rows.length,
    }
  }
  return counts
})

watch(
  [view, boardTasks],
  ([currentView, rows]) => {
    if (currentView !== 'board') return
    void tasks.fetchSubtasksFor(rows.map((task) => task.todo_id))
  },
  { immediate: true },
)

const taskDays = computed<Record<string, number>>(() => {
  const map: Record<string, number> = {}
  for (const task of tasks.tasks) {
    const key = dayKey(task.due_date)
    if (key) map[key] = (map[key] ?? 0) + 1
  }
  return map
})

const dayDone = computed(() => tasksForSelectedDay.value.filter((task) => task.is_completed).length)
const dayTotal = computed(() => tasksForSelectedDay.value.length)
const dayProgress = computed(() => (dayTotal.value ? dayDone.value / dayTotal.value : 0))

const dayMeta = computed(() => {
  if (!dayTotal.value) return 'No tasks scheduled'
  const noun = dayTotal.value === 1 ? 'task' : 'tasks'
  const done = `${dayDone.value} done`
  if (view.value === 'board')
    return `${dayTotal.value} ${noun} · ${done} · ${
      sortMode.value === 'group' ? 'grouped board' : 'priority board'
    }`
  return `${dayTotal.value} ${noun} · ${done} · sorted by ${sortMode.value}`
})

const addTaskLabel = computed(() =>
  selectedDayIsToday.value ? 'Add a task to today' : `Add a task to ${selectedDayWeekday.value}`,
)

const syncLabel = computed(() => (auth.demoMode ? 'Demo workspace' : 'Synced'))

const weekBars = computed(() => {
  const cursor = new Date()
  cursor.setHours(0, 0, 0, 0)
  const offset = (cursor.getDay() + 6) % 7
  const start = new Date(cursor)
  start.setDate(start.getDate() - offset)

  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(start)
    date.setDate(start.getDate() + index)
    const key = dayKey(date)
    const count = tasks.tasks.filter(
      (task) => task.is_completed && dayKey(task.completed_at) === key,
    ).length
    return {
      key: key ?? '',
      label: date.toLocaleDateString('en-US', { weekday: 'narrow' }),
      count,
      isToday: key === today,
    }
  })
})

const weekMax = computed(() => Math.max(1, ...weekBars.value.map((bar) => bar.count)))
const weekDone = computed(() => weekBars.value.reduce((sum, bar) => sum + bar.count, 0))
const rate = computed(() => completionRate(tasks.tasks))
const streak = computed(() => completionStreak(tasks.tasks))

const insight = computed(() => {
  const buckets = [0, 0, 0, 0, 0, 0, 0]
  for (const task of tasks.tasks) {
    if (!task.is_completed || !task.completed_at) continue
    const date = new Date(task.completed_at)
    const index = (date.getDay() + 6) % 7
    buckets[index] = (buckets[index] ?? 0) + 1
  }
  const max = Math.max(...buckets)
  const names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  if (!max) {
    return {
      title: 'Not enough signal yet',
      body: 'Complete a few tasks and this panel will point at your strongest day.',
    }
  }
  const best = buckets.indexOf(max)
  const name = names[best] ?? 'One day'
  return {
    title: `${name} is your strongest day`,
    body: `You finish the most work on ${name.toLowerCase()}. Move one high-priority task there and the week lands better.`,
  }
})

const focusTotal = 25 * 60
const focusLeft = ref(0)
const focusRunning = ref(false)
let focusTimer: number | undefined

const focusTask = computed(() => visibleTasks.value.find((task) => !task.is_completed) ?? null)
const focusProgress = computed(() => (focusTotal - focusLeft.value) / focusTotal)
const focusLabel = computed(() => {
  const minutes = Math.floor(focusLeft.value / 60)
  const seconds = focusLeft.value % 60
  return `${minutes}:${String(seconds).padStart(2, '0')}`
})
const focusButtonLabel = computed(() =>
  focusRunning.value || focusLeft.value > 0 ? `Focus ${focusLabel.value}` : 'Focus',
)

function stopFocusTimer(): void {
  if (focusTimer !== undefined) {
    window.clearInterval(focusTimer)
    focusTimer = undefined
  }
}

function runFocusTimer(): void {
  stopFocusTimer()
  focusTimer = window.setInterval(() => {
    if (focusLeft.value > 1) {
      focusLeft.value -= 1
      return
    }
    focusLeft.value = 0
    focusRunning.value = false
    stopFocusTimer()
    ui.notify('Focus session complete', 'success')
  }, 1000)
}

function startFocus(): void {
  focusLeft.value = focusTotal
  focusRunning.value = true
  runFocusTimer()
}

function toggleFocusPause(): void {
  if (focusRunning.value) {
    focusRunning.value = false
    stopFocusTimer()
    return
  }
  if (focusLeft.value > 0) {
    focusRunning.value = true
    runFocusTimer()
    return
  }
  startFocus()
}

function resetFocus(): void {
  stopFocusTimer()
  focusRunning.value = false
  focusLeft.value = 0
}

const upNext = computed(() =>
  tasks.tasks
    .filter(
      (task) =>
        !task.is_completed &&
        task.due_date !== null &&
        new Date(task.due_date).getTime() >= Date.now(),
    )
    .sort((a, b) => (a.due_date ?? '').localeCompare(b.due_date ?? ''))
    .slice(0, 4),
)

const upcomingReminders = computed(() =>
  reminderStore.active
    .filter((reminder) => new Date(reminder.remind_at).getTime() >= Date.now())
    .sort((a, b) => a.remind_at.localeCompare(b.remind_at))
    .slice(0, 3),
)

function reminderTargetLabel(reminder: Reminder): string {
  if (reminder.project_id) {
    return projects.byId.get(reminder.project_id)?.project_name ?? 'Project'
  }
  const todo = tasks.tasks.find((row) => row.todo_id === reminder.todo_id)
  return todo?.title ?? 'Task'
}

const emptyCopy = computed(() => {
  if (status.value === 'completed') {
    return {
      title: 'Nothing completed yet',
      message: 'Finish a task and it lands here with the day it was done.',
    }
  }
  if (status.value === 'pending') {
    return { title: 'Nothing overdue', message: 'Every open task is still on schedule. Keep it that way.' }
  }
  return {
    title: 'Nothing here yet',
    message: 'The day is clear. Capture the first thing on your mind — a title is enough.',
  }
})

function projectName(task: Todo): string {
  return task.project_id ? projects.byId.get(task.project_id)?.project_name ?? 'Inbox' : 'Inbox'
}

function projectColor(task: Todo): string {
  return task.project_id ? projects.byId.get(task.project_id)?.color ?? '#A1A1AA' : '#A1A1AA'
}

function addTaskForSelectedDay(): void {
  const due = new Date(`${selectedDay.value}T18:00:00`)
  ui.openCreate(due.toISOString())
}

async function load(): Promise<void> {
  loadError.value = null
  try {
    await Promise.all([
      tasks.fetchTasks(),
      projects.loaded ? Promise.resolve() : projects.fetchProjects(),
      // Reminders are a nice-to-have on Today; never fail the day over them.
      reminderStore.loaded
        ? Promise.resolve()
        : reminderStore.fetchReminders().catch(() => undefined),
    ])
  } catch (cause) {
    loadError.value = errorMessage(cause, 'Unable to load your day')
  }
}

async function toggleTask(todoId: number): Promise<void> {
  try {
    await tasks.toggleTask(todoId)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the task'), 'error')
  }
}

function onShortcut(event: KeyboardEvent): void {
  const tag = (document.activeElement?.tagName ?? '').toLowerCase()
  if (['input', 'textarea', 'select'].includes(tag)) return
  if (event.metaKey || event.ctrlKey || event.altKey) return
  // 'n' (new task) and '?' (help) are global; only the focus timer lives here.
  if (event.key.toLowerCase() === 'f') {
    event.preventDefault()
    toggleFocusPause()
  }
}

onMounted(() => {
  void load()
  window.addEventListener('keydown', onShortcut)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onShortcut)
  stopFocusTimer()
  focusRunning.value = false
})
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-[1680px] px-4 pb-6 pt-4 sm:px-6 lg:px-9 lg:py-6">
      <div
        class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_220px] xl:grid-cols-[minmax(0,1fr)_264px]"
      >
        <div class="min-w-0">
          <header class="flex flex-wrap items-start justify-between gap-4">
            <div class="min-w-0">
              <h1
                class="font-display text-[clamp(1.45rem,2.4vw,1.75rem)] font-semibold tracking-[-0.03em] text-ink"
              >
                {{ selectedDayLabel }}
              </h1>
              <p class="mt-1 text-[0.8rem] text-ink3">{{ dayMeta }}</p>
            </div>
            <span class="hidden items-center gap-1.5 pt-1 text-[0.7rem] text-ink3 sm:inline-flex">
              <span class="h-1.5 w-1.5 rounded-full bg-lime-deep" aria-hidden="true" />
              {{ syncLabel }}
            </span>
          </header>

          <div
            class="mt-4 flex flex-wrap items-center gap-3 rounded-2xl border border-line bg-surface px-3.5 py-3 shadow-1"
          >
            <ProgressRing :value="dayProgress" :size="40" :stroke="5" class="flex-none" />
            <div class="min-w-0">
              <p class="font-display text-base font-semibold leading-tight text-ink">
                {{ Math.round(dayProgress * 100) }}%
              </p>
              <p class="text-[0.68rem] text-ink3">{{ dayDone }} of {{ dayTotal }} completed</p>
            </div>
            <div class="ml-auto flex flex-wrap items-center gap-2">
              <span
                class="rounded-full border border-lime-deep bg-lime-wash px-2.5 py-1 font-mono text-[0.56rem] uppercase tracking-[0.06em] text-lime-ink"
              >
                {{ streak }}-day streak
              </span>
              <span
                class="rounded-full bg-canvas px-2.5 py-1 font-mono text-[0.56rem] uppercase tracking-[0.06em] text-ink3"
              >
                {{ pendingCount ? `${pendingCount} overdue` : 'Nothing overdue' }}
              </span>
            </div>
          </div>

          <div class="mt-4">
            <WeekStrip v-model="selectedDay" :task-days="taskDays" />
          </div>

          <div
            v-if="selectedDayIsToday && upcomingReminders.length"
            class="qt-card mt-4 p-3.5"
          >
            <div class="flex items-center justify-between gap-2">
              <p class="qt-overline flex items-center gap-1.5">
                <QtIcon name="alarm" :size="12" /> Reminders
              </p>
              <router-link
                to="/reminders"
                class="text-[0.66rem] font-medium text-ink4 transition hover:text-ink"
              >
                All reminders
                <QtIcon name="arrow-right" :size="11" class="inline" />
              </router-link>
            </div>
            <ul class="mt-1.5 divide-y divide-line-soft">
              <li
                v-for="reminder in upcomingReminders"
                :key="reminder.reminder_id"
                class="flex items-center gap-2 py-1.5"
              >
                <span class="h-1.5 w-1.5 flex-none rounded-full bg-lime-deep" aria-hidden="true" />
                <span class="min-w-0 flex-1 truncate text-[0.76rem] font-medium text-ink2">
                  {{ reminder.title }}
                </span>
                <span class="hidden max-w-[9rem] truncate text-[0.66rem] text-ink4 sm:block">
                  {{ reminderTargetLabel(reminder) }}
                </span>
                <span class="flex-none font-mono text-[0.6rem] text-ink3">
                  {{ formatDue(reminder.remind_at) }}
                </span>
              </li>
            </ul>
          </div>

          <div class="mt-4 flex flex-wrap items-center gap-2">
            <StatusTabs v-model="status" />
            <div class="ml-auto flex flex-wrap items-center gap-2">
              <div
                class="inline-flex items-center gap-0.5 rounded-full border border-line bg-surface p-0.5 md:hidden"
                role="group"
                aria-label="Task view"
              >
                <button
                  type="button"
                  class="rounded-full px-2 py-1 text-[0.64rem] font-medium transition"
                  :class="
                    view === 'list'
                      ? 'bg-ink text-white shadow-1'
                      : 'text-ink3 hover:bg-canvas hover:text-ink'
                  "
                  :aria-pressed="view === 'list'"
                  @click="view = 'list'"
                >
                  List
                </button>
                <button
                  type="button"
                  class="rounded-full px-2 py-1 text-[0.64rem] font-medium transition"
                  :class="
                    view === 'board'
                      ? 'bg-ink text-white shadow-1'
                      : 'text-ink3 hover:bg-canvas hover:text-ink'
                  "
                  :aria-pressed="view === 'board'"
                  @click="view = 'board'"
                >
                  Board
                </button>
              </div>
              <button
                type="button"
                class="qt-btn qt-btn-ghost h-8 px-2.5 text-[0.72rem]"
                :aria-pressed="sortMode === 'priority'"
                :aria-label="sortMode === 'group' ? 'Sort by priority' : 'Sort by group'"
                @click="sortMode = sortMode === 'group' ? 'priority' : 'group'"
              >
                <QtIcon name="flag" :size="12" />
                {{ sortMode === 'group' ? 'Group' : 'Priority' }}
                <QtIcon name="chevron-down" :size="11" class="text-ink4" />
              </button>
              <button
                type="button"
                class="qt-btn qt-btn-ghost h-8 px-2.5 text-[0.72rem]"
                :class="focusRunning || focusLeft ? 'text-ink' : ''"
                :aria-pressed="focusRunning"
                @click="toggleFocusPause"
              >
                <QtIcon name="clock" :size="12" />
                {{ focusButtonLabel }}
              </button>
            </div>
          </div>

          <div v-if="tasks.isLoading && !tasks.loaded" class="mt-6 space-y-2">
            <div v-for="index in 5" :key="index" class="flex items-center gap-3 px-2">
              <div class="h-5 w-5 animate-pulse rounded-md bg-canvas-deep" />
              <div class="flex-1 space-y-1.5">
                <div class="h-3 w-1/3 animate-pulse rounded bg-canvas-deep" />
                <div class="h-2.5 w-1/5 animate-pulse rounded bg-canvas" />
              </div>
            </div>
          </div>

          <div
            v-else-if="loadError"
            class="mt-6 flex flex-col items-start gap-3 rounded-2xl border border-danger/20 bg-danger-wash px-4 py-4 sm:flex-row sm:items-center"
          >
            <QtIcon name="alert" :size="18" class="flex-none text-danger" />
            <div class="min-w-0 flex-1">
              <p class="text-[0.82rem] font-semibold text-danger">Could not load your day</p>
              <p class="text-[0.74rem] text-ink2">{{ loadError }}</p>
            </div>
            <button type="button" class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]" @click="load">
              Retry
            </button>
          </div>

          <div v-else-if="!visibleTasks.length" class="mt-6">
            <EmptyState :title="emptyCopy.title" :message="emptyCopy.message">
              <button
                v-if="status !== 'completed'"
                type="button"
                class="qt-btn qt-btn-ink h-9 px-4 text-[0.78rem]"
                @click="addTaskForSelectedDay"
              >
                <QtIcon name="plus" :size="14" />
                Create task
              </button>
            </EmptyState>
          </div>

          <template v-else>
            <div v-if="view === 'list'" class="mt-5">
              <section
                v-for="group in groups"
                :key="group.id ?? 'inbox'"
                class="mb-5 last:mb-0"
              >
                <div class="mb-2 flex items-center gap-2 px-0.5">
                  <span
                    class="h-[7px] w-[7px] flex-none rounded-[2px]"
                    :style="{ backgroundColor: group.color }"
                    aria-hidden="true"
                  />
                  <h2 class="text-[0.78rem] font-semibold text-ink2">{{ group.name }}</h2>
                  <span class="font-mono text-[0.6rem] text-ink4">{{ group.tasks.length }}</span>
                  <span class="h-px flex-1 bg-line-soft" aria-hidden="true" />
                </div>

                <div class="space-y-1.5">
                  <HomeTaskCard
                    v-for="task in group.tasks"
                    :key="task.todo_id"
                    :task="task"
                    :project-name="group.name"
                    :project-color="group.color"
                    @toggle="toggleTask"
                    @open="ui.openDetail"
                  />
                </div>
              </section>

              <button
                type="button"
                class="flex w-full items-center justify-center gap-1.5 rounded-xl border border-dashed border-line py-2.5 text-[0.75rem] font-medium text-ink3 transition hover:border-ink4 hover:text-ink"
                @click="addTaskForSelectedDay"
              >
                <QtIcon name="plus" :size="13" />
                {{ addTaskLabel }}
              </button>

              <p
                class="mt-3 flex items-center gap-1.5 border-t border-line-soft pt-2.5 text-[0.66rem] text-ink4"
              >
                <span class="h-1.5 w-1.5 rounded-full bg-lime-deep" aria-hidden="true" />
                Every change is stored on this device first — sync runs in the background.
              </p>
            </div>

            <div
              v-if="view === 'board'"
              class="mt-5"
              role="region"
              aria-label="Task board"
              tabindex="0"
            >
              <div v-if="sortMode === 'group'" class="grid gap-x-2.5 gap-y-2 md:grid-cols-2">
                <template v-for="group in groups" :key="group.id ?? 'inbox'">
                  <div class="col-span-full flex items-center gap-2 pb-0.5 pt-1.5 first:pt-0">
                    <h2 class="text-[0.78rem] font-semibold text-ink">{{ group.name }}</h2>
                    <span class="font-mono text-[0.6rem] text-ink4">{{ group.tasks.length }}</span>
                    <span class="h-px flex-1 bg-line" aria-hidden="true" />
                  </div>

                  <HomeTaskCard
                    v-for="task in group.tasks"
                    :key="task.todo_id"
                    :task="task"
                    :project-name="group.name"
                    :project-color="group.color"
                    :subtask-done="subtaskCounts[task.todo_id]?.done ?? 0"
                    :subtask-total="subtaskCounts[task.todo_id]?.total ?? 0"
                    variant="board"
                    @toggle="toggleTask"
                    @open="ui.openDetail"
                  />
                </template>
              </div>

              <div v-else class="grid gap-2.5 md:grid-cols-2">
                <HomeTaskCard
                  v-for="task in priorityTasks"
                  :key="task.todo_id"
                  :task="task"
                  :project-name="projectName(task)"
                  :project-color="projectColor(task)"
                  :subtask-done="subtaskCounts[task.todo_id]?.done ?? 0"
                  :subtask-total="subtaskCounts[task.todo_id]?.total ?? 0"
                  variant="board"
                  @toggle="toggleTask"
                  @open="ui.openDetail"
                />
              </div>

              <p class="sr-only" aria-live="polite">
                {{ sortMode === 'group' ? 'Grouped by project' : 'Sorted by priority' }}
              </p>

              <button
                type="button"
                class="mt-2.5 flex w-full items-center justify-center gap-1.5 rounded-xl border border-dashed border-line bg-surface/50 py-2.5 text-[0.75rem] font-medium text-ink3 transition hover:border-ink4 hover:text-ink"
                @click="addTaskForSelectedDay"
              >
                <QtIcon name="plus" :size="13" />
                {{ addTaskLabel }}
              </button>

              <p
                class="mt-3 flex items-center gap-1.5 border-t border-line-soft pt-2.5 text-[0.66rem] text-ink4"
              >
                <span class="h-1.5 w-1.5 rounded-full bg-lime-deep" aria-hidden="true" />
                Every change is stored on this device first — sync runs in the background.
              </p>
            </div>
          </template>
        </div>

        <aside class="hidden gap-3 md:grid md:grid-cols-2 lg:block lg:space-y-3">
          <div class="qt-card p-4 md:col-span-2 lg:col-span-1">
            <div class="flex items-start justify-between gap-3">
              <p class="qt-overline">This week</p>
              <span class="font-mono text-[0.58rem] text-ink4">{{ weekDone }} done</span>
            </div>
            <div class="mt-2 grid grid-cols-2 gap-2">
              <div class="rounded-xl bg-canvas p-2.5">
                <p class="font-display text-xl font-semibold leading-tight text-ink">
                  {{ weekDone }}
                </p>
                <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">Done</p>
              </div>
              <div class="rounded-xl bg-canvas p-2.5">
                <p class="font-display text-xl font-semibold leading-tight text-ink">{{ rate }}%</p>
                <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">Rate</p>
              </div>
              <div class="rounded-xl bg-canvas p-2.5">
                <p class="font-display text-xl font-semibold leading-tight text-ink">{{ streak }}</p>
                <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">
                  Streak
                </p>
              </div>
              <div class="rounded-xl bg-canvas p-2.5">
                <p class="font-display text-xl font-semibold leading-tight text-ink">
                  {{ pendingCount }}
                </p>
                <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">
                  Overdue
                </p>
              </div>
            </div>
            <div class="mt-3 flex items-end gap-1.5">
              <div v-for="bar in weekBars" :key="bar.key" class="flex h-10 flex-1 flex-col justify-end">
                <div
                  class="w-full rounded-[2px] transition-all"
                  :class="bar.isToday ? 'bg-lime-deep' : 'bg-canvas-deep'"
                  :style="{ height: `${Math.max((bar.count / weekMax) * 100, 6)}%` }"
                  :title="`${bar.count} completed`"
                />
              </div>
            </div>
            <div class="mt-1 flex gap-1.5">
              <span
                v-for="bar in weekBars"
                :key="bar.key"
                class="flex-1 text-center font-mono text-[0.5rem] text-ink4"
              >
                {{ bar.label }}
              </span>
            </div>
          </div>

          <div class="rounded-2xl border border-lime-deep/40 bg-lime-wash p-4">
            <p class="font-mono text-[0.58rem] uppercase tracking-[0.1em] text-lime-ink">Insight</p>
            <p class="mt-2 font-display text-[0.9rem] font-semibold leading-snug text-lime-ink">
              {{ insight.title }}
            </p>
            <p class="mt-1 text-[0.72rem] leading-relaxed text-lime-ink">
              {{ insight.body }}
            </p>
          </div>

          <div class="qt-card p-4">
            <div class="flex items-center justify-between">
              <p class="qt-overline">Up next</p>
              <QtIcon name="clock" :size="13" class="text-ink4" />
            </div>
            <ul v-if="upNext.length" class="mt-1 divide-y divide-line-soft">
              <li v-for="task in upNext" :key="task.todo_id">
                <button
                  type="button"
                  class="flex w-full items-center gap-2 py-2 text-left"
                  @click="ui.openDetail(task.todo_id)"
                >
                  <span class="h-1.5 w-1.5 flex-none rounded-full bg-lime-deep" />
                  <span class="min-w-0 flex-1 truncate text-[0.76rem] font-medium text-ink2">
                    {{ task.title }}
                  </span>
                  <span class="font-mono text-[0.58rem] text-ink3">
                    {{ formatShortDate(task.due_date) }}
                  </span>
                </button>
              </li>
            </ul>
            <p v-else class="mt-1.5 text-[0.76rem] leading-relaxed text-ink3">
              Nothing scheduled ahead. Add something small.
            </p>
          </div>

          <div class="qt-card p-4">
            <div class="flex items-center justify-between">
              <p class="qt-overline">Focus</p>
              <span class="font-mono text-[0.58rem] text-ink4">
                {{ focusRunning ? 'Running' : focusLeft ? 'Paused' : '25:00' }}
              </span>
            </div>
            <div class="mt-2 flex items-center gap-3">
              <ProgressRing
                :value="focusLeft ? focusProgress : 0"
                :size="40"
                :stroke="4"
                class="flex-none"
              />
              <div class="min-w-0 flex-1">
                <p class="font-display text-lg font-semibold leading-tight text-ink">
                  {{ focusLeft ? focusLabel : '25:00' }}
                </p>
                <p class="truncate text-[0.68rem] text-ink3">
                  {{ focusTask ? focusTask.title : 'Nothing open right now' }}
                </p>
              </div>
            </div>
            <div class="mt-3 flex gap-2">
              <button
                type="button"
                class="qt-btn qt-btn-ink h-8 flex-1 px-3 text-[0.72rem]"
                @click="toggleFocusPause"
              >
                {{ focusRunning ? 'Pause' : focusLeft ? 'Resume' : 'Start focus' }}
              </button>
              <button
                v-if="focusLeft"
                type="button"
                class="qt-btn qt-btn-outline h-8 px-3 text-[0.72rem]"
                @click="resetFocus"
              >
                Reset
              </button>
            </div>
          </div>

          <div class="qt-card p-4">
            <p class="qt-overline">Keyboard</p>
            <div class="mt-2 space-y-1.5 text-[0.72rem] text-ink3">
              <div class="flex items-center justify-between">
                <span>Quick add</span>
                <kbd class="rounded border border-line bg-surface px-1.5 py-px font-mono text-[0.6rem]">N</kbd>
              </div>
              <div class="flex items-center justify-between">
                <span>Search</span>
                <kbd class="rounded border border-line bg-surface px-1.5 py-px font-mono text-[0.6rem]">/</kbd>
              </div>
              <div class="flex items-center justify-between">
                <span>Focus</span>
                <kbd class="rounded border border-line bg-surface px-1.5 py-px font-mono text-[0.6rem]">F</kbd>
              </div>
              <div class="flex items-center justify-between">
                <span>All shortcuts</span>
                <kbd class="rounded border border-line bg-surface px-1.5 py-px font-mono text-[0.6rem]">?</kbd>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </AppShell>
</template>
