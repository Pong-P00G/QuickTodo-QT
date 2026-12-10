import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import { errorMessage } from '../lib/format'
import type {
  AdminAuditEntry,
  AdminBroadcastResult,
  AdminDevice,
  AdminNotification,
  AdminGardenAssetUpload,
  AdminGardenOverview,
  AdminGardenSpecies,
  AdminGardenSpeciesCreateInput,
  AdminGardenSpeciesInput,
  AdminMomentAdjustmentResult,
  AdminProject,
  AdminReminder,
  AdminRoleFilter,
  AdminSession,
  AdminStats,
  AdminStatusFilter,
  AdminSystemStatus,
  AdminTag,
  AdminTask,
  AdminTaskCreateInput,
  AdminTaskInput,
  AdminTaskStatus,
  AdminUserCreateInput,
  AdminUserDetail,
  AdminUserGarden,
  AdminUserUpdateInput,
  AuthUser,
} from '../lib/types'

export const useAdminStore = defineStore('admin', () => {
  const auth = useAuthStore()
  const users = ref<AuthUser[]>([])
  const stats = ref<AdminStats | null>(null)
  const system = ref<AdminSystemStatus | null>(null)
  const systemError = ref<string | null>(null)
  const isLoadingSystem = ref(false)
  const sessions = ref<AdminSession[]>([])
  const sessionsError = ref<string | null>(null)
  const isLoadingSessions = ref(false)
  const notifications = ref<AdminNotification[]>([])
  const notificationsError = ref<string | null>(null)
  const isLoadingNotifications = ref(false)
  const devices = ref<AdminDevice[]>([])
  const devicesError = ref<string | null>(null)
  const isLoadingDevices = ref(false)
  const tasks = ref<AdminTask[]>([])
  const tasksError = ref<string | null>(null)
  const isLoadingTasks = ref(false)
  const taskFilters = reactive<{ query: string; status: AdminTaskStatus }>({
    query: '',
    status: 'all',
  })

  const gardenOverview = ref<AdminGardenOverview | null>(null)
  const gardenError = ref<string | null>(null)
  const isLoadingGarden = ref(false)
  const gardenSpecies = ref<AdminGardenSpecies[]>([])
  const speciesError = ref<string | null>(null)
  const isLoadingSpecies = ref(false)

  const userGarden = ref<AdminUserGarden | null>(null)
  const userGardenError = ref<string | null>(null)
  const isLoadingUserGarden = ref(false)

  const audit = ref<AdminAuditEntry[]>([])
  const auditError = ref<string | null>(null)
  const isLoadingAudit = ref(false)

  const projects = ref<AdminProject[]>([])
  const projectsError = ref<string | null>(null)
  const isLoadingProjects = ref(false)
  const tags = ref<AdminTag[]>([])
  const tagsError = ref<string | null>(null)
  const isLoadingTags = ref(false)
  const reminders = ref<AdminReminder[]>([])
  const remindersError = ref<string | null>(null)
  const isLoadingReminders = ref(false)

  const userDetail = ref<AdminUserDetail | null>(null)
  const userDetailError = ref<string | null>(null)
  const isLoadingUser = ref(false)
  const isLoading = ref(false)
  const isLoadingStats = ref(false)
  const error = ref<string | null>(null)
  const notice = ref<string | null>(null)
  const loaded = ref(false)

  const filters = reactive<{
    query: string
    role: AdminRoleFilter
    status: AdminStatusFilter
  }>({ query: '', role: 'all', status: 'all' })

  const hasFilters = computed(
    () => filters.query.trim() !== '' || filters.role !== 'all' || filters.status !== 'all',
  )

  const totalUsers = computed(() => users.value.length)
  const adminCount = computed(() => users.value.filter((u) => u.role === 'admin').length)
  const disabledCount = computed(() => users.value.filter((u) => !u.is_active).length)

  function clearFilters(): void {
    filters.query = ''
    filters.role = 'all'
    filters.status = 'all'
  }

  function usersPath(): string {
    const params = new URLSearchParams()
    const query = filters.query.trim()
    if (query) params.set('q', query)
    if (filters.role !== 'all') params.set('role', filters.role)
    if (filters.status !== 'all') {
      params.set('is_active', String(filters.status === 'active'))
    }
    const suffix = params.toString()
    return suffix ? `/admin/users?${suffix}` : '/admin/users'
  }

  async function fetchUsers(options: { useFilters?: boolean } = {}): Promise<AuthUser[]> {
    isLoading.value = true
    error.value = null
    try {
      const path = options.useFilters === false ? '/admin/users' : usersPath()
      users.value = await auth.authenticatedRequest<AuthUser[]>(path)
      loaded.value = true
      return users.value
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load users')
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function createUser(payload: AdminUserCreateInput): Promise<AuthUser> {
    notice.value = null
    const created = await auth.authenticatedRequest<AuthUser>('/admin/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    users.value = [created, ...users.value]
    notice.value = `Account ${created.email} created. It is claimable on first sign-in.`
    return created
  }

  async function deleteUser(userId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/users/${userId}`, { method: 'DELETE' })
    users.value = users.value.filter((row) => row.user_id !== userId)
    if (userDetail.value?.user_id === userId) userDetail.value = null
    notice.value = 'Account deleted.'
  }

  async function fetchStats(): Promise<AdminStats> {
    isLoadingStats.value = true
    error.value = null
    try {
      stats.value = await auth.authenticatedRequest<AdminStats>('/admin/stats')
      return stats.value
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load admin statistics')
      throw cause
    } finally {
      isLoadingStats.value = false
    }
  }

  async function fetchTasks(): Promise<AdminTask[]> {
    isLoadingTasks.value = true
    tasksError.value = null
    try {
      const params = new URLSearchParams()
      const query = taskFilters.query.trim()
      if (query) params.set('q', query)
      if (taskFilters.status !== 'all') params.set('status', taskFilters.status)
      const suffix = params.toString()
      tasks.value = await auth.authenticatedRequest<AdminTask[]>(
        suffix ? `/admin/tasks?${suffix}` : '/admin/tasks',
      )
      return tasks.value
    } catch (cause) {
      tasksError.value = errorMessage(cause, 'Unable to load tasks')
      throw cause
    } finally {
      isLoadingTasks.value = false
    }
  }

  async function createTask(payload: AdminTaskCreateInput): Promise<AdminTask> {
    notice.value = null
    const created = await auth.authenticatedRequest<AdminTask>('/admin/tasks', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    tasks.value = [created, ...tasks.value]
    notice.value = 'Task added to the owner’s workspace.'
    return created
  }

  async function updateTask(todoId: number, payload: AdminTaskInput): Promise<AdminTask> {
    notice.value = null
    const updated = await auth.authenticatedRequest<AdminTask>(`/admin/tasks/${todoId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    tasks.value = tasks.value.map((row) => (row.todo_id === todoId ? updated : row))
    notice.value = 'Task updated.'
    return updated
  }

  async function removeTask(todoId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/tasks/${todoId}`, { method: 'DELETE' })
    tasks.value = tasks.value.filter((row) => row.todo_id !== todoId)
    notice.value = 'Task removed from the owner’s workspace.'
  }

  async function fetchGardenOverview(): Promise<AdminGardenOverview> {
    isLoadingGarden.value = true
    gardenError.value = null
    try {
      gardenOverview.value = await auth.authenticatedRequest<AdminGardenOverview>(
        '/admin/garden/overview',
      )
      return gardenOverview.value
    } catch (cause) {
      gardenError.value = errorMessage(cause, 'Unable to load garden statistics')
      throw cause
    } finally {
      isLoadingGarden.value = false
    }
  }

  async function fetchGardenSpecies(): Promise<AdminGardenSpecies[]> {
    isLoadingSpecies.value = true
    speciesError.value = null
    try {
      gardenSpecies.value = await auth.authenticatedRequest<AdminGardenSpecies[]>(
        '/admin/garden/species',
      )
      return gardenSpecies.value
    } catch (cause) {
      speciesError.value = errorMessage(cause, 'Unable to load the garden catalog')
      throw cause
    } finally {
      isLoadingSpecies.value = false
    }
  }

  async function updateGardenSpecies(
    assetId: string,
    payload: Partial<AdminGardenSpeciesInput>,
  ): Promise<AdminGardenSpecies> {
    notice.value = null
    const updated = await auth.authenticatedRequest<AdminGardenSpecies>(
      `/admin/garden/species/${encodeURIComponent(assetId)}`,
      { method: 'PATCH', body: JSON.stringify(payload) },
    )
    gardenSpecies.value = gardenSpecies.value.map((row) =>
      row.asset_id === assetId ? updated : row,
    )
    return updated
  }

  async function uploadGardenAssets(
    assetId: string,
    files: File[],
  ): Promise<AdminGardenAssetUpload> {
    const body = new FormData()
    body.append('asset_id', assetId)
    for (const file of files) body.append('files', file)
    return auth.authenticatedRequest<AdminGardenAssetUpload>('/admin/garden/assets', {
      method: 'POST',
      body,
    })
  }

  async function createGardenSpecies(
    payload: AdminGardenSpeciesCreateInput,
  ): Promise<AdminGardenSpecies> {
    notice.value = null
    const created = await auth.authenticatedRequest<AdminGardenSpecies>(
      '/admin/garden/species',
      { method: 'POST', body: JSON.stringify(payload) },
    )
    gardenSpecies.value = [...gardenSpecies.value, created].sort(
      (a, b) => a.sort_order - b.sort_order || a.asset_id.localeCompare(b.asset_id),
    )
    notice.value = `Species ${created.display_name} added to the catalog.`
    return created
  }

  async function deleteGardenSpecies(assetId: string): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(
      `/admin/garden/species/${encodeURIComponent(assetId)}`,
      { method: 'DELETE' },
    )
    gardenSpecies.value = gardenSpecies.value.filter((row) => row.asset_id !== assetId)
    notice.value = 'Species deleted from the catalog.'
  }

  async function fetchSystem(): Promise<AdminSystemStatus> {
    isLoadingSystem.value = true
    systemError.value = null
    try {
      system.value = await auth.authenticatedRequest<AdminSystemStatus>('/admin/system')
      return system.value
    } catch (cause) {
      systemError.value = errorMessage(cause, 'Unable to load system status')
      throw cause
    } finally {
      isLoadingSystem.value = false
    }
  }

  async function fetchSessions(search = ''): Promise<AdminSession[]> {
    isLoadingSessions.value = true
    sessionsError.value = null
    try {
      const query = search.trim()
      const path = query
        ? `/admin/sessions?q=${encodeURIComponent(query)}`
        : '/admin/sessions'
      sessions.value = await auth.authenticatedRequest<AdminSession[]>(path)
      return sessions.value
    } catch (cause) {
      sessionsError.value = errorMessage(cause, 'Unable to load sessions')
      throw cause
    } finally {
      isLoadingSessions.value = false
    }
  }

  async function revokeSession(refreshTokenId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/sessions/${refreshTokenId}`, {
      method: 'DELETE',
    })
    sessions.value = sessions.value.filter((row) => row.refresh_token_id !== refreshTokenId)
    notice.value = 'Session signed out.'
  }

  async function fetchNotifications(search = '', unreadOnly = false): Promise<AdminNotification[]> {
    isLoadingNotifications.value = true
    notificationsError.value = null
    try {
      const params = new URLSearchParams()
      const query = search.trim()
      if (query) params.set('q', query)
      if (unreadOnly) params.set('unread_only', 'true')
      const suffix = params.toString()
      notifications.value = await auth.authenticatedRequest<AdminNotification[]>(
        suffix ? `/admin/notifications?${suffix}` : '/admin/notifications',
      )
      return notifications.value
    } catch (cause) {
      notificationsError.value = errorMessage(cause, 'Unable to load notifications')
      throw cause
    } finally {
      isLoadingNotifications.value = false
    }
  }

  async function removeNotification(notificationId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/notifications/${notificationId}`, {
      method: 'DELETE',
    })
    notifications.value = notifications.value.filter(
      (row) => row.notification_id !== notificationId,
    )
    notice.value = 'Notification deleted from the recipient’s inbox.'
  }

  async function fetchDevices(search = ''): Promise<AdminDevice[]> {
    isLoadingDevices.value = true
    devicesError.value = null
    try {
      const query = search.trim()
      const path = query ? `/admin/devices?q=${encodeURIComponent(query)}` : '/admin/devices'
      devices.value = await auth.authenticatedRequest<AdminDevice[]>(path)
      return devices.value
    } catch (cause) {
      devicesError.value = errorMessage(cause, 'Unable to load devices')
      throw cause
    } finally {
      isLoadingDevices.value = false
    }
  }

  async function removeDevice(deviceId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/devices/${deviceId}`, {
      method: 'DELETE',
    })
    devices.value = devices.value.filter((row) => row.device_id !== deviceId)
    notice.value = 'Device unregistered. Its push token is gone.'
  }

  async function fetchUserGarden(userId: number): Promise<AdminUserGarden> {
    isLoadingUserGarden.value = true
    userGardenError.value = null
    try {
      const garden = await auth.authenticatedRequest<AdminUserGarden>(
        `/admin/users/${userId}/garden`,
      )
      userGarden.value = garden
      return garden
    } catch (cause) {
      userGardenError.value = errorMessage(cause, 'Unable to load this player’s garden')
      throw cause
    } finally {
      isLoadingUserGarden.value = false
    }
  }

  async function adjustMoments(
    userId: number,
    amount: number,
    reason: string,
  ): Promise<AdminMomentAdjustmentResult> {
    notice.value = null
    const result = await auth.authenticatedRequest<AdminMomentAdjustmentResult>(
      `/admin/users/${userId}/garden/moments`,
      { method: 'POST', body: JSON.stringify({ amount, reason: reason.trim() || null }) },
    )
    await fetchUserGarden(userId)
    notice.value = `Moments adjusted by ${amount > 0 ? '+' : ''}${amount}. New balance: ${result.balance}.`
    return result
  }

  async function grantSpecies(userId: number, assetId: string): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest(`/admin/users/${userId}/garden/species`, {
      method: 'POST',
      body: JSON.stringify({ species_asset_id: assetId }),
    })
    await fetchUserGarden(userId)
    notice.value = 'Species granted.'
  }

  async function removeSpecies(userId: number, assetId: string): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest(
      `/admin/users/${userId}/garden/species/${encodeURIComponent(assetId)}`,
      { method: 'DELETE' },
    )
    await fetchUserGarden(userId)
    notice.value = 'Species removed from this player.'
  }

  async function fetchProjects(search = ''): Promise<AdminProject[]> {
    isLoadingProjects.value = true
    projectsError.value = null
    try {
      const query = search.trim()
      const path = query ? `/admin/projects?q=${encodeURIComponent(query)}` : '/admin/projects'
      projects.value = await auth.authenticatedRequest<AdminProject[]>(path)
      return projects.value
    } catch (cause) {
      projectsError.value = errorMessage(cause, 'Unable to load projects')
      throw cause
    } finally {
      isLoadingProjects.value = false
    }
  }

  async function removeProject(projectId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/projects/${projectId}`, {
      method: 'DELETE',
    })
    projects.value = projects.value.filter((row) => row.project_id !== projectId)
    notice.value = 'Project deleted. Its tasks were kept and unlinked.'
  }

  async function fetchTags(search = ''): Promise<AdminTag[]> {
    isLoadingTags.value = true
    tagsError.value = null
    try {
      const query = search.trim()
      const path = query ? `/admin/tags?q=${encodeURIComponent(query)}` : '/admin/tags'
      tags.value = await auth.authenticatedRequest<AdminTag[]>(path)
      return tags.value
    } catch (cause) {
      tagsError.value = errorMessage(cause, 'Unable to load tags')
      throw cause
    } finally {
      isLoadingTags.value = false
    }
  }

  async function removeTag(tagId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/tags/${tagId}`, { method: 'DELETE' })
    tags.value = tags.value.filter((row) => row.tag_id !== tagId)
    notice.value = 'Tag deleted and removed from its tasks.'
  }

  async function fetchReminders(search = ''): Promise<AdminReminder[]> {
    isLoadingReminders.value = true
    remindersError.value = null
    try {
      const query = search.trim()
      const path = query
        ? `/admin/reminders?q=${encodeURIComponent(query)}`
        : '/admin/reminders'
      reminders.value = await auth.authenticatedRequest<AdminReminder[]>(path)
      return reminders.value
    } catch (cause) {
      remindersError.value = errorMessage(cause, 'Unable to load reminders')
      throw cause
    } finally {
      isLoadingReminders.value = false
    }
  }

  async function removeReminder(reminderId: number): Promise<void> {
    notice.value = null
    await auth.authenticatedRequest<void>(`/admin/reminders/${reminderId}`, {
      method: 'DELETE',
    })
    reminders.value = reminders.value.filter((row) => row.reminder_id !== reminderId)
    notice.value = 'Reminder deleted.'
  }

  async function fetchAudit(action = ''): Promise<AdminAuditEntry[]> {
    isLoadingAudit.value = true
    auditError.value = null
    try {
      const suffix = action.trim() ? `?action=${encodeURIComponent(action.trim())}` : ''
      audit.value = await auth.authenticatedRequest<AdminAuditEntry[]>(
        `/admin/audit${suffix}`,
      )
      return audit.value
    } catch (cause) {
      auditError.value = errorMessage(cause, 'Unable to load the audit log')
      throw cause
    } finally {
      isLoadingAudit.value = false
    }
  }

  async function sendBroadcast(payload: {
    title: string
    message?: string
  }): Promise<AdminBroadcastResult> {
    notice.value = null
    const result = await auth.authenticatedRequest<AdminBroadcastResult>(
      '/admin/broadcast',
      { method: 'POST', body: JSON.stringify(payload) },
    )
    notice.value = `Notice sent to ${result.created} active account${
      result.created === 1 ? '' : 's'
    }.`
    return result
  }

  async function fetchUser(userId: number): Promise<AdminUserDetail> {
    isLoadingUser.value = true
    userDetailError.value = null
    try {
      const detail = await auth.authenticatedRequest<AdminUserDetail>(
        `/admin/users/${userId}`,
      )
      userDetail.value = detail
      return detail
    } catch (cause) {
      userDetailError.value = errorMessage(cause, 'Unable to load this user')
      throw cause
    } finally {
      isLoadingUser.value = false
    }
  }

  async function updateUser(
    userId: number,
    payload: AdminUserUpdateInput,
  ): Promise<AuthUser> {
    const updated = await auth.authenticatedRequest<AuthUser>(`/admin/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    users.value = users.value.map((u) => (u.user_id === userId ? updated : u))
    if (userDetail.value?.user_id === userId) {
      userDetail.value = { ...userDetail.value, ...updated }
    }
    return updated
  }

  async function revokeSessions(userId: number): Promise<number> {
    notice.value = null
    const result = await auth.authenticatedRequest<{ revoked: number }>(
      `/admin/users/${userId}/revoke-sessions`,
      { method: 'POST' },
    )
    const count = result.revoked
    notice.value =
      count === 0
        ? 'No active sessions to sign out.'
        : `Signed out of ${count} session${count === 1 ? '' : 's'}.`
    return count
  }

  return {
    users,
    stats,
    system,
    systemError,
    isLoadingSystem,
    tasks,
    tasksError,
    isLoadingTasks,
    taskFilters,
    gardenOverview,
    gardenError,
    isLoadingGarden,
    gardenSpecies,
    speciesError,
    isLoadingSpecies,
    sessions,
    sessionsError,
    isLoadingSessions,
    notifications,
    notificationsError,
    isLoadingNotifications,
    devices,
    devicesError,
    isLoadingDevices,
    userGarden,
    userGardenError,
    isLoadingUserGarden,
    audit,
    auditError,
    isLoadingAudit,
    projects,
    projectsError,
    isLoadingProjects,
    tags,
    tagsError,
    isLoadingTags,
    reminders,
    remindersError,
    isLoadingReminders,
    userDetail,
    userDetailError,
    isLoadingUser,
    isLoading,
    isLoadingStats,
    error,
    notice,
    loaded,
    filters,
    hasFilters,
    totalUsers,
    adminCount,
    disabledCount,
    clearFilters,
    fetchUsers,
    createUser,
    deleteUser,
    fetchStats,
    fetchTasks,
    createTask,
    updateTask,
    removeTask,
    fetchGardenOverview,
    fetchGardenSpecies,
    uploadGardenAssets,
    createGardenSpecies,
    updateGardenSpecies,
    deleteGardenSpecies,
    fetchSystem,
    fetchSessions,
    revokeSession,
    fetchNotifications,
    removeNotification,
    fetchDevices,
    removeDevice,
    fetchUserGarden,
    adjustMoments,
    grantSpecies,
    removeSpecies,
    fetchProjects,
    removeProject,
    fetchTags,
    removeTag,
    fetchReminders,
    removeReminder,
    fetchAudit,
    sendBroadcast,
    fetchUser,
    updateUser,
    revokeSessions,
  }
})
