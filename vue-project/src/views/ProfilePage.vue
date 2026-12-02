<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import ProgressRing from '../components/ProgressRing.vue'
import QtIcon from '../components/QtIcon.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import { useAuthStore } from '../stores/auth'
import { useInsightsStore } from '../stores/insights'
import { useProjectStore } from '../stores/projects'
import { useTagStore } from '../stores/tags'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage, initials, todayKey } from '../lib/format'
import { completedInLastDays, completionRate, completionStreak } from '../lib/stats'

const auth = useAuthStore()
const projects = useProjectStore()
const tags = useTagStore()
const tasks = useTaskStore()
const insights = useInsightsStore()
const ui = useUiStore()
const router = useRouter()

const username = ref(auth.user?.username ?? '')
const savingProfile = ref(false)
const projectName = ref('')
const projectColor = ref('#0E0E10')
const creatingProject = ref(false)
const tagName = ref('')
const creatingTag = ref(false)
const exporting = ref(false)
const confirmDelete = ref(false)
const deletingAccount = ref(false)

const palette = ['#0E0E10', '#B9D62B', '#3F3F46', '#2F5378', '#B3261E', '#6B6B74']

const avatarLabel = computed(() =>
  initials(auth.user?.username || auth.user?.email || 'QuickTodo'),
)

const memberSince = computed(() => {
  const created = auth.user?.created_at
  if (!created) return '—'
  return new Date(created).toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
})

const activeProjects = computed(() => projects.projects.filter((project) => !project.archived_at))

const doneTasks = computed(() => tasks.tasks.filter((task) => task.is_completed))
const openTasks = computed(() => tasks.tasks.filter((task) => !task.is_completed))

const weekDone = computed(() => completedInLastDays(tasks.tasks))
const rate = computed(() => completionRate(tasks.tasks))
const streak = computed(() => completionStreak(tasks.tasks))

const recent = computed(() =>
  [...doneTasks.value]
    .filter((task) => task.completed_at)
    .sort((a, b) => (b.completed_at ?? '').localeCompare(a.completed_at ?? ''))
    .slice(0, 5),
)

const setupSteps = computed(() => [
  { label: 'Pick a display name', done: Boolean(auth.user?.username) },
  { label: 'Create a project', done: projects.projects.length > 0 },
  { label: 'Add a tag', done: tags.tags.length > 0 },
  { label: 'Capture a task', done: tasks.tasks.length > 0 },
  { label: 'Complete something', done: doneTasks.value.length > 0 },
])

const setupDone = computed(() => setupSteps.value.filter((step) => step.done).length)
const setupPercent = computed(() =>
  Math.round((setupDone.value / setupSteps.value.length) * 100),
)

const accountMode = computed(() =>
  auth.demoMode ? 'Demo workspace' : auth.user?.role === 'admin' ? 'Admin account' : 'Member account',
)

watch(
  () => auth.user?.username,
  (value) => {
    username.value = value ?? ''
  },
)

function projectOpenCount(projectId: number): number {
  return tasks.tasks.filter((task) => task.project_id === projectId && !task.is_completed).length
}

