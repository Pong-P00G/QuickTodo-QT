<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '../components/AppShell.vue'
import QtIcon from '../components/QtIcon.vue'
import { useAuthStore } from '../stores/auth'
import { useInsightsStore } from '../stores/insights'
import { useProjectStore } from '../stores/projects'
import { useTagStore } from '../stores/tags'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage, initials, todayKey } from '../lib/format'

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

watch(
  () => auth.user?.username,
  (value) => {
    username.value = value ?? ''
  },
)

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
})
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-[1080px] px-4 pb-6 pt-6 sm:px-6 lg:px-9 lg:py-9">
      <header>
        <p class="qt-overline">Setup &amp; account</p>
        <h1 class="mt-1.5 font-display text-[clamp(1.6rem,3.4vw,2rem)] font-semibold tracking-[-0.03em] text-ink">
          Profile
        </h1>
        <p class="mt-1 text-[0.82rem] text-ink3">
          Identity, projects, tags — the parts of the system you set up once.
        </p>
      </header>

      <div class="mt-6 grid gap-3 lg:grid-cols-2">
        <div class="space-y-3">
          <section class="qt-card p-5">
            <div class="flex items-center gap-3">
              <img
                v-if="auth.user?.photo_url"
                :src="auth.user.photo_url"
                :alt="auth.displayName"
                class="h-12 w-12 flex-none rounded-2xl object-cover"
                referrerpolicy="no-referrer"
              />
              <div
                v-else
                class="grid h-12 w-12 flex-none place-items-center rounded-2xl bg-ink font-display text-sm font-semibold text-white"
              >
                {{ avatarLabel }}
              </div>
              <div class="min-w-0 flex-1">
                <p class="truncate font-display text-lg font-semibold text-ink">
                  {{ auth.user?.username || auth.displayName }}
                </p>
                <p class="truncate text-[0.76rem] text-ink3">{{ auth.user?.email }}</p>
              </div>
              <span
                class="flex-none rounded-full border border-lime-deep bg-lime-wash px-2 py-0.5 font-mono text-[0.56rem] uppercase tracking-[0.06em] text-lime-ink"
              >
                {{ auth.demoMode ? 'Demo' : auth.user?.role === 'admin' ? 'Admin' : 'Member' }}
              </span>
            </div>

            <dl class="mt-4 grid grid-cols-2 gap-2 border-t border-line-soft pt-3">
              <div>
                <dt class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink4">Member since</dt>
                <dd class="text-[0.78rem] font-medium text-ink2">{{ memberSince }}</dd>
              </div>
              <div>
                <dt class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink4">Verified</dt>
                <dd class="text-[0.78rem] font-medium text-ink2">
                  {{ auth.user?.is_verified ? 'Email verified' : 'Not verified' }}
                </dd>
              </div>
            </dl>

            <form class="mt-4 flex items-end gap-2" @submit.prevent="saveProfile">
              <div class="min-w-0 flex-1">
                <label for="profile-username" class="qt-label">Display name</label>
                <input
                  id="profile-username"
                  v-model="username"
                  type="text"
                  maxlength="60"
                  class="qt-input"
                  placeholder="Your name"
                />
              </div>
              <button
                type="submit"
                class="qt-btn qt-btn-ink h-10 px-4 text-[0.78rem]"
                :disabled="savingProfile"
              >
                {{ savingProfile ? 'Saving…' : 'Save' }}
              </button>
            </form>
          </section>

          <section class="qt-card p-5">
            <div class="flex items-center justify-between">
              <div>
                <p class="qt-overline">Projects</p>
                <p class="mt-1 font-display text-base font-semibold text-ink">
                  {{ activeProjects.length }} active
                </p>
              </div>
              <QtIcon name="archive" :size="16" class="text-ink4" />
            </div>

            <ul v-if="activeProjects.length" class="mt-2 divide-y divide-line-soft">
              <li
                v-for="project in activeProjects"
                :key="project.project_id"
                class="group flex items-center gap-2.5 py-2.5"
              >
                <span
                  class="h-2.5 w-2.5 flex-none rounded-[3px]"
                  :style="{ backgroundColor: project.color }"
                />
                <div class="min-w-0 flex-1">
                  <p class="truncate text-[0.82rem] font-medium text-ink2">
                    {{ project.project_name }}
                  </p>
                  <p class="font-mono text-[0.58rem] text-ink4">
                    {{ project.open_count ?? 0 }} open
                  </p>
                </div>
                <button
                  type="button"
                  class="rounded-md p-1 text-ink4 opacity-0 transition hover:text-danger group-hover:opacity-100 focus:opacity-100"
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

            <form class="mt-3 flex items-end gap-2" @submit.prevent="addProject">
              <div class="min-w-0 flex-1">
                <label for="project-name" class="qt-label">New project</label>
                <input
                  id="project-name"
                  v-model="projectName"
                  type="text"
                  maxlength="255"
                  class="qt-input h-10"
                  placeholder="Workload"
                />
              </div>
              <div class="flex flex-none items-center gap-1 pb-1">
                <button
                  v-for="color in palette"
                  :key="color"
                  type="button"
                  class="h-5 w-5 rounded-[5px] border transition"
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
            </form>
          </section>
        </div>

        <div class="space-y-3">
          <section class="qt-card p-5">
            <div class="flex items-center justify-between">
              <div>
                <p class="qt-overline">Tags</p>
                <p class="mt-1 font-display text-base font-semibold text-ink">
                  {{ tags.tags.length }} saved
                </p>
              </div>
              <QtIcon name="tag" :size="16" class="text-ink4" />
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
            <p v-else class="mt-2 text-[0.78rem] text-ink3">
              No tags yet. Use them to mark a kind of work, not a project.
            </p>

            <form class="mt-3 flex items-center gap-2" @submit.prevent="addTag">
              <input
                v-model="tagName"
                type="text"
                maxlength="255"
                class="qt-input h-10"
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

          <section class="qt-card p-5">
            <p class="qt-overline">Your data</p>
            <p class="mt-1 text-[0.78rem] leading-relaxed text-ink3">
              Everything the account owns — tasks, projects, tags, subtasks and notifications —
              in one JSON document.
            </p>
            <div class="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                class="qt-btn qt-btn-outline h-10 px-4 text-[0.78rem]"
                :disabled="exporting"
                @click="exportData"
              >
                <QtIcon name="download" :size="14" />
                {{ exporting ? 'Preparing…' : 'Export JSON' }}
              </button>
              <button
                type="button"
                class="qt-btn qt-btn-ghost h-10 px-4 text-[0.78rem]"
                @click="signOut"
              >
                <QtIcon name="logout" :size="14" />
                Sign out
              </button>
            </div>
          </section>

          <section class="rounded-2xl border border-danger/20 bg-danger-wash p-5">
            <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-danger">Danger zone</p>
            <p class="mt-1 text-[0.78rem] leading-relaxed text-ink2">
              Deleting the account revokes every refresh token and removes the user row. This
              is not reversible.
            </p>
            <button
              type="button"
              class="mt-3 inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[0.76rem] font-semibold transition"
              :class="
                confirmDelete
                  ? 'bg-danger text-white'
                  : 'bg-white text-danger hover:bg-danger hover:text-white'
              "
              :disabled="deletingAccount"
              @click="deleteAccount"
            >
              <QtIcon name="trash" :size="13" />
              {{ confirmDelete ? 'Click again to delete' : 'Delete account' }}
            </button>
          </section>

          <p class="px-1 font-mono text-[0.58rem] uppercase tracking-[0.08em] text-ink4">
            {{ auth.demoMode ? 'Demo data is stored in this browser only' : 'Synced with the QuickTodo API' }}
          </p>
        </div>
      </div>
    </div>
  </AppShell>
</template>
