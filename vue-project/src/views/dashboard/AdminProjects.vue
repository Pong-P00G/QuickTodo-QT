<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { errorMessage } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type { AdminProject } from '../../lib/types'

const admin = useAdminStore()
const search = ref('')
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void admin.fetchProjects().catch(() => undefined)
})

watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    void admin.fetchProjects(search.value).catch(() => undefined)
  }, 250)
})

onBeforeUnmount(() => clearTimeout(searchTimer))

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}

async function remove(project: AdminProject): Promise<void> {
  const confirmed = window.confirm(
    `Delete “${project.project_name}” from ${project.email}? Its ${project.task_count} task(s) are kept but lose the project.`,
  )
  if (!confirmed) return
  try {
    await admin.removeProject(project.project_id)
  } catch (cause) {
    admin.projectsError = errorMessage(cause, 'Unable to delete this project')
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · Moderation</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Projects
      </h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingProjects"
      @click="admin.fetchProjects(search)"
    >
      Refresh
    </button>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search projects</span>
      <input
        v-model="search"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search project or owner email"
      />
    </label>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingProjects">Loading projects…</template>
      <template v-else>
        {{ admin.projects.length }} project{{ admin.projects.length === 1 ? '' : 's' }}
      </template>
    </p>
  </div>

  <p v-if="admin.projectsError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.projectsError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[52rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Project</th>
          <th scope="col" class="px-4 py-3 font-medium">Owner</th>
          <th scope="col" class="px-4 py-3 font-medium">Tasks</th>
          <th scope="col" class="px-4 py-3 font-medium">State</th>
          <th scope="col" class="px-4 py-3 font-medium">Updated</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="project in admin.projects"
          :key="project.project_id"
          class="border-b border-line-soft last:border-0"
        >
          <td class="min-w-0 px-4 py-3">
            <div class="flex items-center gap-2">
              <span
                class="h-3 w-3 flex-none rounded-full border border-line"
                :style="{ backgroundColor: project.color }"
                aria-hidden="true"
              />
              <p class="truncate font-medium text-ink">{{ project.project_name }}</p>
            </div>
            <p class="truncate text-[0.72rem] text-ink3">{{ project.description || '—' }}</p>
          </td>
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${project.user_id}`"
              class="block max-w-[14rem] truncate text-ink2 hover:text-ink hover:underline"
            >
              {{ project.email }}
            </RouterLink>
          </td>
          <td class="px-4 py-3 text-ink2 [font-variant-numeric:tabular-nums]">
            {{ project.task_count }}
          </td>
          <td class="px-4 py-3">
            <span
              class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.66rem] font-semibold uppercase tracking-[0.08em]"
              :class="project.archived_at ? 'bg-canvas-deep text-ink2' : 'bg-lime-wash text-lime-ink'"
            >
              {{ project.archived_at ? 'Archived' : 'Active' }}
            </span>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(project.updated_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="remove(project)"
            >
              Delete
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingProjects && !admin.projects.length">
          <td colspan="6" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            No projects match this search.
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
