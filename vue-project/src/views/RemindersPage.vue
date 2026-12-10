<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import QtIcon from '../components/QtIcon.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import { useProjectStore } from '../stores/projects'
import { useReminderStore } from '../stores/reminders'
import { useAuthStore } from '../stores/auth'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import {
  dayKey,
  errorMessage,
  formatDue,
  fromDatetimeLocal,
  pad,
  parseDate,
  toDatetimeLocal,
  todayKey,
} from '../lib/format'
import { enablePushNotifications } from '../lib/push'
import type { Todo } from '../lib/types'
import type { Reminder, ReminderCreateInput } from '../lib/types'

type TargetType = 'todo' | 'project'

interface ReminderDraft {
  targetType: TargetType
  targetId: number | null
  title: string
  message: string
  remind_at: string
  isDaily: boolean
}

const reminders = useReminderStore()
const auth = useAuthStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const creating = ref(false)
const editingId = ref<number | null>(null)
const isEditing = computed(() => editingId.value !== null)
const nowMs = ref(Date.now())

const targetTypes: { value: TargetType; label: string }[] = [
  { value: 'todo', label: 'Task' },
  { value: 'project', label: 'Project' },
]

const repeatOptions: { value: boolean; label: string }[] = [
  { value: false, label: 'One time' },
  { value: true, label: 'Every day' },
]

function emptyDraft(): ReminderDraft {
  return {
    targetType: 'todo',
    targetId: null,
    title: '',
    message: '',
    remind_at: '',
    isDaily: false,
  }
}

const draft = ref<ReminderDraft>(emptyDraft())

const todoOptions = computed<Todo[]>(() =>
  [...tasks.tasks]
    .filter((task) => !task.deleted_at)
    .sort((a, b) => {
      if (a.is_completed !== b.is_completed) return a.is_completed ? 1 : -1
      return (a.due_date ?? '').localeCompare(b.due_date ?? '') || b.created_at.localeCompare(a.created_at)
    }),
)

const projectOptions = computed(() => projects.projects.filter((project) => !project.archived_at))

function todoLabel(todo: Todo): string {
  const project = todo.project_id ? projects.byId.get(todo.project_id)?.project_name : null
  const projectPart = project ? ` — ${project}` : ''
  return `${todo.title}${projectPart}`
}

// The picked task or project names the reminder, so only a time is required.
const targetLabel = computed(() => {
  if (draft.value.targetId === null) return ''
  if (draft.value.targetType === 'todo') {
    return todoOptions.value.find((todo) => todo.todo_id === draft.value.targetId)?.title ?? ''
  }
  return (
    projectOptions.value.find((project) => project.project_id === draft.value.targetId)
      ?.project_name ?? ''
  )
})

function reminderTargetLabel(reminder: Reminder): string {
  if (reminder.project_id) {
    return projects.byId.get(reminder.project_id)?.project_name ?? 'Project'
  }
  const todo = tasks.tasks.find((row) => row.todo_id === reminder.todo_id)
  return todo?.title ?? 'Task'
}

function reminderTargetColor(reminder: Reminder): string {
  if (reminder.project_id) return projects.byId.get(reminder.project_id)?.color ?? '#A1A1AA'
  const todo = tasks.tasks.find((row) => row.todo_id === reminder.todo_id)
  return todo?.project_id ? projects.byId.get(todo.project_id)?.color ?? '#A1A1AA' : '#A1A1AA'
}

