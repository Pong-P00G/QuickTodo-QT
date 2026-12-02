<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import QtIcon from '../components/QtIcon.vue'
import TaskRow from '../components/TaskRow.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage } from '../lib/format'
import type { Project, Todo } from '../lib/types'

const route = useRoute()
const projects = useProjectStore()
const tasks = useTaskStore()
const ui = useUiStore()

const palette = ['#0e0e10', '#b9d62b', '#2e6f63', '#6d5a9c', '#c4694b', '#4f9bb5']

const creating = ref(false)
const draftName = ref('')
const draftColor = ref(palette[1] ?? '#b9d62b')
const saving = ref(false)
const isCustomColor = computed(() => !palette.includes(draftColor.value))

const selectedId = computed(() => {
  const value = Number(route.query.project)
  return Number.isFinite(value) && value > 0 ? value : null
})

const visibleProjects = computed(() =>
  [...projects.projects]
    .filter((project) => !project.archived_at)
    .filter((project) => (selectedId.value ? project.project_id === selectedId.value : true))
    .sort((a, b) => a.position - b.position),
)

function tasksOf(projectId: number): Todo[] {
  return tasks.tasks
    .filter((task) => task.project_id === projectId)
    .sort((a, b) => {
      if (a.is_completed !== b.is_completed) return a.is_completed ? 1 : -1
      return (a.due_date ?? '').localeCompare(b.due_date ?? '')
    })
}

function doneCount(projectId: number): number {
  return tasks.tasks.filter((task) => task.project_id === projectId && task.is_completed).length
}

function progress(project: Project): number {
  const all = tasksOf(project.project_id)
  if (!all.length) return 0
  return Math.round((doneCount(project.project_id) / all.length) * 100)
}

async function createProject(): Promise<void> {
  const name = draftName.value.trim()
  if (!name) {
    ui.notify('Give the project a name', 'error')
    return
  }
  saving.value = true
  try {
    await projects.createProject({ project_name: name, color: draftColor.value })
    draftName.value = ''
    creating.value = false
    ui.notify('Project created')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not create the project'), 'error')
  } finally {
    saving.value = false
  }
}

async function toggleTask(todoId: number): Promise<void> {
  try {
    await tasks.toggleTask(todoId)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update the task'), 'error')
  }
}

onMounted(async () => {
  try {
    await Promise.all([
      projects.loaded ? Promise.resolve() : projects.fetchProjects(),
      tasks.loaded ? Promise.resolve() : tasks.fetchTasks(),
    ])
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Unable to load projects'), 'error')
  }
})
</script>

