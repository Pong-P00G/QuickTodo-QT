<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import AdminDialog from '../../components/AdminDialog.vue'
import { errorMessage, fromDatetimeLocal, toDatetimeLocal } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type { AdminTask, AdminTaskInput } from '../../lib/types'

const admin = useAdminStore()
let searchTimer: ReturnType<typeof setTimeout> | undefined

const showForm = ref(false)
const editing = ref<AdminTask | null>(null)
const saving = ref(false)
const formError = ref<string | null>(null)
const form = reactive({
  user_id: '' as number | '',
  title: '',
  description: '',
  priority: '2' as '1' | '2' | '3',
  due_date: '',
  is_completed: false,
})

function resetForm(): void {
  form.user_id = ''
  form.title = ''
  form.description = ''
  form.priority = '2'
  form.due_date = ''
  form.is_completed = false
  formError.value = null
}

function openCreate(): void {
  editing.value = null
  resetForm()
  showForm.value = true
  if (!admin.users.length) void admin.fetchUsers({ useFilters: false }).catch(() => undefined)
}

function openEdit(task: AdminTask): void {
  editing.value = task
  form.user_id = task.user_id
  form.title = task.title
  form.description = task.description ?? ''
  form.priority = String(task.priority) as '1' | '2' | '3'
  form.due_date = toDatetimeLocal(task.due_date)
  form.is_completed = task.is_completed
  formError.value = null
  showForm.value = true
}

async function submitForm(): Promise<void> {
  const title = form.title.trim()
  if (!title) return
  if (!editing.value && !form.user_id) {
    formError.value = 'Choose the account this task belongs to.'
    return
  }

  const payload: AdminTaskInput = {
    title,
    description: form.description.trim() || null,
    priority: Number(form.priority) as 1 | 2 | 3,
    due_date: fromDatetimeLocal(form.due_date),
    is_completed: form.is_completed,
  }

  saving.value = true
  formError.value = null
  try {
    if (editing.value) {
      await admin.updateTask(editing.value.todo_id, payload)
    } else {
      await admin.createTask({ ...payload, user_id: Number(form.user_id) })
    }
    showForm.value = false
  } catch (cause) {
    formError.value = errorMessage(cause, 'Unable to save this task')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  if (!admin.tasks.length) void admin.fetchTasks().catch(() => undefined)
})

watch(
  () => [admin.taskFilters.query, admin.taskFilters.status],
  () => {
    clearTimeout(searchTimer)
    searchTimer = setTimeout(() => {
      void admin.fetchTasks().catch(() => undefined)
    }, 250)
  },
)

onBeforeUnmount(() => clearTimeout(searchTimer))

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}

function isOverdue(task: AdminTask): boolean {
  return (
    !task.is_completed && task.due_date !== null && new Date(task.due_date).getTime() < Date.now()
  )
}

