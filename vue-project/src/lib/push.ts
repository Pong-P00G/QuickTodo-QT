import { getToken } from 'firebase/messaging'

import { firebaseConfigured, firebaseWebConfig, getFirebaseMessaging } from '../firebase'
import type { useAuthStore } from '../stores/auth'

type AuthStore = ReturnType<typeof useAuthStore>

const vapidKey = (import.meta.env.VITE_FIREBASE_VAPID_KEY as string | undefined)?.trim()

/** Push needs a VAPID key from the Firebase console plus the web config. */
export const pushConfigured = Boolean(vapidKey && firebaseConfigured)

const SERVICE_WORKER_PATH = '/firebase-messaging-sw.js'

function serviceWorkerUrl(): string {
  const params = new URLSearchParams()
  const entries: Record<string, string | undefined> = {
    apiKey: firebaseWebConfig.apiKey,
    authDomain: firebaseWebConfig.authDomain,
    projectId: firebaseWebConfig.projectId,
    storageBucket: firebaseWebConfig.storageBucket,
    messagingSenderId: firebaseWebConfig.messagingSenderId,
    appId: firebaseWebConfig.appId,
  }
  for (const [key, value] of Object.entries(entries)) {
    if (value) params.set(key, value)
  }
  return `${SERVICE_WORKER_PATH}?${params.toString()}`
}

async function registerServiceWorker(): Promise<ServiceWorkerRegistration | null> {
  if (typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return null
  try {
    return await navigator.serviceWorker.register(serviceWorkerUrl())
  } catch {
    return null
  }
}

/**
 * Register this install's FCM token so the server can push due reminders while
 * the app is closed. Silently does nothing until the user has granted
 * notification permission; call {@link enablePushNotifications} for the prompt.
 */
export async function syncPushToken(auth: AuthStore): Promise<boolean> {
  if (!pushConfigured || auth.demoMode || !auth.isAuthenticated) return false
  if (typeof Notification === 'undefined' || Notification.permission !== 'granted') return false

  const messaging = getFirebaseMessaging()
  if (!messaging) return false

  try {
    const registration = await registerServiceWorker()
    const token = await getToken(messaging, {
      vapidKey,
      serviceWorkerRegistration: registration ?? undefined,
    })
    if (!token) return false

    await auth.authenticatedRequest('/devices', {
      method: 'POST',
      body: JSON.stringify({
        device_identifier: auth.getDeviceId(),
        platform: 'web',
        push_token: token,
      }),
    })
    return true
  } catch {
    // Push is best-effort; reminders still arrive through the in-app poll.
    return false
  }
}

export type PushEnableResult =
  | 'enabled'
  | 'denied'
  | 'unsupported'
  | 'unconfigured'
  | 'failed'

export function notificationPermission(): NotificationPermission | 'unsupported' {
  if (typeof Notification === 'undefined') return 'unsupported'
  return Notification.permission
}

/** Ask for permission (inside a user gesture) and register the push token. */
export async function enablePushNotifications(
  auth: AuthStore,
): Promise<PushEnableResult> {
  if (!pushConfigured) return 'unconfigured'
  if (typeof Notification === 'undefined' || !('serviceWorker' in navigator)) {
    return 'unsupported'
  }

  let permission = Notification.permission
  if (permission === 'default') permission = await Notification.requestPermission()
  if (permission !== 'granted') return 'denied'

  return (await syncPushToken(auth)) ? 'enabled' : 'failed'
}
