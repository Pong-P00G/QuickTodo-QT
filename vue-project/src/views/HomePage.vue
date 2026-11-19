<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import AppShell from '../components/AppShell.vue'
import EmptyState from '../components/EmptyState.vue'
import PriorityMeter from '../components/PriorityMeter.vue'
import ProgressRing from '../components/ProgressRing.vue'
import QtIcon from '../components/QtIcon.vue'
import StatusTabs from '../components/StatusTabs.vue'
import TaskRow from '../components/TaskRow.vue'
import WeekStrip from '../components/WeekStrip.vue'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import {
  dayKey,
  errorMessage,
  formatDue,
  formatShortDate,
  greeting,
  initials,
  isOverdue,
  priorityLabel,
  todayKey,
} from '../lib/format'
import type { StatusFilter, Todo } from '../lib/types'

interface TaskGroup {
  id: number | null
  name: string
  color: string
  tasks: Todo[]
}

const auth = useAuthStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const avatarLabel = computed(() =>
  initials(auth.user?.username || auth.user?.email || 'QuickTodo'),
)

const today = todayKey()
const selectedDay = ref(today)
const status = ref<StatusFilter>('todo')
const view = ref<'list' | 'board'>('list')
const search = ref('')
const searchOpen = ref(false)
const loadError = ref<string | null>(null)

const todayLabel = new Date().toLocaleDateString('en-US', {
  weekday: 'long',
  month: 'long',
  day: 'numeric',
})

const selectedDayIsToday = computed(() => selectedDay.value === today)
const pendingTasks = computed(() => tasks.tasks.filter((task) => isOverdue(task)))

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

const counts = computed<Record<StatusFilter, number>>(() => ({
  todo: todoForDay.value.length,
  completed: completedForDay.value.length,
  pending: pendingTasks.value.length,
}))

function matchesSearch(task: Todo, query: string): boolean {
  if (!query) return true
  return (
    task.title.toLowerCase().includes(query) ||
    (task.description ?? '').toLowerCase().includes(query)
  )
}

function withSearch(rows: Todo[]): Todo[] {
  const query = search.value.trim().toLowerCase()
  return query ? rows.filter((task) => matchesSearch(task, query)) : rows
}

const visibleTasks = computed(() => {
  const query = search.value.trim().toLowerCase()
  let rows: Todo[]
  if (status.value === 'pending') rows = pendingTasks.value
  else if (status.value === 'completed') rows = query ? tasks.tasks.filter((task) => task.is_completed) : completedForDay.value
  else rows = query ? tasks.tasks.filter((task) => !task.is_completed) : todoForDay.value
  return withSearch(rows)
})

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
        tasks: rows,
      })
      buckets.delete(project.project_id)
    }
  }

  const inbox = buckets.get(null)
  if (inbox && inbox.length) {
    result.push({ id: null, name: 'Inbox', color: '#A1A1AA', tasks: inbox })
    buckets.delete(null)
  }

  for (const [key, rows] of buckets) {
    if (key === null || !rows.length) continue
    result.push({ id: key, name: `Project #${key}`, color: '#A1A1AA', tasks: rows })
  }
  return result
})

const boardColumns = computed(() => [
  { key: 'planned', title: 'Planned', tasks: withSearch(todoForDay.value) },
  { key: 'overdue', title: 'Overdue', tasks: withSearch(pendingTasks.value) },
  { key: 'done', title: 'Completed', tasks: withSearch(completedForDay.value) },
])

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
const openCount = computed(() => tasks.tasks.filter((task) => !task.is_completed).length)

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

