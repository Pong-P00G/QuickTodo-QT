<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AdminDialog from '../../components/AdminDialog.vue'
import { errorMessage } from '../../lib/format'
import { useAuthStore } from '../../stores/auth'
import { useAdminStore } from '../../stores/admin'
import type { AdminUserDetail } from '../../lib/types'

const auth = useAuthStore()
const admin = useAdminStore()
const route = useRoute()
const router = useRouter()

const showEdit = ref(false)
const saving = ref(false)
const editError = ref<string | null>(null)
const momentAmount = ref<number | null>(null)
const momentReason = ref('')
const adjustingMoments = ref(false)
const momentError = ref<string | null>(null)
const editForm = reactive({
  email: '',
  username: '',
  photo_url: '',
  is_verified: false,
})

function openEdit(): void {
  const detail = user.value
  if (!detail) return
  editForm.email = detail.email
  editForm.username = detail.username ?? ''
  editForm.photo_url = detail.photo_url ?? ''
  editForm.is_verified = detail.is_verified
  editError.value = null
  showEdit.value = true
}

async function submitEdit(): Promise<void> {
  const detail = user.value
  if (!detail || !editForm.email.trim()) return
  saving.value = true
  editError.value = null
  try {
    await admin.updateUser(detail.user_id, {
      email: editForm.email.trim(),
      username: editForm.username.trim() || null,
      photo_url: editForm.photo_url.trim() || null,
      is_verified: editForm.is_verified,
    })
    showEdit.value = false
  } catch (cause) {
    editError.value = errorMessage(cause, 'Unable to save this profile')
  } finally {
    saving.value = false
  }
}

async function deleteAccount(): Promise<void> {
  const detail = user.value
  if (!detail || isSelf.value) return
  const confirmed = window.confirm(
    `Delete ${detail.email}? Every task, project, tag, reminder and garden row they own is deleted too.`,
  )
  if (!confirmed) return
  try {
    await admin.deleteUser(detail.user_id)
    void admin.fetchStats().catch(() => undefined)
    await router.push('/admin/users')
  } catch (cause) {
    admin.userDetailError = errorMessage(cause, 'Unable to delete this account')
  }
}

const userId = computed(() => Number(route.params.id))

const user = computed<AdminUserDetail | null>(() =>
  admin.userDetail?.user_id === userId.value ? admin.userDetail : null,
)

const loading = computed(() => admin.isLoadingUser || (!user.value && !admin.userDetailError))

const garden = computed(() =>
  admin.userGarden?.user_id === userId.value ? admin.userGarden : null,
)
const ownedIds = computed(
  () => new Set((garden.value?.owned ?? []).map((species) => species.asset_id)),
)
const grantable = computed(() =>
  admin.gardenSpecies.filter((row) => row.is_enabled && !ownedIds.value.has(row.asset_id)),
)
const selectedSpecies = ref('')

const counts = computed(() => {
  const detail = user.value
  return [
    {
      key: 'tasks',
      label: 'Tasks',
      value: detail?.todo_count ?? 0,
      note: `${detail?.open_todo_count ?? 0} open · ${detail?.completed_todo_count ?? 0} done`,
    },
    { key: 'open', label: 'Open', value: detail?.open_todo_count ?? 0, note: 'not completed' },
    {
      key: 'overdue',
      label: 'Overdue',
      value: detail?.overdue_todo_count ?? 0,
      note: 'past due and open',
      alert: (detail?.overdue_todo_count ?? 0) > 0,
    },
    { key: 'projects', label: 'Projects', value: detail?.project_count ?? 0, note: 'not archived' },
    { key: 'tags', label: 'Tags', value: detail?.tag_count ?? 0, note: 'personal labels' },
    {
      key: 'reminders',
      label: 'Reminders',
      value: detail?.reminder_count ?? 0,
      note: 'active',
    },
  ]
})

const isSelf = computed(() => user.value?.user_id === auth.user?.user_id)

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

async function load(): Promise<void> {
  if (!Number.isFinite(userId.value)) return
  try {
    await admin.fetchUser(userId.value)
  } catch {
    // The store exposes the message via userDetailError.
  }
}

async function setRole(): Promise<void> {
  const detail = user.value
  if (!detail || isSelf.value) return
  try {
    await admin.updateUser(detail.user_id, { role: detail.role === 'admin' ? 'user' : 'admin' })
  } catch {
    // Error text is surfaced by the store.
  }
}

async function toggleActive(): Promise<void> {
  const detail = user.value
  if (!detail || isSelf.value) return
  try {
    await admin.updateUser(detail.user_id, { is_active: !detail.is_active })
  } catch {
    // Error text is surfaced by the store.
  }
}

