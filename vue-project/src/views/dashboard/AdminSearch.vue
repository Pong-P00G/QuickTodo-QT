<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAdminStore } from '../../stores/admin'

const admin = useAdminStore()
const route = useRoute()

const query = ref(typeof route.query.q === 'string' ? route.query.q : '')
let searchTimer: ReturnType<typeof setTimeout> | undefined

watch(
  () => route.query.q,
  (value) => {
    const next = typeof value === 'string' ? value : ''
    if (next !== query.value) query.value = next
  },
)

const trimmed = computed(() => query.value.trim())
const hasQuery = computed(() => trimmed.value !== '')
const isBusy = computed(
  () =>
    admin.isLoading ||
    admin.isLoadingProjects ||
    admin.isLoadingTags ||
    admin.isLoadingReminders ||
    admin.isLoadingTasks,
)

const anyError = computed(
  () =>
    admin.error ??
    admin.projectsError ??
    admin.tagsError ??
    admin.remindersError ??
    admin.tasksError ??
    null,
)

const totalResults = computed(
  () =>
    admin.users.length +
    admin.tasks.length +
    admin.projects.length +
    admin.tags.length +
    admin.reminders.length,
)

async function runSearch(): Promise<void> {
  const q = trimmed.value
  if (!q) return
  admin.filters.query = q
  admin.taskFilters.query = q
  await Promise.allSettled([
    admin.fetchUsers({ useFilters: true }),
    admin.fetchProjects(q),
    admin.fetchTags(q),
    admin.fetchReminders(q),
    admin.fetchTasks(),
  ])
}

watch(query, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => void runSearch(), 250)
})

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}

onMounted(() => {
  if (trimmed.value) void runSearch()
})

onBeforeUnmount(() => clearTimeout(searchTimer))
</script>

