import { ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import { errorMessage } from '../lib/format'
import type { Tag } from '../lib/types'

export const useTagStore = defineStore('tags', () => {
  const auth = useAuthStore()
  const tags = ref<Tag[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const loaded = ref(false)

  async function fetchTags(): Promise<Tag[]> {
    isLoading.value = true
    error.value = null
    try {
      tags.value = await auth.authenticatedRequest<Tag[]>('/tags')
      loaded.value = true
      return tags.value
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load tags')
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function createTag(tagName: string): Promise<Tag> {
    const tag = await auth.authenticatedRequest<Tag>('/tags', {
      method: 'POST',
      body: JSON.stringify({ tag_name: tagName }),
    })
    tags.value = [...tags.value, { ...tag, task_count: 0 }]
    return tag
  }

  async function deleteTag(tagId: number): Promise<void> {
    await auth.authenticatedRequest<void>(`/tags/${tagId}`, { method: 'DELETE' })
    tags.value = tags.value.filter((tag) => tag.tag_id !== tagId)
  }

  function clearTags(): void {
    tags.value = []
    loaded.value = false
    error.value = null
  }

  return { tags, isLoading, error, loaded, fetchTags, createTag, deleteTag, clearTags }
})