async function signOutEverywhere(): Promise<void> {
  const detail = user.value
  if (!detail) return
  try {
    await admin.revokeSessions(detail.user_id)
  } catch {
    // Error text is surfaced by the store.
  }
}

async function adjustMoments(): Promise<void> {
  const amount = Number(momentAmount.value)
  if (!Number.isFinite(amount) || amount === 0) {
    momentError.value = 'Enter a non-zero amount to add or remove.'
    return
  }
  adjustingMoments.value = true
  momentError.value = null
  try {
    await admin.adjustMoments(userId.value, amount, momentReason.value)
    momentAmount.value = null
    momentReason.value = ''
  } catch (cause) {
    momentError.value = errorMessage(cause, 'Unable to adjust Moments')
  } finally {
    adjustingMoments.value = false
  }
}

async function grant(): Promise<void> {
  const assetId = selectedSpecies.value
  if (!assetId) return
  try {
    await admin.grantSpecies(userId.value, assetId)
    selectedSpecies.value = ''
  } catch {
    // Error text is surfaced by the store.
  }
}

async function revoke(assetId: string): Promise<void> {
  const confirmed = window.confirm(
    'Remove this species from the player? Its growth progress, placement and equipment go with it.',
  )
  if (!confirmed) return
  try {
    await admin.removeSpecies(userId.value, assetId)
  } catch {
    // Error text is surfaced by the store.
  }
}

onMounted(() => {
  void load()
  void admin.fetchUserGarden(userId.value).catch(() => undefined)
  if (!admin.gardenSpecies.length) void admin.fetchGardenSpecies().catch(() => undefined)
})
</script>

