<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useAdminStore } from '../../stores/admin'

const admin = useAdminStore()

onMounted(() => {
  if (!admin.stats) void admin.fetchStats().catch(() => undefined)
  if (!admin.loaded) void admin.fetchUsers({ useFilters: false }).catch(() => undefined)
})

const stats = computed(() => admin.stats)

const userCards = computed(() => [
  { key: 'total', label: 'Total users', value: stats.value?.total_users ?? 0, note: 'all accounts' },
  { key: 'active', label: 'Active', value: stats.value?.active_users ?? 0, note: 'can sign in' },
  { key: 'admins', label: 'Admins', value: stats.value?.admin_users ?? 0, note: 'dashboard access' },
  { key: 'new', label: 'New this week', value: stats.value?.new_users_7d ?? 0, note: 'last 7 days' },
])

const completionRate = computed(() => {
  const value = stats.value
  if (!value || !value.total_todos) return 0
  return Math.round((value.completed_todos / value.total_todos) * 100)
})

const fleetCards = computed(() => [
  {
    key: 'todos',
    label: 'Tasks',
    value: stats.value?.total_todos ?? 0,
    note: `${stats.value?.completed_todos ?? 0} completed · ${completionRate.value}%`,
  },
  {
    key: 'overdue',
    label: 'Overdue tasks',
    value: stats.value?.overdue_todos ?? 0,
    note: 'past due and open',
    alert: (stats.value?.overdue_todos ?? 0) > 0,
  },
  {
    key: 'reminders',
    label: 'Active reminders',
    value: stats.value?.active_reminders ?? 0,
    note: 'waiting to fire',
  },
  {
    key: 'projects',
    label: 'Projects',
    value: stats.value?.active_projects ?? 0,
    note: 'not archived',
  },
])

const recentUsers = computed(() => admin.users.slice(0, 5))

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}

function refresh(): void {
  void admin.fetchStats().catch(() => undefined)
  void admin.fetchUsers({ useFilters: false }).catch(() => undefined)
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Overview
      </h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingStats || admin.isLoading"
      @click="refresh"
    >
      Refresh
    </button>
  </header>

  <p v-if="admin.error" class="mt-4 text-[0.85rem] text-danger" role="alert">{{ admin.error }}</p>

  <section class="mt-6" aria-labelledby="admin-people">
    <h2 id="admin-people" class="qt-overline">People</h2>
    <div class="mt-2 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <div v-for="card in userCards" :key="card.key" class="qt-card p-5">
        <p class="text-[0.78rem] font-semibold text-ink2">{{ card.label }}</p>
        <p
          class="mt-2 font-display text-3xl font-semibold text-ink [font-variant-numeric:tabular-nums]"
        >
          {{ admin.isLoadingStats ? '…' : card.value }}
        </p>
        <p class="mt-1 text-[0.72rem] text-ink3">{{ card.note }}</p>
      </div>
    </div>
  </section>

  <section class="mt-8" aria-labelledby="admin-workspace">
    <h2 id="admin-workspace" class="qt-overline">Workspace</h2>
    <div class="mt-2 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <div v-for="card in fleetCards" :key="card.key" class="qt-card p-5">
        <p class="text-[0.78rem] font-semibold text-ink2">{{ card.label }}</p>
        <p
          class="mt-2 font-display text-3xl font-semibold [font-variant-numeric:tabular-nums]"
          :class="card.alert ? 'text-danger' : 'text-ink'"
        >
          {{ admin.isLoadingStats ? '…' : card.value }}
        </p>
        <p class="mt-1 text-[0.72rem] text-ink3">{{ card.note }}</p>
      </div>
    </div>

    <div class="qt-card mt-4 p-5">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <p class="text-[0.88rem] font-semibold text-ink">Task completion</p>
        <span class="font-mono text-[0.65rem] text-ink3">{{ completionRate }}% of all tasks</span>
      </div>
      <div
        class="mt-3 h-2 overflow-hidden rounded-full bg-canvas-deep"
        role="progressbar"
        :aria-valuenow="completionRate"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-label="Task completion rate"
      >
        <div class="h-full rounded-full bg-lime-deep transition-all" :style="{ width: `${completionRate}%` }" />
      </div>
      <p class="mt-2 text-[0.74rem] text-ink3">
        {{ stats?.completed_todos ?? 0 }} completed ·
        {{ (stats?.total_todos ?? 0) - (stats?.completed_todos ?? 0) }} still open ·
        {{ stats?.disabled_users ?? 0 }} disabled account{{ stats?.disabled_users === 1 ? '' : 's' }}
      </p>
    </div>
  </section>

  <section class="mt-8" aria-labelledby="admin-recent">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <h2 id="admin-recent" class="qt-overline">Newest accounts</h2>
      <RouterLink to="/admin/users" class="text-[0.76rem] font-semibold text-ink2 hover:text-ink">
        All users →
      </RouterLink>
    </div>

    <div class="qt-card admin-scroll mt-2">
      <table class="w-full min-w-[34rem] border-collapse text-left text-[0.85rem]">
        <thead>
          <tr class="border-b border-line text-ink3">
            <th scope="col" class="px-4 py-3 font-medium">User</th>
            <th scope="col" class="px-4 py-3 font-medium">Role</th>
            <th scope="col" class="px-4 py-3 font-medium">Status</th>
            <th scope="col" class="px-4 py-3 font-medium">Joined</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="user in recentUsers"
            :key="user.user_id"
            class="border-b border-line-soft last:border-0"
          >
            <td class="min-w-0 px-4 py-3">
              <p class="truncate font-medium text-ink">{{ user.username || user.email }}</p>
              <p class="truncate text-[0.75rem] text-ink3">{{ user.email }}</p>
            </td>
            <td class="px-4 py-3">
              <span
                class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.68rem] font-semibold uppercase tracking-[0.08em]"
                :class="user.role === 'admin' ? 'bg-lime text-ink' : 'bg-canvas-deep text-ink2'"
              >
                {{ user.role }}
              </span>
            </td>
            <td class="px-4 py-3" :class="user.is_active ? 'text-ink2' : 'text-danger'">
              {{ user.is_active ? 'Active' : 'Disabled' }}
            </td>
            <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
              {{ formatDate(user.created_at) }}
            </td>
          </tr>
          <tr v-if="!admin.isLoading && !recentUsers.length">
            <td colspan="4" class="px-4 py-8 text-center text-[0.8rem] text-ink3">
              No accounts yet.
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
