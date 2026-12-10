<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAdminStore } from '../../stores/admin'
import type { AdminSession } from '../../lib/types'

const admin = useAdminStore()
const search = ref('')
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void admin.fetchSessions().catch(() => undefined)
})

watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    void admin.fetchSessions(search.value).catch(() => undefined)
  }, 250)
})

onBeforeUnmount(() => clearTimeout(searchTimer))

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function deviceLabel(session: AdminSession): string {
  return session.device_id || 'unknown device'
}

async function revoke(session: AdminSession): Promise<void> {
  try {
    await admin.revokeSession(session.refresh_token_id)
  } catch {
    // Error text is surfaced by the store.
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Sessions
      </h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingSessions"
      @click="admin.fetchSessions(search)"
    >
      Refresh
    </button>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search sessions</span>
      <input
        v-model="search"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search by email or username"
      />
    </label>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingSessions">Loading sessions…</template>
      <template v-else>
        {{ admin.sessions.length }} live session{{ admin.sessions.length === 1 ? '' : 's' }}
      </template>
    </p>
  </div>

  <p v-if="admin.sessionsError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.sessionsError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[50rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Account</th>
          <th scope="col" class="px-4 py-3 font-medium">Device</th>
          <th scope="col" class="px-4 py-3 font-medium">Client</th>
          <th scope="col" class="px-4 py-3 font-medium">Signed in</th>
          <th scope="col" class="px-4 py-3 font-medium">Expires</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="session in admin.sessions"
          :key="session.refresh_token_id"
          class="border-b border-line-soft last:border-0"
        >
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${session.user_id}`"
              class="block truncate font-medium text-ink hover:underline"
            >
              {{ session.email }}
            </RouterLink>
            <p class="truncate font-mono text-[0.68rem] text-ink4">user {{ session.user_id }}</p>
          </td>
          <td class="px-4 py-3 text-ink2">
            <span class="block max-w-[12rem] truncate">{{ deviceLabel(session) }}</span>
          </td>
          <td class="px-4 py-3 text-ink3">
            <span class="block max-w-[16rem] truncate" :title="session.user_agent ?? undefined">
              {{ session.user_agent || '—' }}
            </span>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(session.created_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(session.expires_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="revoke(session)"
            >
              Revoke
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingSessions && !admin.sessions.length">
          <td colspan="6" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            <template v-if="search.trim()">No live sessions match that search.</template>
            <template v-else>No live sessions.</template>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
