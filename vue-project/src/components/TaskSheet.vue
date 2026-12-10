<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'

import PriorityMeter from './PriorityMeter.vue'
import QtIcon from './QtIcon.vue'
import { useProjectStore } from '../stores/projects'
import { useTagStore } from '../stores/tags'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage, fromDatetimeLocal, toDatetimeLocal } from '../lib/format'
import { containsDatePhrase, parseDueDate } from '../lib/nlpDate'
import type { Priority } from '../lib/types'

const ui = useUiStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const tags = useTagStore()

const titleInput = ref<HTMLInputElement | null>(null)
const titleError = ref(false)
const submitting = ref(false)

const form = reactive({
  title: '',
  description: '',
  due: '',
  priority: 2 as Priority,
  projectId: '',
  tagIds: [] as number[],
})

const editingTask = computed(() =>
  ui.editingTaskId ? tasks.tasks.find((task) => task.todo_id === ui.editingTaskId) ?? null : null,
)
const isEditing = computed(() => editingTask.value !== null)

const priorities: { value: Priority; label: string }[] = [
  { value: 1, label: 'High' },
  { value: 2, label: 'Medium' },
  { value: 3, label: 'Low' },
]

function setDue(offsetDays: number | null): void {
  if (offsetDays === null) {
    form.due = ''
    return
  }
  const date = new Date()
  date.setDate(date.getDate() + offsetDays)
  date.setHours(18, 0, 0, 0)
  form.due = toDatetimeLocal(date.toISOString())
}

// Natural-language due dates: "tomorrow 3pm", "fri", "in 2 days" → picker value.
const duePhrase = ref('')
const duePhraseParsed = computed(() => containsDatePhrase(duePhrase.value))

function applyDuePhrase(): void {
  const parsed = parseDueDate(duePhrase.value)
  if (parsed !== null) {
    form.due = parsed
    duePhrase.value = ''
  }
}

function hydrate(): void {
  titleError.value = false
  duePhrase.value = ''
  const task = editingTask.value
  if (task) {
    form.title = task.title
    form.description = task.description ?? ''
    form.due = toDatetimeLocal(task.due_date)
    form.priority = task.priority
    form.projectId = task.project_id ? String(task.project_id) : ''
  } else {
    form.title = ''
    form.description = ''
    form.due = ui.draftDueDate ? toDatetimeLocal(ui.draftDueDate) : ''
    form.priority = 2
    form.projectId = ''
  }
  form.tagIds = []
  void nextTick(() => {
    titleInput.value?.focus()
    titleInput.value?.select()
  })
}

function toggleTag(tagId: number): void {
  form.tagIds = form.tagIds.includes(tagId)
    ? form.tagIds.filter((id) => id !== tagId)
    : [...form.tagIds, tagId]
}

async function loadLookups(): Promise<void> {
  try {
    await Promise.all([
      projects.loaded ? Promise.resolve() : projects.fetchProjects(),
      tags.loaded ? Promise.resolve() : tags.fetchTags(),
    ])
  } catch {
    // The fields fall back to "Inbox" and no tags; saving still works.
  }
}

watch(
  () => [ui.taskSheetOpen, ui.editingTaskId, ui.draftDueDate] as const,
  ([open]) => {
    if (!open) return
    hydrate()
    void loadLookups()
  },
  { immediate: true },
)

