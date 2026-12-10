<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { errorMessage } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type { AdminReminder } from '../../lib/types'

const admin = useAdminStore()
const search = ref('')
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void admin.fetchReminders().catch(() => undefined)
})

watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    void admin.fetchReminders(search.value).catch(() => undefined)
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

async function remove(reminder: AdminReminder): Promise<void> {
  const confirmed = window.confirm(
    `Delete “${reminder.title}” for ${reminder.email}? The owner's client syncs the deletion.`,
  )
  if (!confirmed) return
  try {
    await admin.removeReminder(reminder.reminder_id)
  } catch (cause) {
    admin.remindersError = errorMessage(cause, 'Unable to delete this reminder')
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · Moderation</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Reminders
      </h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingReminders"
      @click="admin.fetchReminders(search)"
    >
      Refresh
    </button>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search reminders</span>
      <input
        v-model="search"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search title or owner email"
      />
    </label>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingReminders">Loading reminders…</template>
      <template v-else>
        {{ admin.reminders.length }} reminder{{ admin.reminders.length === 1 ? '' : 's' }}
      </template>
    </p>
  </div>

  <p v-if="admin.remindersError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.remindersError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[54rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Reminder</th>
          <th scope="col" class="px-4 py-3 font-medium">Owner</th>
          <th scope="col" class="px-4 py-3 font-medium">Target</th>
          <th scope="col" class="px-4 py-3 font-medium">Fires</th>
          <th scope="col" class="px-4 py-3 font-medium">State</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="reminder in admin.reminders"
          :key="reminder.reminder_id"
          class="border-b border-line-soft last:border-0"
        >
          <td class="min-w-0 px-4 py-3">
            <p class="truncate font-medium text-ink">{{ reminder.title }}</p>
            <p class="truncate text-[0.72rem] text-ink3">{{ reminder.message || '—' }}</p>
          </td>
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${reminder.user_id}`"
              class="block max-w-[14rem] truncate text-ink2 hover:text-ink hover:underline"
            >
              {{ reminder.email }}
            </RouterLink>
          </td>
          <td class="px-4 py-3 text-ink3">
            <span v-if="reminder.todo_id">Task {{ reminder.todo_id }}</span>
            <span v-else-if="reminder.project_id">Project {{ reminder.project_id }}</span>
            <span v-else>—</span>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(reminder.remind_at) }}
            <span v-if="reminder.is_daily" class="block text-[0.68rem] text-ink4">daily</span>
          </td>
          <td class="px-4 py-3">
            <span
              class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.66rem] font-semibold uppercase tracking-[0.08em]"
              :class="reminder.is_active ? 'bg-lime-wash text-lime-ink' : 'bg-canvas-deep text-ink2'"
            >
              {{ reminder.is_active ? 'Active' : 'Paused' }}
            </span>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="remove(reminder)"
            >
              Delete
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingReminders && !admin.reminders.length">
          <td colspan="6" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            No reminders match this search.
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
