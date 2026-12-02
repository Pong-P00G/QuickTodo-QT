<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import AppShell from '../components/AppShell.vue'
import QtIcon from '../components/QtIcon.vue'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage, formatDue, formatShortDate, isOverdue } from '../lib/format'
import type { Todo } from '../lib/types'

const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const draft = ref('')
const filing = ref<number | null>(null)

const inboxTasks = computed(() =>
  tasks.tasks
    .filter((task) => task.project_id === null)
    .sort((a, b) => {
      if (a.is_completed !== b.is_completed) return a.is_completed ? 1 : -1
      return b.created_at.localeCompare(a.created_at)
    }),
)

const openInbox = computed(() => inboxTasks.value.filter((task) => !task.is_completed).length)
const unscheduled = computed(
  () => inboxTasks.value.filter((task) => !task.due_date && !task.is_completed).length,
)

const weekLoad = computed(() => {
  const cursor = new Date()
  cursor.setHours(0, 0, 0, 0)
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(cursor)
    date.setDate(cursor.getDate() + index)
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
      date.getDate(),
    ).padStart(2, '0')}`
    const count = tasks.tasks.filter(
      (task) => !task.is_completed && task.due_date && dayKeyOf(task.due_date) === key,
    ).length
    return {
      key,
      label: date.toLocaleDateString('en-US', { weekday: 'narrow' }),
      count,
      isToday: index === 0,
    }
  })
})

const weekTotal = computed(() => weekLoad.value.reduce((sum, day) => sum + day.count, 0))

function dayKeyOf(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate(),
  ).padStart(2, '0')}`
}

async function capture(): Promise<void> {
  const title = draft.value.trim()
  if (!title) return
  try {
    await tasks.createTask({ title })
    draft.value = ''
    ui.notify('Captured to Inbox')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not save the task'), 'error')
  }
}

async function refresh(): Promise<void> {
  try {
    await Promise.all([
      tasks.fetchTasks(),
      projects.loaded ? Promise.resolve() : projects.fetchProjects(),
    ])
    ui.notify('Inbox refreshed')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not refresh the Inbox'), 'error')
  }
}

async function toggleTask(todoId: number): Promise<void> {
  try {
    await tasks.toggleTask(todoId)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the task'), 'error')
  }
}

async function fileTask(task: Todo, value: string): Promise<void> {
  filing.value = task.todo_id
  try {
    await tasks.updateTask(task.todo_id, {
      project_id: value === '' ? null : Number(value),
    })
    ui.notify(value === '' ? 'Moved back to Inbox' : 'Task filed')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not move the task'), 'error')
  } finally {
    filing.value = null
  }
}