function timeLabel(value: string): string {
  const date = parseDate(value)
  if (!date) return '--:--'
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function dayLabel(value: string): string {
  const date = parseDate(value)
  if (!date) return ''
  const key = dayKey(date)
  if (key === todayKey()) return 'Today'
  const tomorrow = new Date()
  tomorrow.setDate(tomorrow.getDate() + 1)
  if (key === dayKey(tomorrow)) return 'Tomorrow'
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

function relativeLabel(value: string): string {
  const diff = new Date(value).getTime() - nowMs.value
  if (diff <= 0) return 'Ready'
  const minutes = Math.round(diff / 60_000)
  if (minutes < 60) return `in ${minutes} min`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `in ${hours} h`
  return `in ${Math.round(hours / 24)} d`
}

const activeReminders = computed(() =>
  [...reminders.active].sort(
    (a, b) => new Date(a.remind_at).getTime() - new Date(b.remind_at).getTime(),
  ),
)

const archivedReminders = computed(() =>
  reminders.reminders
    .filter((row) => !row.is_active)
    .sort((a, b) => new Date(b.remind_at).getTime() - new Date(a.remind_at).getTime()),
)

/** Active reminders split into ready now / today / everything after. */
const reminderGroups = computed(() => {
  const groups = [
    { key: 'ready', label: 'Ready now', items: [] as Reminder[] },
    { key: 'today', label: 'Later today', items: [] as Reminder[] },
    { key: 'upcoming', label: 'Upcoming', items: [] as Reminder[] },
  ]
  for (const reminder of activeReminders.value) {
    const time = new Date(reminder.remind_at).getTime()
    if (time <= nowMs.value) groups[0]!.items.push(reminder)
    else if (dayKey(reminder.remind_at) === todayKey()) groups[1]!.items.push(reminder)
    else groups[2]!.items.push(reminder)
  }
  return groups.filter((group) => group.items.length > 0)
})

const nextReminder = computed<Reminder | null>(() => activeReminders.value[0] ?? null)
const todayCount = computed(
  () => reminders.active.filter((row) => dayKey(row.remind_at) === todayKey()).length,
)
const dismissedCount = computed(() => archivedReminders.value.length)

const todayLabel = computed(() =>
  new Date(nowMs.value).toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  }),
)

/** Visual tone per timeline group, so the pills read at a glance. */
const groupTone: Record<string, { chip: string; dot: string }> = {
  ready: { chip: 'border-danger/25 bg-danger-wash text-danger', dot: 'bg-danger' },
  today: { chip: 'border-lime-deep/40 bg-lime-wash text-lime-ink', dot: 'bg-lime-deep' },
  upcoming: { chip: 'border-line bg-canvas text-ink3', dot: 'bg-ink4' },
}

function startCreate(): void {
  editingId.value = null
  draft.value = emptyDraft()
  creating.value = true
}

function startEdit(reminder: Reminder): void {
  editingId.value = reminder.reminder_id
  draft.value = {
    targetType: reminder.project_id ? 'project' : 'todo',
    targetId: reminder.project_id ?? reminder.todo_id,
    title: reminder.title,
    message: reminder.message ?? '',
    remind_at: toDatetimeLocal(reminder.remind_at),
    isDaily: reminder.is_daily,
  }
  creating.value = true
}

function cancel(): void {
  creating.value = false
  editingId.value = null
  draft.value = emptyDraft()
}

async function save(): Promise<void> {
  if (draft.value.targetId === null) {
    ui.notify(
      `Pick a ${draft.value.targetType === 'todo' ? 'task' : 'project'} to remind you about`,
      'error',
    )
    return
  }

  const remindAt = fromDatetimeLocal(draft.value.remind_at)
  if (!remindAt) {
    ui.notify('Set the time for the reminder', 'error')
    return
  }

  const title = draft.value.title.trim() || targetLabel.value || 'Reminder'
  const payload: ReminderCreateInput = {
    todo_id: draft.value.targetType === 'todo' ? draft.value.targetId : null,
    project_id: draft.value.targetType === 'project' ? draft.value.targetId : null,
    title,
    message: draft.value.message.trim() || null,
    remind_at: remindAt,
    is_daily: draft.value.isDaily,
  }

  // Ask while still inside the submit gesture, which browsers require. Granting
  // also registers this install for background pushes.
  if (!editingId.value) void enablePushNotifications(auth)

  try {
    if (editingId.value) {
      await reminders.updateReminder(editingId.value, { ...payload, title })
      ui.notify('Reminder updated', 'success')
    } else {
      await reminders.createReminder(payload)
      ui.notify(`Reminder set for ${formatDue(remindAt)}`, 'success')
    }
    cancel()
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not save the reminder'), 'error')
  }
}

const snoozeOptions = [5, 15, 60]
const snoozingId = ref<number | null>(null)

