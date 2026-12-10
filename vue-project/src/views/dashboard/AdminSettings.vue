<script setup lang="ts">
import { computed } from 'vue'
import QtIcon from '../../components/QtIcon.vue'
import { useAuthStore } from '../../stores/auth'
import { useThemeStore } from '../../stores/theme'

const auth = useAuthStore()
const theme = useThemeStore()

const displayName = computed(() => auth.user?.username || auth.user?.email || 'Admin')

type Appearance = 'light' | 'dark' | 'system'

const appearance = computed<Appearance>(() => {
  if (theme.followsSystem) return 'system'
  return theme.dark ? 'dark' : 'light'
})

function setAppearance(value: Appearance): void {
  if (value === 'light') theme.setDark(false)
  else if (value === 'dark') theme.setDark(true)
  else theme.followSystem()
}

const shortcuts = [
  { name: 'admin-sessions', label: 'Sessions', description: 'Review sign-ins and revoke access.', icon: 'shield' as const },
  { name: 'admin-devices', label: 'Devices', description: 'See trusted devices for every account.', icon: 'smartphone' as const },
  { name: 'admin-system', label: 'System', description: 'Check database and service health.', icon: 'chart' as const },
  { name: 'admin-audit', label: 'Audit log', description: 'Trace admin actions across the workspace.', icon: 'list' as const },
]
</script>

<template>
  <header>
    <p class="qt-overline">Admin</p>
    <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">Settings</h1>
    <p class="mt-1 max-w-xl text-[0.85rem] text-ink3">
      Appearance and quick links for this admin session. Settings apply instantly and are kept on this device.
    </p>
  </header>

  <section class="qt-card mt-6 p-5" aria-labelledby="admin-settings-account">
    <h2 id="admin-settings-account" class="qt-overline">Signed-in admin</h2>
    <div class="mt-3 flex flex-wrap items-center gap-3">
      <span class="flex h-10 w-10 items-center justify-center rounded-full bg-lime text-ink">
        <QtIcon name="user" :size="18" />
      </span>
      <div class="min-w-0">
        <p class="truncate text-[0.9rem] font-semibold text-ink">{{ displayName }}</p>
        <p class="truncate text-[0.8rem] text-ink3">{{ auth.user?.email }}</p>
      </div>
      <span class="ml-auto rounded-full bg-lime px-2.5 py-1 text-[0.72rem] font-semibold capitalize text-ink">
        {{ auth.user?.role }}
      </span>
    </div>
    <p class="mt-3 text-[0.8rem] text-ink3">
      <span :class="auth.user?.is_active ? 'text-ink2' : 'text-danger'">
        {{ auth.user?.is_active ? 'Active account' : 'Disabled account' }}
      </span>
      <span v-if="auth.user?.is_verified"> · Email verified</span>
    </p>
  </section>

  <section class="qt-card mt-4 p-5" aria-labelledby="admin-settings-appearance">
    <h2 id="admin-settings-appearance" class="qt-overline">Appearance</h2>
    <p class="mt-2 text-[0.85rem] text-ink3">
      The admin ledger follows the same pine-and-lime theme in light and dark. System follows your device setting.
    </p>
    <div class="mt-4 flex flex-wrap gap-2" role="group" aria-label="Appearance">
      <button
        type="button"
        class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
        :class="{ '!border-ink !bg-lime !text-ink': appearance === 'light' }"
        :aria-pressed="appearance === 'light'"
        @click="setAppearance('light')"
      >
        <QtIcon name="sun" :size="15" /> Light
      </button>
      <button
        type="button"
        class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
        :class="{ '!border-ink !bg-lime !text-ink': appearance === 'dark' }"
        :aria-pressed="appearance === 'dark'"
        @click="setAppearance('dark')"
      >
        <QtIcon name="moon" :size="15" /> Dark
      </button>
      <button
        type="button"
        class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
        :class="{ '!border-ink !bg-lime !text-ink': appearance === 'system' }"
        :aria-pressed="appearance === 'system'"
        @click="setAppearance('system')"
      >
        <QtIcon name="sliders" :size="15" /> System
      </button>
    </div>
    <p class="mt-3 text-[0.78rem] text-ink3" aria-live="polite">
      Current: {{ appearance === 'system' ? `System (${theme.dark ? 'dark' : 'light'})` : appearance }}
    </p>
  </section>

  <section class="mt-4" aria-labelledby="admin-settings-links">
    <h2 id="admin-settings-links" class="qt-overline">Operations</h2>
    <div class="mt-2 grid gap-3 sm:grid-cols-2">
      <RouterLink
        v-for="item in shortcuts"
        :key="item.name"
        :to="{ name: item.name }"
        class="qt-card flex items-start gap-3 p-4 transition-colors hover:border-ink3"
      >
        <span class="flex h-9 w-9 flex-none items-center justify-center rounded-xl bg-lime-wash text-lime-ink">
          <QtIcon :name="item.icon" :size="17" />
        </span>
        <span>
          <span class="block text-[0.88rem] font-semibold text-ink">{{ item.label }}</span>
          <span class="mt-0.5 block text-[0.8rem] text-ink3">{{ item.description }}</span>
        </span>
      </RouterLink>
    </div>
  </section>

  <p class="mt-4 text-[0.78rem] text-ink3">
    Press <kbd class="rounded border border-line bg-canvas px-1.5 py-px font-mono text-[0.65rem]">⌘K</kbd> or
    <kbd class="rounded border border-line bg-canvas px-1.5 py-px font-mono text-[0.65rem]">/</kbd> anywhere in admin to jump to search.
  </p>
</template>
