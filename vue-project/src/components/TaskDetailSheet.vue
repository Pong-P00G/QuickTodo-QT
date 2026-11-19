<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import PriorityMeter from './PriorityMeter.vue'
import QtIcon from './QtIcon.vue'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import {
  dayKey,
  errorMessage,
  formatDue,
  isOverdue,
  priorityLabel,
  todayKey,
} from '../lib/format'

const ui = useUiStore()
const tasks = useTaskStore()
const projects = useProjectStore()

const loading = ref(false)
const subtaskDraft = ref('')
const confirmDelete = ref(false)
const isBusy = ref(false)

const task = computed(() =>
  ui.detailTaskId
    ? tasks.tasks.find((item) => item.todo_id === ui.detailTaskId) ?? null
    : null,
)
const subtasks = computed(() =>
  ui.detailTaskId ? tasks.subtasksFor(ui.detailTaskId) : [],
)
const doneSubtasks = computed(() => subtasks.value.filter((row) => row.is_completed).length)
const progress = computed(() => {
  if (subtasks.value.length) return doneSubtasks.value / subtasks.value.length
  return task.value?.is_completed ? 1 : 0
})
const projectName = computed(() => {
  const projectId = task.value?.project_id
  if (!projectId) return 'Inbox'
  return projects.byId.get(projectId)?.project_name ?? 'Inbox'
})
const dueLabel = computed(() => formatDue(task.value?.due_date))
const overdue = computed(() => (task.value ? isOverdue(task.value) : false))
const completedToday = computed(
  () => task.value?.is_completed === true && dayKey(task.value.completed_at) === todayKey(),
)

async function loadDetail(todoId: number): Promise<void> {
  loading.value = true
  subtaskDraft.value = ''
  confirmDelete.value = false
  try {
    await tasks.fetchTask(todoId)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not load that task'), 'error')
    ui.closeDetail()
    return
  } finally {
    loading.value = false
  }
  try {
    await tasks.fetchSubtasks(todoId)
  } catch {
    // The detail stays usable without the subtask list.
  }
}

watch(
  () => ui.detailTaskId,
  (todoId) => {
    if (todoId) void loadDetail(todoId)
  },
  { immediate: true },
)

async function toggleTask(): Promise<void> {
  if (!task.value) return
  try {
    await tasks.toggleTask(task.value.todo_id)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the task'), 'error')
  }
}

async function addSubtask(): Promise<void> {
  const title = subtaskDraft.value.trim()
  if (!title || !task.value) return
  isBusy.value = true
  try {
    await tasks.createSubtask(task.value.todo_id, title)
    subtaskDraft.value = ''
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not add the subtask'), 'error')
  } finally {
    isBusy.value = false
  }
}

async function toggleSubtask(subtask: (typeof subtasks.value)[number]): Promise<void> {
  try {
    await tasks.toggleSubtask(subtask)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the subtask'), 'error')
  }
}

async function removeSubtask(subtask: (typeof subtasks.value)[number]): Promise<void> {
  try {
    await tasks.deleteSubtask(subtask)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not delete the subtask'), 'error')
  }
}

async function removeTask(): Promise<void> {
  if (!task.value) return
  if (!confirmDelete.value) {
    confirmDelete.value = true
    window.setTimeout(() => {
      confirmDelete.value = false
    }, 4000)
    return
  }

  isBusy.value = true
  try {
    await tasks.deleteTask(task.value.todo_id)
    ui.closeDetail()
    ui.notify('Task deleted', 'info')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not delete the task'), 'error')
  } finally {
    isBusy.value = false
  }
}

