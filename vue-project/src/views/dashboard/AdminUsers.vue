<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import AdminDialog from '../../components/AdminDialog.vue'
import { errorMessage } from '../../lib/format'
import { useAuthStore } from '../../stores/auth'
import { useAdminStore } from '../../stores/admin'
import type { AuthUser } from '../../lib/types'

const auth = useAuthStore()
const admin = useAdminStore()

const showCreate = ref(false)
const creating = ref(false)
const createError = ref<string | null>(null)
const createForm = reactive({
  email: '',
  username: '',
  role: 'user' as 'admin' | 'user',
  is_active: true,
})

function openCreate(): void {
  createForm.email = ''
  createForm.username = ''
  createForm.role = 'user'
  createForm.is_active = true
  createError.value = null
  showCreate.value = true
}

async function submitCreate(): Promise<void> {
  const email = createForm.email.trim()
  if (!email) return
  creating.value = true
  createError.value = null
  try {
    await admin.createUser({
      email,
      username: createForm.username.trim() || null,
      role: createForm.role,
      is_active: createForm.is_active,
    })
    showCreate.value = false
    void admin.fetchStats().catch(() => undefined)
    if (admin.hasFilters) void admin.fetchUsers().catch(() => undefined)
  } catch (cause) {
    createError.value = errorMessage(cause, 'Unable to create this account')
  } finally {
    creating.value = false
  }
}

let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  if (!admin.loaded || admin.hasFilters) void admin.fetchUsers().catch(() => undefined)
})

// Debounce text input; selects re-query immediately after the same short pause.
watch(
  () => [admin.filters.query, admin.filters.role, admin.filters.status],
  () => {
    clearTimeout(searchTimer)
    searchTimer = setTimeout(() => {
      void admin.fetchUsers().catch(() => undefined)
    }, 250)
  },
)

onBeforeUnmount(() => clearTimeout(searchTimer))

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}

async function setRole(target: AuthUser, role: 'admin' | 'user'): Promise<void> {
  if (target.role === role) return
  admin.notice = null
  try {
    await admin.updateUser(target.user_id, { role })
  } catch {
    // Error text is surfaced by the store; the row keeps its previous state.
  }
}

async function toggleActive(target: AuthUser): Promise<void> {
  admin.notice = null
  try {
    await admin.updateUser(target.user_id, { is_active: !target.is_active })
  } catch {
    // Error text is surfaced by the store; the row keeps its previous state.
  }
}

async function signOutEverywhere(target: AuthUser): Promise<void> {
  try {
    await admin.revokeSessions(target.user_id)
    void admin.fetchStats().catch(() => undefined)
  } catch {
    // Error text is surfaced by the store.
  }
}

