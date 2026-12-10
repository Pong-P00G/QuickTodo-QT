<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAdminStore } from '../../stores/admin'

const admin = useAdminStore()
const noticeTitle = ref('')
const noticeMessage = ref('')
const isSending = ref(false)

onMounted(() => {
  if (!admin.system) void admin.fetchSystem().catch(() => undefined)
})

const system = computed(() => admin.system)

const checks = computed(() => [
  {
    key: 'database',
    label: 'Database',
    ok: system.value?.database_ok ?? false,
    detail: system.value?.database_target ?? 'not reachable',
  },
  {
    key: 'schema',
    label: 'Schema revision',
    ok: Boolean(system.value?.schema_revision),
    detail: system.value?.schema_revision ?? 'no alembic_version row',
  },
  {
    key: 'firebase',
    label: 'Firebase admin',
    ok: system.value?.firebase_configured ?? false,
    detail: system.value?.firebase_configured ? 'credentials configured' : 'no credentials',
  },
  {
    key: 'sessions',
    label: 'Active sessions',
    ok: (system.value?.active_sessions ?? 0) >= 0,
    detail: `${system.value?.active_sessions ?? 0} refresh token${
      system.value?.active_sessions === 1 ? '' : 's'
    }`,
  },
])

const settings = computed(() => {
  const value = system.value
  if (!value) return []
  return [
    { label: 'Auto-create schema', value: value.auto_create_schema ? 'on' : 'off' },
    { label: 'Debug / SQL echo', value: value.debug ? 'on' : 'off' },
    { label: 'Secure cookies', value: value.cookie_secure ? 'on' : 'off' },
    { label: 'Allowed origins', value: value.cors_origins.join(', ') || 'none' },
    { label: 'Server time', value: formatTimestamp(value.server_time) },
    { label: 'Uptime', value: formatUptime(value.uptime_seconds) },
  ]
})

function formatTimestamp(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'medium',
  }).format(new Date(value))
}

function formatUptime(seconds: number): string {
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  if (days) return `${days}d ${hours}h`
  if (hours) return `${hours}h ${minutes}m`
  if (minutes) return `${minutes}m`
  return `${seconds}s`
}

function refresh(): void {
  void admin.fetchSystem().catch(() => undefined)
}

async function sendNotice(): Promise<void> {
  const title = noticeTitle.value.trim()
  if (!title) return
  isSending.value = true
  try {
    await admin.sendBroadcast({
      title,
      message: noticeMessage.value.trim() || undefined,
    })
    noticeTitle.value = ''
    noticeMessage.value = ''
  } catch {
    // Error text is surfaced by the store.
  } finally {
    isSending.value = false
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">System</h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingSystem"
      @click="refresh"
    >
      Refresh
    </button>
  </header>

  <p v-if="admin.systemError" class="mt-4 text-[0.85rem] text-danger" role="alert">
    {{ admin.systemError }}
  </p>

  <div v-else-if="!system" class="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <div v-for="index in 4" :key="index" class="h-28 animate-pulse rounded-xl bg-canvas-deep" />
  </div>

  <template v-else>
    <div
      class="mt-5 flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3"
      :class="
        system.status === 'ok'
          ? 'border-lime-deep/50 bg-lime-wash'
          : 'border-danger/25 bg-danger-wash'
      "
      role="status"
    >
      <span
        class="h-2 w-2 flex-none rounded-full"
        :class="system.status === 'ok' ? 'bg-lime-deep' : 'bg-danger'"
        aria-hidden="true"
      />
      <p class="text-[0.85rem] font-semibold" :class="system.status === 'ok' ? 'text-lime-ink' : 'text-danger'">
        {{ system.status === 'ok' ? 'All systems operational' : 'Degraded — database unreachable' }}
      </p>
      <p class="text-[0.75rem] text-ink3">checked {{ admin.isLoadingSystem ? 'now' : 'just now' }}</p>
    </div>

    <section class="mt-6" aria-labelledby="admin-system-checks">
      <h2 id="admin-system-checks" class="qt-overline">Checks</h2>
      <div class="mt-2 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div v-for="check in checks" :key="check.key" class="qt-card p-5">
          <div class="flex items-center justify-between gap-2">
            <p class="text-[0.78rem] font-semibold text-ink2">{{ check.label }}</p>
            <span
              class="inline-flex items-center rounded-full px-2 py-0.5 font-mono text-[0.6rem] font-semibold uppercase tracking-[0.08em]"
              :class="check.ok ? 'bg-lime-wash text-lime-ink' : 'bg-danger-wash text-danger'"
            >
              {{ check.ok ? 'ok' : 'down' }}
            </span>
          </div>
          <p class="mt-3 break-words font-mono text-[0.7rem] leading-relaxed text-ink3">
            {{ check.detail }}
          </p>
        </div>
      </div>
    </section>

    <section class="mt-8" aria-labelledby="admin-system-settings">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="admin-system-settings" class="qt-overline">Runtime settings</h2>
        <RouterLink
          to="/admin/sessions"
          class="text-[0.76rem] font-semibold text-ink2 hover:text-ink"
        >
          Manage sessions →
        </RouterLink>
      </div>
      <div class="qt-card mt-2 divide-y divide-line-soft">
        <div
          v-for="row in settings"
          :key="row.label"
          class="flex flex-wrap items-baseline justify-between gap-2 px-5 py-3"
        >
          <span class="text-[0.78rem] text-ink3">{{ row.label }}</span>
          <span class="text-[0.8rem] text-ink2">{{ row.value }}</span>
        </div>
      </div>
    </section>

    <section class="mt-8" aria-labelledby="admin-system-broadcast">
      <h2 id="admin-system-broadcast" class="qt-overline">Maintenance notice</h2>
      <p class="mt-1 text-[0.75rem] text-ink3">
        Creates one notification for every active account. Deactivated accounts are skipped.
      </p>

      <form class="qt-card mt-2 space-y-3 p-5" @submit.prevent="sendNotice">
        <label class="block">
          <span class="qt-label">Title</span>
          <input
            v-model="noticeTitle"
            type="text"
            class="qt-input"
            maxlength="200"
            placeholder="Scheduled maintenance tonight"
            required
          />
        </label>
        <label class="block">
          <span class="qt-label">Message</span>
          <textarea
            v-model="noticeMessage"
            class="qt-input min-h-24 resize-y"
            maxlength="2000"
            placeholder="QuickTodo will be read-only from 22:00 to 22:30 UTC."
          />
        </label>
        <div class="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]"
            :disabled="isSending || !noticeTitle.trim()"
          >
            {{ isSending ? 'Sending…' : 'Send to all active users' }}
          </button>
          <p v-if="admin.notice" class="text-[0.8rem] text-ink2" role="status">{{ admin.notice }}</p>
        </div>
      </form>
    </section>
  </template>
</template>
