<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import QtIcon from '../components/QtIcon.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import { useProjectStore } from '../stores/projects'
import { useReminderStore } from '../stores/reminders'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage, toDatetimeLocal, formatDue } from '../lib/format'
import type { Todo } from '../lib/types'
import type {
  Reminder,
  ReminderCreateInput,
  ReminderUpdateInput,
} from '../lib/types'

const reminders = useReminderStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const creating = ref(false)
const editingId = ref<number | null>(null)
const isEditing = computed(() => editingId.value !== null)
const draft = ref<ReminderCreateInput>({
  todo_id: 0,
  title: '',
  message: '',
  remind_at: '',
})

const todoOptions = computed<Todo[]>(() =>
  [...tasks.tasks]
    .filter((task) => !task.deleted_at)
    .sort((a, b) => {
      if (a.is_completed !== b.is_completed) return a.is_completed ? 1 : -1
      return (a.due_date ?? '').localeCompare(b.due_date ?? '') || b.created_at.localeCompare(a.created_at)
    }),
)

function todoLabel(todo: Todo): string {
  const project = todo.project_id ? projects.byId.get(todo.project_id)?.project_name : null
  const projectPart = project ? ` — ${project}` : ''
  return `${todo.title}${projectPart}`
}

function startCreate(): void {
  editingId.value = null
  draft.value = {
    todo_id: 0,
    title: '',
    message: '',
    remind_at: '',
  }
  creating.value = true
}

function startEdit(reminder: Reminder): void {
  editingId.value = reminder.reminder_id
  draft.value = {
    todo_id: reminder.todo_id,
    title: reminder.title,
    message: reminder.message ?? '',
    remind_at: toDatetimeLocal(reminder.remind_at),
  }
  creating.value = true
}

function cancel(): void {
  creating.value = false
  editingId.value = null
  draft.value = {
    todo_id: 0,
    title: '',
    message: '',
    remind_at: '',
  }
}

