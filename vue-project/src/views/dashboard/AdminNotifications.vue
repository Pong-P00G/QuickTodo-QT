<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { errorMessage } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type { AdminNotification } from '../../lib/types'

const admin = useAdminStore()
const search = ref('')
const unreadOnly = ref(false)
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void admin.fetchNotifications().catch(() => undefined)
})

watch([search, unreadOnly], () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    void admin.fetchNotifications(search.value, unreadOnly.value).catch(() => undefined)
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

function stateLabel(notification: AdminNotification): string {
  if (!notification.is_read) return 'Unread'
  return 'Read'
}

async function remove(notification: AdminNotification): Promise<void> {
  const confirmed = window.confirm(
    `Delete “${notification.title}” from ${notification.email}'s inbox? This cannot be undone.`,
  )
  if (!confirmed) return
  try {
    await admin.removeNotification(notification.notification_id)
  } catch (cause) {
    admin.notificationsError = errorMessage(cause, 'Unable to delete this notification')
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · Inbox</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Notifications
      </h1>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <RouterLink to="/admin/system" class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]">
        Send notice
      </RouterLink>
      <button
        type="button"
        class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
        :disabled="admin.isLoadingNotifications"
        @click="admin.fetchNotifications(search, unreadOnly)"
      >
        Refresh
      </button>
    </div>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search notifications</span>
      <input
        v-model="search"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search title, message or owner email"
      />
    </label>
    <label class="flex items-center gap-2 pb-2">
      <input v-model="unreadOnly" type="checkbox" class="accent-lime" />
      <span class="text-[0.82rem] text-ink2">Unread only</span>
    </label>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingNotifications">Loading notifications…</template>
      <template v-else>
        {{ admin.notifications.length }} notification{{
          admin.notifications.length === 1 ? '' : 's'
        }}
      </template>
    </p>
  </div>

  <p v-if="admin.notificationsError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.notificationsError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[50rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Notification</th>
          <th scope="col" class="px-4 py-3 font-medium">Recipient</th>
          <th scope="col" class="px-4 py-3 font-medium">Delivery</th>
          <th scope="col" class="px-4 py-3 font-medium">State</th>
          <th scope="col" class="px-4 py-3 font-medium">Created</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="notification in admin.notifications"
          :key="notification.notification_id"
          class="border-b border-line-soft last:border-0"
        >
          <td class="min-w-0 px-4 py-3">
            <p class="truncate font-medium text-ink">{{ notification.title }}</p>
            <p class="truncate text-[0.72rem] text-ink3">
              {{ notification.message || '—' }}
            </p>
          </td>
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${notification.user_id}`"
              class="block max-w-[14rem] truncate text-ink2 hover:text-ink hover:underline"
            >
              {{ notification.email }}
            </RouterLink>
            <p v-if="notification.todo_id" class="text-[0.68rem] text-ink4">
              task {{ notification.todo_id }}
            </p>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3">
            <span v-if="notification.sent_at">Sent {{ formatDate(notification.sent_at) }}</span>
            <span v-else-if="notification.remind_at">
              Scheduled {{ formatDate(notification.remind_at) }}
            </span>
            <span v-else>Not delivered</span>
          </td>
          <td class="px-4 py-3">
            <span
              class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.66rem] font-semibold uppercase tracking-[0.08em]"
              :class="
                notification.is_read
                  ? 'bg-canvas-deep text-ink2'
                  : 'bg-lime-wash text-lime-ink'
              "
            >
              {{ stateLabel(notification) }}
            </span>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(notification.created_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="remove(notification)"
            >
              Delete
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingNotifications && !admin.notifications.length">
          <td colspan="6" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            <template v-if="search.trim() || unreadOnly">
              No notifications match these filters.
            </template>
            <template v-else>No notifications yet.</template>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
