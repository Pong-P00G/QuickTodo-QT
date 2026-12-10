import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { signInWithPopup } from 'firebase/auth'

import { ApiError, apiRequest, setDemoAdapter } from '../lib/http'
import { createDemoAdapter, DEMO_SESSION_KEY } from '../lib/demo'
import { firebaseApiKey, getFirebaseAuth, googleProvider } from '../firebase'
import type { AuthUser, TokenPair } from '../lib/types'

const ACCESS_TOKEN_KEY = 'quicktodo.accessToken'
const REFRESH_TOKEN_KEY = 'quicktodo.refreshToken'
const DEVICE_ID_KEY = 'quicktodo.deviceId'

export { firebaseConfigured } from '../firebase'

const FIREBASE_ERRORS: Record<string, string> = {
  EMAIL_NOT_FOUND: 'No account found for that email.',
  INVALID_PASSWORD: 'That password is incorrect.',
  INVALID_LOGIN_CREDENTIALS: 'Email or password is incorrect.',
  EMAIL_EXISTS: 'An account already exists for that email — sign in instead.',
  WEAK_PASSWORD: 'Use a password with at least 6 characters.',
  MISSING_PASSWORD: 'Enter your password.',
  INVALID_EMAIL: 'Enter a valid email address.',
  TOO_MANY_ATTEMPTS_TRY_LATER: 'Too many attempts. Try again in a little while.',
  OPERATION_NOT_ALLOWED: 'Email sign-in is disabled for this Firebase project.',
  USER_DISABLED: 'This account has been disabled.',
}

interface FirebaseAuthResponse {
  idToken?: string
  error?: { message?: string }
}

const OAUTH_ERRORS: Record<string, string> = {
  'popup-closed-by-user': 'Google sign-in was cancelled.',
  'cancelled-popup-request': 'Google sign-in was cancelled.',
  'popup-blocked':
    'Your browser blocked the sign-in popup. Allow popups for this site and try again.',
  'operation-not-allowed': 'Google sign-in is disabled for this Firebase project.',
  'unauthorized-domain': 'This domain is not authorized for Google sign-in in Firebase.',
  'network-request-failed': 'Cannot reach Firebase. Check your connection.',
  'account-exists-with-different-credential':
    'An account already exists for that email with a different sign-in method.',
}