async function remove(task: AdminTask): Promise<void> {
  const confirmed = window.confirm(
    `Remove “${task.title}” from ${task.email}? The owner will see it disappear on their next sync.`,
  )
  if (!confirmed) return
  try {
    await admin.removeTask(task.todo_id)
  } catch {
    // Error text is surfaced by the store.
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · QuickTodo</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">Tasks</h1>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <button type="button" class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]" @click="openCreate">
        New task
      </button>
      <button
        type="button"
        class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
        :disabled="admin.isLoadingTasks"
        @click="admin.fetchTasks()"
      >
        Refresh
      </button>
    </div>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search tasks</span>
      <input
        v-model="admin.taskFilters.query"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search task titles"
      />
    </label>

    <label>
      <span class="sr-only">Filter by status</span>
      <select v-model="admin.taskFilters.status" class="qt-input !h-9 !py-0 !text-[0.82rem] sm:!w-40">
        <option value="all">Any status</option>
        <option value="open">Open</option>
        <option value="completed">Completed</option>
        <option value="overdue">Overdue</option>
      </select>
    </label>

    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingTasks">Loading tasks…</template>
      <template v-else>{{ admin.tasks.length }} task{{ admin.tasks.length === 1 ? '' : 's' }}</template>
    </p>
  </div>

  <p v-if="admin.tasksError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.tasksError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[50rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Task</th>
          <th scope="col" class="px-4 py-3 font-medium">Owner</th>
          <th scope="col" class="px-4 py-3 font-medium">Project</th>
          <th scope="col" class="px-4 py-3 font-medium">Due</th>
          <th scope="col" class="px-4 py-3 font-medium">Status</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="task in admin.tasks" :key="task.todo_id" class="border-b border-line-soft last:border-0">
          <td class="min-w-0 px-4 py-3">
            <p class="truncate font-medium text-ink" :title="task.title">{{ task.title }}</p>
            <p class="font-mono text-[0.68rem] text-ink4">priority {{ task.priority }}</p>
          </td>
          <td class="px-4 py-3">
            <RouterLink
              :to="`/admin/users/${task.user_id}`"
              class="block max-w-[14rem] truncate text-ink2 hover:text-ink hover:underline"
            >
              {{ task.email }}
            </RouterLink>
          </td>
          <td class="px-4 py-3 text-ink3">
            <span class="block max-w-[10rem] truncate">{{ task.project_name || '—' }}</span>
          </td>
          <td
            class="whitespace-nowrap px-4 py-3 [font-variant-numeric:tabular-nums]"
            :class="isOverdue(task) ? 'font-semibold text-danger' : 'text-ink3'"
          >
            {{ formatDate(task.due_date) }}
          </td>
          <td class="px-4 py-3 text-ink2">
            {{ task.is_completed ? 'Completed' : isOverdue(task) ? 'Overdue' : 'Open' }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem]"
              @click="openEdit(task)"
            >
              Edit
            </button>
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="remove(task)"
            >
              Remove
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingTasks && !admin.tasks.length">
          <td colspan="6" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            No tasks match these filters.
          </td>
        </tr>
      </tbody>
    </table>
  </div>

  <AdminDialog
    v-if="showForm"
    :title="editing ? 'Edit task' : 'New task'"
    :description="
      editing
        ? `Owner: ${editing.email}. Changes sync to their devices.`
        : 'File a task directly into a user’s workspace.'
    "
    @close="showForm = false"
  >
    <form id="admin-task-form" class="space-y-3" @submit.prevent="submitForm">
      <label v-if="!editing" class="block">
        <span class="qt-overline">Owner</span>
        <select v-model="form.user_id" required class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]">
          <option value="" disabled>Choose an account…</option>
          <option v-for="user in admin.users" :key="user.user_id" :value="user.user_id">
            {{ user.username || user.email }} · {{ user.email }}
          </option>
        </select>
      </label>
      <label class="block">
        <span class="qt-overline">Title</span>
        <input
          v-model="form.title"
          type="text"
          required
          maxlength="200"
          class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          placeholder="What needs doing?"
        />
      </label>
      <label class="block">
        <span class="qt-overline">Description</span>
        <textarea
          v-model="form.description"
          rows="3"
          class="qt-input mt-1 text-[0.85rem]"
          placeholder="Optional detail"
        />
      </label>
      <div class="grid gap-3 sm:grid-cols-2">
        <label class="block">
          <span class="qt-overline">Priority</span>
          <select v-model="form.priority" class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]">
            <option value="1">High</option>
            <option value="2">Medium</option>
            <option value="3">Low</option>
          </select>
        </label>
        <label class="block">
          <span class="qt-overline">Due</span>
          <input
            v-model="form.due_date"
            type="datetime-local"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          />
        </label>
      </div>
      <label v-if="editing" class="flex items-center gap-2">
        <input v-model="form.is_completed" type="checkbox" class="accent-lime" />
        <span class="text-[0.82rem] text-ink2">Completed</span>
      </label>
      <p v-if="formError" class="text-[0.82rem] text-danger" role="alert">{{ formError }}</p>
    </form>

    <template #footer>
      <button type="button" class="qt-btn qt-btn-ghost !h-9 !text-[0.8rem]" @click="showForm = false">
        Cancel
      </button>
      <button
        type="submit"
        form="admin-task-form"
        class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]"
        :disabled="saving"
      >
        {{ saving ? 'Saving…' : editing ? 'Save changes' : 'Create task' }}
      </button>
    </template>
  </AdminDialog>
</template>
