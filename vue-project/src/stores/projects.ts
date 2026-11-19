import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import { errorMessage } from '../lib/format'
import type { Project } from '../lib/types'

export const useProjectStore = defineStore('projects', () => {
  const auth = useAuthStore()
  const projects = ref<Project[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const loaded = ref(false)

  const byId = computed(() => {
    const map = new Map<number, Project>()
    for (const project of projects.value) map.set(project.project_id, project)
    return map
  })

  async function fetchProjects(includeArchived = false): Promise<Project[]> {
    isLoading.value = true
    error.value = null
    try {
      const query = includeArchived ? '?include_archived=true' : ''
      projects.value = await auth.authenticatedRequest<Project[]>(`/projects${query}`)
      loaded.value = true
      return projects.value
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load projects')
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function createProject(payload: { project_name: string; color?: string }): Promise<Project> {
    const project = await auth.authenticatedRequest<Project>('/projects', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    projects.value = [...projects.value, project]
    return project
  }

  async function updateProject(
    projectId: number,
    payload: { project_name?: string; color?: string; archived?: boolean },
  ): Promise<Project> {
    const project = await auth.authenticatedRequest<Project>(`/projects/${projectId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    projects.value = projects.value.map((row) =>
      row.project_id === projectId ? { ...row, ...project } : row,
    )
    return project
  }

  function clearProjects(): void {
    projects.value = []
    loaded.value = false
    error.value = null
  }

  return {
    projects,
    byId,
    isLoading,
    error,
    loaded,
    fetchProjects,
    createProject,
    updateProject,
    clearProjects,
  }
})