<template>
  <header>
    <p class="qt-overline">Admin</p>
    <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
      Search
    </h1>
    <p class="mt-1 max-w-xl text-[0.85rem] text-ink3">
      Search users, tasks, projects, tags, and reminders in one place.
    </p>
  </header>

  <form class="mt-5 max-w-xl" role="search" @submit.prevent="runSearch">
    <label class="sr-only" for="admin-search-input">Search admin</label>
    <input
      id="admin-search-input"
      v-model="query"
      type="search"
      class="qt-input !h-10"
      placeholder="Search users, tasks, projects…"
      autocomplete="off"
    />
  </form>

  <p v-if="anyError && hasQuery" class="mt-4 text-[0.85rem] text-danger" role="alert">
    {{ anyError }}
  </p>
  <p v-if="isBusy && hasQuery" class="mt-4 text-[0.85rem] text-ink3" role="status">Searching…</p>

  <div v-if="!hasQuery" class="qt-card mt-6 p-5">
    <p class="text-[0.88rem] font-semibold text-ink">Start with a name, email, or keyword</p>
    <p class="mt-1 text-[0.82rem] text-ink3">
      Results appear here grouped by area. Tip: press
      <kbd class="rounded border border-line bg-canvas px-1.5 py-px font-mono text-[0.65rem]">⌘K</kbd>
      or <kbd class="rounded border border-line bg-canvas px-1.5 py-px font-mono text-[0.65rem]">/</kbd>
      anywhere in admin to jump to search.
    </p>
  </div>

  <template v-else>
    <p class="mt-5 text-[0.82rem] text-ink3" aria-live="polite">
      {{ isBusy ? 'Searching…' : `${totalResults} result${totalResults === 1 ? '' : 's'} for “${trimmed}”` }}
    </p>

    <div v-if="!isBusy && totalResults === 0" class="qt-card mt-3 p-5">
      <p class="text-[0.88rem] text-ink3">No results for “{{ trimmed }}”. Try an email or a shorter keyword.</p>
    </div>

    <section v-if="admin.users.length" class="mt-6" aria-labelledby="admin-search-users">
      <h2 id="admin-search-users" class="qt-overline">Users</h2>
      <div class="qt-card admin-scroll mt-2">
        <table class="w-full min-w-[34rem] border-collapse text-left text-[0.85rem]">
          <tbody>
            <tr v-for="user in admin.users" :key="user.user_id" class="border-b border-line-soft last:border-0">
              <td class="px-4 py-3">
                <RouterLink :to="`/admin/users/${user.user_id}`" class="font-medium text-ink hover:underline">
                  {{ user.username || user.email }}
                </RouterLink>
                <p class="text-[0.75rem] text-ink3">{{ user.email }}</p>
              </td>
              <td class="px-4 py-3 text-ink2">{{ user.role }}</td>
              <td class="px-4 py-3" :class="user.is_active ? 'text-ink2' : 'text-danger'">
                {{ user.is_active ? 'Active' : 'Disabled' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="admin.tasks.length" class="mt-6" aria-labelledby="admin-search-tasks">
      <h2 id="admin-search-tasks" class="qt-overline">Tasks</h2>
      <div class="qt-card admin-scroll mt-2">
        <table class="w-full min-w-[34rem] border-collapse text-left text-[0.85rem]">
          <tbody>
            <tr v-for="task in admin.tasks" :key="task.todo_id" class="border-b border-line-soft last:border-0">
              <td class="px-4 py-3">
                <p class="font-medium text-ink">{{ task.title }}</p>
                <p class="text-[0.75rem] text-ink3">{{ task.email }}</p>
              </td>
              <td class="px-4 py-3 text-ink2">
                {{ task.is_completed ? 'Completed' : task.due_date ? `Due ${formatDate(task.due_date)}` : 'Open' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="admin.projects.length" class="mt-6" aria-labelledby="admin-search-projects">
      <h2 id="admin-search-projects" class="qt-overline">Projects</h2>
      <div class="qt-card admin-scroll mt-2">
        <table class="w-full min-w-[34rem] border-collapse text-left text-[0.85rem]">
          <tbody>
            <tr v-for="project in admin.projects" :key="project.project_id" class="border-b border-line-soft last:border-0">
              <td class="px-4 py-3">
                <span class="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle" :style="{ backgroundColor: project.color || 'transparent' }" />
                <span class="font-medium text-ink">{{ project.project_name }}</span>
                <p class="text-[0.75rem] text-ink3">{{ project.email }}</p>
              </td>
              <td class="px-4 py-3 text-ink2">{{ project.archived_at ? 'Archived' : 'Active' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="admin.tags.length" class="mt-6" aria-labelledby="admin-search-tags">
      <h2 id="admin-search-tags" class="qt-overline">Tags</h2>
      <div class="qt-card admin-scroll mt-2">
        <table class="w-full min-w-[34rem] border-collapse text-left text-[0.85rem]">
          <tbody>
            <tr v-for="tag in admin.tags" :key="tag.tag_id" class="border-b border-line-soft last:border-0">
              <td class="px-4 py-3">
                <p class="font-medium text-ink">{{ tag.tag_name }}</p>
                <p class="text-[0.75rem] text-ink3">{{ tag.email }}</p>
              </td>
              <td class="px-4 py-3 text-ink2">{{ tag.task_count }} task{{ tag.task_count === 1 ? '' : 's' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="admin.reminders.length" class="mt-6" aria-labelledby="admin-search-reminders">
      <h2 id="admin-search-reminders" class="qt-overline">Reminders</h2>
      <div class="qt-card admin-scroll mt-2">
        <table class="w-full min-w-[34rem] border-collapse text-left text-[0.85rem]">
          <tbody>
            <tr v-for="reminder in admin.reminders" :key="reminder.reminder_id" class="border-b border-line-soft last:border-0">
              <td class="px-4 py-3">
                <p class="font-medium text-ink">{{ reminder.title }}</p>
                <p class="text-[0.75rem] text-ink3">{{ reminder.email }}</p>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-ink2">{{ formatDate(reminder.remind_at) }}</td>
              <td class="px-4 py-3" :class="reminder.is_active ? 'text-ink2' : 'text-ink3'">
                {{ reminder.is_active ? 'Active' : 'Inactive' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </template>
</template>
