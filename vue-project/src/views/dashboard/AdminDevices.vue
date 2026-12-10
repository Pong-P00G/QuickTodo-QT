<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { errorMessage } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type { AdminDevice } from '../../lib/types'

const admin = useAdminStore()
const search = ref('')
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void admin.fetchDevices().catch(() => undefined)
})

watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    void admin.fetchDevices(search.value).catch(() => undefined)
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

function shortToken(token: string): string {
  return token.length > 18 ? `${token.slice(0, 10)}…${token.slice(-6)}` : token
}

async function remove(device: AdminDevice): Promise<void> {
  const confirmed = window.confirm(
    `Unregister “${device.device_identifier}” for ${device.email}? It stops receiving push notifications until it signs in again.`,
  )
  if (!confirmed) return
  try {
    await admin.removeDevice(device.device_id)
  } catch (cause) {
    admin.devicesError = errorMessage(cause, 'Unable to unregister this device')
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · Operations</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Devices
      </h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingDevices"
      @click="admin.fetchDevices(search)"
    >
      Refresh
    </button>
  </header>

  <p class="mt-2 text-[0.78rem] text-ink3">
    Installs registered for sync and push. Removing one clears its push token; the client
    re-registers the next time it signs in.
  </p>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search devices</span>
      <input
        v-model="search"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search email, identifier or platform"
      />
    </label>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingDevices">Loading devices…</template>
      <template v-else>
        {{ admin.devices.length }} device{{ admin.devices.length === 1 ? '' : 's' }}
      </template>
    </p>
  </div>

  <p v-if="admin.devicesError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.devicesError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[52rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Account</th>
          <th scope="col" class="px-4 py-3 font-medium">Install</th>
          <th scope="col" class="px-4 py-3 font-medium">Platform</th>
          <th scope="col" class="px-4 py-3 font-medium">Push token</th>
          <th scope="col" class="px-4 py-3 font-medium">Registered</th>
          <th scope="col" class="px-4 py-3 font-medium">Last seen</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="device in admin.devices"
          :key="device.device_id"
          class="border-b border-line-soft last:border-0"
        >
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${device.user_id}`"
              class="block max-w-[14rem] truncate font-medium text-ink hover:underline"
            >
              {{ device.email }}
            </RouterLink>
            <p class="font-mono text-[0.68rem] text-ink4">user {{ device.user_id }}</p>
          </td>
          <td class="px-4 py-3">
            <span
              class="block max-w-[14rem] truncate font-mono text-[0.72rem] text-ink2"
              :title="device.device_identifier"
            >
              {{ device.device_identifier }}
            </span>
          </td>
          <td class="px-4 py-3 text-ink3">{{ device.platform || '—' }}</td>
          <td class="px-4 py-3">
            <span
              v-if="device.push_token"
              class="block max-w-[12rem] truncate font-mono text-[0.72rem] text-ink2"
              :title="device.push_token"
            >
              {{ shortToken(device.push_token) }}
            </span>
            <span v-else class="text-[0.75rem] text-ink4">none</span>
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(device.created_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(device.updated_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="remove(device)"
            >
              Unregister
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingDevices && !admin.devices.length">
          <td colspan="7" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            <template v-if="search.trim()">No devices match this search.</template>
            <template v-else>No devices registered yet.</template>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