async function snooze(reminder: Reminder, minutes: number): Promise<void> {
  if (snoozingId.value !== null) return
  snoozingId.value = reminder.reminder_id
  try {
    await reminders.snoozeAlert(reminder.reminder_id, minutes)
    ui.notify(`Snoozed ${minutes} minutes`, 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not snooze the reminder'), 'error')
  } finally {
    snoozingId.value = null
  }
}

async function toggleActive(reminder: Reminder): Promise<void> {
  try {
    await reminders.updateReminder(reminder.reminder_id, {
      is_active: !reminder.is_active,
    })
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the reminder'), 'error')
  }
}

async function removeReminder(reminder: Reminder): Promise<void> {
  if (!window.confirm(`Dismiss “${reminder.title}”?`)) return
  try {
    await reminders.deleteReminder(reminder.reminder_id)
    ui.notify('Reminder dismissed', 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not dismiss the reminder'), 'error')
  }
}

watch(
  () => draft.value.targetType,
  () => {
    draft.value.targetId = null
  },
)

watch(
  () => creating.value,
  (creatingNow) => {
    if (!creatingNow) return
    if (!tasks.loaded) void tasks.fetchTasks()
    if (!projects.loaded) void projects.fetchProjects()
  },
)

let ticker: number | undefined

onMounted(async () => {
  try {
    if (!reminders.loaded) await reminders.fetchReminders()
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Unable to load reminders'), 'error')
  }
  if (!projects.loaded) void projects.fetchProjects()
  // Keeps the Ready/Later split and countdowns honest while the page is open.
  ticker = window.setInterval(() => {
    nowMs.value = Date.now()
  }, 30_000)
})

onBeforeUnmount(() => {
  if (ticker !== undefined) window.clearInterval(ticker)
})
</script>

<template>
  <WorkspaceLayout
    overline="Nudges for your tasks and projects"
    title="Reminders"
    description="Pick a task or a project, set a time, and get an alert when it arrives."
  >
    <template #actions>
      <button
        type="button"
        class="qt-btn h-9 px-4 text-[0.76rem]"
        :class="creating ? 'qt-btn-outline' : 'qt-btn-ink'"
        @click="creating ? cancel() : startCreate()"
      >
        <QtIcon :name="creating ? 'x' : 'plus'" :size="14" />
        {{ creating ? 'Close' : 'New reminder' }}
      </button>
    </template>

    <!-- Composer -->
    <form v-if="creating" class="qt-card animate-rise mb-6 overflow-hidden" @submit.prevent="save">
      <div class="flex items-center justify-between gap-3 border-b border-line bg-ink px-4 py-3">
        <div class="flex min-w-0 items-center gap-2.5">
          <span class="grid h-7 w-7 flex-none place-items-center rounded-full bg-lime text-ink">
            <QtIcon :name="isEditing ? 'edit' : 'alarm'" :size="14" />
          </span>
          <div class="min-w-0">
            <p class="font-mono text-[0.58rem] font-semibold uppercase tracking-[0.12em] text-lime">
              {{ isEditing ? 'Edit reminder' : 'New reminder' }}
            </p>
            <p class="truncate text-[0.7rem] text-white/50">
              {{
                isEditing
                  ? 'Update the time, target or message.'
                  : 'Choose what to nudge, then when it should land.'
              }}
            </p>
          </div>
        </div>
        <button
          type="button"
          class="qt-btn qt-btn-ghost h-7 flex-none px-2 text-[0.68rem] text-white/50 hover:text-white"
          @click="cancel"
        >
          <QtIcon name="x" :size="12" /> Close
        </button>
      </div>

      <div class="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-12">
        <div class="min-w-0 xl:col-span-2">
          <span class="qt-label">Remind about</span>
          <div
            class="flex w-full rounded-full border border-line bg-canvas p-0.5"
            role="group"
            aria-label="Reminder target type"
          >
            <button
              v-for="option in targetTypes"
              :key="option.value"
              type="button"
              class="flex-1 rounded-full px-2 py-1.5 text-[0.68rem] font-semibold transition"
              :class="
                draft.targetType === option.value
                  ? 'bg-surface text-ink shadow-1'
                  : 'text-ink3 hover:text-ink'
              "
              :aria-pressed="draft.targetType === option.value"
              @click="draft.targetType = option.value"
            >
              {{ option.label }}
            </button>
          </div>
        </div>

        <div class="min-w-0 xl:col-span-4">
          <label class="qt-label" for="reminder-target">
            {{ draft.targetType === 'todo' ? 'Task' : 'Project' }}
          </label>
          <select
            v-if="draft.targetType === 'todo'"
            id="reminder-target"
            v-model="draft.targetId"
            class="qt-input"
          >
            <option :value="null">Pick a task…</option>
            <option v-for="todo in todoOptions" :key="todo.todo_id" :value="todo.todo_id">
              {{ todoLabel(todo) }}
            </option>
          </select>
          <select v-else id="reminder-target" v-model="draft.targetId" class="qt-input">
            <option :value="null">Pick a project…</option>
            <option
              v-for="project in projectOptions"
              :key="project.project_id"
              :value="project.project_id"
            >
              {{ project.project_name }}
            </option>
          </select>
        </div>

        <div class="min-w-0 xl:col-span-3">
          <label class="qt-label" for="reminder-at">
            {{ draft.isDaily ? 'First alert' : 'Alert time' }}
          </label>
          <input
            id="reminder-at"
            v-model="draft.remind_at"
            type="datetime-local"
            class="qt-input"
          />
        </div>

        <div class="min-w-0 xl:col-span-3">
          <span class="qt-label">Repeat</span>
          <div
            class="flex w-full rounded-full border border-line bg-canvas p-0.5"
            role="group"
            aria-label="Reminder repeat"
          >
            <button
              v-for="option in repeatOptions"
              :key="option.label"
              type="button"
              class="flex-1 rounded-full px-2 py-1.5 text-[0.68rem] font-semibold transition"
              :class="
                draft.isDaily === option.value
                  ? 'bg-surface text-ink shadow-1'
                  : 'text-ink3 hover:text-ink'
              "
              :aria-pressed="draft.isDaily === option.value"
              @click="draft.isDaily = option.value"
            >
              {{ option.label }}
            </button>
          </div>
          <p
            v-if="draft.isDaily"
            class="mt-1.5 font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink4"
          >
            Fires daily at this time
          </p>
        </div>

        <div class="min-w-0 sm:col-span-2 xl:col-span-5">
          <label class="qt-label" for="reminder-title">Title</label>
          <input
            id="reminder-title"
            v-model="draft.title"
            type="text"
            class="qt-input"
            :placeholder="targetLabel ? `Auto — ${targetLabel}` : 'Named after your pick'"
          />
        </div>

        <div class="min-w-0 sm:col-span-2 xl:col-span-7">
          <label class="qt-label" for="reminder-message">Alert message</label>
          <input
            id="reminder-message"
            v-model="draft.message"
            type="text"
            class="qt-input"
            placeholder="Bin goes to the curb tonight."
          />
        </div>

        <div
          class="col-span-full flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3"
        >
          <p class="flex items-center gap-1.5 text-[0.66rem] text-ink4">
            <QtIcon name="habit" :size="12" />
            Daily routines re-arm themselves after they fire.
          </p>
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="qt-btn qt-btn-ghost h-9 px-3 text-[0.76rem]"
              @click="cancel"
            >
              Cancel
            </button>
            <button type="submit" class="qt-btn qt-btn-lime h-9 px-4 text-[0.78rem]">
              <QtIcon name="check" :size="13" />
              {{ isEditing ? 'Save changes' : 'Set reminder' }}
            </button>
          </div>
        </div>
      </div>
    </form>

    <!-- Timeline -->
    <div v-if="reminderGroups.length" class="grid gap-6">
      <div class="flex flex-wrap items-end justify-between gap-2">
        <div class="min-w-0">
          <p class="qt-overline">Timeline</p>
          <p class="mt-1 font-display text-lg font-semibold tracking-[-0.02em] text-ink">
            {{ todayLabel }}
          </p>
        </div>
        <p class="font-mono text-[0.56rem] uppercase tracking-[0.1em] text-ink4">
          {{ activeReminders.length }} active
          <span class="px-1.5 text-line" aria-hidden="true">/</span>
          {{ todayCount }} today
        </p>
      </div>

      <section v-for="group in reminderGroups" :key="group.key" class="mt-1">
        <div class="mb-3 flex items-center gap-2">
          <h2
            class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-[0.56rem] font-semibold uppercase tracking-[0.1em]"
            :class="groupTone[group.key]?.chip"
          >
            <span
              class="h-1.5 w-1.5 rounded-full"
              :class="groupTone[group.key]?.dot"
              aria-hidden="true"
            />
            {{ group.label }}
          </h2>
          <span class="font-mono text-[0.58rem] text-ink4">
            {{ group.items.length }} {{ group.items.length === 1 ? 'alert' : 'alerts' }}
          </span>
          <span class="h-px flex-1 bg-line" aria-hidden="true" />
        </div>

        <div class="relative">
          <span
            class="absolute bottom-4 left-[0.7rem] top-4 w-px bg-line sm:left-[4.9rem]"
            aria-hidden="true"
          />
          <article
            v-for="reminder in group.items"
            :key="reminder.reminder_id"
            class="group grid grid-cols-[1.4rem_minmax(0,1fr)] items-stretch py-1 sm:grid-cols-[4.2rem_1.4rem_minmax(0,1fr)]"
          >
            <div class="hidden select-none pr-1 pt-3.5 text-right sm:block">
              <p
                class="font-mono text-[0.82rem] font-semibold leading-none tabular-nums"
                :class="group.key === 'ready' ? 'text-danger' : 'text-ink'"
              >
                {{ timeLabel(reminder.remind_at) }}
              </p>
              <p class="mt-1 font-mono text-[0.5rem] uppercase tracking-[0.08em] text-ink4">
                {{ dayLabel(reminder.remind_at) }}
              </p>
            </div>

            <div class="relative flex justify-center pt-4">
              <span
                class="relative z-10 h-2.5 w-2.5 rounded-full ring-4 ring-canvas"
                :class="
                  group.key === 'ready'
                    ? 'bg-danger'
                    : reminder.is_daily
                      ? 'bg-lime-deep'
                      : 'bg-ink4'
                "
                aria-hidden="true"
              />
            </div>

            <div
              class="qt-card min-w-0 p-3.5 transition group-hover:border-ink4 group-hover:shadow-2"
              :class="group.key === 'ready' ? 'border-danger/30' : ''"
            >
              <div class="flex items-start gap-2">
                <div class="min-w-0 flex-1">
                  <p
                    class="mb-1 flex items-center gap-1.5 font-mono text-[0.58rem] uppercase tracking-[0.08em] text-ink4 sm:hidden"
                  >
                    <QtIcon name="clock" :size="10" />
                    {{ timeLabel(reminder.remind_at) }} · {{ dayLabel(reminder.remind_at) }}
                  </p>
                  <h3
                    class="truncate font-display text-[0.92rem] font-semibold leading-snug text-ink"
                  >
                    {{ reminder.title }}
                  </h3>
                  <div
                    class="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[0.68rem] text-ink3"
                  >
                    <span class="inline-flex min-w-0 items-center gap-1.5">
                      <span
                        class="h-1.5 w-1.5 flex-none rounded-full"
                        :style="{ backgroundColor: reminderTargetColor(reminder) }"
                        aria-hidden="true"
                      />
                      <QtIcon
                        :name="reminder.project_id ? 'board' : 'check'"
                        :size="11"
                        class="flex-none"
                      />
                      <span class="truncate">
                        {{ reminder.project_id ? 'Project' : 'Task' }} ·
                        {{ reminderTargetLabel(reminder) }}
                      </span>
                    </span>
                    <span
                      v-if="reminder.is_daily"
                      class="inline-flex flex-none items-center gap-1 rounded-full border border-line bg-canvas px-1.5 py-px font-mono text-[0.5rem] font-semibold uppercase tracking-[0.06em] text-ink3"
                    >
                      <QtIcon name="habit" :size="9" /> Daily
                    </span>
                  </div>
                </div>

                <span
                  class="flex-none rounded-full px-2 py-0.5 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.06em]"
                  :class="
                    group.key === 'ready'
                      ? 'bg-danger-wash text-danger'
                      : 'bg-lime-wash text-lime-ink'
                  "
                >
                  {{ relativeLabel(reminder.remind_at) }}
                </span>

                <div
                  class="flex flex-none items-center gap-0.5 opacity-60 transition group-focus-within:opacity-100 group-hover:opacity-100 sm:opacity-0"
                >
                  <button
                    type="button"
                    class="grid h-7 w-7 place-items-center rounded-full text-ink3 transition hover:bg-canvas hover:text-ink"
                    aria-label="Edit reminder"
                    @click="startEdit(reminder)"
                  >
                    <QtIcon name="edit" :size="13" />
                  </button>
                  <button
                    type="button"
                    class="grid h-7 w-7 place-items-center rounded-full text-ink3 transition hover:bg-danger-wash hover:text-danger"
                    aria-label="Dismiss reminder"
                    @click="removeReminder(reminder)"
                  >
                    <QtIcon name="x" :size="13" />
                  </button>
                </div>
              </div>

              <p
                v-if="reminder.message"
                class="mt-2.5 border-l-2 border-line-soft pl-2.5 text-[0.75rem] leading-relaxed text-ink3"
              >
                {{ reminder.message }}
              </p>

              <div
                class="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-line-soft pt-2"
              >
                <span class="font-mono text-[0.52rem] uppercase tracking-[0.1em] text-ink4">
                  Snooze
                </span>
                <button
                  v-for="minutes in snoozeOptions"
                  :key="minutes"
                  type="button"
                  class="rounded-full border border-line px-2 py-px font-mono text-[0.56rem] font-semibold text-ink3 transition hover:border-ink4 hover:text-ink disabled:opacity-40"
                  :disabled="snoozingId === reminder.reminder_id"
                  @click="snooze(reminder, minutes)"
                >
                  {{ minutes }}m
                </button>
              </div>
            </div>
          </article>
        </div>
      </section>
    </div>

    <!-- Empty -->
    <div
      v-else-if="!creating && reminders.loaded"
      class="qt-card relative flex flex-col items-center gap-4 overflow-hidden px-6 py-16 text-center"
    >
      <span
        class="pointer-events-none absolute left-1/2 top-0 h-52 w-52 -translate-x-1/2 -translate-y-1/2 rounded-full bg-lime-wash"
        aria-hidden="true"
      />
      <span
        class="relative grid h-16 w-16 place-items-center rounded-full border border-lime-deep/40 bg-surface text-lime-ink shadow-1"
      >
        <QtIcon name="alarm" :size="28" />
      </span>
      <div class="relative">
        <p class="font-display text-lg font-semibold text-ink">Nothing on the clock yet</p>
        <p class="mx-auto mt-1.5 max-w-sm text-[0.8rem] leading-relaxed text-ink3">
          Pick a task or a project and set a time. When it arrives, the reminder finds you wherever
          you are in the workspace.
        </p>
      </div>
      <button
        type="button"
        class="qt-btn qt-btn-lime relative h-9 px-4 text-[0.78rem]"
        @click="startCreate"
      >
        <QtIcon name="plus" :size="14" /> Create a reminder
      </button>
      <p class="relative font-mono text-[0.54rem] uppercase tracking-[0.1em] text-ink4">
        One-time or every day · alerts anywhere in the workspace
      </p>
    </div>

    <!-- Dismissed -->
    <section v-if="archivedReminders.length" class="qt-card mt-8 overflow-hidden">
      <div class="flex flex-wrap items-center gap-2 border-b border-line bg-canvas/60 px-4 py-2.5">
        <QtIcon name="archive" :size="12" class="text-ink4" />
        <h2 class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.1em] text-ink3">
          Dismissed
        </h2>
        <span class="font-mono text-[0.58rem] text-ink4">{{ dismissedCount }}</span>
        <span class="ml-auto font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink4">
          Restore any to bring it back
        </span>
      </div>

      <div class="divide-y divide-line-soft px-4">
        <article
          v-for="reminder in archivedReminders"
          :key="reminder.reminder_id"
          class="group flex flex-wrap items-center gap-3 py-2.5"
        >
          <span class="h-1.5 w-1.5 flex-none rounded-full bg-ink4/60" aria-hidden="true" />
          <div class="min-w-[10rem] flex-1">
            <p class="truncate text-[0.8rem] font-medium text-ink3 line-through">
              {{ reminder.title }}
            </p>
            <p class="mt-0.5 truncate text-[0.66rem] font-mono text-ink4">
              {{ formatDue(reminder.remind_at) }} · {{ reminderTargetLabel(reminder) }}
            </p>
          </div>
          <button
            type="button"
            class="qt-btn qt-btn-ghost h-8 flex-none px-2.5 text-[0.68rem] text-ink3 hover:text-ink"
            @click="toggleActive(reminder)"
          >
            <QtIcon name="habit" :size="12" /> Restore
          </button>
        </article>
      </div>
    </section>

    <template #rail>
      <div
        v-if="nextReminder"
        class="relative overflow-hidden rounded-2xl bg-ink p-5 text-white"
      >
        <span
          class="pointer-events-none absolute -right-8 -top-10 h-28 w-28 rounded-full bg-lime/10"
          aria-hidden="true"
        />
        <div class="relative">
          <div class="flex items-center gap-1.5">
            <span class="h-1.5 w-1.5 rounded-full bg-lime" aria-hidden="true" />
            <p class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.12em] text-lime">
              Next alert
            </p>
          </div>
          <p class="mt-2 font-mono text-[2rem] font-semibold leading-none tabular-nums">
            {{ timeLabel(nextReminder.remind_at) }}
          </p>
          <p class="mt-1.5 font-mono text-[0.56rem] uppercase tracking-[0.1em] text-white/50">
            {{ dayLabel(nextReminder.remind_at) }} · {{ relativeLabel(nextReminder.remind_at) }}
          </p>
          <p class="mt-3 truncate font-display text-[0.95rem] font-semibold leading-snug">
            {{ nextReminder.title }}
          </p>
          <p class="mt-1 flex items-center gap-1.5 text-[0.68rem] text-white/60">
            <QtIcon :name="nextReminder.project_id ? 'board' : 'check'" :size="11" />
            {{ nextReminder.project_id ? 'Project' : 'Task' }} ·
            {{ reminderTargetLabel(nextReminder) }}
          </p>
          <p
            v-if="nextReminder.is_daily"
            class="mt-2 inline-flex items-center gap-1 rounded-full bg-white/10 px-2 py-0.5 font-mono text-[0.52rem] font-semibold uppercase tracking-[0.06em] text-white/70"
          >
            <QtIcon name="habit" :size="9" /> Daily
          </p>
          <button
            type="button"
            class="mt-4 inline-flex w-full items-center justify-center gap-1.5 rounded-full border border-white/20 py-2 text-[0.72rem] font-semibold text-white transition hover:border-lime hover:text-lime"
            @click="startEdit(nextReminder)"
          >
            <QtIcon name="edit" :size="12" /> Edit reminder
          </button>
        </div>
      </div>

      <div
        v-else-if="reminders.loaded"
        class="rounded-2xl border border-dashed border-line bg-surface/60 p-5 text-center"
      >
        <p class="font-display text-sm font-semibold text-ink">The clock is clear</p>
        <p class="mt-1 text-[0.72rem] leading-relaxed text-ink3">
          No alerts queued. Set one and it will show up here.
        </p>
        <button
          type="button"
          class="qt-btn qt-btn-outline mt-3 h-8 w-full text-[0.72rem]"
          @click="startCreate"
        >
          <QtIcon name="plus" :size="12" /> Set a reminder
        </button>
      </div>

      <div class="qt-card p-4">
        <div class="flex items-baseline justify-between">
          <p class="qt-overline">Overview</p>
          <QtIcon name="chart" :size="12" class="text-ink4" />
        </div>
        <p class="mt-1 font-display text-3xl font-semibold leading-none text-ink">
          {{ activeReminders.length }}
        </p>
        <p class="mt-1 font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink3">
          Active reminders
        </p>
        <dl class="mt-3 grid grid-cols-2 gap-2">
          <div class="rounded-xl bg-canvas p-2.5">
            <dt class="font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink3">Today</dt>
            <dd class="mt-0.5 font-display text-base font-semibold leading-none text-ink">
              {{ todayCount }}
            </dd>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <dt class="font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink3">
              Dismissed
            </dt>
            <dd class="mt-0.5 font-display text-base font-semibold leading-none text-ink">
              {{ dismissedCount }}
            </dd>
          </div>
        </dl>
      </div>

      <div class="rounded-2xl border border-lime-deep/40 bg-lime-wash p-4">
        <div class="flex items-center gap-1.5">
          <QtIcon name="alarm" :size="12" class="text-lime-ink" />
          <p class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.12em] text-lime-ink">
            When it fires
          </p>
        </div>
        <ul class="mt-2.5 space-y-2 text-[0.7rem] leading-relaxed text-lime-ink">
          <li class="flex gap-2">
            <span class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink" aria-hidden="true" />
            An alert card appears anywhere in the workspace.
          </li>
          <li class="flex gap-2">
            <span class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink" aria-hidden="true" />
            Snooze it 5, 15 or 60 minutes from the card.
          </li>
          <li class="flex gap-2">
            <span class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink" aria-hidden="true" />
            With your permission, a system notification fires when the tab is hidden.
          </li>
          <li class="flex gap-2">
            <span class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink" aria-hidden="true" />
            Daily routines re-arm for the next day automatically.
          </li>
        </ul>
      </div>
    </template>
  </WorkspaceLayout>
</template>
