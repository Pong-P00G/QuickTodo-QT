import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createPinia, setActivePinia } from 'pinia'

import AdminUsers from '../views/dashboard/AdminUsers.vue'
import AdminOverview from '../views/dashboard/AdminOverview.vue'
import AdminUserDetail from '../views/dashboard/AdminUserDetail.vue'
import AdminSystem from '../views/dashboard/AdminSystem.vue'
import AdminSessions from '../views/dashboard/AdminSessions.vue'
import AdminTasks from '../views/dashboard/AdminTasks.vue'
import AdminGarden from '../views/dashboard/AdminGarden.vue'
import AdminAudit from '../views/dashboard/AdminAudit.vue'
import router from '../router'
import { useAuthStore } from '../stores/auth'
import { useAdminStore } from '../stores/admin'
import type { AuthUser } from '../lib/types'

const adminUser: AuthUser = {
  user_id: 1,
  email: 'ada@example.com',
  username: 'ada',
  photo_url: null,
  role: 'admin',
  is_active: true,
  is_verified: true,
  last_login: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

// A plain user (not an admin) with an access token so the guard sees an authenticated session.
const otherUser: AuthUser = {
  ...adminUser,
  user_id: 2,
  username: null,
  email: 'grace@example.com',
  role: 'user',
}

function makeRouter(): ReturnType<typeof createRouter> {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin', name: 'admin-overview', component: AdminOverview },
      { path: '/admin/users', name: 'admin-users', component: AdminUsers },
      { path: '/admin/users/:id', name: 'admin-user-detail', component: AdminUserDetail },
      { path: '/admin/system', name: 'admin-system', component: AdminSystem },
      { path: '/admin/sessions', name: 'admin-sessions', component: AdminSessions },
      { path: '/admin/tasks', name: 'admin-tasks', component: AdminTasks },
      { path: '/admin/garden', name: 'admin-garden', component: AdminGarden },
      { path: '/admin/audit', name: 'admin-audit', component: AdminAudit },
      { path: '/home', name: 'home', component: { template: '<div />' } },
    ],
  })
}

