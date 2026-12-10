<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import QtIcon from '../components/QtIcon.vue'
import type { IconName } from '../lib/icons'
import { useAuthStore } from '../stores/auth'
import { useThemeStore } from '../stores/theme'

const auth = useAuthStore()
const theme = useThemeStore()
const route = useRoute()
const router = useRouter()

interface AdminLink {
  name: string
  to: string
  label: string
  icon: IconName
  match: string[]
}

const links: AdminLink[] = [
  { name: 'admin-overview', to: '/admin', label: 'Overview', icon: 'home', match: ['admin-overview'] },
  { name: 'admin-search', to: '/admin/search', label: 'Search', icon: 'search', match: ['admin-search'] },
  {
    name: 'admin-users',
    to: '/admin/users',
    label: 'Users',
    icon: 'user',
    match: ['admin-users', 'admin-user-detail'],
  },
  { name: 'admin-tasks', to: '/admin/tasks', label: 'Tasks', icon: 'check', match: ['admin-tasks'] },
  {
    name: 'admin-projects',
    to: '/admin/projects',
    label: 'Projects',
    icon: 'board',
    match: ['admin-projects'],
  },
  { name: 'admin-tags', to: '/admin/tags', label: 'Tags', icon: 'tag', match: ['admin-tags'] },
  {
    name: 'admin-reminders',
    to: '/admin/reminders',
    label: 'Reminders',
    icon: 'alarm',
    match: ['admin-reminders'],
  },
  {
    name: 'admin-notifications',
    to: '/admin/notifications',
    label: 'Notifications',
    icon: 'bell',
    match: ['admin-notifications'],
  },
  { name: 'admin-garden', to: '/admin/garden', label: 'Garden', icon: 'garden', match: ['admin-garden'] },
  {
    name: 'admin-sessions',
    to: '/admin/sessions',
    label: 'Sessions',
    icon: 'shield',
    match: ['admin-sessions'],
  },
  {
    name: 'admin-devices',
    to: '/admin/devices',
    label: 'Devices',
    icon: 'smartphone',
    match: ['admin-devices'],
  },
  { name: 'admin-system', to: '/admin/system', label: 'System', icon: 'chart', match: ['admin-system'] },
  { name: 'admin-audit', to: '/admin/audit', label: 'Audit', icon: 'list', match: ['admin-audit'] },
]

const groupNames: Record<string, string> = {
  'admin-overview': 'Overview',
  'admin-search': 'Overview',
  'admin-users': 'People',
  'admin-tasks': 'Workspace',
  'admin-projects': 'Workspace',
  'admin-tags': 'Workspace',
  'admin-reminders': 'Workspace',
  'admin-notifications': 'Workspace',
  'admin-garden': 'Garden',
  'admin-sessions': 'Operations',
  'admin-devices': 'Operations',
  'admin-system': 'Operations',
  'admin-audit': 'Operations',
}

const linkGroups = [
  { label: 'Overview', links: links.filter((link) => groupNames[link.name] === 'Overview') },
  { label: 'People', links: links.filter((link) => groupNames[link.name] === 'People') },
  { label: 'Workspace', links: links.filter((link) => groupNames[link.name] === 'Workspace') },
  { label: 'Garden', links: links.filter((link) => groupNames[link.name] === 'Garden') },
  { label: 'Operations', links: links.filter((link) => groupNames[link.name] === 'Operations') },
]

function isActive(link: AdminLink): boolean {
  return link.match.includes(String(route.name))
}

// --- global search box ----------------------------------------------------
const searchQuery = ref('')
let searchTimer: ReturnType<typeof setTimeout> | undefined

function submitSearch(): void {
  clearTimeout(searchTimer)
  void router.push({ name: 'admin-search', query: { q: searchQuery.value.trim() || undefined } })
}

function onSearchInput(): void {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    if (String(route.name) !== 'admin-search') return
    void router.replace({ name: 'admin-search', query: { q: searchQuery.value.trim() || undefined } })
  }, 300)
}

watch(
  () => route.query.q,
  (value) => {
    const next = typeof value === 'string' ? value : ''
    if (next !== searchQuery.value) searchQuery.value = next
  },
  { immediate: true },
)

function isSettingsActive(): boolean {
  return String(route.name) === 'admin-settings'
}

function onKeydown(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null
  const inField =
    target != null &&
    (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT' || target.isContentEditable)
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    document.getElementById('admin-global-search')?.focus()
  } else if (event.key === '/' && !inField) {
    event.preventDefault()
    document.getElementById('admin-global-search')?.focus()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  clearTimeout(searchTimer)
})
</script>

