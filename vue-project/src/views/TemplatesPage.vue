<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import QtIcon from '../components/QtIcon.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import type { IconName } from '../lib/icons'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useTemplateStore, type TaskTemplate } from '../stores/templates'
import { useUiStore } from '../stores/ui'
import { errorMessage, priorityLabel } from '../lib/format'
import type { Priority } from '../lib/types'

const templates = useTemplateStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const title = ref('')
const note = ref('')
const priority = ref<Priority>(2)
const projectId = ref('')
const showingForm = ref(false)
const pickerOpen = ref(false)

const cardIcons: IconName[] = ['template', 'habit', 'calendar', 'flag', 'archive', 'tag', 'list']

const openTasks = computed(() => tasks.tasks.filter((task) => !task.is_completed).length)
const totalUses = computed(() => templates.templates.reduce((sum, row) => sum + row.uses, 0))

const description = computed(
  () =>
    `${templates.templates.length} saved · ${openTasks.value} open tasks · applying one creates a dated task`,
)

const pickableTemplates = computed(() =>
  [...templates.templates].sort((a, b) => b.uses - a.uses || a.title.localeCompare(b.title)),
)

const mostUsed = computed(() =>
  [...templates.templates]
    .sort((a, b) => b.uses - a.uses || b.created_at.localeCompare(a.created_at))
    .slice(0, 3),
)

function iconFor(index: number): IconName {
  return cardIcons[index % cardIcons.length] ?? 'template'
}

function projectName(id: number | null): string {
  if (id === null) return 'Inbox'
  return projects.byId.get(id)?.project_name ?? 'Inbox'
}

function projectColor(id: number | null): string {
  if (id === null) return '#A1A1AA'
  return projects.byId.get(id)?.color ?? '#A1A1AA'
}

function usageLabel(template: TaskTemplate): string {
  return `${template.uses} use${template.uses === 1 ? '' : 's'}`
}

function addTemplate(): void {
  const row = templates.addTemplate({
    title: title.value,
    note: note.value,
    priority: priority.value,
    project_id: projectId.value ? Number(projectId.value) : null,
  })
  if (!row) {
    ui.notify('Give the template a title first', 'error')
    return
  }
  title.value = ''
  note.value = ''
  priority.value = 2
  projectId.value = ''
  showingForm.value = false
  ui.notify('Template saved')
}

async function useTemplate(id: string): Promise<void> {
  const template = templates.templates.find((row) => row.id === id)
  if (!template) return
  try {
    await tasks.createTask({
      title: template.title,
      description: template.note || null,
      priority: template.priority,
      project_id: template.project_id,
    })
    templates.markUsed(id)
    ui.notify('Task added from template')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not add the task'), 'error')
  }
}

function removeTemplate(id: string, name: string): void {
  templates.removeTemplate(id)
  ui.notify(`Removed ${name}`, 'info')
}

function openPicker(): void {
  if (!templates.templates.length) {
    ui.notify('Save a template first', 'info')
    return
  }
  pickerOpen.value = true
}

async function pickTemplate(id: string): Promise<void> {
  await useTemplate(id)
  pickerOpen.value = false
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && pickerOpen.value) pickerOpen.value = false
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  if (!projects.loaded) void projects.fetchProjects().catch(() => undefined)
  if (!tasks.loaded) void tasks.fetchTasks().catch(() => undefined)
})

onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <WorkspaceLayout overline="Reusable work" title="Templates" :description="description">
    <template #actions>
      <button
        type="button"
        class="qt-btn h-9 px-4 text-[0.76rem]"
        :class="showingForm ? 'qt-btn-outline' : 'qt-btn-ink'"
        :aria-expanded="showingForm"
        @click="showingForm = !showingForm"
      >
        <QtIcon :name="showingForm ? 'x' : 'plus'" :size="14" />
        {{ showingForm ? 'Close' : 'New template' }}
      </button>
      <button
        type="button"
        class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]"
        :disabled="!templates.templates.length"
        aria-haspopup="dialog"
        @click="openPicker"
      >
        <QtIcon name="template" :size="14" /> Use a template
      </button>
    </template>

    <!-- Composer -->
    <form
      v-if="showingForm"
      class="qt-card animate-rise mb-6 overflow-hidden"
      @submit.prevent="addTemplate"
    >
      <div class="flex items-center justify-between gap-3 border-b border-line bg-ink px-4 py-3">
        <div class="flex min-w-0 items-center gap-2.5">
          <span class="grid h-7 w-7 flex-none place-items-center rounded-full bg-lime text-ink">
            <QtIcon name="template" :size="14" />
          </span>
          <div class="min-w-0">
            <p class="font-mono text-[0.58rem] font-semibold uppercase tracking-[0.12em] text-lime">
              New template
            </p>
            <p class="truncate text-[0.7rem] text-white/50">
              Only the title is required. The rest can come later.
            </p>
          </div>
        </div>
        <button
          type="button"
          class="qt-btn qt-btn-ghost h-7 flex-none px-2 text-[0.68rem] text-white/50 hover:text-white"
          @click="showingForm = false"
        >
          <QtIcon name="x" :size="12" /> Close
        </button>
      </div>

      <div class="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-12">
        <div class="min-w-0 sm:col-span-2 xl:col-span-6">
          <label class="qt-label" for="template-title">Title</label>
          <input
            id="template-title"
            v-model="title"
            type="text"
            class="qt-input"
            placeholder="Weekly review"
            autofocus
          />
        </div>
        <div class="min-w-0 xl:col-span-3">
          <label class="qt-label" for="template-priority">Priority</label>
          <select id="template-priority" v-model.number="priority" class="qt-input">
            <option :value="1">High</option>
            <option :value="2">Medium</option>
            <option :value="3">Low</option>
          </select>
        </div>
        <div class="min-w-0 xl:col-span-3">
          <label class="qt-label" for="template-project">Project</label>
          <select id="template-project" v-model="projectId" class="qt-input">
            <option value="">Inbox</option>
            <option
              v-for="project in projects.projects"
              :key="project.project_id"
              :value="project.project_id"
            >
              {{ project.project_name }}
            </option>
          </select>
        </div>
        <div class="min-w-0 sm:col-span-2 xl:col-span-12">
          <label class="qt-label" for="template-note">Note</label>
          <textarea
            id="template-note"
            v-model="note"
            rows="2"
            class="qt-input resize-none"
            placeholder="What does done look like?"
          />
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-canvas/60 px-4 py-3">
        <p class="flex items-center gap-1.5 text-[0.66rem] text-ink4">
          <QtIcon name="clock" :size="12" />
          Applying a template creates a dated copy, never a schedule.
        </p>
        <button type="submit" class="qt-btn qt-btn-lime h-9 px-4 text-[0.78rem]">
          <QtIcon name="check" :size="13" /> Save template
        </button>
      </div>
    </form>

    <!-- Library -->
    <div
      v-if="templates.templates.length"
      class="mb-3 flex flex-wrap items-end justify-between gap-2"
    >
      <div class="min-w-0">
        <p class="qt-overline">Library</p>
        <p class="mt-1 font-display text-lg font-semibold tracking-[-0.02em] text-ink">
          Saved templates
        </p>
      </div>
      <p class="font-mono text-[0.56rem] uppercase tracking-[0.1em] text-ink4">
        {{ templates.templates.length }} saved
        <span class="px-1.5 text-line" aria-hidden="true">/</span>
        {{ totalUses }} uses
      </p>
    </div>

    <div v-if="templates.templates.length" class="grid gap-3 sm:grid-cols-2">
      <article
        v-for="(template, index) in templates.templates"
        :key="template.id"
        class="qt-card group relative flex flex-col overflow-hidden transition hover:-translate-y-0.5 hover:border-ink4 hover:shadow-2"
      >
        <div
          class="flex items-center justify-between gap-2 border-b border-line-soft bg-canvas/40 px-4 py-2.5"
        >
          <div class="flex min-w-0 items-center gap-2">
            <span
              class="grid h-7 w-7 flex-none place-items-center rounded-lg bg-lime-wash text-lime-ink"
              aria-hidden="true"
            >
              <QtIcon :name="iconFor(index)" :size="14" />
            </span>
            <span class="truncate font-mono text-[0.54rem] uppercase tracking-[0.1em] text-ink4">
              {{ usageLabel(template) }}
            </span>
          </div>
          <button
            type="button"
            class="grid h-7 w-7 flex-none place-items-center rounded-lg text-ink4 opacity-0 transition hover:bg-danger-wash hover:text-danger focus-visible:opacity-100 group-hover:opacity-100"
            :aria-label="`Remove ${template.title}`"
            @click="removeTemplate(template.id, template.title)"
          >
            <QtIcon name="trash" :size="13" />
          </button>
        </div>

        <div class="flex min-w-0 flex-1 flex-col px-4 pb-3.5 pt-3">
          <button
            type="button"
            class="min-w-0 text-left"
            :aria-label="`Add a task from ${template.title}`"
            @click="useTemplate(template.id)"
          >
            <h2 class="truncate font-display text-[0.98rem] font-semibold leading-snug text-ink">
              {{ template.title }}
            </h2>
            <p
              v-if="template.note"
              class="mt-1 line-clamp-2 text-[0.73rem] leading-relaxed text-ink3"
            >
              {{ template.note }}
            </p>
          </button>

          <div class="mt-auto flex flex-wrap items-center gap-1.5 pt-3">
            <span
              class="inline-flex flex-none items-center gap-1 rounded-full border border-line bg-surface px-2 py-px font-mono text-[0.5rem] font-semibold uppercase tracking-[0.06em] text-ink3"
            >
              <QtIcon name="flag" :size="9" /> {{ priorityLabel(template.priority) }}
            </span>
            <span
              class="inline-flex min-w-0 items-center gap-1.5 rounded-full bg-canvas px-2 py-px font-mono text-[0.5rem] font-semibold uppercase tracking-[0.06em] text-ink3"
            >
              <span
                class="h-1.5 w-1.5 flex-none rounded-full"
                :style="{ backgroundColor: projectColor(template.project_id) }"
                aria-hidden="true"
              />
              <span class="truncate">{{ projectName(template.project_id) }}</span>
            </span>
          </div>
        </div>

        <div
          class="flex items-center justify-between gap-2 border-t border-line-soft bg-canvas/30 px-4 py-2.5"
        >
          <span class="font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink4">
            Creates a copy
          </span>
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-full bg-ink px-3 py-1.5 text-[0.68rem] font-semibold text-white transition hover:bg-ink2"
            @click="useTemplate(template.id)"
          >
            Use template
            <QtIcon name="arrow-right" :size="11" />
          </button>
        </div>
      </article>
    </div>

    <!-- Empty -->
    <div
      v-else-if="!showingForm"
      class="qt-card relative flex flex-col items-center gap-4 overflow-hidden px-6 py-16 text-center"
    >
      <span
        class="pointer-events-none absolute left-1/2 top-0 h-52 w-52 -translate-x-1/2 -translate-y-1/2 rounded-full bg-lime-wash"
        aria-hidden="true"
      />
      <span
        class="relative grid h-16 w-16 place-items-center rounded-full border border-lime-deep/40 bg-surface text-lime-ink shadow-1"
      >
        <QtIcon name="template" :size="28" />
      </span>
      <div class="relative">
        <p class="font-display text-lg font-semibold text-ink">No templates yet</p>
        <p class="mx-auto mt-1.5 max-w-sm text-[0.8rem] leading-relaxed text-ink3">
          Save a task you repeat and it shows up here, ready to drop into any day.
        </p>
      </div>
      <button
        type="button"
        class="qt-btn qt-btn-lime relative h-9 px-4 text-[0.78rem]"
        @click="showingForm = true"
      >
        <QtIcon name="plus" :size="14" /> New template
      </button>
      <p class="relative font-mono text-[0.54rem] uppercase tracking-[0.1em] text-ink4">
        Templates stay untouched when used
      </p>
    </div>

    <template #rail>
      <div v-if="mostUsed.length" class="qt-card overflow-hidden">
        <div
          class="flex items-center justify-between gap-2 border-b border-line-soft bg-canvas/60 px-4 py-2.5"
        >
          <p class="qt-overline">Most used</p>
          <QtIcon name="clock" :size="12" class="text-ink4" />
        </div>
        <ul class="divide-y divide-line-soft px-4">
          <li
            v-for="(template, index) in mostUsed"
            :key="`most-${template.id}`"
            class="flex items-center gap-2.5 py-2.5"
          >
            <span class="font-mono text-[0.56rem] text-ink4">
              {{ String(index + 1).padStart(2, '0') }}
            </span>
            <div class="min-w-0 flex-1">
              <p class="truncate text-[0.78rem] font-semibold text-ink">{{ template.title }}</p>
              <p class="truncate font-mono text-[0.52rem] uppercase tracking-[0.06em] text-ink4">
                {{ usageLabel(template) }} · {{ projectName(template.project_id) }}
              </p>
            </div>
            <button
              type="button"
              class="grid h-7 w-7 flex-none place-items-center rounded-full border border-line text-ink3 transition hover:border-ink4 hover:text-ink"
              :aria-label="`Add a task from ${template.title}`"
              @click="useTemplate(template.id)"
            >
              <QtIcon name="plus" :size="12" />
            </button>
          </li>
        </ul>
      </div>

      <div class="qt-card p-4">
        <div class="flex items-baseline justify-between">
          <p class="qt-overline">Library</p>
          <QtIcon name="chart" :size="12" class="text-ink4" />
        </div>
        <p class="mt-1 font-display text-3xl font-semibold leading-none text-ink">
          {{ templates.templates.length }}
        </p>
        <p class="mt-1 font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink3">
          Saved templates
        </p>
        <dl class="mt-3 grid grid-cols-2 gap-2">
          <div class="rounded-xl bg-canvas p-2.5">
            <dt class="font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink3">Uses</dt>
            <dd class="mt-0.5 font-display text-base font-semibold leading-none text-ink">
              {{ totalUses }}
            </dd>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <dt class="font-mono text-[0.52rem] uppercase tracking-[0.08em] text-ink3">
              Open tasks
            </dt>
            <dd class="mt-0.5 font-display text-base font-semibold leading-none text-ink">
              {{ openTasks }}
            </dd>
          </div>
        </dl>
      </div>

      <div class="rounded-2xl border border-lime-deep/40 bg-lime-wash p-4">
        <div class="flex items-center gap-1.5">
          <QtIcon name="template" :size="12" class="text-lime-ink" />
          <p
            class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.12em] text-lime-ink"
          >
            How it works
          </p>
        </div>
        <ul class="mt-2.5 space-y-2 text-[0.7rem] leading-relaxed text-lime-ink">
          <li class="flex gap-2">
            <span
              class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink"
              aria-hidden="true"
            />
            Write it once — a title is enough.
          </li>
          <li class="flex gap-2">
            <span
              class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink"
              aria-hidden="true"
            />
            Apply it anywhere to create a dated copy.
          </li>
          <li class="flex gap-2">
            <span
              class="mt-[0.42rem] h-1 w-1 flex-none rounded-full bg-lime-ink"
              aria-hidden="true"
            />
            The template itself is never changed.
          </li>
        </ul>
      </div>
    </template>
  </WorkspaceLayout>

  <Teleport to="body">
    <Transition name="fade" appear>
      <div
        v-if="pickerOpen"
        class="fixed inset-0 z-50 flex items-end justify-center bg-ink/20 backdrop-blur-[2px] sm:items-center sm:p-6"
        @click.self="pickerOpen = false"
      >
        <div
          class="animate-rise flex max-h-[85vh] w-full flex-col overflow-hidden rounded-t-[24px] border border-line bg-surface shadow-3 sm:max-w-lg sm:rounded-3xl"
          role="dialog"
          aria-modal="true"
          aria-label="Choose a template"
        >
          <div
            class="flex items-start justify-between gap-3 border-b border-line-soft bg-canvas/50 px-5 pb-4 pt-4"
          >
            <div class="flex min-w-0 items-start gap-2.5">
              <span class="grid h-8 w-8 flex-none place-items-center rounded-full bg-lime text-ink">
                <QtIcon name="template" :size="15" />
              </span>
              <div class="min-w-0">
                <p class="font-mono text-[0.56rem] font-semibold uppercase tracking-[0.12em] text-ink3">
                  Use a template
                </p>
                <h2 class="mt-1 font-display text-lg font-semibold leading-tight text-ink">
                  Pick one to add
                </h2>
                <p class="mt-0.5 text-[0.72rem] text-ink3">
                  It creates a dated copy — the template stays untouched.
                </p>
              </div>
            </div>
            <button
              type="button"
              class="grid h-8 w-8 flex-none place-items-center rounded-lg text-ink3 transition hover:bg-canvas hover:text-ink"
              aria-label="Close"
              @click="pickerOpen = false"
            >
              <QtIcon name="x" :size="16" />
            </button>
          </div>

          <div class="no-scrollbar flex-1 overflow-y-auto p-2">
            <button
              v-for="(template, index) in pickableTemplates"
              :key="template.id"
              type="button"
              class="group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition hover:bg-canvas"
              @click="pickTemplate(template.id)"
            >
              <span
                class="grid h-9 w-9 flex-none place-items-center rounded-[10px] bg-lime-wash text-lime-ink"
                aria-hidden="true"
              >
                <QtIcon :name="iconFor(index)" :size="16" />
              </span>
              <span class="min-w-0 flex-1">
                <span class="block truncate text-[0.86rem] font-semibold text-ink">
                  {{ template.title }}
                </span>
                <span
                  class="mt-1 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-[0.66rem] text-ink3"
                >
                  <span>{{ priorityLabel(template.priority) }}</span>
                  <span class="h-0.5 w-0.5 rounded-full bg-ink4" aria-hidden="true" />
                  <span class="truncate">{{ projectName(template.project_id) }}</span>
                  <span class="h-0.5 w-0.5 rounded-full bg-ink4" aria-hidden="true" />
                  <span>{{ usageLabel(template) }}</span>
                </span>
              </span>
              <span
                class="flex-none rounded-full border border-line px-2 py-0.5 font-mono text-[0.54rem] font-semibold uppercase tracking-[0.06em] text-ink3 transition group-hover:border-ink4 group-hover:text-ink"
              >
                Use
              </span>
            </button>
          </div>

          <div class="flex items-center justify-between gap-3 border-t border-line-soft px-5 py-3">
            <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink4">
              {{ templates.templates.length }} template{{ templates.templates.length === 1 ? '' : 's' }}
              saved
            </p>
            <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink4">Esc to close</p>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
