<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import PriorityMeter from '../components/PriorityMeter.vue'
import QtIcon from '../components/QtIcon.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import {
  dayKey,
  errorMessage,
  formatShortDate,
  isOverdue,
  pad,
  parseDate,
  todayKey,
} from '../lib/format'
import type { Todo } from '../lib/types'

const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const now = new Date()
const cursor = ref(new Date(now.getFullYear(), now.getMonth(), 1))
const selectedKey = ref(todayKey())
const loadError = ref<string | null>(null)

const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

const byDay = computed(() => {
  const map = new Map<string, Todo[]>()
  for (const task of tasks.tasks) {
    const key = dayKey(task.due_date)
    if (!key) continue
    const rows = map.get(key) ?? []
    rows.push(task)
    map.set(key, rows)
  }
  return map
})

const cells = computed(() => {
  const year = cursor.value.getFullYear()
  const month = cursor.value.getMonth()
  const offset = (new Date(year, month, 1).getDay() + 6) % 7
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const total = Math.ceil((offset + daysInMonth) / 7) * 7
  const today = todayKey()

  return Array.from({ length: total }, (_, index) => {
    const date = new Date(year, month, index - offset + 1)
    const key = dayKey(date) ?? ''
    const rows = byDay.value.get(key) ?? []
    return {
      key,
      day: date.getDate(),
      inMonth: date.getMonth() === month,
      isToday: key === today,
      total: rows.length,
      open: rows.filter((task) => !task.is_completed).length,
    }
  })
})

const monthLabel = computed(() =>
  cursor.value.toLocaleDateString('en-US', { month: 'long', year: 'numeric' }),
)

const monthStats = computed(() => {
  const year = cursor.value.getFullYear()
  const month = cursor.value.getMonth()
  const rows = tasks.tasks.filter((task) => {
    const key = dayKey(task.due_date)
    if (!key) return false
    const [rowYear, rowMonth] = key.split('-').map(Number)
    return rowYear === year && rowMonth === month + 1
  })
  const done = rows.filter((task) => task.is_completed).length
  return {
    total: rows.length,
    done,
    open: rows.length - done,
    rate: rows.length ? Math.round((done / rows.length) * 100) : 0,
  }
})

const selectedTasks = computed(() => {
  const rows = [...(byDay.value.get(selectedKey.value) ?? [])]
  return rows.sort((a, b) => {
    if (a.is_completed !== b.is_completed) return a.is_completed ? 1 : -1
    return (a.due_date ?? '').localeCompare(b.due_date ?? '')
  })
})

const selectedLabel = computed(() => {
  const rows = byDay.value.get(selectedKey.value) ?? []
  const done = rows.filter((task) => task.is_completed).length
  return `${rows.length} scheduled · ${done} done`
})

const selectedDateLabel = computed(() => {
  const [year = 0, month = 1, day = 1] = selectedKey.value.split('-').map(Number)
  const date = new Date(year, month - 1, day)
  return date.toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  })
})

const upcoming = computed(() =>
  tasks.tasks
    .filter((task) => !task.is_completed && task.due_date)
    .sort((a, b) => (a.due_date ?? '').localeCompare(b.due_date ?? ''))
    .slice(0, 5),
)

function shiftMonth(delta: number): void {
  cursor.value = new Date(cursor.value.getFullYear(), cursor.value.getMonth() + delta, 1)
}

function selectDay(key: string): void {
  selectedKey.value = key
}

function jumpToToday(): void {
  const date = new Date()
  cursor.value = new Date(date.getFullYear(), date.getMonth(), 1)
  selectedKey.value = todayKey()
}

function projectName(task: Todo): string {
  return task.project_id ? projects.byId.get(task.project_id)?.project_name ?? 'Inbox' : 'Inbox'
}

function projectColor(task: Todo): string {
  return task.project_id ? projects.byId.get(task.project_id)?.color ?? '#A1A1AA' : '#A1A1AA'
}

