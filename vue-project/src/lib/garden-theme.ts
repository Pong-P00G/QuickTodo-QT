import { ref } from 'vue'

const STORAGE_KEY = 'garden-theme'

function initialDark(): boolean {
  if (typeof window === 'undefined') return false
  return window.localStorage.getItem(STORAGE_KEY) === 'dark'
}

const dark = ref(initialDark())

export function useGardenTheme() {
  function toggle() {
    dark.value = !dark.value
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEY, dark.value ? 'dark' : 'light')
    }
  }

  return { dark, toggle }
}