describe('admin RBAC', () => {
  it('redirects a non-admin away from /admin in the router guard', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore()
    // A signed-in user without the admin role.
    auth.$patch({ user: { ...adminUser, role: 'user' }, initialized: true, accessToken: 'test-token' })

    await router.push('/admin')
    await router.isReady()

    expect(router.currentRoute.value.name).toBe('home')
  })

  it('renders user rows with role and status for an admin', async () => {
    const router = makeRouter()
    router.push('/admin/users')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.users = [adminUser, otherUser]
    admin.loaded = true

    const wrapper = mount(AdminUsers, { global: { plugins: [pinia, router] } })

    const rows = wrapper.findAll('tbody tr')
    expect(rows).toHaveLength(2)
    const ownRow = rows[0]!
    const otherRow = rows[1]!
    expect(ownRow.text()).toContain('ada')
    expect(otherRow.text()).toContain('user')
    // The signed-in admin cannot modify their own row.
    expect(ownRow.text()).toContain('You')
    expect(ownRow.find('button').exists()).toBe(false)
  })

  it('updates the role through the store action', async () => {
    const router = makeRouter()
    router.push('/admin/users')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.users = [otherUser]
    admin.loaded = true
    // Mimic the real action: PATCH returns the updated row, which replaces it in the list.
    const updated: AuthUser = { ...otherUser, role: 'admin' }
    admin.updateUser = async () => {
      admin.users = [updated]
      return updated
    }

    const wrapper = mount(AdminUsers, { global: { plugins: [pinia, router] } })
    const makeAdmin = wrapper.findAll('button').find((b) => b.text() === 'Make admin')
    expect(makeAdmin).toBeDefined()
    await makeAdmin!.trigger('click')

    expect(admin.users[0]!.role).toBe('admin')
  })

  it('requests users with the active filters as query parameters', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore()
    auth.$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.filters.query = ' grace '
    admin.filters.role = 'user'
    admin.filters.status = 'disabled'

    let requested = ''
    auth.authenticatedRequest = async <T>(path: string): Promise<T> => {
      requested = path
      return [] as unknown as T
    }

    await admin.fetchUsers()

    expect(requested).toBe('/admin/users?q=grace&role=user&is_active=false')
  })

  it('shows a user footprint and account actions on the detail page', async () => {
    const router = makeRouter()
    await router.push('/admin/users/2')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.userDetail = {
      ...otherUser,
      firebase_uid: 'firebase-uid-2',
      todo_count: 12,
      open_todo_count: 5,
      completed_todo_count: 7,
      overdue_todo_count: 2,
      project_count: 3,
      tag_count: 4,
      reminder_count: 6,
    }
    admin.fetchUser = async () => admin.userDetail!

    const wrapper = mount(AdminUserDetail, { global: { plugins: [pinia, router] } })
    await router.isReady()

    expect(wrapper.text()).toContain('Workspace footprint')
    expect(wrapper.text()).toContain('12')
    expect(wrapper.text()).toContain('7 done')
    expect(wrapper.text()).toContain('firebase-uid-2')
    // Viewing another account offers the moderation actions.
    expect(wrapper.text()).toContain('Make admin')
    expect(wrapper.text()).toContain('Sign out everywhere')
  })

  it('renders the system checks from the status endpoint', async () => {
    const router = makeRouter()
    router.push('/admin/system')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.system = {
      status: 'ok',
      database_ok: true,
      database_target: 'postgresql+asyncpg://localhost:5432/todo_db',
      schema_revision: 'f4b8d2c6a1e9',
      firebase_configured: true,
      active_sessions: 2,
      uptime_seconds: 90,
      server_time: '2026-01-01T00:00:00Z',
      auto_create_schema: false,
      debug: false,
      cookie_secure: false,
      cors_origins: ['http://localhost:3000'],
    }
    admin.fetchSystem = async () => admin.system!

    const wrapper = mount(AdminSystem, { global: { plugins: [pinia, router] } })

    expect(wrapper.text()).toContain('All systems operational')
    expect(wrapper.text()).toContain('f4b8d2c6a1e9')
    expect(wrapper.text()).toContain('postgresql+asyncpg://localhost:5432/todo_db')
    expect(wrapper.text()).toContain('2 refresh tokens')
  })

  it('lists live sessions and revokes one', async () => {
    const router = makeRouter()
    router.push('/admin/sessions')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.sessions = [
      {
        refresh_token_id: 42,
        user_id: 2,
        email: 'grace@example.com',
        device_id: 'device-1',
        user_agent: 'pytest',
        created_at: '2026-01-01T00:00:00Z',
        expires_at: '2026-02-01T00:00:00Z',
      },
    ]
    admin.fetchSessions = async () => admin.sessions
    let revoked = 0
    admin.revokeSession = async () => {
      revoked += 1
      admin.sessions = []
    }

    const wrapper = mount(AdminSessions, { global: { plugins: [pinia, router] } })
    expect(wrapper.text()).toContain('grace@example.com')

    await wrapper.get('tbody button').trigger('click')

    expect(revoked).toBe(1)
    expect(admin.sessions).toHaveLength(0)
  })

  it('lists tasks for moderation with the owner', async () => {
    const router = makeRouter()
    router.push('/admin/tasks')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.tasks = [
      {
        todo_id: 9,
        user_id: 2,
        email: 'grace@example.com',
        title: 'Ship the release',
        description: null,
        is_completed: false,
        priority: 1,
        due_date: null,
        completed_at: null,
        project_id: null,
        project_name: 'Workload',
        created_at: '2026-01-01T00:00:00Z',
      },
    ]
    admin.fetchTasks = async () => admin.tasks

    const wrapper = mount(AdminTasks, { global: { plugins: [pinia, router] } })

    expect(wrapper.text()).toContain('Ship the release')
    expect(wrapper.text()).toContain('grace@example.com')
    expect(wrapper.text()).toContain('Remove')
  })

  it('renders garden stats and disables a species', async () => {
    const router = makeRouter()
    router.push('/admin/garden')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.gardenOverview = {
      species_total: 34,
      species_enabled: 30,
      biome_count: 6,
      character_count: 4,
      chapter_count: 12,
      user_profiles: 5,
      owned_species: 22,
      placements: 18,
      moments_total: 1234,
      transactions: 40,
      top_species: [{ asset_id: 'growth.oak', display_name: 'Oak', owner_count: 7 }],
      recent_transactions: [],
    }
    admin.gardenSpecies = [
      {
        asset_id: 'growth.oak',
        display_name: 'Oak',
        category: 'tree',
        rarity: 'common',
        short_description: null,
        lore: null,
        model_path: '/garden/models/growth/growth_oak.glb',
        unlock_level: 1,
        cost_moments: 10,
        cost_points: 0,
        sell_value: 2,
        is_enabled: true,
        is_starter: true,
        sort_order: 0,
        owner_count: 7,
      },
    ]
    admin.fetchGardenOverview = async () => admin.gardenOverview!
    admin.fetchGardenSpecies = async () => admin.gardenSpecies
    let toggled = ''
    admin.updateGardenSpecies = async (assetId, payload) => {
      toggled = `${assetId}:${String(payload.is_enabled)}`
      return admin.gardenSpecies[0]!
    }

    const wrapper = mount(AdminGarden, { global: { plugins: [pinia, router] } })
    expect(wrapper.text()).toContain('1234')
    expect(wrapper.text()).toContain('Oak')

    const disable = wrapper.findAll('button').find((b) => b.text() === 'Disable')
    await disable!.trigger('click')

    expect(toggled).toBe('growth.oak:false')
  })

  it('grants and lists garden species on the user detail page', async () => {
    const router = makeRouter()
    await router.push('/admin/users/2')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.userDetail = {
      ...otherUser,
      firebase_uid: 'firebase-uid-2',
      todo_count: 0,
      open_todo_count: 0,
      completed_todo_count: 0,
      overdue_todo_count: 0,
      project_count: 0,
      tag_count: 0,
      reminder_count: 0,
    }
    admin.userGarden = {
      user_id: 2,
      email: 'grace@example.com',
      has_profile: true,
      moments_total: 31,
      balance: 27,
      streak_days: 4,
      owned: [],
    }
    admin.gardenSpecies = [
      {
        asset_id: 'growth.pine',
        display_name: 'Pine',
        category: 'tree',
        rarity: 'uncommon',
        short_description: null,
        lore: null,
        model_path: '/garden/models/growth/growth_pine.glb',
        unlock_level: 5,
        cost_moments: 10,
        cost_points: 0,
        sell_value: 2,
        is_enabled: true,
        is_starter: false,
        sort_order: 0,
        owner_count: 1,
      },
    ]
    admin.fetchUser = async () => admin.userDetail!
    admin.fetchUserGarden = async () => admin.userGarden!
    admin.fetchGardenSpecies = async () => admin.gardenSpecies
    let granted = ''
    admin.grantSpecies = async (_userId, assetId) => {
      granted = assetId
    }

    const wrapper = mount(AdminUserDetail, { global: { plugins: [pinia, router] } })
    expect(wrapper.text()).toContain('31')

    await wrapper.get('select').setValue('growth.pine')
    const grantButton = wrapper.findAll('button').find((b) => b.text() === 'Grant species')
    await grantButton!.trigger('click')

    expect(granted).toBe('growth.pine')
  })

  it('sends a maintenance notice from the system page', async () => {
    const router = makeRouter()
    router.push('/admin/system')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.system = {
      status: 'ok',
      database_ok: true,
      database_target: 'postgresql+asyncpg://localhost:5432/todo_db',
      schema_revision: 'a7d9e2f4c6b8',
      firebase_configured: true,
      active_sessions: 0,
      uptime_seconds: 5,
      server_time: '2026-01-01T00:00:00Z',
      auto_create_schema: false,
      debug: false,
      cookie_secure: false,
      cors_origins: [],
    }
    admin.fetchSystem = async () => admin.system!
    let sent: { title: string; message?: string } | null = null
    admin.sendBroadcast = async (payload) => {
      sent = payload
      return { created: 2 }
    }

    const wrapper = mount(AdminSystem, { global: { plugins: [pinia, router] } })
    await wrapper.get('input[type="text"]').setValue('Maintenance tonight')
    await wrapper.get('form').trigger('submit')

    expect(sent).toEqual({ title: 'Maintenance tonight', message: undefined })
  })

  it('renders audit entries with actor and action', async () => {
    const router = makeRouter()
    router.push('/admin/audit')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.audit = [
      {
        audit_id: 4,
        actor_user_id: 1,
        actor_email: 'ada@example.com',
        action: 'user.role_change',
        target_user_id: 2,
        target_type: 'user',
        target_id: '2',
        detail: { role: 'admin' },
        created_at: '2026-01-01T00:00:00Z',
      },
    ]
    admin.fetchAudit = async () => admin.audit

    const wrapper = mount(AdminAudit, { global: { plugins: [pinia, router] } })

    expect(wrapper.text()).toContain('user.role_change')
    expect(wrapper.text()).toContain('ada@example.com')
    expect(wrapper.text()).toContain('role: admin')
  })

  it('fetches and renders workspace totals on the overview', async () => {
    const router = makeRouter()
    router.push('/admin')
    const pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore().$patch({ user: adminUser, initialized: true })
    const admin = useAdminStore()
    admin.stats = {
      total_users: 42,
      active_users: 39,
      disabled_users: 3,
      admin_users: 2,
      new_users_7d: 5,
      total_todos: 200,
      completed_todos: 150,
      overdue_todos: 4,
      active_reminders: 7,
      active_projects: 6,
    }
    admin.users = [adminUser]
    admin.loaded = true

    const wrapper = mount(AdminOverview, { global: { plugins: [pinia, router] } })

    expect(wrapper.text()).toContain('42')
    expect(wrapper.text()).toContain('75% of all tasks')
    expect(wrapper.text()).toContain('7')
    expect(wrapper.text()).toContain('ada@example.com')
  })
})