const emptyCopy = computed(() => {
  const query = search.value.trim()
  if (query) {
    return { title: 'No matches', message: `Nothing matches “${query}”. Try a different word.` }
  }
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

async function load(): Promise<void> {
  loadError.value = null
  try {
    await Promise.all([
      tasks.fetchTasks(),
      projects.loaded ? Promise.resolve() : projects.fetchProjects(),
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

onMounted(load)
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-[1180px] px-4 pb-6 pt-6 sm:px-6 lg:px-9 lg:py-9">
      <div class="grid gap-8 xl:grid-cols-[minmax(0,1fr)_284px]">
        <div class="min-w-0">
          <header class="flex items-start justify-between gap-4">
            <div class="min-w-0">
              <p class="qt-overline">{{ todayLabel }}</p>
              <h1 class="mt-1.5 font-display text-[clamp(1.5rem,3.2vw,2rem)] font-semibold tracking-[-0.03em] text-ink">
                {{ greeting() }}, {{ auth.displayName }}
              </h1>
              <p class="mt-1 text-[0.82rem] text-ink3">
                Let’s make progress today — {{ counts.todo }} open, {{ counts.pending }} overdue.
              </p>
            </div>
            <div class="flex flex-none items-center gap-1.5">
              <router-link
                to="/profile"
                class="grid h-10 w-10 flex-none place-items-center overflow-hidden rounded-xl border border-line bg-ink font-display text-[0.7rem] font-semibold text-white lg:hidden"
                :aria-label="`Open ${auth.displayName}'s profile`"
              >
                <img
                  v-if="auth.user?.photo_url"
                  :src="auth.user.photo_url"
                  :alt="auth.displayName"
                  class="h-full w-full object-cover"
                  referrerpolicy="no-referrer"
                />
                <template v-else>{{ avatarLabel }}</template>
              </router-link>
              <button
                type="button"
                class="grid h-10 w-10 place-items-center rounded-xl border border-line bg-surface text-ink2 transition hover:border-ink4 sm:hidden"
                aria-label="Search tasks"
                @click="searchOpen = !searchOpen"
              >
                <QtIcon name="search" :size="16" />
              </button>
              <button
                type="button"
                class="qt-btn qt-btn-ink hidden h-10 px-4 text-[0.8rem] sm:inline-flex xl:hidden"
                @click="ui.openCreate()"
              >
                <QtIcon name="plus" :size="15" />
                New task
              </button>
            </div>
          </header>

          <div class="relative mt-4 hidden sm:block sm:max-w-xs xl:max-w-sm">
            <QtIcon
              name="search"
              :size="14"
              class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink3"
            />
            <input
              v-model="search"
              type="search"
              class="qt-input h-9 pl-8 text-[0.8rem]"
              placeholder="Search your tasks"
              aria-label="Search tasks"
            />
          </div>

          <div v-if="searchOpen" class="relative mt-3 sm:hidden">
            <QtIcon
              name="search"
              :size="14"
              class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink3"
            />
            <input
              v-model="search"
              type="search"
              class="qt-input h-9 pl-8 text-[0.8rem]"
              placeholder="Search your tasks"
              aria-label="Search tasks"
            />
          </div>

          <div class="mt-5">
            <WeekStrip v-model="selectedDay" :task-days="taskDays" />
          </div>

          <div class="mt-4 flex flex-wrap items-center gap-2">
            <StatusTabs v-model="status" :counts="counts" class="min-w-[250px] flex-1" />
            <div class="ml-auto hidden items-center gap-0.5 rounded-full border border-line bg-surface p-[3px] md:flex">
              <button
                type="button"
                class="flex items-center gap-1.5 rounded-full px-2.5 py-1.5 text-[0.68rem] font-medium transition"
                :class="view === 'list' ? 'bg-ink text-white' : 'text-ink3 hover:text-ink'"
                :aria-pressed="view === 'list'"
                @click="view = 'list'"
              >
                <QtIcon name="list" :size="13" />
                List
              </button>
              <button
                type="button"
                class="flex items-center gap-1.5 rounded-full px-2.5 py-1.5 text-[0.68rem] font-medium transition"
                :class="view === 'board' ? 'bg-ink text-white' : 'text-ink3 hover:text-ink'"
                :aria-pressed="view === 'board'"
                @click="view = 'board'"
              >
                <QtIcon name="board" :size="13" />
                Board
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
                v-if="status !== 'completed' && !search"
                type="button"
                class="qt-btn qt-btn-ink h-9 px-4 text-[0.78rem]"
                @click="ui.openCreate()"
              >
                <QtIcon name="plus" :size="14" />
                Create task
              </button>
            </EmptyState>
          </div>

          <template v-else>
            <div class="mt-5" :class="view === 'board' ? 'md:hidden' : ''">
              <section v-for="group in groups" :key="group.id ?? 'inbox'" class="mb-5 last:mb-0">
                <div class="mb-1.5 flex items-center gap-2 px-1">
                  <span
                    class="h-2 w-2 rounded-[2px]"
                    :style="{ backgroundColor: group.color }"
                    aria-hidden="true"
                  />
                  <h2 class="text-[0.76rem] font-semibold text-ink">{{ group.name }}</h2>
                  <span class="ml-auto font-mono text-[0.62rem] text-ink4">
                    {{ group.tasks.length }}
                  </span>
                </div>
                <div
                  class="divide-y divide-line-soft rounded-2xl border border-line bg-white/55 p-1.5 sm:p-2"
                >
                  <TaskRow
                    v-for="task in group.tasks"
                    :key="task.todo_id"
                    :task="task"
                    :project-name="group.name"
                    @toggle="toggleTask"
                    @open="ui.openDetail"
                  />
                </div>
              </section>

              <button
                type="button"
                class="mt-1 flex w-full items-center justify-center gap-1.5 rounded-xl border border-dashed border-line py-2.5 text-[0.75rem] font-medium text-ink3 transition hover:border-ink4 hover:text-ink"
                @click="ui.openCreate()"
              >
                <QtIcon name="plus" :size="13" />
                Add a task
              </button>
            </div>

            <div v-if="view === 'board'" class="mt-5 hidden gap-3 md:grid md:grid-cols-3">
              <section
                v-for="column in boardColumns"
                :key="column.key"
                class="rounded-2xl border border-line-soft bg-canvas-deep/60 p-2.5"
              >
                <div class="flex items-center gap-2 px-1 pb-2">
                  <h2 class="text-[0.76rem] font-semibold text-ink2">{{ column.title }}</h2>
                  <span class="font-mono text-[0.6rem] text-ink3">{{ column.tasks.length }}</span>
                  <button
                    v-if="column.key === 'planned'"
                    type="button"
                    class="ml-auto grid h-6 w-6 place-items-center rounded-md text-ink3 transition hover:bg-white hover:text-ink"
                    aria-label="Add task"
                    @click="ui.openCreate()"
                  >
                    <QtIcon name="plus" :size="14" />
                  </button>
                </div>

                <div class="space-y-2">
                  <article
                    v-for="task in column.tasks"
                    :key="task.todo_id"
                    class="rounded-xl border border-line-soft bg-white p-2.5 shadow-1"
                  >
                    <div class="flex items-start gap-2">
                      <button
                        type="button"
                        role="checkbox"
                        :aria-checked="task.is_completed"
                        class="mt-0.5 grid h-4 w-4 flex-none place-items-center rounded-[5px] border-[1.4px] transition"
                        :class="
                          task.is_completed
                            ? 'border-ink bg-ink text-lime'
                            : 'border-ink4 text-transparent hover:border-ink'
                        "
                        :aria-label="task.is_completed ? 'Reopen task' : 'Complete task'"
                        @click="toggleTask(task.todo_id)"
                      >
                        <QtIcon name="check" :size="9" />
                      </button>
                      <button
                        type="button"
                        class="min-w-0 flex-1 text-left"
                        @click="ui.openDetail(task.todo_id)"
                      >
                        <p
                          class="text-[0.8rem] font-semibold leading-snug"
                          :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink'"
                        >
                          {{ task.title }}
                        </p>
                        <p class="mt-1 truncate text-[0.66rem] text-ink3">
                          {{ projectName(task) }} · {{ formatDue(task.due_date) }}
                        </p>
                      </button>
                    </div>
                    <div class="mt-2 flex items-center justify-between border-t border-line-soft pt-1.5">
                      <span class="flex items-center gap-1.5 text-[0.62rem] text-ink3">
                        <PriorityMeter :priority="task.priority" />
                        {{ priorityLabel(task.priority) }}
                      </span>
                      <span
                        v-if="isOverdue(task)"
                        class="font-mono text-[0.55rem] uppercase tracking-[0.06em] text-danger"
                      >
                        Overdue
                      </span>
                    </div>
                  </article>

                  <EmptyState
                    v-if="!column.tasks.length"
                    compact
                    title="Nothing here"
                    :message="column.key === 'done' ? 'Complete a task to see it here.' : 'Add a task when you are ready.'"
                  />
                </div>
              </section>
            </div>
          </template>
        </div>

        <aside class="hidden space-y-3 xl:block">
          <div class="qt-card p-5">
            <div class="flex items-start justify-between gap-3">
              <div>
                <p class="qt-overline">Selected day</p>
                <p class="mt-1 font-display text-lg font-semibold text-ink">
                  {{ dayDone }} of {{ dayTotal }} done
                </p>
                <p class="mt-0.5 text-[0.72rem] text-ink3">Progress, not pressure.</p>
              </div>
              <ProgressRing :value="dayProgress" :size="54" :stroke="5" />
            </div>
            <div class="mt-4 grid grid-cols-2 gap-2">
              <div class="rounded-xl bg-canvas p-2.5">
                <p class="font-display text-lg font-semibold text-ink">{{ openCount }}</p>
                <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Open</p>
              </div>
              <div class="rounded-xl bg-canvas p-2.5">
                <p class="font-display text-lg font-semibold text-ink">{{ counts.pending }}</p>
                <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">
                  Overdue
                </p>
              </div>
            </div>
          </div>

          <div class="qt-card p-5">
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

          <div class="rounded-2xl bg-ink p-5 text-white">
            <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-lime">Capture first</p>
            <p class="mt-1.5 font-display text-base font-semibold">A title is enough.</p>
            <p class="mt-1 text-[0.73rem] leading-relaxed text-white/60">
              Due, project and priority can wait. Save the thought before it leaves.
            </p>
            <button
              type="button"
              class="qt-btn qt-btn-lime mt-3 h-9 px-4 text-[0.75rem]"
              @click="ui.openCreate()"
            >
              New task
            </button>
          </div>
        </aside>
      </div>
    </div>
  </AppShell>
</template>