async function submit(): Promise<void> {
  const title = form.title.trim()
  if (!title) {
    titleError.value = true
    titleInput.value?.focus()
    return
  }

  submitting.value = true
  try {
    const payload = {
      title,
      description: form.description.trim() || null,
      due_date: fromDatetimeLocal(form.due),
      priority: form.priority,
      project_id: form.projectId ? Number(form.projectId) : null,
    }

    if (editingTask.value) {
      await tasks.updateTask(editingTask.value.todo_id, payload)
      ui.notify('Task updated', 'success')
    } else {
      await tasks.createTask({ ...payload, tag_ids: [...form.tagIds] })
      ui.notify('Task added', 'success')
    }
    ui.closeTaskSheet()
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not save the task'), 'error')
  } finally {
    submitting.value = false
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && ui.taskSheetOpen) ui.closeTaskSheet()
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <Teleport to="body">
    <Transition name="fade" appear>
      <div
        v-if="ui.taskSheetOpen"
        class="fixed inset-0 z-50 flex items-end justify-center bg-ink/20 backdrop-blur-[2px] sm:items-center sm:p-6"
        @click.self="ui.closeTaskSheet()"
      >
        <div
          class="animate-rise flex max-h-[92vh] w-full flex-col overflow-hidden rounded-t-[24px] border border-line bg-surface shadow-3 sm:max-w-lg sm:rounded-3xl"
          role="dialog"
          aria-modal="true"
          :aria-label="isEditing ? 'Edit task' : 'New task'"
        >
          <div class="border-b border-line-soft px-5 pb-3 pt-2.5 sm:pt-5">
            <div class="mx-auto mb-3 h-[3.5px] w-[34px] rounded-full bg-line sm:hidden" />
            <div class="flex items-start justify-between gap-3">
              <div>
                <h2 class="font-display text-lg font-semibold text-ink">
                  {{ isEditing ? 'Edit task' : 'New task' }}
                </h2>
                <p class="mt-0.5 text-[0.72rem] text-ink3">
                  {{
                    isEditing
                      ? 'Update the details, or leave everything optional empty.'
                      : 'Title is focused on open — everything else is optional.'
                  }}
                </p>
              </div>
              <button
                type="button"
                class="grid h-8 w-8 flex-none place-items-center rounded-lg text-ink3 transition hover:bg-canvas hover:text-ink"
                aria-label="Close"
                @click="ui.closeTaskSheet()"
              >
                <QtIcon name="x" :size="16" />
              </button>
            </div>
          </div>

          <form class="flex min-h-0 flex-1 flex-col" @submit.prevent="submit">
            <div class="no-scrollbar flex-1 space-y-4 overflow-y-auto px-5 py-4">
              <div>
                <label class="qt-label" for="task-title">Title</label>
                <input
                  id="task-title"
                  ref="titleInput"
                  v-model="form.title"
                  type="text"
                  maxlength="200"
                  class="qt-input text-[0.95rem] font-medium"
                  :class="titleError ? 'border-danger' : ''"
                  placeholder="Draft the API contract"
                  autocomplete="off"
                  @input="titleError = false"
                />
                <p v-if="titleError" class="mt-1 text-[0.72rem] font-medium text-danger">
                  A title is all a task needs.
                </p>
              </div>

              <div>
                <label class="qt-label" for="task-description">Note</label>
                <textarea
                  id="task-description"
                  v-model="form.description"
                  rows="2"
                  class="qt-input resize-none"
                  placeholder="Anything worth remembering when you come back to it."
                />
              </div>

              <div>
                <label class="qt-label" for="task-due">Due</label>
                <div class="flex items-center gap-2">
                  <input id="task-due" v-model="form.due" type="datetime-local" class="qt-input" />
                  <button
                    v-if="form.due"
                    type="button"
                    class="grid h-9 w-9 flex-none place-items-center rounded-lg border border-line text-ink3 transition hover:text-ink"
                    aria-label="Clear due date"
                    @click="form.due = ''"
                  >
                    <QtIcon name="x" :size="14" />
                  </button>
                </div>
                <div class="mt-2 flex items-center gap-2">
                  <input
                    v-model="duePhrase"
                    type="text"
                    class="qt-input !py-1.5 !text-[0.78rem]"
                    placeholder='e.g. tomorrow 3pm…'
                    aria-label="Set a due date in natural language"
                    @keydown.enter.prevent="applyDuePhrase"
                  />
                </div>
                <p v-if="duePhrase && !duePhraseParsed" class="mt-1 text-[0.7rem] text-ink4">
                  No date phrase detected yet — press Enter after “tomorrow 9am”, “fri”, “in 2 days”.
                </p>
                <div class="mt-2 flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    class="rounded-full border border-line bg-surface px-2.5 py-1 text-[0.68rem] font-medium text-ink3 transition hover:border-ink4 hover:text-ink"
                    @click="setDue(0)"
                  >
                    Today
                  </button>
                  <button
                    type="button"
                    class="rounded-full border border-line bg-surface px-2.5 py-1 text-[0.68rem] font-medium text-ink3 transition hover:border-ink4 hover:text-ink"
                    @click="setDue(1)"
                  >
                    Tomorrow
                  </button>
                  <button
                    type="button"
                    class="rounded-full border border-line bg-surface px-2.5 py-1 text-[0.68rem] font-medium text-ink3 transition hover:border-ink4 hover:text-ink"
                    @click="setDue(7)"
                  >
                    Next week
                  </button>
                  <button
                    type="button"
                    class="rounded-full px-2.5 py-1 text-[0.68rem] font-medium text-ink3 transition hover:text-ink"
                    @click="setDue(null)"
                  >
                    No date
                  </button>
                </div>
              </div>

              <div class="grid gap-4 sm:grid-cols-2">
                <div>
                  <label class="qt-label" for="task-project">Project</label>
                  <select id="task-project" v-model="form.projectId" class="qt-input">
                    <option value="">Inbox</option>
                    <option
                      v-for="project in projects.projects"
                      :key="project.project_id"
                      :value="String(project.project_id)"
                    >
                      {{ project.project_name }}
                    </option>
                  </select>
                </div>

                <div>
                  <span class="qt-label">Priority</span>
                  <div class="flex gap-0.5 rounded-full bg-canvas-deep p-[3px]">
                    <button
                      v-for="priority in priorities"
                      :key="priority.value"
                      type="button"
                      class="flex flex-1 items-center justify-center gap-1.5 rounded-full py-1.5 text-[0.68rem] transition"
                      :class="
                        form.priority === priority.value
                          ? 'bg-ink font-semibold text-white'
                          : 'font-medium text-ink3 hover:text-ink2'
                      "
                      :aria-pressed="form.priority === priority.value"
                      @click="form.priority = priority.value"
                    >
                      <PriorityMeter :priority="priority.value" />
                      {{ priority.label }}
                    </button>
                  </div>
                </div>
              </div>

              <div v-if="tags.tags.length">
                <span class="qt-label">Tags</span>
                <div class="flex flex-wrap gap-1.5">
                  <button
                    v-for="tag in tags.tags"
                    :key="tag.tag_id"
                    type="button"
                    class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[0.7rem] font-medium transition"
                    :class="
                      form.tagIds.includes(tag.tag_id)
                        ? 'border-ink bg-ink text-white'
                        : 'border-line bg-surface text-ink2 hover:border-ink4'
                    "
                    :aria-pressed="form.tagIds.includes(tag.tag_id)"
                    @click="toggleTag(tag.tag_id)"
                  >
                    <QtIcon name="tag" :size="11" />
                    {{ tag.tag_name }}
                  </button>
                </div>
              </div>
            </div>

            <div
              class="flex items-center justify-end gap-2 border-t border-line-soft bg-surface px-5 py-3.5 pb-[max(0.875rem,env(safe-area-inset-bottom))]"
            >
              <button
                type="button"
                class="qt-btn qt-btn-ghost"
                @click="ui.closeTaskSheet()"
              >
                Cancel
              </button>
              <button
                type="submit"
                class="qt-btn qt-btn-lime min-w-[7.5rem]"
                :disabled="submitting || tasks.isSaving"
              >
                {{ submitting ? 'Saving…' : isEditing ? 'Save changes' : 'Save task' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
