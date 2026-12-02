import type { Todo } from './types'
import { dayKey } from './format'

const DAY_MS = 24 * 60 * 60 * 1000

export function completedInLastDays(tasks: Todo[], days = 7): number {
  const cutoff = Date.now() - (days - 1) * DAY_MS
  return tasks.filter((task) => {
    if (!task.is_completed || !task.completed_at) return false
    return new Date(task.completed_at).getTime() >= cutoff
  }).length
}

/** Consecutive days with a completion, counting back from today (or yesterday). */
export function completionStreak(tasks: Todo[], from = new Date()): number {
  const days = new Set(
    tasks
      .filter((task) => task.is_completed)
      .map((task) => dayKey(task.completed_at))
      .filter((key): key is string => key !== null),
  )
  const cursor = new Date(from)
  cursor.setHours(0, 0, 0, 0)
  if (!days.has(dayKey(cursor) ?? '')) cursor.setDate(cursor.getDate() - 1)
  let count = 0
  while (days.has(dayKey(cursor) ?? '')) {
    count += 1
    cursor.setDate(cursor.getDate() - 1)
  }
  return count
}

export function completionRate(tasks: Todo[]): number {
  if (!tasks.length) return 0
  return Math.round((tasks.filter((task) => task.is_completed).length / tasks.length) * 100)
}