async function save(): Promise<void> {
  const title = draft.value.title.trim()
  if (!title) {
    ui.notify('Give the reminder a title', 'error')
    return
  }

  if (!draft.value.todo_id) {
    ui.notify('Pick a task for this reminder', 'error')
    return
  }

  const payload: ReminderCreateInput | ReminderUpdateInput = {
    todo_id: draft.value.todo_id,
    title,
    message: draft.value.message?.trim() ?? null,
    remind_at: draft.value.remind_at,
  }

  try {
    if (editingId.value) {
      await reminders.updateReminder(editingId.value, payload)
      ui.notify('Reminder updated', 'success')
    } else {
      await reminders.createReminder(payload as ReminderCreateInput)
      ui.notify('Reminder created', 'success')
    }
    cancel()
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not save the reminder'), 'error')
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

const activeReminders = computed(() => reminders.active)
const archivedReminders = computed(() => reminders.reminders.filter((row) => !row.is_active))

watch(
  () => creating.value,
  (creatingNow) => {
    if (creatingNow) {
      void tasks.fetchTasks()
    }
  },
)

onMounted(async () => {
  try {
    if (!reminders.loaded) await reminders.fetchReminders()
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Unable to load reminders'), 'error')
  }
})
</script>

<template>
  <WorkspaceLayout
    overline="Nudges for your tasks"
    title="Reminders"
    description="Create a reminder for any task, then dismiss it when it is done."
  >
    <template #actions>
      <button
        type="button"
        class="qt-btn qt-btn-ink h-9 px-4 text-[0.76rem]"
        @click="startCreate"
      >
        <QtIcon name="plus" :size="14" /> New reminder
      </button>
    </template>

    <form v-if="creating" class="qt-card mb-3 p-4 sm:p-5" @submit.prevent="save">
      <p class="qt-overline">{{
        isEditing ? 'Edit reminder' : 'New reminder'
      }}</p>
      <div class="mt-3 flex flex-col gap-3 sm:flex-row sm:items-end">
        <div class="min-w-0 flex-1">
          <label class="qt-label" for="reminder-task">Task</label>
          <select
            id="reminder-task"
            v-model="draft.todo_id"
            class="qt-input"
          >
            <option value="0">Pick a task…</option>
            <option
              v-for="todo in todoOptions"
              :key="todo.todo_id"
              :value="todo.todo_id"
            >
              {{ todoLabel(todo) }}
            </option>
          </select>
        </div>
        <div class="min-w-0 flex-1">
          <label class="qt-label" for="reminder-title">Title</label>
          <input
            id="reminder-title"
            v-model="draft.title"
            type="text"
            class="qt-input"
            placeholder="Take the trash out"
            autofocus
          />
        </div>
        <div class="min-w-0 flex-1">
          <label class="qt-label" for="reminder-message">Note</label>
          <input
            id="reminder-message"
            v-model="draft.message"
            type="text"
            class="qt-input"
            placeholder="Bin goes to the curb tonight."
          />
        </div>
        <div class="min-w-0 flex-1">
          <label class="qt-label" for="reminder-at">Remind at</label>
          <input
            id="reminder-at"
            v-model="draft.remind_at"
            type="datetime-local"
            class="qt-input"
          />
        </div>
        <button type="submit" class="qt-btn qt-btn-lime h-10 px-4 text-[0.8rem]">
          {{ isEditing ? 'Save changes' : 'Create reminder' }}
        </button>
        <button type="button" class="qt-btn qt-btn-ghost h-10 px-4 text-[0.8rem]" @click="cancel">
          Cancel
        </button>
      </div>
    </form>

    <div v-if="activeReminders.length" class="grid gap-3">
      <div class="font-mono text-[0.6rem] uppercase tracking-widest text-ink4 mb-2">
        Active reminders
      </div>
      <div class="grid gap-2">
        <article
          v-for="reminder in activeReminders"
          :key="reminder.reminder_id"
          class="qt-card p-4 flex items-start gap-3"
        >
          <div class="mt-2 flex-none">
            <button
              type="button"
              class="rounded-full border border-line p-1 text-ink3 transition hover:border-lime-deep hover:text-lime-deep"
              :aria-pressed="reminder.is_active"
              @click="() => toggleActive(reminder)"
            >
              <QtIcon name="clock" :size="16" />
            </button>
          </div>
          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-start gap-1.5">
              <h2 class="font-display text-sm font-semibold text-ink truncate">
                {{ reminder.title }}
              </h2>
              <button
                type="button"
                class="grid h-6 w-6 flex-none place-items-center rounded-lg text-ink3 hover:text-ink"
                aria-label="Edit reminder"
                @click="startEdit(reminder)"
              >
                <QtIcon name="edit" :size="12" />
              </button>
              <button
                type="button"
                class="grid h-6 w-6 flex-none place-items-center rounded-lg text-ink3 hover:text-danger"
                aria-label="Dismiss reminder"
                @click.stop="removeReminder(reminder)"
              >
                <QtIcon name="x" :size="12" />
              </button>
            </div>
            <p v-if="reminder.message" class="mt-0.5 text-[0.72rem] text-ink3">
              {{ reminder.message }}
            </p>
            <p class="mt-1 flex items-center gap-1 text-[0.66rem] font-mono text-ink4">
              <QtIcon name="clock" :size="11" />
              {{ formatDue(reminder.remind_at) }}
            </p>
          </div>
        </article>
      </div>
    </div>

    <div v-else-if="!creating && reminders.loaded" class="rounded-2xl border border-dashed border-line bg-white/60 px-6 py-12 text-center text-[0.82rem] text-ink3">
      No active reminders yet. Create one to stay on top of a task.
    </div>

    <div v-if="archivedReminders.length" class="mt-6 grid gap-3">
      <div class="font-mono text-[0.6rem] uppercase tracking-widest text-ink4 mb-2">
        Dismissed reminders
      </div>
      <div class="grid gap-2">
        <article
          v-for="reminder in archivedReminders"
          :key="reminder.reminder_id"
          class="qt-card p-4 flex items-start gap-3 opacity-70"
        >
          <div class="mt-2 flex-none">
            <button
              type="button"
              class="rounded-full border border-line p-1 text-ink3 transition hover:border-lime-deep hover:text-lime-deep"
              :aria-pressed="reminder.is_active"
              @click="() => toggleActive(reminder)"
            >
              <QtIcon name="clock" :size="16" />
            </button>
          </div>
          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-start gap-1.5">
              <h2 class="font-display text-sm font-semibold text-ink truncate line-through">
                {{ reminder.title }}
              </h2>
              <button
                type="button"
                class="grid h-6 w-6 flex-none place-items-center rounded-lg text-ink3 hover:text-ink"
                aria-label="Edit reminder"
                @click="startEdit(reminder)"
              >
                <QtIcon name="edit" :size="12" />
              </button>
              <button
                type="button"
                class="grid h-6 w-6 flex-none place-items-center rounded-lg text-ink3 hover:text-danger"
                aria-label="Dismiss reminder"
                @click.stop="removeReminder(reminder)"
              >
                <QtIcon name="x" :size="12" />
              </button>
            </div>
            <p v-if="reminder.message" class="mt-0.5 text-[0.72rem] text-ink3">
              {{ reminder.message }}
            </p>
            <p class="mt-1 flex items-center gap-1 text-[0.66rem] font-mono text-ink4">
              <QtIcon name="clock" :size="11" />
              {{ formatDue(reminder.remind_at) }}
            </p>
          </div>
        </article>
      </div>
    </div>
  </WorkspaceLayout>
</template>
