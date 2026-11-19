import { afterEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { nextTick } from 'vue'

import AuthPage from '../views/AuthPage.vue'

vi.mock('firebase/auth', () => ({ signInWithPopup: vi.fn() }))

vi.mock('../firebase', () => ({
  firebaseConfigured: true,
  firebaseApiKey: 'test-api-key',
  getFirebaseAuth: () => ({ name: 'test-auth' }),
  googleProvider: { providerId: 'google.com' },
}))

function setOnline(value: boolean): void {
  Object.defineProperty(window.navigator, 'onLine', { value, configurable: true })
}

async function mountPage() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/auth', component: AuthPage },
    ],
  })
  await router.push('/auth')
  await router.isReady()

  return mount(AuthPage, { global: { plugins: [pinia, router] } })
}

function button(wrapper: Awaited<ReturnType<typeof mountPage>>, label: string) {
  const match = wrapper.findAll('button').find((item) => item.text().includes(label))
  if (!match) throw new Error(`no button matching ${label}`)
  return match
}

afterEach(() => {
  setOnline(true)
})

describe('AuthPage offline handling', () => {
  it('shows a banner and disables sign-in when offline', async () => {
    setOnline(false)
    const wrapper = await mountPage()

    expect(wrapper.text()).toContain("You're offline")
    expect(button(wrapper, 'Continue with Google').attributes('disabled')).toBeDefined()
    expect(wrapper.get('form button[type="submit"]').attributes('disabled')).toBeDefined()
    // The demo workspace is local, so it stays available.
    expect(button(wrapper, 'demo mode').attributes('disabled')).toBeUndefined()
  })

  it('hides the banner while online', async () => {
    const wrapper = await mountPage()

    expect(wrapper.text()).not.toContain("You're offline")
    expect(button(wrapper, 'Continue with Google').attributes('disabled')).toBeUndefined()
  })

  it('reacts when the connection drops after mount', async () => {
    const wrapper = await mountPage()
    expect(wrapper.text()).not.toContain("You're offline")

    setOnline(false)
    window.dispatchEvent(new Event('offline'))
    await nextTick()

    expect(wrapper.text()).toContain("You're offline")
    expect(button(wrapper, 'Continue with Google').attributes('disabled')).toBeDefined()
  })
})
