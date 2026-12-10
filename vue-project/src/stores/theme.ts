import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

const STORAGE_KEY = 'qt-theme'

type ThemePreference = 'light' | 'dark' | null

function readPreference(): ThemePreference {
  if (typeof window === 'undefined') return null
  try {
    const value = window.localStorage.getItem(STORAGE_KEY)
    if (value === 'dark') return 'dark'
    if (value === 'light') return 'light'
  } catch {
    // Storage can be blocked; the OS preference still applies.
  }
  return null
}

function systemPrefersDark(): boolean {
  if (typeof window === 'undefined' || !window.matchMedia) return false
  return window.matchMedia('(prefers-color-scheme: dark)').matches
}

export const useThemeStore = defineStore('theme', () => {
  const dark = ref(false)
  // null means "follow the operating system".
  const preference = ref<ThemePreference>(null)
  const followsSystem = computed(() => preference.value === null)

  let query: MediaQueryList | null = null

  function apply(): void {
    if (typeof document === 'undefined') return
    document.documentElement.classList.toggle('dark', dark.value)
    document.documentElement.style.colorScheme = dark.value ? 'dark' : 'light'
    const meta = document.querySelector('meta[name="theme-color"]')
    if (meta) meta.setAttribute('content', dark.value ? '#111c1d' : '#f1f1f3')
  }

  function onSystemChange(event: MediaQueryListEvent): void {
    if (preference.value !== null) return
    dark.value = event.matches
    apply()
  }

  function watchSystem(): void {
    if (typeof window === 'undefined' || !window.matchMedia) return
    query?.removeEventListener('change', onSystemChange)
    query = window.matchMedia('(prefers-color-scheme: dark)')
    query.addEventListener('change', onSystemChange)
  }

  function init(): void {
    preference.value = readPreference()
    dark.value = preference.value === null ? systemPrefersDark() : preference.value === 'dark'
    apply()
    watchSystem()
  }

  function setDark(value: boolean): void {
    preference.value = value ? 'dark' : 'light'
    dark.value = value
    if (typeof window !== 'undefined') {
      try {
        window.localStorage.setItem(STORAGE_KEY, preference.value)
      } catch {
        // The class still flips for this session.
      }
    }
    apply()
  }

  function toggle(): void {
    setDark(!dark.value)
  }

  function followSystem(): void {
    preference.value = null
    dark.value = systemPrefersDark()
    if (typeof window !== 'undefined') {
      try {
        window.localStorage.removeItem(STORAGE_KEY)
      } catch {
        // Storage can be blocked; the OS preference still applies.
      }
    }
    apply()
  }

  return { dark, preference, followsSystem, init, setDark, toggle, followSystem }
})
