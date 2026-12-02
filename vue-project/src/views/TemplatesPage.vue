<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import AppShell from '../components/AppShell.vue'
import QtIcon from '../components/QtIcon.vue'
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

const pickableTemplates = computed(() =>
  [...templates.templates].sort((a, b) => b.uses - a.uses || a.title.localeCompare(b.title)),
)

const recentlyUsed = computed(() =>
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
  <AppShell>
    <div class="mx-auto w-full max-w-[1560px] px-4 pb-8 pt-6 sm:px-6 lg:px-9 lg:py-8">
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0">
          <h1
            class="font-display text-[clamp(1.6rem,3vw,1.95rem)] font-semibold tracking-[-0.03em] text-ink"
          >
            Templates
          </h1>
          <p class="mt-1 text-[0.82rem] text-ink3">
            {{ templates.templates.length }} saved · {{ openTasks }} open tasks today · applying
            one creates a dated task
          </p>
        </div>

        <div class="flex flex-none flex-wrap items-center gap-2">
          <button
            type="button"
            class="qt-btn qt-btn-outline h-9 px-4 text-[0.78rem]"
            :aria-expanded="showingForm"
            @click="showingForm = !showingForm"
          >
            {{ showingForm ? 'Close' : 'New template' }}
          </button>
          <button
            type="button"
            class="qt-btn qt-btn-ink h-9 px-4 text-[0.78rem]"
            :disabled="!templates.templates.length"
            aria-haspopup="dialog"
            @click="openPicker"
          >
            Use a template
          </button>
        </div>
      </header>

      <form
        v-if="showingForm"
        class="mt-5 rounded-xl border border-line bg-surface p-5"
        @submit.prevent="addTemplate"
      >
        <p class="text-[0.88rem] font-semibold text-ink">New template</p>
        <p class="mt-0.5 text-[0.72rem] text-ink3">
          The title is required. Everything else can be filled in later.
        </p>

        <div class="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <div class="lg:col-span-1">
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
          <div>
            <label class="qt-label" for="template-priority">Priority</label>
            <select id="template-priority" v-model.number="priority" class="qt-input">
              <option :value="1">High</option>
              <option :value="2">Medium</option>
              <option :value="3">Low</option>
            </select>
          </div>
          <div>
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
        </div>

        <div class="mt-3">
          <label class="qt-label" for="template-note">Note</label>
          <textarea
            id="template-note"
            v-model="note"
            rows="2"
            class="qt-input resize-none"
            placeholder="What does done look like?"
          />
        </div>

        <div class="mt-4 flex justify-end">
          <button type="submit" class="qt-btn qt-btn-ink h-9 px-4 text-[0.78rem]">
            <QtIcon name="plus" :size="14" />
            Save template
          </button>
        </div>
      </form>

      <div
        v-if="templates.templates.length"
        class="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3"
      >
        <article
          v-for="(template, index) in templates.templates"
          :key="template.id"
          class="group relative flex flex-col rounded-xl border border-line-soft bg-surface px-5 py-4 transition hover:border-lime-deep"
        >
          <div class="flex items-start justify-between gap-2">
            <span
              class="grid h-8 w-8 place-items-center rounded-[9px] bg-lime-wash text-lime-ink"
              aria-hidden="true"
            >
              <QtIcon :name="iconFor(index)" :size="15" />
            </span>
            <button
              type="button"
              class="grid h-7 w-7 place-items-center rounded-lg text-ink4 opacity-0 transition hover:bg-canvas hover:text-danger focus-visible:opacity-100 group-hover:opacity-100"
              :aria-label="`Remove ${template.title}`"
              @click="removeTemplate(template.id, template.title)"
            >
              <QtIcon name="trash" :size="13" />
            </button>
          </div>

          <button
            type="button"
            class="mt-4 min-w-0 text-left"
            :aria-label="`Add a task from ${template.title}`"
            @click="useTemplate(template.id)"
          >
            <h2 class="truncate text-[0.95rem] font-semibold leading-snug text-ink">
              {{ template.title }}
            </h2>
            <p class="mt-1 truncate text-[0.7rem] text-ink3">
              {{ priorityLabel(template.priority) }} ·
              {{ projectName(template.project_id) }} · {{ usageLabel(template) }}
            </p>
            <p
              v-if="template.note"
              class="mt-1.5 line-clamp-1 text-[0.72rem] leading-relaxed text-ink3"
            >
              {{ template.note }}
            </p>
          </button>

          <div class="mt-4 flex items-center justify-between border-t border-line-soft pt-3">
            <span class="font-mono text-[0.56rem] uppercase tracking-[0.06em] text-ink4">
              Creates a copy
            </span>
            <button
              type="button"
              class="inline-flex items-center gap-1 font-mono text-[0.6rem] font-medium text-ink2 transition hover:text-ink"
              @click="useTemplate(template.id)"
            >
              Reuse
              <QtIcon name="arrow-right" :size="11" />
            </button>
          </div>
        </article>
      </div>

      <div
        v-else
        class="mt-5 flex flex-col items-center gap-2 rounded-xl border border-dashed border-line bg-surface/60 px-6 py-14 text-center"
      >
        <span class="grid h-10 w-10 place-items-center rounded-[10px] bg-lime-wash text-lime-ink">
          <QtIcon name="template" :size="18" />
        </span>
        <p class="mt-1 text-[0.9rem] font-semibold text-ink">No templates yet</p>
        <p class="max-w-sm text-[0.76rem] leading-relaxed text-ink3">
          Save a task you repeat and it shows up here, ready to drop into any day.
        </p>
        <button
          type="button"
          class="qt-btn qt-btn-ink mt-2 h-9 px-4 text-[0.78rem]"
          @click="showingForm = true"
        >
          <QtIcon name="plus" :size="14" />
          New template
        </button>
      </div>

      <section
        v-if="recentlyUsed.length"
        class="mt-5 overflow-hidden rounded-xl border border-line-soft bg-surface"
      >
        <div class="flex items-center justify-between gap-3 px-5 py-3.5">
          <p class="text-[0.88rem] font-semibold text-ink">Recently used</p>
          <span class="font-mono text-[0.56rem] uppercase tracking-[0.06em] text-ink4">
            One click each
          </span>
        </div>
        <div class="border-t border-line-soft">
          <div
            v-for="template in recentlyUsed"
            :key="`recent-${template.id}`"
            class="flex items-center gap-3 border-b border-line-soft px-5 py-3 last:border-b-0"
          >
            <span
              class="grid h-8 w-8 flex-none place-items-center rounded-[9px] bg-lime-wash text-lime-ink"
              aria-hidden="true"
            >
              <QtIcon name="clock" :size="14" />
            </span>
            <div class="min-w-0 flex-1">
              <p class="truncate text-[0.84rem] font-semibold text-ink">{{ template.title }}</p>
              <p class="mt-0.5 truncate text-[0.7rem] text-ink3">
                {{ projectName(template.project_id) }} · {{ priorityLabel(template.priority) }} ·
                {{ usageLabel(template) }}
              </p>
            </div>
            <button
              type="button"
              class="flex-none font-mono text-[0.62rem] font-medium text-ink2 transition hover:text-ink"
              @click="useTemplate(template.id)"
            >
              Reuse
            </button>
          </div>
        </div>
      </section>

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
              <div class="flex items-start justify-between gap-3 border-b border-line-soft px-5 pb-3 pt-4">
                <div class="min-w-0">
                  <p class="qt-overline text-lime-ink">Use a template</p>
                  <h2 class="mt-1.5 font-display text-lg font-semibold text-ink">
                    Pick one to add
                  </h2>
                  <p class="mt-0.5 text-[0.74rem] text-ink3">
                    It creates a dated copy — the template stays untouched.
                  </p>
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
                  class="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition hover:bg-canvas"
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
                    <span class="mt-0.5 block truncate text-[0.7rem] text-ink3">
                      {{ priorityLabel(template.priority) }} ·
                      {{ projectName(template.project_id) }} · {{ usageLabel(template) }}
                    </span>
                  </span>
                  <span class="flex-none font-mono text-[0.6rem] font-medium text-ink3">Use</span>
                  <QtIcon name="arrow-right" :size="12" class="flex-none text-ink4" />
                </button>
              </div>

              <div class="border-t border-line-soft px-5 py-3 text-[0.68rem] text-ink4">
                {{ templates.templates.length }} template{{ templates.templates.length === 1 ? '' : 's' }}
                saved
              </div>
            </div>
          </div>
        </Transition>
      </Teleport>
    </div>
  </AppShell>
</template>
