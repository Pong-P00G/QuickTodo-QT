import { ref } from 'vue'
import { defineStore } from 'pinia'

export type ToastTone = 'success' | 'error' | 'info'

export interface Toast {
  id: number
  message: string
  tone: ToastTone
}

export const useUiStore = defineStore('ui', () => {
  const toasts = ref<Toast[]>([])
  const taskSheetOpen = ref(false)
  const editingTaskId = ref<number | null>(null)
  const detailTaskId = ref<number | null>(null)

  let nextToastId = 1

  function dismissToast(id: number): void {
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  function notify(message: string, tone: ToastTone = 'info', timeout = 3600): void {
    const id = nextToastId++
    toasts.value = [...toasts.value, { id, message, tone }]
    window.setTimeout(() => dismissToast(id), timeout)
  }

  function openCreate(): void {
    editingTaskId.value = null
    detailTaskId.value = null
    taskSheetOpen.value = true
  }

  function openEdit(todoId: number): void {
    detailTaskId.value = null
    editingTaskId.value = todoId
    taskSheetOpen.value = true
  }

  function closeTaskSheet(): void {
    taskSheetOpen.value = false
    editingTaskId.value = null
  }

  function openDetail(todoId: number): void {
    taskSheetOpen.value = false
    editingTaskId.value = null
    detailTaskId.value = todoId
  }

  function closeDetail(): void {
    detailTaskId.value = null
  }

  function closeAllSheets(): void {
    closeTaskSheet()
    closeDetail()
  }

  return {
    toasts,
    taskSheetOpen,
    editingTaskId,
    detailTaskId,
    notify,
    dismissToast,
    openCreate,
    openEdit,
    closeTaskSheet,
    openDetail,
    closeDetail,
    closeAllSheets,
  }
})
