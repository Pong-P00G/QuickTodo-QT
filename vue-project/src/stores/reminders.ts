import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import { errorMessage } from '../lib/format'
import { showBrowserNotification } from '../lib/notifications'
import type { Reminder, ReminderCreateInput, ReminderUpdateInput } from '../lib/types'

// How often the workspace asks the API for reminders whose time has arrived.
const ALERT_POLL_MS = 20_000

export const useReminderStore = defineStore('reminders', () => {
  const auth = useAuthStore()

  const reminders = ref<Reminder[]>([])
  const alerts = ref<Reminder[]>([])
  const isLoading = ref(false)
  const isSaving = ref(false)
  const error = ref<string | null>(null)
  const loaded = ref(false)

  let pollTimer: number | null = null

  const active = computed(() => reminders.value.filter((row) => row.is_active))

  function upsert(reminder: Reminder): void {
    const exists = reminders.value.some((item) => item.reminder_id === reminder.reminder_id)
    reminders.value = exists
      ? reminders.value.map((item) =>
          item.reminder_id === reminder.reminder_id ? reminder : item,
        )
      : [...reminders.value, reminder]
  }

  async function fetchReminders(): Promise<Reminder[]> {
    isLoading.value = true
    error.value = null
    try {
      reminders.value = await auth.authenticatedRequest<Reminder[]>('/reminders')
      loaded.value = true
      return reminders.value
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load reminders')
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  /** Reminders the server just released; each one is delivered exactly once. */
  async function fetchDueReminders(): Promise<Reminder[]> {
    const rows = await auth.authenticatedRequest<Reminder[]>('/reminders/due')
    for (const row of rows) {
      upsert(row)
      if (!alerts.value.some((item) => item.reminder_id === row.reminder_id)) {
        alerts.value = [...alerts.value, row]
        showBrowserNotification(row)
      }
    }
    return rows
  }

  function dismissAlert(reminderId: number): void {
    alerts.value = alerts.value.filter((row) => row.reminder_id !== reminderId)
  }

  /** Push a fired reminder forward; the server re-arms the alert at the new time. */
  async function snoozeAlert(reminderId: number, minutes: number): Promise<Reminder> {
    const remindAt = new Date(Date.now() + minutes * 60_000).toISOString()
    const reminder = await updateReminder(reminderId, { remind_at: remindAt })
    dismissAlert(reminderId)
    return reminder
  }

  function clearAlerts(): void {
    alerts.value = []
  }

  async function pollDue(): Promise<void> {
    if (!auth.isAuthenticated) return
    try {
      await fetchDueReminders()
    } catch {
      // A failed poll is not worth a toast; the next tick tries again.
    }
  }

  /** Poll for due reminders; safe to call repeatedly. */
  function startAlertPolling(): void {
    if (pollTimer !== null) return
    void pollDue()
    pollTimer = window.setInterval(() => void pollDue(), ALERT_POLL_MS)
  }

  function stopAlertPolling(): void {
    if (pollTimer === null) return
    window.clearInterval(pollTimer)
    pollTimer = null
  }

  async function getReminder(reminderId: number): Promise<Reminder> {
    const existing = reminders.value.find((row) => row.reminder_id === reminderId)
    if (existing) return existing
    return auth.authenticatedRequest<Reminder>(`/reminders/${reminderId}`)
  }

  async function createReminder(payload: ReminderCreateInput): Promise<Reminder> {
    isSaving.value = true
    error.value = null
    try {
      const reminder = await auth.authenticatedRequest<Reminder>('/reminders', {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      upsert(reminder)
      return reminder
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to create reminder')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  async function updateReminder(
    reminderId: number,
    changes: ReminderUpdateInput,
  ): Promise<Reminder> {
    isSaving.value = true
    error.value = null
    try {
      const reminder = await auth.authenticatedRequest<Reminder>(`/reminders/${reminderId}`, {
        method: 'PATCH',
        body: JSON.stringify(changes),
      })
      upsert(reminder)
      return reminder
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to update reminder')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  async function deleteReminder(reminderId: number): Promise<void> {
    isSaving.value = true
    error.value = null
    try {
      await auth.authenticatedRequest<void>(`/reminders/${reminderId}`, { method: 'DELETE' })
      // Dismissing archives the row server-side; mirror that so it can be restored.
      reminders.value = reminders.value.map((row) =>
        row.reminder_id === reminderId ? { ...row, is_active: false } : row,
      )
      dismissAlert(reminderId)
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to delete reminder')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  function clearReminders(): void {
    reminders.value = []
    alerts.value = []
    loaded.value = false
    error.value = null
    stopAlertPolling()
  }

  return {
    reminders,
    alerts,
    active,
    isLoading,
    isSaving,
    loaded,
    error,
    fetchReminders,
    fetchDueReminders,
    dismissAlert,
    snoozeAlert,
    clearAlerts,
    startAlertPolling,
    stopAlertPolling,
    getReminder,
    createReminder,
    updateReminder,
    deleteReminder,
    clearReminders,
  }
})
