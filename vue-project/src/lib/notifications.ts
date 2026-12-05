import type { Reminder } from './types'

export function notificationsSupported(): boolean {
  return typeof window !== 'undefined' && 'Notification' in window
}

export function notificationPermission(): NotificationPermission | 'unsupported' {
  if (!notificationsSupported()) return 'unsupported'
  return Notification.permission
}

/**
 * Ask for notification permission. Call from a user gesture (e.g. saving a
 * reminder); browsers ignore silent requests.
 */
export async function requestNotificationPermission(): Promise<boolean> {
  if (!notificationsSupported()) return false
  if (Notification.permission === 'granted') return true
  if (Notification.permission === 'denied') return false
  try {
    return (await Notification.requestPermission()) === 'granted'
  } catch {
    return false
  }
}

/**
 * Show a reminder as a system notification, but only while the tab is in the
 * background — the in-app alert card covers the visible case.
 */
export function showBrowserNotification(reminder: Reminder): void {
  if (!notificationsSupported() || Notification.permission !== 'granted') return
  if (typeof document === 'undefined' || !document.hidden) return
  try {
    const notification = new Notification(reminder.title, {
      body: reminder.message ?? 'It is time for this reminder.',
      tag: `reminder-${reminder.reminder_id}`,
    })
    notification.onclick = () => {
      window.focus()
      notification.close()
    }
  } catch {
    // Some browsers only allow notifications from a service worker.
  }
}
