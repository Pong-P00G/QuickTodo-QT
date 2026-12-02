import { ref } from 'vue'
import { defineStore } from 'pinia'

import { useAuthStore } from './auth'
import type {
  Priority,
  StatusFilter,
  Subtask,
  Todo,
  TodoCreateInput,
  TodoFilters,
  TodoUpdateInput,
} from '../lib/types'
import { errorMessage } from '../lib/format'

function sortTasks(rows: Todo[]): Todo[] {
  return [...rows].sort((a, b) => {
    if (!a.due_date && !b.due_date) return b.created_at.localeCompare(a.created_at)
    if (!a.due_date) return 1
    if (!b.due_date) return -1
    return a.due_date.localeCompare(b.due_date) || b.created_at.localeCompare(a.created_at)
  })
}

export const useTaskStore = defineStore('tasks', () => {
  const auth = useAuthStore()

  const tasks = ref<Todo[]>([])
  const subtasksByTask = ref<Record<number, Subtask[]>>({})
  const isLoading = ref(false)
  const isSaving = ref(false)
  const loaded = ref(false)
  const error = ref<string | null>(null)

  function upsert(task: Todo): void {
    const exists = tasks.value.some((item) => item.todo_id === task.todo_id)
    tasks.value = sortTasks(
      exists
        ? tasks.value.map((item) => (item.todo_id === task.todo_id ? task : item))
        : [...tasks.value, task],
    )
  }

  function subtasksFor(todoId: number): Subtask[] {
    return subtasksByTask.value[todoId] ?? []
  }

  function setSubtasks(todoId: number, rows: Subtask[]): void {
    subtasksByTask.value = { ...subtasksByTask.value, [todoId]: rows }
  }

  async function fetchTasks(filters: TodoFilters = {}): Promise<Todo[]> {
    isLoading.value = true
    error.value = null
    try {
      const params = new URLSearchParams()
      for (const [key, value] of Object.entries(filters)) {
        if (value === undefined || value === '') continue
        params.set(key, Array.isArray(value) ? value.join(',') : String(value))
      }
      const query = params.size ? `?${params.toString()}` : ''
      tasks.value = sortTasks(await auth.authenticatedRequest<Todo[]>(`/todos${query}`))
      loaded.value = true
      return tasks.value
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load tasks')
      throw cause
    } finally {
      isLoading.value = false
    }
  }

  async function fetchTask(todoId: number): Promise<Todo> {
    const task = await auth.authenticatedRequest<Todo>(`/todos/${todoId}`)
    upsert(task)
    return task
  }

  async function createTask(payload: TodoCreateInput): Promise<Todo> {
    isSaving.value = true
    error.value = null
    try {
      const task = await auth.authenticatedRequest<Todo>('/todos', {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      upsert(task)
      return task
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to create task')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  async function updateTask(todoId: number, changes: TodoUpdateInput): Promise<Todo> {
    isSaving.value = true
    error.value = null
    try {
      const task = await auth.authenticatedRequest<Todo>(`/todos/${todoId}`, {
        method: 'PATCH',
        body: JSON.stringify(changes),
      })
      upsert(task)
      return task
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to update task')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  async function toggleTask(todoId: number): Promise<void> {
    const task = tasks.value.find((item) => item.todo_id === todoId)
    if (!task) return

    const nextCompleted = !task.is_completed
    const previousCompletedAt = task.completed_at
    task.is_completed = nextCompleted
    task.completed_at = nextCompleted ? new Date().toISOString() : null

    try {
      const saved = await auth.authenticatedRequest<Todo>(`/todos/${todoId}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_completed: nextCompleted }),
      })
      upsert(saved)
    } catch (cause) {
      task.is_completed = !nextCompleted
      task.completed_at = previousCompletedAt
      throw cause
    }
  }

  async function deleteTask(todoId: number): Promise<void> {
    isSaving.value = true
    error.value = null
    try {
      await auth.authenticatedRequest<void>(`/todos/${todoId}`, { method: 'DELETE' })
      tasks.value = tasks.value.filter((task) => task.todo_id !== todoId)
      const next = { ...subtasksByTask.value }
      delete next[todoId]
      subtasksByTask.value = next
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to delete task')
      throw cause
    } finally {
      isSaving.value = false
    }
  }

  async function fetchSubtasks(todoId: number): Promise<Subtask[]> {
    try {
      const rows = await auth.authenticatedRequest<Subtask[]>(`/todos/${todoId}/subtasks`)
      setSubtasks(todoId, rows)
      return rows
    } catch (cause) {
      error.value = errorMessage(cause, 'Unable to load subtasks')
      throw cause
    }
  }

  async function fetchSubtasksFor(todoIds: number[]): Promise<void> {
    const missing = todoIds.filter((todoId) => !(todoId in subtasksByTask.value))
    await Promise.all(
      missing.map(async (todoId) => {
        try {
          const rows = await auth.authenticatedRequest<Subtask[]>(`/todos/${todoId}/subtasks`)
          setSubtasks(todoId, rows)
        } catch {
          // Progress is an enhancement — a missing subtask list should not break the card.
        }
      }),
    )
  }

  async function createSubtask(todoId: number, title: string): Promise<Subtask> {
    const row = await auth.authenticatedRequest<Subtask>(`/todos/${todoId}/subtasks`, {
      method: 'POST',
      body: JSON.stringify({ title }),
    })
    setSubtasks(todoId, [...subtasksFor(todoId), row])
    return row
  }

  async function toggleSubtask(subtask: Subtask): Promise<void> {
    const updated = await auth.authenticatedRequest<Subtask>(`/subtasks/${subtask.subtask_id}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_completed: !subtask.is_completed }),
    })
    setSubtasks(
      subtask.todo_id,
      subtasksFor(subtask.todo_id).map((row) =>
        row.subtask_id === updated.subtask_id ? updated : row,
      ),
    )
  }

  async function deleteSubtask(subtask: Subtask): Promise<void> {
    await auth.authenticatedRequest<void>(`/subtasks/${subtask.subtask_id}`, { method: 'DELETE' })
    setSubtasks(
      subtask.todo_id,
      subtasksFor(subtask.todo_id).filter((row) => row.subtask_id !== subtask.subtask_id),
    )
  }

  async function attachTag(todoId: number, tagId: number): Promise<void> {
    await auth.authenticatedRequest(`/todos/${todoId}/tags/${tagId}`, { method: 'POST' })
  }

  async function detachTag(todoId: number, tagId: number): Promise<void> {
    await auth.authenticatedRequest<void>(`/todos/${todoId}/tags/${tagId}`, { method: 'DELETE' })
  }

  function priorityOf(todoId: number): Priority {
    return tasks.value.find((task) => task.todo_id === todoId)?.priority ?? 2
  }

  function clearTasks(): void {
    tasks.value = []
    subtasksByTask.value = {}
    loaded.value = false
    error.value = null
  }

  return {
    tasks,
    isLoading,
    isSaving,
    loaded,
    error,
    fetchTasks,
    fetchTask,
    createTask,
    updateTask,
    toggleTask,
    deleteTask,
    subtasksFor,
    fetchSubtasks,
    fetchSubtasksFor,
    createSubtask,
    toggleSubtask,
    deleteSubtask,
    attachTag,
    detachTag,
    priorityOf,
    clearTasks,
  }
})

export type { StatusFilter }