function startEditing(): void {
  if (!task.value) return
  ui.openEdit(task.value.todo_id)
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && ui.detailTaskId) ui.closeDetail()
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <Teleport to="body">
    <Transition name="fade" appear>
      <div
        v-if="ui.detailTaskId"
        class="fixed inset-0 z-50 flex items-end justify-center bg-ink/20 backdrop-blur-[2px] sm:items-center sm:p-6"
        @click.self="ui.closeDetail()"
      >
        <div
          class="animate-rise flex max-h-[92vh] w-full flex-col overflow-hidden rounded-t-[24px] border border-line bg-surface shadow-3 sm:max-w-xl sm:rounded-3xl"
          role="dialog"
          aria-modal="true"
          aria-label="Task detail"
        >
          <div class="flex items-start justify-between gap-3 border-b border-line-soft px-5 pb-3 pt-2.5 sm:pt-5">
            <div class="min-w-0 flex-1">
              <p class="qt-overline text-lime-ink">Task detail</p>
              <div class="mt-2 flex items-start gap-3">
                <button
                  v-if="task"
                  type="button"
                  role="checkbox"
                  :aria-checked="task.is_completed"
                  class="mt-0.5 grid h-5 w-5 flex-none place-items-center rounded-md border-[1.5px] transition"
                  :class="
                    task.is_completed
                      ? 'border-ink bg-ink text-lime'
                      : 'border-ink4 text-transparent hover:border-ink'
                  "
                  :aria-label="task.is_completed ? 'Mark as to do' : 'Complete task'"
                  @click="toggleTask"
                >
                  <QtIcon name="check" :size="11" />
                </button>
                <h2
                  class="font-display text-xl font-semibold leading-tight"
                  :class="task?.is_completed ? 'text-ink4 line-through' : 'text-ink'"
                >
                  {{ task?.title ?? 'Loading task…' }}
                </h2>
              </div>
            </div>
            <button
              type="button"
              class="grid h-8 w-8 flex-none place-items-center rounded-lg text-ink3 transition hover:bg-canvas hover:text-ink"
              aria-label="Close"
              @click="ui.closeDetail()"
            >
              <QtIcon name="x" :size="16" />
            </button>
          </div>

          <div class="no-scrollbar flex-1 overflow-y-auto px-5 py-4">
            <div v-if="loading" class="space-y-2">
              <div class="h-16 animate-pulse rounded-xl bg-canvas" />
              <div class="h-24 animate-pulse rounded-xl bg-canvas" />
            </div>

            <template v-else-if="task">
              <div class="grid grid-cols-2 gap-2">
                <div class="rounded-xl bg-canvas p-3">
                  <p class="qt-overline">Due</p>
                  <p
                    class="mt-1 flex items-center gap-1.5 text-[0.8rem] font-medium"
                    :class="overdue ? 'text-danger' : 'text-ink'"
                  >
                    <QtIcon name="calendar" :size="13" />
                    {{ dueLabel }}
                  </p>
                </div>
                <div class="rounded-xl bg-canvas p-3">
                  <p class="qt-overline">Project</p>
                  <p class="mt-1 flex items-center gap-1.5 text-[0.8rem] font-medium text-ink">
                    <span
                      class="h-2 w-2 rounded-full bg-ink4"
                      aria-hidden="true"
                    />
                    {{ projectName }}
                  </p>
                </div>
                <div class="rounded-xl bg-canvas p-3">
                  <p class="qt-overline">Priority</p>
                  <p class="mt-1.5 flex items-center gap-2 text-[0.8rem] font-medium text-ink">
                    <PriorityMeter :priority="task.priority" />
                    {{ priorityLabel(task.priority) }}
                  </p>
                </div>
                <div class="rounded-xl bg-canvas p-3">
                  <p class="qt-overline">Status</p>
                  <p class="mt-1 flex items-center gap-1.5 text-[0.8rem] font-medium text-ink">
                    <span
                      class="h-1.5 w-1.5 rounded-full"
                      :class="task.is_completed ? 'bg-lime-deep' : 'bg-ink4'"
                    />
                    {{ task.is_completed ? (completedToday ? 'Done today' : 'Completed') : overdue ? 'Overdue' : 'To do' }}
                  </p>
                </div>
              </div>

              <div v-if="task.description" class="mt-3 rounded-xl border border-line p-3.5">
                <p class="qt-overline">Note</p>
                <p class="mt-1 whitespace-pre-line text-[0.82rem] leading-relaxed text-ink2">
                  {{ task.description }}
                </p>
              </div>

              <section class="mt-5">
                <div class="flex items-center justify-between gap-3">
                  <h3 class="font-display text-[0.95rem] font-semibold text-ink">
                    Subtasks
                    <span class="ml-1 font-mono text-[0.65rem] font-normal text-ink3">
                      {{ doneSubtasks }}/{{ subtasks.length }}
                    </span>
                  </h3>
                  <span class="font-mono text-[0.62rem] text-ink3">
                    {{ Math.round(progress * 100) }}%
                  </span>
                </div>
                <div class="mt-2 h-1 overflow-hidden rounded-full bg-line">
                  <div
                    class="h-full rounded-full bg-lime-deep transition-all duration-300"
                    :style="{ width: `${Math.max(progress * 100, progress > 0 ? 4 : 0)}%` }"
                  />
                </div>

                <ul v-if="subtasks.length" class="mt-2">
                  <li
                    v-for="subtask in subtasks"
                    :key="subtask.subtask_id"
                    class="group flex items-center gap-2.5 border-b border-line-soft py-2 last:border-0"
                  >
                    <button
                      type="button"
                      role="checkbox"
                      :aria-checked="subtask.is_completed"
                      class="grid h-4 w-4 flex-none place-items-center rounded-[5px] border-[1.4px] transition"
                      :class="
                        subtask.is_completed
                          ? 'border-ink bg-ink text-lime'
                          : 'border-ink4 text-transparent hover:border-ink'
                      "
                      :aria-label="subtask.is_completed ? `Reopen ${subtask.title}` : `Complete ${subtask.title}`"
                      @click="toggleSubtask(subtask)"
                    >
                      <QtIcon name="check" :size="9" />
                    </button>
                    <span
                      class="min-w-0 flex-1 text-[0.8rem]"
                      :class="subtask.is_completed ? 'text-ink4 line-through' : 'text-ink2'"
                    >
                      {{ subtask.title }}
                    </span>
                    <button
                      type="button"
                      class="rounded-md p-1 text-ink4 opacity-0 transition hover:text-danger group-hover:opacity-100 focus:opacity-100"
                      :aria-label="`Delete ${subtask.title}`"
                      @click="removeSubtask(subtask)"
                    >
                      <QtIcon name="x" :size="12" />
                    </button>
                  </li>
                </ul>

                <form class="mt-2.5 flex items-center gap-2" @submit.prevent="addSubtask">
                  <input
                    v-model="subtaskDraft"
                    type="text"
                    maxlength="255"
                    class="qt-input py-2 text-[0.8rem]"
                    placeholder="Add a subtask"
                    aria-label="Add a subtask"
                  />
                  <button
                    type="submit"
                    class="grid h-9 w-9 flex-none place-items-center rounded-lg bg-ink text-white transition hover:bg-ink2 disabled:opacity-40"
                    :disabled="!subtaskDraft.trim() || isBusy"
                    aria-label="Add subtask"
                  >
                    <QtIcon name="plus" :size="15" />
                  </button>
                </form>
              </section>
            </template>
          </div>

          <div
            class="flex items-center justify-between gap-2 border-t border-line-soft px-5 py-3.5 pb-[max(0.875rem,env(safe-area-inset-bottom))]"
          >
            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-2 text-[0.75rem] font-semibold transition"
              :class="
                confirmDelete
                  ? 'bg-danger-wash text-danger'
                  : 'text-ink3 hover:bg-canvas hover:text-danger'
              "
              :disabled="!task || isBusy"
              @click="removeTask"
            >
              <QtIcon name="trash" :size="14" />
              {{ confirmDelete ? 'Confirm delete' : 'Delete' }}
            </button>

            <div class="flex items-center gap-2">
              <button
                type="button"
                class="qt-btn qt-btn-outline h-9 px-4 text-[0.78rem]"
                :disabled="!task"
                @click="startEditing"
              >
                <QtIcon name="edit" :size="14" />
                Edit
              </button>
              <button
                type="button"
                class="qt-btn qt-btn-ink h-9 px-5 text-[0.78rem]"
                @click="ui.closeDetail()"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