<template>
  <RouterLink
    to="/admin/users"
    class="inline-flex items-center gap-1 text-[0.78rem] font-semibold text-ink3 hover:text-ink"
  >
    ← All users
  </RouterLink>

  <p v-if="admin.userDetailError" class="mt-4 text-[0.85rem] text-danger" role="alert">
    {{ admin.userDetailError }}
  </p>

  <div v-if="loading" class="mt-6 space-y-3">
    <div class="h-24 animate-pulse rounded-xl bg-canvas-deep" />
    <div class="grid gap-3 sm:grid-cols-3">
      <div v-for="index in 3" :key="index" class="h-28 animate-pulse rounded-xl bg-canvas-deep" />
    </div>
  </div>

  <template v-else-if="user">
    <header class="mt-4 flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0">
        <p class="qt-overline">Admin · User {{ user.user_id }}</p>
        <h1
          class="mt-1 truncate font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl"
        >
          {{ user.username || user.email }}
        </h1>
        <p class="truncate text-[0.85rem] text-ink3">{{ user.email }}</p>
        <div class="mt-2 flex flex-wrap items-center gap-2">
          <span
            class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.68rem] font-semibold uppercase tracking-[0.08em]"
            :class="user.role === 'admin' ? 'bg-lime text-ink' : 'bg-canvas-deep text-ink2'"
          >
            {{ user.role }}
          </span>
          <span
            class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.68rem] font-semibold uppercase tracking-[0.08em]"
            :class="user.is_active ? 'bg-canvas-deep text-ink2' : 'bg-danger-wash text-danger'"
          >
            {{ user.is_active ? 'Active' : 'Disabled' }}
          </span>
          <span
            v-if="!user.is_verified"
            class="inline-flex items-center rounded-full bg-canvas-deep px-2.5 py-0.5 font-mono text-[0.68rem] font-semibold uppercase tracking-[0.08em] text-ink2"
          >
            Unverified
          </span>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button type="button" class="qt-btn qt-btn-outline !h-9 !text-[0.78rem]" @click="openEdit">
          Edit profile
        </button>
        <template v-if="!isSelf">
          <button type="button" class="qt-btn qt-btn-outline !h-9 !text-[0.78rem]" @click="setRole">
            {{ user.role === 'admin' ? 'Demote to user' : 'Make admin' }}
          </button>
          <button
            type="button"
            class="qt-btn qt-btn-outline !h-9 !text-[0.78rem]"
            :class="{ '!text-danger': user.is_active }"
            @click="toggleActive"
          >
            {{ user.is_active ? 'Disable account' : 'Enable account' }}
          </button>
          <button
            type="button"
            class="qt-btn qt-btn-ghost !h-9 !text-[0.78rem]"
            @click="signOutEverywhere"
          >
            Sign out everywhere
          </button>
          <button
            type="button"
            class="qt-btn qt-btn-ghost !h-9 !text-[0.78rem] !text-danger"
            @click="deleteAccount"
          >
            Delete account
          </button>
        </template>
        <p v-else class="text-[0.75rem] text-ink4">This is your account.</p>
      </div>
    </header>

    <p v-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
      {{ admin.notice }}
    </p>

    <section class="mt-6" aria-labelledby="admin-user-footprint">
      <h2 id="admin-user-footprint" class="qt-overline">Workspace footprint</h2>
      <div class="mt-2 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <div v-for="card in counts" :key="card.key" class="qt-card p-5">
          <p class="text-[0.78rem] font-semibold text-ink2">{{ card.label }}</p>
          <p
            class="mt-2 font-display text-3xl font-semibold [font-variant-numeric:tabular-nums]"
            :class="card.alert ? 'text-danger' : 'text-ink'"
          >
            {{ card.value }}
          </p>
          <p class="mt-1 text-[0.72rem] text-ink3">{{ card.note }}</p>
        </div>
      </div>
    </section>

    <section class="mt-8" aria-labelledby="admin-user-garden">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="admin-user-garden" class="qt-overline">Garden</h2>
        <span class="font-mono text-[0.62rem] uppercase tracking-[0.06em] text-ink4">
          {{ garden?.owned.length ?? 0 }} species owned
        </span>
      </div>

      <p v-if="admin.userGardenError" class="mt-2 text-[0.85rem] text-danger" role="alert">
        {{ admin.userGardenError }}
      </p>

      <div v-else-if="!garden" class="mt-2 h-24 animate-pulse rounded-xl bg-canvas-deep" />

      <template v-else>
        <div class="mt-2 grid gap-4 sm:grid-cols-3">
          <div class="qt-card p-4">
            <p class="text-[0.78rem] font-semibold text-ink2">Moments balance</p>
            <p class="mt-1 font-display text-2xl font-semibold text-ink">
              {{ garden.balance }}
            </p>
            <p class="mt-0.5 text-[0.68rem] text-ink4">{{ garden.moments_total }} earned total</p>
          </div>
          <div class="qt-card p-4">
            <p class="text-[0.78rem] font-semibold text-ink2">Streak</p>
            <p class="mt-1 font-display text-2xl font-semibold text-ink">
              {{ garden.streak_days }}d
            </p>
          </div>
          <div class="qt-card p-4">
            <p class="text-[0.78rem] font-semibold text-ink2">Profile</p>
            <p class="mt-1 text-[0.85rem] font-semibold text-ink">
              {{ garden.has_profile ? 'Initialised' : 'Not started' }}
            </p>
          </div>
        </div>

        <form class="qt-card mt-3 flex flex-wrap items-end gap-2 p-4" @submit.prevent="adjustMoments">
          <label class="w-36">
            <span class="qt-overline">Adjust moments</span>
            <input
              v-model.number="momentAmount"
              type="number"
              step="1"
              class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
              placeholder="+25 or -10"
            />
          </label>
          <label class="min-w-0 flex-1 sm:max-w-xs">
            <span class="qt-overline">Reason</span>
            <input
              v-model="momentReason"
              type="text"
              maxlength="500"
              class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
              placeholder="Support correction"
            />
          </label>
          <button
            type="submit"
            class="qt-btn qt-btn-outline !h-9 !text-[0.78rem]"
            :disabled="adjustingMoments"
          >
            {{ adjustingMoments ? 'Adjusting…' : 'Apply' }}
          </button>
          <p v-if="momentError" class="w-full text-[0.8rem] text-danger" role="alert">
            {{ momentError }}
          </p>
        </form>

        <div class="mt-3 flex flex-wrap items-end gap-2">
          <label class="min-w-0 flex-1 sm:max-w-sm">
            <span class="sr-only">Species to grant</span>
            <select v-model="selectedSpecies" class="qt-input !h-9 !py-0 !text-[0.82rem]">
              <option value="">Choose a species to grant…</option>
              <option v-for="species in grantable" :key="species.asset_id" :value="species.asset_id">
                {{ species.display_name }} · {{ species.rarity }}
              </option>
            </select>
          </label>
          <button
            type="button"
            class="qt-btn qt-btn-outline !h-9 !text-[0.78rem]"
            :disabled="!selectedSpecies"
            @click="grant"
          >
            Grant species
          </button>
        </div>

        <div class="qt-card admin-scroll mt-3">
          <table class="w-full min-w-[36rem] border-collapse text-left text-[0.85rem]">
            <thead>
              <tr class="border-b border-line text-ink3">
                <th scope="col" class="px-4 py-3 font-medium">Species</th>
                <th scope="col" class="px-4 py-3 font-medium">Rarity</th>
                <th scope="col" class="px-4 py-3 font-medium">Acquired</th>
                <th scope="col" class="px-4 py-3 font-medium">Growth</th>
                <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="species in garden.owned"
                :key="species.asset_id"
                class="border-b border-line-soft last:border-0"
              >
                <td class="min-w-0 px-4 py-3">
                  <p class="truncate font-medium text-ink">{{ species.display_name }}</p>
                  <p class="truncate font-mono text-[0.66rem] text-ink4">{{ species.asset_id }}</p>
                </td>
                <td class="px-4 py-3 capitalize text-ink2">{{ species.rarity }}</td>
                <td class="px-4 py-3 text-ink3">
                  <span class="block">{{ species.acquisition_type }}</span>
                  <span class="text-[0.7rem] text-ink4">{{ formatDate(species.acquired_at) }}</span>
                </td>
                <td class="px-4 py-3 text-ink2 [font-variant-numeric:tabular-nums]">
                  {{ species.growth_moments }}
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right">
                  <button
                    type="button"
                    class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
                    @click="revoke(species.asset_id)"
                  >
                    Remove
                  </button>
                </td>
              </tr>
              <tr v-if="!garden.owned.length">
                <td colspan="5" class="px-4 py-8 text-center text-[0.8rem] text-ink3">
                  This player has no garden species yet.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </section>

    <section class="mt-8" aria-labelledby="admin-user-account">
      <h2 id="admin-user-account" class="qt-overline">Account</h2>
      <div class="qt-card mt-2 divide-y divide-line-soft">
        <div class="flex flex-wrap items-baseline justify-between gap-2 px-5 py-3">
          <span class="text-[0.78rem] text-ink3">Firebase UID</span>
          <span class="break-all font-mono text-[0.72rem] text-ink2">{{ user.firebase_uid }}</span>
        </div>
        <div class="flex flex-wrap items-baseline justify-between gap-2 px-5 py-3">
          <span class="text-[0.78rem] text-ink3">Joined</span>
          <span class="text-[0.8rem] text-ink2 [font-variant-numeric:tabular-nums]">
            {{ formatDate(user.created_at) }}
          </span>
        </div>
        <div class="flex flex-wrap items-baseline justify-between gap-2 px-5 py-3">
          <span class="text-[0.78rem] text-ink3">Last sign-in</span>
          <span class="text-[0.8rem] text-ink2 [font-variant-numeric:tabular-nums]">
            {{ formatDate(user.last_login) }}
          </span>
        </div>
        <div class="flex flex-wrap items-baseline justify-between gap-2 px-5 py-3">
          <span class="text-[0.78rem] text-ink3">Email verified</span>
          <span class="text-[0.8rem] text-ink2">{{ user.is_verified ? 'Yes' : 'No' }}</span>
        </div>
        <div class="flex flex-wrap items-baseline justify-between gap-2 px-5 py-3">
          <span class="text-[0.78rem] text-ink3">Last updated</span>
          <span class="text-[0.8rem] text-ink2 [font-variant-numeric:tabular-nums]">
            {{ formatDate(user.updated_at) }}
          </span>
        </div>
      </div>
    </section>
  </template>

  <div v-else class="mt-6 rounded-xl border border-line bg-surface px-5 py-8 text-center">
    <p class="text-[0.85rem] text-ink2">This user could not be loaded.</p>
    <button type="button" class="qt-btn qt-btn-outline mt-3 !h-9 !text-[0.8rem]" @click="load">
      Retry
    </button>
  </div>

  <AdminDialog
    v-if="showEdit && user"
    title="Edit profile"
    description="Changes save immediately and are written to the audit log."
    @close="showEdit = false"
  >
    <form id="admin-edit-user" class="space-y-3" @submit.prevent="submitEdit">
      <label class="block">
        <span class="qt-overline">Email</span>
        <input
          v-model="editForm.email"
          type="email"
          required
          class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
        />
      </label>
      <label class="block">
        <span class="qt-overline">Username</span>
        <input
          v-model="editForm.username"
          type="text"
          maxlength="50"
          class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          placeholder="No username"
        />
      </label>
      <label class="block">
        <span class="qt-overline">Photo URL</span>
        <input
          v-model="editForm.photo_url"
          type="url"
          maxlength="500"
          class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          placeholder="https://…"
        />
      </label>
      <label class="flex items-center gap-2">
        <input v-model="editForm.is_verified" type="checkbox" class="accent-lime" />
        <span class="text-[0.82rem] text-ink2">Email verified</span>
      </label>
      <p v-if="editError" class="text-[0.82rem] text-danger" role="alert">{{ editError }}</p>
    </form>

    <template #footer>
      <button type="button" class="qt-btn qt-btn-ghost !h-9 !text-[0.8rem]" @click="showEdit = false">
        Cancel
      </button>
      <button
        type="submit"
        form="admin-edit-user"
        class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]"
        :disabled="saving"
      >
        {{ saving ? 'Saving…' : 'Save changes' }}
      </button>
    </template>
  </AdminDialog>
</template>
