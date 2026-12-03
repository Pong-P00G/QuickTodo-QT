import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import { errorMessage } from '../lib/format'
import type { Reminder, ReminderCreateInput, ReminderUpdateInput } from '../lib/types'

export const useReminderStore = defineStore('reminders', () => {
  const auth = useAuthStore()

  const reminders = ref<Reminder[]>([])
  const isLoading = ref(false)
  const isSaving = ref(false)
  const error = ref<string | null>(null)
  const loaded = ref(false)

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
      reminders.value = reminders.value.filter((row) => row.reminder_id !== reminderId)
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to delete reminder')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  function clearReminders(): void {
    reminders.value = []
    loaded.value = false
    error.value = null
  }

  return {
    reminders,
    active,
    isLoading,
    isSaving,
    loaded,
    error,
    fetchReminders,
    getReminder,
    createReminder,
    updateReminder,
    deleteReminder,
    clearReminders,
  }
})