<template>
  <WorkspaceLayout
    overline="Grouped work"
    title="Projects"
    :description="
      selectedId
        ? 'Showing one project and its tasks.'
        : 'Every project, its workload, and the next few tasks inside it.'
    "
  >
    <template #actions>
      <router-link
        v-if="selectedId"
        to="/projects"
        class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]"
      >
        All projects
      </router-link>
      <button
        type="button"
        class="qt-btn qt-btn-ink h-9 px-4 text-[0.76rem]"
        @click="creating = !creating"
      >
        <QtIcon :name="creating ? 'x' : 'plus'" :size="14" />
        {{ creating ? 'Cancel' : 'New project' }}
      </button>
    </template>

    <form v-if="creating" class="qt-card mb-3 p-4 sm:p-5" @submit.prevent="createProject">
      <p class="qt-overline">New project</p>
      <div class="mt-3 flex flex-col gap-3 sm:flex-row sm:items-end">
        <div class="min-w-0 flex-1">
          <label class="qt-label" for="project-name">Name</label>
          <input
            id="project-name"
            v-model="draftName"
            type="text"
            class="qt-input"
            placeholder="Studio"
            autofocus
          />
        </div>
        <div>
          <p class="qt-label">Colour</p>
          <div class="flex flex-wrap items-center gap-1.5">
            <button
              v-for="color in palette"
              :key="color"
              type="button"
              class="grid h-8 w-8 place-items-center rounded-full border-2 transition"
              :class="draftColor === color ? 'border-ink' : 'border-transparent'"
              :style="{ backgroundColor: color }"
              :aria-label="`Use colour ${color}`"
              :aria-pressed="draftColor === color"
              @click="draftColor = color"
            >
              <QtIcon
                v-if="draftColor === color"
                name="check"
                :size="12"
                class="text-white mix-blend-difference"
              />
            </button>

            <label
              class="relative inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-full border-2 bg-surface pl-1 pr-2.5 transition focus-within:border-ink focus-within:ring-2 focus-within:ring-lime-deep/40"
              :class="
                isCustomColor
                  ? 'border-ink bg-canvas'
                  : 'border-line hover:border-ink4'
              "
              title="Choose a custom colour"
            >
              <span
                class="relative grid h-5 w-5 flex-none place-items-center overflow-hidden rounded-full border border-ink/20"
                :style="{ backgroundColor: draftColor }"
              >
                <input
                  v-model="draftColor"
                  type="color"
                  class="absolute inset-0 h-full w-full cursor-pointer opacity-0"
                  aria-label="Choose a custom project colour"
                />
              </span>
              <span class="text-[0.66rem] font-semibold text-ink2">Custom</span>
            </label>
          </div>
          <p class="mt-1 font-mono text-[0.58rem] uppercase tracking-[0.08em] text-ink3">
            {{ draftColor.toUpperCase() }}
          </p>
        </div>
        <button type="submit" class="qt-btn qt-btn-lime h-10 px-4 text-[0.8rem]" :disabled="saving">
          Create
        </button>
      </div>
    </form>

    <div v-if="visibleProjects.length" class="grid gap-3 lg:grid-cols-2">
      <article v-for="project in visibleProjects" :key="project.project_id" class="qt-card p-4 sm:p-5">
        <div class="flex items-start gap-2.5">
          <span
            class="mt-1.5 h-2.5 w-2.5 flex-none rounded-full"
            :style="{ backgroundColor: project.color }"
            aria-hidden="true"
          />
          <div class="min-w-0 flex-1">
            <h2 class="truncate font-display text-base font-semibold text-ink">
              {{ project.project_name }}
            </h2>
            <p class="mt-0.5 text-[0.7rem] text-ink3">
              {{ tasksOf(project.project_id).length }} tasks ·
              {{ doneCount(project.project_id) }} done
            </p>
          </div>
          <span class="font-display text-lg font-semibold text-ink">{{ progress(project) }}%</span>
        </div>

        <div class="mt-3 h-1.5 overflow-hidden rounded-full bg-canvas-deep">
          <div
            class="h-full rounded-full transition-all"
            :style="{ width: `${progress(project)}%`, backgroundColor: project.color }"
          />
        </div>

        <div v-if="tasksOf(project.project_id).length" class="mt-2 divide-y divide-line-soft">
          <TaskRow
            v-for="task in tasksOf(project.project_id).slice(0, 3)"
            :key="task.todo_id"
            :task="task"
            @toggle="toggleTask"
            @open="ui.openDetail"
          />
        </div>
        <p v-else class="mt-3 rounded-xl border border-dashed border-line px-3 py-5 text-center text-[0.74rem] text-ink3">
          No tasks yet.
        </p>

        <button
          type="button"
          class="mt-2 inline-flex items-center gap-1 text-[0.72rem] font-semibold text-ink underline decoration-lime-deep decoration-2 underline-offset-4"
          @click="ui.openCreate()"
        >
          Add a task
          <QtIcon name="arrow-right" :size="12" />
        </button>
      </article>
    </div>

    <p
      v-else
      class="rounded-2xl border border-dashed border-line bg-white/60 px-6 py-12 text-center text-[0.82rem] text-ink3"
    >
      No projects yet. Create one and tasks stop living in the Inbox.
    </p>

    <template #rail>
      <div class="qt-card p-5">
        <p class="qt-overline">Portfolio</p>
        <div class="mt-3 grid grid-cols-2 gap-2">
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ projects.projects.length }}</p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Projects</p>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">
              {{ tasks.tasks.filter((task) => !task.is_completed).length }}
            </p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Open</p>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">
              {{ tasks.tasks.filter((task) => task.project_id === null && !task.is_completed).length }}
            </p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Inbox</p>
          </div>
          <div class="rounded-xl bg-lime-wash p-2.5">
            <p class="font-display text-lg font-semibold text-lime-ink">
              {{ tasks.tasks.filter((task) => task.is_completed).length }}
            </p>
            <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-lime-ink">Done</p>
          </div>
        </div>
      </div>

      <div class="qt-card p-5">
        <p class="qt-overline">Rule of thumb</p>
        <p class="mt-1 font-display text-base font-semibold text-ink">Three projects, maximum.</p>
        <p class="mt-1 text-[0.74rem] leading-relaxed text-ink3">
          More than that and the list stops being a plan. Archive what you are not doing this month.
        </p>
      </div>

      <div class="rounded-2xl bg-ink p-5 text-white">
        <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-lime">A project is a promise</p>
        <p class="mt-1.5 font-display text-base font-semibold">Keep it to outcomes.</p>
        <p class="mt-1 text-[0.73rem] leading-relaxed text-white/60">
          If it has no finish line, it is a folder — not a project.
        </p>
      </div>
    </template>
  </WorkspaceLayout>
</template>