<template>
  <div class="admin-shell admin-paper flex min-h-screen">
    <a
      href="#admin-main"
      class="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-lime focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-ink"
    >
      Skip to content
    </a>

    <!-- Sidebar: deep pine so the admin ledger reads apart from the workspace -->
    <aside
      class="admin-sidebar sticky top-0 hidden h-screen w-64 flex-none flex-col justify-between overflow-y-auto border-r border-black/20 p-5 lg:flex"
    >
      <div>
        <p class="qt-overline !text-white/50">QuickTodo</p>
        <p class="mt-1 font-display text-lg font-semibold tracking-[-0.02em]">Admin</p>

        <form class="relative mt-5" role="search" @submit.prevent="submitSearch">
          <span class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-white/40">
            <QtIcon name="search" :size="15" />
          </span>
          <label class="sr-only" for="admin-global-search">Search admin</label>
          <input
            id="admin-global-search"
            v-model="searchQuery"
            type="search"
            class="h-9 w-full rounded-xl border border-white/15 bg-white/[0.06] py-0 pl-9 pr-12 text-[0.8rem] text-white placeholder:text-white/40 focus:border-white/40 focus:outline-none"
            placeholder="Search admin…"
            autocomplete="off"
            @input="onSearchInput"
          />
          <kbd
            class="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 rounded border border-white/20 px-1.5 py-px font-mono text-[0.6rem] text-white/50"
          >
            ⌘K
          </kbd>
        </form>

        <nav class="mt-6 space-y-5" aria-label="Admin">
          <div v-for="group in linkGroups" :key="group.label">
            <p class="px-3 font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-white/40">
              {{ group.label }}
            </p>
            <div class="mt-1.5 space-y-0.5">
              <RouterLink
                v-for="link in group.links"
                :key="link.name"
                :to="link.to"
                class="admin-nav-link flex items-center gap-2.5 rounded-xl px-3 py-2 text-[0.85rem] font-medium transition-colors"
                :class="{ 'is-active': isActive(link) }"
                :aria-current="isActive(link) ? 'page' : undefined"
              >
                <QtIcon :name="link.icon" :size="16" />
                {{ link.label }}
              </RouterLink>
            </div>
          </div>
        </nav>
      </div>

      <div class="space-y-2 border-t border-white/10 pt-4">
        <div class="flex items-center gap-2">
          <RouterLink
            :to="{ name: 'admin-settings' }"
            class="admin-nav-link flex flex-1 items-center gap-2.5 rounded-xl px-3 py-2 text-[0.82rem] font-medium transition-colors"
            :class="{ 'is-active': isSettingsActive() }"
            :aria-current="isSettingsActive() ? 'page' : undefined"
          >
            <QtIcon name="gear" :size="16" />
            Settings
          </RouterLink>
          <button
            type="button"
            class="flex h-9 w-9 items-center justify-center rounded-xl border border-white/15 text-white/80 transition-colors hover:bg-white/10 hover:text-white"
            :aria-label="theme.dark ? 'Switch to light theme' : 'Switch to dark theme'"
            :title="theme.dark ? 'Switch to light theme' : 'Switch to dark theme'"
            @click="theme.toggle()"
          >
            <QtIcon :name="theme.dark ? 'sun' : 'moon'" :size="17" />
          </button>
        </div>
        <p class="truncate px-1 text-[0.78rem] text-white/60" :title="auth.user?.email ?? undefined">
          {{ auth.user?.email }}
        </p>
        <RouterLink to="/home" class="qt-btn qt-btn-lime !h-9 w-full !text-[0.78rem]"> Back to app </RouterLink>
      </div>
    </aside>

    <div class="min-w-0 flex-1">
      <!-- Mobile/tablet nav: grouped scroll chips so every section stays one swipe -->
      <div class="admin-sidebar sticky top-0 z-40 lg:hidden">
        <nav class="flex items-start gap-4 overflow-x-auto px-4 py-3" aria-label="Admin">
          <div v-for="group in linkGroups" :key="group.label" class="flex flex-none flex-col gap-1.5">
            <span class="px-1 font-mono text-[0.6rem] font-semibold uppercase tracking-[0.12em] text-white/40">
              {{ group.label }}
            </span>
            <div class="flex items-center gap-1.5">
              <RouterLink
                v-for="link in group.links"
                :key="link.name"
                :to="link.to"
                class="whitespace-nowrap rounded-full px-3 py-2 text-[0.8rem] font-semibold text-white/70 transition-colors hover:text-white"
                :class="{ 'bg-lime text-ink': isActive(link) }"
                :aria-current="isActive(link) ? 'page' : undefined"
              >
                {{ link.label }}
              </RouterLink>
            </div>
          </div>
          <RouterLink
            :to="{ name: 'admin-settings' }"
            class="whitespace-nowrap rounded-full px-3 py-2 text-[0.8rem] font-semibold text-white/70 transition-colors hover:text-white"
            :class="{ 'bg-lime text-ink': isSettingsActive() }"
            :aria-current="isSettingsActive() ? 'page' : undefined"
          >
            Settings
          </RouterLink>
          <RouterLink
            to="/home"
            class="ml-auto whitespace-nowrap rounded-full bg-lime px-3 py-1.5 text-[0.8rem] font-semibold text-ink"
          >
            Back to app
          </RouterLink>
        </nav>
        <form class="relative px-4 pb-3" role="search" @submit.prevent="submitSearch">
          <span class="pointer-events-none absolute left-7 top-[1.15rem] -translate-y-1/2 text-white/40">
            <QtIcon name="search" :size="15" />
          </span>
          <label class="sr-only" for="admin-global-search-mobile">Search admin</label>
          <input
            id="admin-global-search-mobile"
            v-model="searchQuery"
            type="search"
            class="h-9 w-full rounded-xl border border-white/15 bg-white/[0.06] py-0 pl-9 pr-3 text-[0.8rem] text-white placeholder:text-white/40 focus:border-white/40 focus:outline-none"
            placeholder="Search admin…"
            autocomplete="off"
            @input="onSearchInput"
          />
        </form>
      </div>

      <main id="admin-main" class="mx-auto w-full max-w-[76rem] px-3 py-5 sm:px-6 lg:py-8">
        <RouterView />
      </main>
    </div>
  </div>
</template>
