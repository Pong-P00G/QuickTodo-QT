<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useAdminStore } from '../../stores/admin'
import type { AdminAuditEntry } from '../../lib/types'

const admin = useAdminStore()
const actionFilter = ref('')

onMounted(() => {
  void admin.fetchAudit().catch(() => undefined)
})

function formatDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function detail(entry: AdminAuditEntry): string {
  const entries = Object.entries(entry.detail)
  if (!entries.length) return '—'
  return entries.map(([key, value]) => `${key}: ${String(value)}`).join(' · ')
}

function target(entry: AdminAuditEntry): string {
  if (!entry.target_type) return '—'
  return entry.target_id ? `${entry.target_type} ${entry.target_id}` : entry.target_type
}

function applyFilter(): void {
  void admin.fetchAudit(actionFilter.value).catch(() => undefined)
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Audit log
      </h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingAudit"
      @click="admin.fetchAudit(actionFilter)"
    >
      Refresh
    </button>
  </header>

  <p class="mt-2 text-[0.78rem] text-ink3">
    Every moderation action, newest first. Actors and targets are kept by name even after an
    account is deleted.
  </p>

  <form class="mt-4 flex flex-wrap items-end gap-2" @submit.prevent="applyFilter">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Filter by action</span>
      <input
        v-model="actionFilter"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Filter by action, e.g. user.role_change"
      />
    </label>
    <button type="submit" class="qt-btn qt-btn-outline !h-9 !text-[0.78rem]">Filter</button>
    <button
      v-if="actionFilter"
      type="button"
      class="qt-btn qt-btn-ghost !h-9 !text-[0.78rem]"
      @click="actionFilter = ''; applyFilter()"
    >
      Clear
    </button>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      {{ admin.audit.length }} entr{{ admin.audit.length === 1 ? 'y' : 'ies' }}
    </p>
  </form>

  <p v-if="admin.auditError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.auditError }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[52rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">When</th>
          <th scope="col" class="px-4 py-3 font-medium">Actor</th>
          <th scope="col" class="px-4 py-3 font-medium">Action</th>
          <th scope="col" class="px-4 py-3 font-medium">Target</th>
          <th scope="col" class="px-4 py-3 font-medium">Detail</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="entry in admin.audit" :key="entry.audit_id" class="border-b border-line-soft last:border-0">
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(entry.created_at) }}
          </td>
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              v-if="entry.actor_user_id"
              :to="`/admin/users/${entry.actor_user_id}`"
              class="block max-w-[14rem] truncate text-ink2 hover:text-ink hover:underline"
            >
              {{ entry.actor_email || 'deleted admin' }}
            </RouterLink>
            <span v-else class="block max-w-[14rem] truncate text-ink2">
              {{ entry.actor_email || 'deleted admin' }}
            </span>
          </td>
          <td class="px-4 py-3">
            <span
              class="inline-flex items-center rounded-full bg-canvas-deep px-2.5 py-0.5 font-mono text-[0.66rem] font-semibold text-ink2"
            >
              {{ entry.action }}
            </span>
          </td>
          <td class="px-4 py-3 text-ink3">
            <RouterLink
              v-if="entry.target_user_id"
              :to="`/admin/users/${entry.target_user_id}`"
              class="hover:text-ink hover:underline"
            >
              user {{ entry.target_user_id }}
            </RouterLink>
            <span v-else>{{ target(entry) }}</span>
          </td>
          <td class="px-4 py-3 text-ink3">
            <span class="block max-w-[20rem] truncate" :title="detail(entry)">{{ detail(entry) }}</span>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingAudit && !admin.audit.length">
          <td colspan="5" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            No audit entries yet.
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
