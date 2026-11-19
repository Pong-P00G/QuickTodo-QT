import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { signInWithPopup } from 'firebase/auth'

import { useAuthStore } from '../stores/auth'
import { setDemoAdapter } from '../lib/http'
import { DEMO_SESSION_KEY } from '../lib/demo'
import type { AuthUser, TokenPair } from '../lib/types'

vi.mock('firebase/auth', () => ({ signInWithPopup: vi.fn() }))

vi.mock('../firebase', () => ({
  firebaseConfigured: true,
  firebaseApiKey: 'test-api-key',
  getFirebaseAuth: () => ({ name: 'test-auth' }),
  googleProvider: { providerId: 'google.com' },
}))

const TOKENS: TokenPair = {
  access_token: 'access-token',
  refresh_token: 'refresh-token',
  token_type: 'bearer',
  expires_in: 900,
}

const USER: AuthUser = {
  user_id: 7,
  email: 'ada@example.com',
  username: null,
  photo_url: 'https://lh3.googleusercontent.com/a/photo',
  role: 'user',
  is_active: true,
  is_verified: true,
  last_login: '2026-11-20T09:00:00Z',
  created_at: '2026-11-01T09:00:00Z',
  updated_at: '2026-11-20T09:00:00Z',
}

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

function googleCredential(idToken = 'google-id-token') {
  return {
    user: { getIdToken: vi.fn(async () => idToken) },
  } as unknown as Awaited<ReturnType<typeof signInWithPopup>>
}

/** Serve the two endpoints the Google exchange touches; 404 anything else. */
function mockApi(): void {
  fetchMock.mockImplementation(async (input: unknown) => {
    const url = String(input)
    if (url.endsWith('/auth/firebase')) return jsonResponse(TOKENS)
    if (url.endsWith('/auth/me')) return jsonResponse(USER)
    return jsonResponse({ detail: 'not found' }, 404)
  })
}

let fetchMock: ReturnType<typeof vi.fn>

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  setDemoAdapter(null)
  fetchMock = vi.fn()
  vi.stubGlobal('fetch', fetchMock)
  vi.mocked(signInWithPopup).mockReset()
})

afterEach(() => {
  setDemoAdapter(null)
  vi.unstubAllGlobals()
})

describe('Google sign-in', () => {
  it('exchanges the Google ID token for API tokens and loads the user', async () => {
    vi.mocked(signInWithPopup).mockResolvedValue(googleCredential())
    mockApi()

    const auth = useAuthStore()
    const user = await auth.signInWithGoogle()

    expect(signInWithPopup).toHaveBeenCalledTimes(1)
    expect(user.email).toBe(USER.email)
    expect(auth.user?.photo_url).toBe(USER.photo_url)
    expect(auth.isAuthenticated).toBe(true)
    expect(auth.demoMode).toBe(false)

    const exchange = fetchMock.mock.calls.find(([url]) => String(url).endsWith('/auth/firebase'))
    expect(exchange).toBeDefined()
    expect(JSON.parse(String(exchange?.[1]?.body))).toMatchObject({
      id_token: 'google-id-token',
    })
    expect(localStorage.getItem('quicktodo.accessToken')).toBe(TOKENS.access_token)
    expect(localStorage.getItem('quicktodo.refreshToken')).toBe(TOKENS.refresh_token)
  })

  it('leaves demo mode before exchanging, so demo tokens are never kept', async () => {
    const auth = useAuthStore()
    await auth.startDemo()
    expect(auth.demoMode).toBe(true)
    expect(auth.accessToken).toBe('demo-access-token')
    expect(fetchMock).not.toHaveBeenCalled()

    vi.mocked(signInWithPopup).mockResolvedValue(googleCredential('google-id-token'))
    mockApi()

    await auth.signInWithGoogle()

    expect(fetchMock).toHaveBeenCalled()
    expect(auth.demoMode).toBe(false)
    expect(auth.accessToken).toBe(TOKENS.access_token)
    expect(auth.user?.email).toBe(USER.email)
    expect(localStorage.getItem(DEMO_SESSION_KEY)).toBeNull()
    expect(localStorage.getItem('quicktodo.accessToken')).toBe(TOKENS.access_token)
  })

  it('surfaces a friendly message when the popup is closed', async () => {
    vi.mocked(signInWithPopup).mockRejectedValue(
      Object.assign(new Error('Firebase: Error (auth/popup-closed-by-user).'), {
        code: 'auth/popup-closed-by-user',
      }),
    )

    const auth = useAuthStore()
    await expect(auth.signInWithGoogle()).rejects.toThrow()

    expect(auth.error).toBe('Google sign-in was cancelled.')
    expect(auth.isLoading).toBe(false)
    expect(auth.isAuthenticated).toBe(false)
    expect(fetchMock).not.toHaveBeenCalled()
  })
})
