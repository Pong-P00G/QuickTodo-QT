import { ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import { errorMessage } from '../lib/format'
import type { InsightsSummary } from '../lib/types'

export type InsightRange = '7d' | '30d'

export const useInsightsStore = defineStore('insights', () => {
  const auth = useAuthStore()
  const summary = ref<InsightsSummary | null>(null)
  const range = ref<InsightRange>('7d')
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  async function fetchSummary(nextRange: InsightRange = range.value): Promise<InsightsSummary> {
    range.value = nextRange
    isLoading.value = true
    error.value = null
    try {
      const data = await auth.authenticatedRequest<InsightsSummary>(
        `/insights/summary?range=${nextRange}`,
      )
      summary.value = data
      return data
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load insights')
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  function reset(): void {
    summary.value = null
    range.value = '7d'
    error.value = null
  }

  return { summary, range, isLoading, error, fetchSummary, reset }
})
