import { ref } from 'vue'
import { defineStore } from 'pinia'

export type ToastTone = 'success' | 'error' | 'info'
export type TaskView = 'list' | 'board'

export interface Toast {
  id: number
  message: string
  tone: ToastTone
}

export const useUiStore = defineStore('ui', () => {
  const toasts = ref<Toast[]>([])
  const taskView = ref<TaskView>('list')
  const taskSheetOpen = ref(false)
  const editingTaskId = ref<number | null>(null)
  const detailTaskId = ref<number | null>(null)
  const draftDueDate = ref<string | null>(null)
  const shortcutsHelpOpen = ref(false)
  // Bumped whenever a shortcut asks the navbar to focus its search field.
  const searchFocusTick = ref(0)

  function toggleShortcutsHelp(): void {
    shortcutsHelpOpen.value = !shortcutsHelpOpen.value
  }

  function requestSearchFocus(): void {
    searchFocusTick.value += 1
  }

  let nextToastId = 1

  function dismissToast(id: number): void {
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  function notify(message: string, tone: ToastTone = 'info', timeout = 3600): void {
    const id = nextToastId++
    toasts.value = [...toasts.value, { id, message, tone }]
    window.setTimeout(() => dismissToast(id), timeout)
  }

  function setTaskView(value: TaskView): void {
    taskView.value = value
  }

  function toggleTaskView(): void {
    taskView.value = taskView.value === 'list' ? 'board' : 'list'
  }

  function openCreate(dueDate: string | null = null): void {
    editingTaskId.value = null
    detailTaskId.value = null
    draftDueDate.value = dueDate
    taskSheetOpen.value = true
  }

  function openEdit(todoId: number): void {
    detailTaskId.value = null
    draftDueDate.value = null
    editingTaskId.value = todoId
    taskSheetOpen.value = true
  }

  function closeTaskSheet(): void {
    taskSheetOpen.value = false
    editingTaskId.value = null
    draftDueDate.value = null
  }

  function openDetail(todoId: number): void {
    taskSheetOpen.value = false
    editingTaskId.value = null
    draftDueDate.value = null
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
    taskView,
    setTaskView,
    toggleTaskView,
    taskSheetOpen,
    editingTaskId,
    detailTaskId,
    draftDueDate,
    notify,
    dismissToast,
    openCreate,
    openEdit,
    closeTaskSheet,
    openDetail,
    closeDetail,
    closeAllSheets,
    shortcutsHelpOpen,
    toggleShortcutsHelp,
    searchFocusTick,
    requestSearchFocus,
  }
})