function timeLabel(value: string | null): string {
  const date = parseDate(value)
  if (!date) return '--:--'
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function taskDotClass(task: Todo): string {
  if (task.is_completed) return 'bg-lime-deep'
  return isOverdue(task) ? 'bg-danger' : 'bg-ink4'
}

async function toggleTask(todoId: number): Promise<void> {
  try {
    await tasks.toggleTask(todoId)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the task'), 'error')
  }
}

async function load(): Promise<void> {
  loadError.value = null
  try {
    await Promise.all([
      tasks.loaded ? Promise.resolve() : tasks.fetchTasks(),
      projects.loaded ? Promise.resolve() : projects.fetchProjects(),
    ])
  } catch (cause) {
    loadError.value = errorMessage(cause, 'Unable to load your calendar')
  }
}

onMounted(load)
</script>

<template>
  <WorkspaceLayout
    overline="Month view"
    title="Calendar"
    description="Every scheduled task on one grid. Pick a day to see its list, or capture something new."
  >
    <template #actions>
      <div class="flex items-center gap-0.5 rounded-full border border-line bg-surface p-[3px]">
        <button
          type="button"
          class="grid h-8 w-8 place-items-center rounded-full text-ink3 transition hover:bg-canvas hover:text-ink"
          aria-label="Previous month"
          @click="shiftMonth(-1)"
        >
          <QtIcon name="chevron-left" :size="14" />
        </button>
        <span class="min-w-[9rem] px-2 text-center text-[0.78rem] font-semibold text-ink">
          {{ monthLabel }}
        </span>
        <button
          type="button"
          class="grid h-8 w-8 place-items-center rounded-full text-ink3 transition hover:bg-canvas hover:text-ink"
          aria-label="Next month"
          @click="shiftMonth(1)"
        >
          <QtIcon name="chevron-right" :size="14" />
        </button>
      </div>
      <button type="button" class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]" @click="jumpToToday">
        Today
      </button>
    </template>

    <div v-if="loadError" class="rounded-2xl border border-danger/20 bg-danger-wash px-4 py-3">
      <p class="text-[0.8rem] font-semibold text-danger">{{ loadError }}</p>
    </div>

    <div v-else class="qt-card overflow-hidden">
      <div class="grid grid-cols-7 border-b border-line bg-canvas/60">
        <div
          v-for="day in weekdays"
          :key="day"
          class="px-2 py-2 text-center font-mono text-[0.58rem] uppercase tracking-[0.1em] text-ink3"
        >
          {{ day }}
        </div>
      </div>
      <div class="grid grid-cols-7 gap-px bg-line">
        <button
          v-for="cell in cells"
          :key="cell.key"
          type="button"
          class="relative flex min-h-[4.6rem] flex-col items-start gap-1 bg-surface p-2 text-left transition hover:bg-canvas"
          :class="[
            cell.inMonth ? '' : 'opacity-40',
            cell.key === selectedKey ? 'bg-lime-wash hover:bg-lime-wash' : '',
          ]"
          :aria-label="`${cell.key}, ${cell.total} tasks`"
          :aria-pressed="cell.key === selectedKey"
          @click="selectDay(cell.key)"
        >
          <span
            class="grid h-6 w-6 place-items-center rounded-full text-[0.72rem] font-semibold"
            :class="[
              cell.isToday ? 'bg-ink text-white' : 'text-ink2',
              cell.key === selectedKey && !cell.isToday ? 'bg-lime text-ink' : '',
            ]"
          >
            {{ cell.day }}
          </span>
          <span v-if="cell.total" class="text-[0.62rem] text-ink3">
            {{ cell.total }} task{{ cell.total === 1 ? '' : 's' }}
          </span>
          <span v-if="cell.open" class="mt-auto flex items-center gap-1">
            <span
              v-for="dot in Math.min(cell.open, 3)"
              :key="dot"
              class="h-1.5 w-1.5 rounded-full bg-lime-deep"
            />
            <span v-if="cell.open > 3" class="font-mono text-[0.55rem] text-ink4">
              +{{ cell.open - 3 }}
            </span>
          </span>
        </button>
      </div>
    </div>

    <section class="qt-card mt-3 p-4 sm:p-5">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <p class="qt-overline">Selected day</p>
          <h2 class="mt-1 font-display text-lg font-semibold tracking-[-0.02em] text-ink">
            {{ selectedDateLabel }}
          </h2>
          <p class="mt-0.5 font-mono text-[0.56rem] uppercase tracking-[0.1em] text-ink4">
            {{ selectedLabel }}
          </p>
        </div>
        <button
          type="button"
          class="qt-btn qt-btn-ink h-9 px-4 text-[0.76rem]"
          @click="ui.openCreate()"
        >
          <QtIcon name="plus" :size="14" />
          New task
        </button>
      </div>

      <div v-if="selectedTasks.length" class="relative mt-4">
        <span
          class="absolute bottom-4 left-[0.7rem] top-4 w-px bg-line sm:left-[3.9rem]"
          aria-hidden="true"
        />
        <article
          v-for="task in selectedTasks"
          :key="task.todo_id"
          class="group grid grid-cols-[1.4rem_minmax(0,1fr)] items-stretch py-1 sm:grid-cols-[3.2rem_1.4rem_minmax(0,1fr)]"
        >
          <div class="hidden select-none pr-1 pt-3.5 text-right sm:block">
            <p
              class="font-mono text-[0.8rem] font-semibold leading-none tabular-nums"
              :class="
                task.is_completed ? 'text-ink4' : isOverdue(task) ? 'text-danger' : 'text-ink'
              "
            >
              {{ timeLabel(task.due_date) }}
            </p>
          </div>

          <div class="relative flex justify-center pt-4">
            <span
              class="relative z-10 h-2.5 w-2.5 rounded-full ring-4 ring-surface"
              :class="taskDotClass(task)"
              aria-hidden="true"
            />
          </div>

          <div
            class="qt-card min-w-0 p-3 transition group-hover:border-ink4 group-hover:shadow-2"
            :class="isOverdue(task) ? 'border-danger/30' : ''"
          >
            <div class="flex items-start gap-2.5">
              <button
                type="button"
                role="checkbox"
                :aria-checked="task.is_completed"
                :aria-label="
                  task.is_completed ? `Mark ${task.title} as to do` : `Complete ${task.title}`
                "
                class="mt-0.5 grid h-5 w-5 flex-none place-items-center rounded-md border-[1.5px] transition"
                :class="
                  task.is_completed
                    ? 'border-ink bg-ink text-lime'
                    : 'border-ink4 text-transparent hover:border-ink hover:text-ink'
                "
                @click="toggleTask(task.todo_id)"
              >
                <QtIcon name="check" :size="11" />
              </button>

              <button
                type="button"
                class="min-w-0 flex-1 text-left"
                @click="ui.openDetail(task.todo_id)"
              >
                <span
                  class="block truncate font-display text-[0.9rem] font-semibold leading-snug"
                  :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink'"
                >
                  {{ task.title }}
                </span>
                <span
                  class="mt-1 flex flex-wrap items-center gap-x-1.5 gap-y-1 text-[0.66rem] text-ink3"
                >
                  <span
                    class="h-1.5 w-1.5 flex-none rounded-full"
                    :style="{ backgroundColor: projectColor(task) }"
                    aria-hidden="true"
                  />
                  <span class="truncate">{{ projectName(task) }}</span>
                  <span class="h-0.5 w-0.5 rounded-full bg-ink4" aria-hidden="true" />
                  <QtIcon name="clock" :size="10" class="sm:hidden" />
                  <span class="sm:hidden">{{ timeLabel(task.due_date) }}</span>
                  <span
                    v-if="task.is_completed"
                    class="rounded-full bg-lime-wash px-1.5 py-px font-mono text-[0.5rem] font-semibold uppercase tracking-[0.06em] text-lime-ink"
                  >
                    Done
                  </span>
                  <span
                    v-else-if="isOverdue(task)"
                    class="rounded-full bg-danger-wash px-1.5 py-px font-mono text-[0.5rem] font-semibold uppercase tracking-[0.06em] text-danger"
                  >
                    Overdue
                  </span>
                </span>
              </button>

              <PriorityMeter :priority="task.priority" class="hidden sm:flex" />
            </div>
          </div>
        </article>
      </div>
      <p
        v-else
        class="mt-4 rounded-xl border border-dashed border-line px-4 py-10 text-center text-[0.8rem] text-ink3"
      >
        Nothing scheduled. The day is clear.
      </p>
    </section>

    <template #rail>
      <div class="qt-card p-5">
        <p class="qt-overline">This month</p>
        <div class="mt-3 grid grid-cols-2 gap-2">
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ monthStats.total }}</p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Scheduled</p>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ monthStats.done }}</p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Done</p>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ monthStats.open }}</p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Open</p>
          </div>
          <div class="rounded-xl bg-lime-wash p-2.5">
            <p class="font-display text-lg font-semibold text-lime-ink">{{ monthStats.rate }}%</p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-lime-ink">Rate</p>
          </div>
        </div>
      </div>

      <div class="qt-card p-5">
        <p class="qt-overline">Coming up</p>
        <ul v-if="upcoming.length" class="mt-1 divide-y divide-line-soft">
          <li v-for="task in upcoming" :key="task.todo_id">
            <button
              type="button"
              class="flex w-full items-center gap-2 py-2 text-left"
              @click="ui.openDetail(task.todo_id)"
            >
              <span
                class="h-1.5 w-1.5 flex-none rounded-full"
                :class="isOverdue(task) ? 'bg-danger' : 'bg-lime-deep'"
              />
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
        <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-lime">Read the month</p>
        <p class="mt-1.5 font-display text-base font-semibold">Time is the only filter.</p>
        <p class="mt-1 text-[0.73rem] leading-relaxed text-white/60">
          A crowded week is a signal to move work, not to move the date.
        </p>
      </div>
    </template>
  </WorkspaceLayout>
</template>
