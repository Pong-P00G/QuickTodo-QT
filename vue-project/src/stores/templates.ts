import { ref } from 'vue'
import { defineStore } from 'pinia'

import type { Priority } from '../lib/types'

export interface TaskTemplate {
  id: string
  title: string
  note: string
  priority: Priority
  project_id: number | null
  uses: number
  created_at: string
}

export interface TemplateInput {
  title: string
  note?: string
  priority?: Priority
  project_id?: number | null
}

const STORAGE_KEY = 'qt-templates'

function canPersist(): boolean {
  return typeof window !== 'undefined' && typeof window.localStorage !== 'undefined'
}

function newId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function readStorage(): TaskTemplate[] {
  if (!canPersist()) return []
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(
      (row): row is TaskTemplate =>
        typeof row === 'object' &&
        row !== null &&
        typeof (row as TaskTemplate).id === 'string' &&
        typeof (row as TaskTemplate).title === 'string',
    )
  } catch {
    return []
  }
}

function writeStorage(rows: TaskTemplate[]): void {
  if (!canPersist()) return
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(rows))
  } catch {
    // Storage can be full or blocked; templates keep working for this session.
  }
}

export const useTemplateStore = defineStore('templates', () => {
  const templates = ref<TaskTemplate[]>(readStorage())

  function persist(): void {
    writeStorage(templates.value)
  }

  function addTemplate(input: TemplateInput): TaskTemplate | null {
    const title = input.title.trim()
    if (!title) return null
    const template: TaskTemplate = {
      id: newId(),
      title,
      note: input.note?.trim() ?? '',
      priority: input.priority ?? 2,
      project_id: input.project_id ?? null,
      uses: 0,
      created_at: new Date().toISOString(),
    }
    templates.value = [...templates.value, template]
    persist()
    return template
  }

  function removeTemplate(id: string): void {
    templates.value = templates.value.filter((template) => template.id !== id)
    persist()
  }

  function markUsed(id: string): void {
    templates.value = templates.value.map((template) =>
      template.id === id ? { ...template, uses: template.uses + 1 } : template,
    )
    persist()
  }

  return {
    templates,
    addTemplate,
    removeTemplate,
    markUsed,
  }
})