onMounted(() => {
  if (!tasks.loaded) void tasks.fetchTasks().catch(() => undefined)
  if (!projects.loaded) void projects.fetchProjects().catch(() => undefined)
})
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-[1560px] px-4 pb-8 pt-6 sm:px-6 lg:px-9 lg:py-8">
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0">
          <h1
            class="font-display text-[clamp(1.6rem,3vw,1.95rem)] font-semibold tracking-[-0.03em] text-ink"
          >
            Inbox
          </h1>
          <p class="mt-1 text-[0.82rem] text-ink3">
            {{ openInbox }} open · {{ unscheduled }} unscheduled ·
            {{ projects.projects.length }} projects
          </p>
        </div>

        <div class="flex flex-none flex-wrap items-center gap-2">
          <button type="button" class="qt-btn qt-btn-outline h-9 px-4 text-[0.78rem]" @click="refresh">
            Refresh
          </button>
          <button type="button" class="qt-btn qt-btn-ink h-9 px-4 text-[0.78rem]" @click="ui.openCreate()">
            <QtIcon name="plus" :size="14" />
            New task
          </button>
        </div>
      </header>

      <form
        class="mt-5 flex items-center gap-2 rounded-xl border border-line-soft bg-surface px-3 py-2.5"
        @submit.prevent="capture"
      >
        <QtIcon name="plus" :size="15" class="flex-none text-ink4" />
        <input
          v-model="draft"
          type="text"
          class="h-9 flex-1 bg-transparent text-[0.86rem] text-ink outline-none placeholder:text-ink4"
          placeholder="Capture a thought — a title is enough"
          aria-label="Capture a task to Inbox"
        />
        <button
          type="submit"
          class="qt-btn qt-btn-lime h-8 px-3.5 text-[0.74rem]"
          :disabled="!draft.trim()"
        >
          Add
        </button>
      </form>

      <div
        v-if="inboxTasks.length"
        class="mt-3 overflow-hidden rounded-xl border border-line-soft bg-surface"
      >
        <div
          v-for="task in inboxTasks"
          :key="task.todo_id"
          class="flex items-center gap-3 border-b border-line-soft px-4 py-3 transition last:border-b-0 hover:bg-canvas/40"
        >
          <button
            type="button"
            role="checkbox"
            :aria-checked="task.is_completed"
            :aria-label="task.is_completed ? `Reopen ${task.title}` : `Complete ${task.title}`"
            class="grid h-9 w-9 flex-none place-items-center rounded-[9px] bg-lime-wash transition hover:bg-lime/60"
            @click="toggleTask(task.todo_id)"
          >
            <span
              class="grid h-4 w-4 place-items-center rounded-[4px] border-[1.5px] transition"
              :class="
                task.is_completed
                  ? 'border-ink bg-ink text-lime'
                  : 'border-ink3 text-transparent'
              "
            >
              <QtIcon name="check" :size="9" />
            </span>
          </button>

          <button type="button" class="min-w-0 flex-1 text-left" @click="ui.openDetail(task.todo_id)">
            <p
              class="truncate text-[0.88rem] font-semibold leading-snug"
              :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink'"
            >
              {{ task.title }}
            </p>
            <p
              class="mt-0.5 flex items-center gap-1 truncate text-[0.68rem]"
              :class="isOverdue(task) ? 'text-danger' : 'text-ink3'"
            >
              <QtIcon name="clock" :size="11" class="flex-none" />
              <span class="truncate">{{ formatDue(task.due_date) }}</span>
            </p>
          </button>

          <select
            class="h-8 w-[7rem] flex-none rounded-full border border-line bg-surface px-2.5 text-[0.68rem] text-ink2 outline-none transition hover:border-ink4"
            :value="task.project_id ?? ''"
            :disabled="filing === task.todo_id"
            :aria-label="`File ${task.title} into a project`"
            @change="fileTask(task, ($event.target as HTMLSelectElement).value)"
          >
            <option value="">Inbox</option>
            <option
              v-for="project in projects.projects"
              :key="project.project_id"
              :value="project.project_id"
            >
              {{ project.project_name }}
            </option>
          </select>

          <span class="hidden w-14 flex-none text-right font-mono text-[0.6rem] text-ink4 sm:block">
            {{ formatShortDate(task.created_at) }}
          </span>
        </div>
      </div>

      <div
        v-else
        class="mt-3 flex flex-col items-center gap-2 rounded-xl border border-dashed border-line bg-surface/60 px-6 py-14 text-center"
      >
        <span class="grid h-10 w-10 place-items-center rounded-[10px] bg-lime-wash text-lime-ink">
          <QtIcon name="inbox" :size="18" />
        </span>
        <p class="mt-1 text-[0.9rem] font-semibold text-ink">Inbox zero</p>
        <p class="max-w-sm text-[0.76rem] leading-relaxed text-ink3">
          Everything has a project. Capture the next thought above.
        </p>
      </div>

      <section class="mt-3 rounded-xl border border-line-soft bg-surface px-5 py-4">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <p class="text-[0.88rem] font-semibold text-ink">Week load</p>
          <p class="text-[0.72rem] text-ink3">
            Next 7 days · {{ weekTotal }} task{{ weekTotal === 1 ? '' : 's' }} due
          </p>
        </div>
        <div class="mt-4 flex gap-1">
          <div v-for="day in weekLoad" :key="day.key" class="flex-1">
            <div
              class="h-1.5 rounded-full transition"
              :class="day.count ? 'bg-lime-deep' : 'bg-canvas-deep'"
              :title="`${day.count} task${day.count === 1 ? '' : 's'} due`"
            />
            <p
              class="mt-1.5 text-center font-mono text-[0.55rem] uppercase tracking-[0.06em]"
              :class="day.isToday ? 'text-ink2' : 'text-ink4'"
            >
              {{ day.label }}
            </p>
          </div>
        </div>
      </section>
    </div>
  </AppShell>
</template>