function oauthErrorMessage(cause: unknown): string {
  if (cause && typeof cause === 'object' && 'code' in cause) {
    const code = String((cause as { code: unknown }).code).replace(/^auth\//, '')
    const friendly = OAUTH_ERRORS[code]
    if (friendly) return friendly
  }
  return cause instanceof Error ? cause.message : 'Google sign-in failed. Please try again.'
}

function getDeviceId(): string {
  let deviceId = localStorage.getItem(DEVICE_ID_KEY)
  if (!deviceId) {
    deviceId =
      globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`
    localStorage.setItem(DEVICE_ID_KEY, deviceId)
  }
  return deviceId
}

async function firebaseRequest(
  action: 'signInWithPassword' | 'signUp',
  email: string,
  password: string,
): Promise<string> {
  const key = firebaseApiKey
  if (!key) {
    throw new Error(
      'Firebase is not configured. Add VITE_FIREBASE_API_KEY to vue-project/.env, or use the demo workspace.',
    )
  }

  let response: Response
  try {
    response = await fetch(
      `https://identitytoolkit.googleapis.com/v1/accounts:${action}?key=${key}`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, returnSecureToken: true }),
      },
    )
  } catch {
    throw new Error('Cannot reach Firebase. Check your connection.')
  }

  const payload = (await response.json().catch(() => ({}))) as FirebaseAuthResponse
  if (!response.ok || !payload.idToken) {
    const code = payload.error?.message?.split(' ')[0] ?? 'UNKNOWN'
    throw new Error(FIREBASE_ERRORS[code] ?? 'Sign in failed. Please try again.')
  }
  return payload.idToken
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<AuthUser | null>(null)
  const accessToken = ref<string | null>(localStorage.getItem(ACCESS_TOKEN_KEY))
  const refreshToken = ref<string | null>(localStorage.getItem(REFRESH_TOKEN_KEY))
  const isLoading = ref(false)
  const initialized = ref(false)
  const demoMode = ref(false)
  const error = ref<string | null>(null)

  const isAuthenticated = computed(
    () => user.value !== null && (demoMode.value || accessToken.value !== null),
  )

  const displayName = computed(() => {
    const current = user.value
    if (!current) return 'there'
    return current.username || current.email.split('@')[0] || 'there'
  })

  function saveTokens(tokens: TokenPair): void {
    accessToken.value = tokens.access_token
    refreshToken.value = tokens.refresh_token
    localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token)
    localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token)
  }

  function clearSession(): void {
    user.value = null
    accessToken.value = null
    refreshToken.value = null
    demoMode.value = false
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
    localStorage.removeItem(DEMO_SESSION_KEY)
    setDemoAdapter(null)
  }

  async function loadUser(): Promise<AuthUser> {
    const currentUser = await apiRequest<AuthUser>(
      '/auth/me',
      {},
      accessToken.value ?? (demoMode.value ? 'demo' : null),
    )
    user.value = currentUser
    return currentUser
  }

  async function authenticatedRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
    try {
      return await apiRequest<T>(path, init, accessToken.value)
    } catch (cause) {
      const canRefresh =
        cause instanceof ApiError && cause.status === 401 && Boolean(refreshToken.value)
      if (!canRefresh || demoMode.value) throw cause
      await refreshSession()
      return apiRequest<T>(path, init, accessToken.value)
    }
  }

  async function completeFirebaseLogin(idToken: string): Promise<AuthUser> {
    // Leave demo mode before the exchange: the demo adapter would otherwise
    // answer /auth/firebase with fake tokens.
    setDemoAdapter(null)
    localStorage.removeItem(DEMO_SESSION_KEY)
    const tokens = await apiRequest<TokenPair>('/auth/firebase', {
      method: 'POST',
      body: JSON.stringify({ id_token: idToken, device_id: getDeviceId() }),
    })
    saveTokens(tokens)
    demoMode.value = false
    return loadUser()
  }

  async function signInWithGoogle(): Promise<AuthUser> {
    isLoading.value = true
    error.value = null
    try {
      const firebaseAuth = getFirebaseAuth()
      if (!firebaseAuth) {
        throw new Error(
          'Firebase is not configured. Add VITE_FIREBASE_API_KEY to vue-project/.env, or use the demo workspace.',
        )
      }
      const credential = await signInWithPopup(firebaseAuth, googleProvider)
      const idToken = await credential.user.getIdToken()
      return await completeFirebaseLogin(idToken)
    } catch (cause) {
      error.value = oauthErrorMessage(cause)
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function signIn(email: string, password: string): Promise<AuthUser> {
    isLoading.value = true
    error.value = null
    try {
      const idToken = await firebaseRequest('signInWithPassword', email.trim(), password)
      return await completeFirebaseLogin(idToken)
    } catch (cause) {
      error.value = cause instanceof Error ? cause.message : 'Unable to sign in'
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function signUp(email: string, password: string): Promise<AuthUser> {
    isLoading.value = true
    error.value = null
    try {
      const idToken = await firebaseRequest('signUp', email.trim(), password)
      return await completeFirebaseLogin(idToken)
    } catch (cause) {
      error.value = cause instanceof Error ? cause.message : 'Unable to create your account'
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function startDemo(persistSession = true): Promise<AuthUser> {
    isLoading.value = true
    error.value = null
    setDemoAdapter(createDemoAdapter())
    demoMode.value = true
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
    accessToken.value = 'demo-access-token'
    refreshToken.value = 'demo-refresh-token'
    if (persistSession) localStorage.setItem(DEMO_SESSION_KEY, '1')
    try {
      const demoUser = await loadUser()
      initialized.value = true
      return demoUser
    } finally {
      isLoading.value = false
    }
  }

  async function refreshSession(): Promise<AuthUser> {
    if (!refreshToken.value) throw new Error('No refresh token')
    const tokens = await apiRequest<TokenPair>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken.value, device_id: getDeviceId() }),
    })
    saveTokens(tokens)
    return loadUser()
  }

  async function restoreSession(): Promise<boolean> {
    if (!refreshToken.value) {
      clearSession()
      return false
    }
    isLoading.value = true
    error.value = null
    try {
      await refreshSession()
      return true
    } catch (cause) {
      clearSession()
      error.value = cause instanceof Error ? cause.message : 'Unable to restore session'
      return false
    } finally {
      isLoading.value = false
    }
  }

  let initPromise: Promise<void> | null = null

  async function init(): Promise<void> {
    if (initialized.value) return
    if (!initPromise) {
      initPromise = (async () => {
        if (localStorage.getItem(DEMO_SESSION_KEY)) {
          try {
            await startDemo(false)
          } catch {
            clearSession()
          }
        } else if (refreshToken.value) {
          await restoreSession()
        }
        initialized.value = true
      })()
    }
    await initPromise
  }

  async function logout(): Promise<void> {
    isLoading.value = true
    error.value = null
    try {
      if (accessToken.value && !demoMode.value) {
        await apiRequest('/auth/logout', { method: 'POST' }, accessToken.value)
      }
    } catch {
      // The local session is cleared regardless of the API's answer.
    } finally {
      clearSession()
      isLoading.value = false
    }
  }

  async function updateProfile(payload: Partial<Pick<AuthUser, 'username' | 'photo_url'>>): Promise<AuthUser> {
    const updated = await authenticatedRequest<AuthUser>('/me', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    user.value = updated
    return updated
  }

  return {
    user,
    accessToken,
    refreshToken,
    isLoading,
    initialized,
    demoMode,
    error,
    isAuthenticated,
    displayName,
    init,
    getDeviceId,
    signIn,
    signUp,
    signInWithGoogle,
    startDemo,
    restoreSession,
    refreshSession,
    loadUser,
    authenticatedRequest,
    logout,
    updateProfile,
  }
})