/** The signed-in admin cannot change their own role or state (server-enforced too). */
function isSelf(target: AuthUser): boolean {
  return target.user_id === auth.user?.user_id
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">Users</h1>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <button type="button" class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]" @click="openCreate">
        New user
      </button>
      <button type="button" class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]" @click="admin.fetchUsers()">
        Refresh
      </button>
    </div>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search users</span>
      <input
        v-model="admin.filters.query"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search email or username"
      />
    </label>

    <label>
      <span class="sr-only">Filter by role</span>
      <select v-model="admin.filters.role" class="qt-input !h-9 !py-0 !text-[0.82rem] sm:!w-36">
        <option value="all">All roles</option>
        <option value="admin">Admins</option>
        <option value="user">Users</option>
      </select>
    </label>

    <label>
      <span class="sr-only">Filter by status</span>
      <select v-model="admin.filters.status" class="qt-input !h-9 !py-0 !text-[0.82rem] sm:!w-36">
        <option value="all">Any status</option>
        <option value="active">Active</option>
        <option value="disabled">Disabled</option>
      </select>
    </label>

    <button
      v-if="admin.hasFilters"
      type="button"
      class="qt-btn qt-btn-ghost !h-9 !text-[0.78rem]"
      @click="admin.clearFilters()"
    >
      Clear
    </button>
  </div>

  <p class="mt-3 text-[0.75rem] text-ink3" aria-live="polite">
    <template v-if="admin.isLoading">Loading users…</template>
    <template v-else>
      {{ admin.users.length }} user{{ admin.users.length === 1 ? '' : 's' }}
      <template v-if="admin.hasFilters">matched</template>
    </template>
  </p>

  <p v-if="admin.error" class="mt-2 text-[0.85rem] text-danger" role="alert">{{ admin.error }}</p>
  <p v-else-if="admin.notice" class="mt-2 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[48rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">User</th>
          <th scope="col" class="px-4 py-3 font-medium">Role</th>
          <th scope="col" class="px-4 py-3 font-medium">Status</th>
          <th scope="col" class="px-4 py-3 font-medium">Last sign-in</th>
          <th scope="col" class="px-4 py-3 font-medium">Joined</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="user in admin.users" :key="user.user_id" class="border-b border-line-soft last:border-0">
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${user.user_id}`"
              class="block truncate font-medium text-ink hover:underline"
            >
              {{ user.username || user.email }}
            </RouterLink>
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
            {{ formatDate(user.last_login) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(user.created_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <template v-if="isSelf(user)">
              <span class="text-[0.75rem] text-ink4">You</span>
            </template>
            <template v-else>
              <button
                type="button"
                class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem]"
                @click="setRole(user, user.role === 'admin' ? 'user' : 'admin')"
              >
                {{ user.role === 'admin' ? 'Demote' : 'Make admin' }}
              </button>
              <button
                type="button"
                class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem]"
                :class="{ '!text-danger': user.is_active }"
                @click="toggleActive(user)"
              >
                {{ user.is_active ? 'Disable' : 'Enable' }}
              </button>
              <button
                type="button"
                class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem]"
                @click="signOutEverywhere(user)"
              >
                Sign out everywhere
              </button>
            </template>
          </td>
        </tr>
        <tr v-if="!admin.isLoading && !admin.users.length">
          <td colspan="6" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            <template v-if="admin.hasFilters">No users match these filters.</template>
            <template v-else>No users yet.</template>
          </td>
        </tr>
      </tbody>
    </table>
  </div>

  <AdminDialog
    v-if="showCreate"
    title="New user"
    description="Pre-provision an account. It becomes claimable when the owner signs in with this email for the first time."
    @close="showCreate = false"
  >
    <form id="admin-create-user" class="space-y-3" @submit.prevent="submitCreate">
      <label class="block">
        <span class="qt-overline">Email</span>
        <input
          v-model="createForm.email"
          type="email"
          required
          autocomplete="off"
          class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          placeholder="person@example.com"
        />
      </label>
      <label class="block">
        <span class="qt-overline">Username (optional)</span>
        <input
          v-model="createForm.username"
          type="text"
          maxlength="50"
          autocomplete="off"
          class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          placeholder="ada"
        />
      </label>
      <div class="grid gap-3 sm:grid-cols-2">
        <label class="block">
          <span class="qt-overline">Role</span>
          <select v-model="createForm.role" class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]">
            <option value="user">User</option>
            <option value="admin">Admin</option>
          </select>
        </label>
        <label class="flex items-center gap-2 self-end pb-2">
          <input v-model="createForm.is_active" type="checkbox" class="accent-lime" />
          <span class="text-[0.82rem] text-ink2">Active immediately</span>
        </label>
      </div>
      <p v-if="createError" class="text-[0.82rem] text-danger" role="alert">{{ createError }}</p>
    </form>

    <template #footer>
      <button type="button" class="qt-btn qt-btn-ghost !h-9 !text-[0.8rem]" @click="showCreate = false">
        Cancel
      </button>
      <button
        type="submit"
        form="admin-create-user"
        class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]"
        :disabled="creating"
      >
        {{ creating ? 'Creating…' : 'Create account' }}
      </button>
    </template>
  </AdminDialog>
</template>