function timeAgo(value: string | null): string {
  if (!value) return '—'
  const date = new Date(value)
  const minutes = Math.round((Date.now() - date.getTime()) / 60000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.round(hours / 24)
  if (days === 1) return 'yesterday'
  if (days < 7) return `${days}d ago`
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

async function saveProfile(): Promise<void> {
  const nextName = username.value.trim()
  if (!nextName) {
    ui.notify('Pick a username first', 'info')
    return
  }
  savingProfile.value = true
  try {
    await auth.updateProfile({ username: nextName })
    ui.notify('Profile updated', 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not update your profile'), 'error')
  } finally {
    savingProfile.value = false
  }
}

async function addProject(): Promise<void> {
  const name = projectName.value.trim()
  if (!name) return
  creatingProject.value = true
  try {
    await projects.createProject({ project_name: name, color: projectColor.value })
    projectName.value = ''
    ui.notify('Project added', 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not add the project'), 'error')
  } finally {
    creatingProject.value = false
  }
}

async function archiveProject(projectId: number): Promise<void> {
  try {
    await projects.updateProject(projectId, { archived: true })
    await projects.fetchProjects()
    ui.notify('Project archived', 'info')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not archive the project'), 'error')
  }
}

async function addTag(): Promise<void> {
  const name = tagName.value.trim()
  if (!name) return
  creatingTag.value = true
  try {
    await tags.createTag(name)
    tagName.value = ''
    ui.notify('Tag added', 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not add the tag'), 'error')
  } finally {
    creatingTag.value = false
  }
}

async function removeTag(tagId: number): Promise<void> {
  try {
    await tags.deleteTag(tagId)
    ui.notify('Tag deleted', 'info')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not delete the tag'), 'error')
  }
}

async function exportData(): Promise<void> {
  exporting.value = true
  try {
    const data = await auth.authenticatedRequest<Record<string, unknown>>('/me/export', {
      method: 'POST',
    })
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `quicktodo-export-${todayKey()}.json`
    link.click()
    URL.revokeObjectURL(url)
    ui.notify('Export downloaded', 'success')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not export your data'), 'error')
  } finally {
    exporting.value = false
  }
}

async function signOut(): Promise<void> {
  await auth.logout()
  tasks.clearTasks()
  projects.clearProjects()
  tags.clearTags()
  insights.reset()
  await router.push('/')
}

async function deleteAccount(): Promise<void> {
  if (!confirmDelete.value) {
    confirmDelete.value = true
    window.setTimeout(() => {
      confirmDelete.value = false
    }, 5000)
    return
  }

  deletingAccount.value = true
  try {
    await auth.authenticatedRequest('/me', { method: 'DELETE' })
    await auth.logout()
    tasks.clearTasks()
    projects.clearProjects()
    tags.clearTags()
    insights.reset()
    await router.push('/')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not delete the account'), 'error')
  } finally {
    deletingAccount.value = false
  }
}

onMounted(() => {
  if (!projects.loaded) void projects.fetchProjects().catch(() => undefined)
  if (!tags.loaded) void tags.fetchTags().catch(() => undefined)
  if (!tasks.loaded) void tasks.fetchTasks().catch(() => undefined)
})
</script>

<template>
  <WorkspaceLayout
    overline="Setup & account"
    title="Profile"
    description="Identity, projects, tags, and the handful of settings you touch once and forget."
  >
    <template #actions>
      <button
        type="button"
        class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]"
        :disabled="exporting"
        @click="exportData"
      >
        <QtIcon name="download" :size="14" />
        {{ exporting ? 'Preparing…' : 'Export' }}
      </button>
      <button type="button" class="qt-btn qt-btn-ink h-9 px-4 text-[0.76rem]" @click="signOut">
        <QtIcon name="logout" :size="14" />
        Sign out
      </button>
    </template>

    <section class="qt-card overflow-hidden">
      <div class="flex flex-col gap-4 p-4 sm:flex-row sm:items-start sm:p-5">
        <div class="relative flex-none">
          <img
            v-if="auth.user?.photo_url"
            :src="auth.user.photo_url"
            :alt="auth.displayName"
            class="h-16 w-16 rounded-2xl object-cover sm:h-20 sm:w-20"
            referrerpolicy="no-referrer"
          />
          <div
            v-else
            class="grid h-16 w-16 place-items-center rounded-2xl bg-ink font-display text-xl font-semibold text-white sm:h-20 sm:w-20"
          >
            {{ avatarLabel }}
          </div>
          <span
            v-if="auth.user?.is_verified"
            class="absolute -bottom-1 -right-1 grid h-6 w-6 place-items-center rounded-full border-2 border-surface bg-lime text-ink"
            title="Verified email"
          >
            <QtIcon name="check" :size="11" />
          </span>
        </div>

        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="truncate font-display text-xl font-semibold tracking-[-0.02em] text-ink">
              {{ auth.user?.username || auth.displayName }}
            </h2>
            <span
              class="rounded-full border border-lime-deep bg-lime-wash px-2 py-0.5 font-mono text-[0.56rem] uppercase tracking-[0.06em] text-lime-ink"
            >
              {{ auth.demoMode ? 'Demo' : auth.user?.role === 'admin' ? 'Admin' : 'Member' }}
            </span>
          </div>
          <p class="mt-0.5 truncate text-[0.8rem] text-ink3">{{ auth.user?.email }}</p>
          <p class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[0.7rem] text-ink3">
            <span class="inline-flex items-center gap-1.5">
              <QtIcon name="calendar" :size="12" />
              Joined {{ memberSince }}
            </span>
            <span class="inline-flex items-center gap-1.5">
              <QtIcon name="alert" :size="12" />
              {{ auth.user?.is_verified ? 'Email verified' : 'Email not verified' }}
            </span>
          </p>
        </div>

        <div class="grid flex-none grid-cols-2 gap-2 sm:w-52">
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ openTasks.length }}</p>
            <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">Open</p>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ doneTasks.length }}</p>
            <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">Done</p>
          </div>
        </div>
      </div>

      <form
        class="flex flex-col gap-2 border-t border-line-soft bg-canvas/40 px-4 py-3.5 sm:flex-row sm:items-end sm:px-5"
        @submit.prevent="saveProfile"
      >
        <div class="min-w-0 flex-1">
          <label for="profile-username" class="qt-label">Display name</label>
          <input
            id="profile-username"
            v-model="username"
            type="text"
            maxlength="60"
            class="qt-input h-10"
            placeholder="Your name"
          />
        </div>
        <button
          type="submit"
          class="qt-btn qt-btn-ink h-10 px-5 text-[0.78rem]"
          :disabled="savingProfile"
        >
          {{ savingProfile ? 'Saving…' : 'Save changes' }}
        </button>
      </form>
    </section>

    <div class="mt-3 grid gap-3 lg:grid-cols-2">
      <section class="qt-card flex flex-col p-4 sm:p-5">
        <div class="flex items-start justify-between gap-3">
          <div>
            <p class="qt-overline">Projects</p>
            <p class="mt-1 font-display text-base font-semibold text-ink">
              {{ activeProjects.length }} active
            </p>
          </div>
          <router-link
            to="/projects"
            class="inline-flex items-center gap-1 text-[0.72rem] font-semibold text-ink3 transition hover:text-ink"
          >
            Manage
            <QtIcon name="arrow-right" :size="12" />
          </router-link>
        </div>

        <ul v-if="activeProjects.length" class="mt-2 divide-y divide-line-soft">
          <li
            v-for="project in activeProjects"
            :key="project.project_id"
            class="group flex items-center gap-2.5 py-2.5"
          >
            <span
              class="h-2.5 w-2.5 flex-none rounded-full"
              :style="{ backgroundColor: project.color }"
              aria-hidden="true"
            />
            <div class="min-w-0 flex-1">
              <p class="truncate text-[0.84rem] font-medium text-ink2">
                {{ project.project_name }}
              </p>
              <p class="font-mono text-[0.58rem] text-ink4">
                {{ projectOpenCount(project.project_id) }} open
              </p>
            </div>
            <button
              type="button"
              class="rounded-md p-1 text-ink4 opacity-0 transition hover:text-danger group-hover:opacity-100 focus-visible:opacity-100"
              :aria-label="`Archive ${project.project_name}`"
              @click="archiveProject(project.project_id)"
            >
              <QtIcon name="archive" :size="14" />
            </button>
          </li>
        </ul>
        <p v-else class="mt-2 text-[0.78rem] text-ink3">
          No projects yet. A project is just a group with a name and a colour.
        </p>

        <form class="mt-auto pt-3" @submit.prevent="addProject">
          <label for="project-name" class="qt-label">New project</label>
          <div class="flex items-center gap-2">
            <input
              id="project-name"
              v-model="projectName"
              type="text"
              maxlength="255"
              class="qt-input h-10 flex-1"
              placeholder="Workload"
            />
            <div class="flex flex-none items-center gap-1">
              <button
                v-for="color in palette"
                :key="color"
                type="button"
                class="h-5 w-5 rounded-full border transition"
                :class="projectColor === color ? 'border-ink ring-2 ring-lime' : 'border-transparent'"
                :style="{ backgroundColor: color }"
                :aria-label="`Use colour ${color}`"
                :aria-pressed="projectColor === color"
                @click="projectColor = color"
              />
            </div>
            <button
              type="submit"
              class="grid h-10 w-10 flex-none place-items-center rounded-xl bg-ink text-white transition hover:bg-ink2 disabled:opacity-40"
              :disabled="!projectName.trim() || creatingProject"
              aria-label="Add project"
            >
              <QtIcon name="plus" :size="16" />
            </button>
          </div>
        </form>
      </section>

      <section class="qt-card flex flex-col p-4 sm:p-5">
        <div class="flex items-start justify-between gap-3">
          <div>
            <p class="qt-overline">Tags</p>
            <p class="mt-1 font-display text-base font-semibold text-ink">
              {{ tags.tags.length }} saved
            </p>
          </div>
          <QtIcon name="tag" :size="16" class="mt-0.5 text-ink4" />
        </div>

        <div v-if="tags.tags.length" class="mt-3 flex flex-wrap gap-1.5">
          <span
            v-for="tag in tags.tags"
            :key="tag.tag_id"
            class="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface px-2.5 py-1 text-[0.72rem] font-medium text-ink2"
          >
            {{ tag.tag_name }}
            <span class="font-mono text-[0.56rem] text-ink4">{{ tag.task_count ?? 0 }}</span>
            <button
              type="button"
              class="rounded-full p-0.5 text-ink4 transition hover:text-danger"
              :aria-label="`Delete ${tag.tag_name}`"
              @click="removeTag(tag.tag_id)"
            >
              <QtIcon name="x" :size="10" />
            </button>
          </span>
        </div>
        <p v-else class="mt-2 text-[0.78rem] leading-relaxed text-ink3">
          No tags yet. Use them to mark a kind of work — deep work, errands, waiting — not a
          project.
        </p>

        <form class="mt-auto flex items-center gap-2 pt-3" @submit.prevent="addTag">
          <input
            v-model="tagName"
            type="text"
            maxlength="255"
            class="qt-input h-10 flex-1"
            placeholder="Deep work"
            aria-label="New tag name"
          />
          <button
            type="submit"
            class="grid h-10 w-10 flex-none place-items-center rounded-xl bg-ink text-white transition hover:bg-ink2 disabled:opacity-40"
            :disabled="!tagName.trim() || creatingTag"
            aria-label="Add tag"
          >
            <QtIcon name="plus" :size="16" />
          </button>
        </form>
      </section>
    </div>

    <section class="qt-card mt-3 p-4 sm:p-5">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p class="qt-overline">Account &amp; data</p>
          <p class="mt-1 font-display text-base font-semibold text-ink">Everything is yours.</p>
          <p class="mt-1 max-w-lg text-[0.76rem] leading-relaxed text-ink3">
            Export tasks, projects, tags, subtasks and notifications as one JSON document. Signing
            out clears this device; your data stays in the account.
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]"
            :disabled="exporting"
            @click="exportData"
          >
            <QtIcon name="download" :size="14" />
            {{ exporting ? 'Preparing…' : 'Export JSON' }}
          </button>
          <button type="button" class="qt-btn qt-btn-ghost h-9 px-4 text-[0.76rem]" @click="signOut">
            <QtIcon name="logout" :size="14" />
            Sign out
          </button>
        </div>
      </div>
      <div class="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1.5 border-t border-line-soft pt-3 text-[0.72rem] text-ink3">
        <span class="inline-flex items-center gap-1.5">
          <span class="h-1.5 w-1.5 rounded-full bg-lime-deep" />
          {{ auth.demoMode ? 'Demo data lives in this browser' : 'Synced with the QuickTodo API' }}
        </span>
        <span>{{ accountMode }}</span>
        <span class="font-mono text-[0.62rem] text-ink4">ID {{ auth.user?.user_id ?? '—' }}</span>
      </div>
    </section>

    <section class="mt-3 rounded-2xl border border-danger/20 bg-danger-wash p-4 sm:p-5">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-danger">Danger zone</p>
          <p class="mt-1 max-w-md text-[0.76rem] leading-relaxed text-ink2">
            Deleting the account revokes every refresh token and removes the user row. This is not
            reversible.
          </p>
        </div>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-[0.76rem] font-semibold transition"
          :class="
            confirmDelete ? 'bg-danger text-white' : 'bg-white text-danger hover:bg-danger hover:text-white'
          "
          :disabled="deletingAccount"
          @click="deleteAccount"
        >
          <QtIcon name="trash" :size="13" />
          {{ confirmDelete ? 'Click again to delete' : 'Delete account' }}
        </button>
      </div>
    </section>

    <template #rail>
      <div class="qt-card p-5">
        <div class="flex items-start justify-between gap-3">
          <div>
            <p class="qt-overline">This week</p>
            <p class="mt-1 font-display text-lg font-semibold text-ink">
              {{ weekDone }} completed
            </p>
            <p class="mt-0.5 text-[0.72rem] text-ink3">{{ streak }} day streak</p>
          </div>
          <ProgressRing :value="rate / 100" :size="50" :stroke="5" />
        </div>
        <div class="mt-3 grid grid-cols-2 gap-2">
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ openTasks.length }}</p>
            <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">Open</p>
          </div>
          <div class="rounded-xl bg-canvas p-2.5">
            <p class="font-display text-lg font-semibold text-ink">{{ rate }}%</p>
            <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink3">All time</p>
          </div>
        </div>
      </div>

      <div class="qt-card p-5">
        <div class="flex items-center justify-between gap-2">
          <p class="qt-overline">Setup</p>
          <span class="font-mono text-[0.58rem] text-ink3">{{ setupDone }}/{{ setupSteps.length }}</span>
        </div>
        <div class="mt-2 h-1.5 overflow-hidden rounded-full bg-canvas-deep">
          <div
            class="h-full rounded-full bg-lime-deep transition-all"
            :style="{ width: `${setupPercent}%` }"
          />
        </div>
        <ul class="mt-3 space-y-1.5">
          <li
            v-for="step in setupSteps"
            :key="step.label"
            class="flex items-center gap-2 text-[0.76rem]"
            :class="step.done ? 'text-ink3' : 'text-ink2'"
          >
            <span
              class="grid h-4 w-4 flex-none place-items-center rounded-full border"
              :class="step.done ? 'border-lime-deep bg-lime text-ink' : 'border-line text-transparent'"
            >
              <QtIcon name="check" :size="9" />
            </span>
            <span :class="step.done ? 'line-through decoration-ink4/60' : 'font-medium'">
              {{ step.label }}
            </span>
          </li>
        </ul>
      </div>

      <div class="qt-card p-5">
        <div class="flex items-center justify-between">
          <p class="qt-overline">Recent activity</p>
          <QtIcon name="clock" :size="13" class="text-ink4" />
        </div>
        <ul v-if="recent.length" class="mt-1 divide-y divide-line-soft">
          <li v-for="task in recent" :key="task.todo_id" class="flex items-start gap-2 py-2">
            <span class="mt-1.5 h-1.5 w-1.5 flex-none rounded-full bg-lime-deep" />
            <div class="min-w-0 flex-1">
              <p class="truncate text-[0.76rem] font-medium text-ink2">{{ task.title }}</p>
              <p class="font-mono text-[0.56rem] text-ink4">{{ timeAgo(task.completed_at) }}</p>
            </div>
          </li>
        </ul>
        <p v-else class="mt-1.5 text-[0.76rem] leading-relaxed text-ink3">
          Nothing completed yet. Finish one small thing and it lands here.
        </p>
      </div>

      <div class="rounded-2xl bg-ink p-5 text-white">
        <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-lime">Set up once</p>
        <p class="mt-1.5 font-display text-base font-semibold">Then forget the settings.</p>
        <p class="mt-1 text-[0.73rem] leading-relaxed text-white/60">
          A good workspace disappears. The fewer knobs you turn, the more time you spend on the
          list.
        </p>
      </div>
    </template>
  </WorkspaceLayout>
</template>
