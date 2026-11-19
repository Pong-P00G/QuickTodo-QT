import type { Todo } from './types'

const DAY_MS = 24 * 60 * 60 * 1000

export function pad(value: number): string {
  return String(value).padStart(2, '0')
}

export function parseDate(value: string | null | undefined): Date | null {
  if (!value) return null
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

export function startOfDay(value: Date): Date {
  const date = new Date(value)
  date.setHours(0, 0, 0, 0)
  return date
}

export function dayKey(value: string | Date | null | undefined): string | null {
  if (!value) return null
  const date = typeof value === 'string' ? parseDate(value) : value
  if (!date) return null
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function todayKey(): string {
  return dayKey(new Date()) ?? ''
}

export function isOverdue(todo: Pick<Todo, 'due_date' | 'is_completed'>): boolean {
  if (todo.is_completed) return false
  const due = parseDate(todo.due_date)
  return due !== null && due.getTime() < Date.now()
}

export function priorityLabel(priority: number): string {
  if (priority === 1) return 'High'
  if (priority === 2) return 'Medium'
  return 'Low'
}

export function formatDue(value: string | null | undefined): string {
  const date = parseDate(value)
  if (!date) return 'No date'
  const today = startOfDay(new Date())
  const target = startOfDay(date)
  const diffDays = Math.round((target.getTime() - today.getTime()) / DAY_MS)
  const time = `${pad(date.getHours())}:${pad(date.getMinutes())}`

  if (diffDays === 0) return `Today · ${time}`
  if (diffDays === 1) return `Tomorrow · ${time}`
  if (diffDays === -1) return `Yesterday · ${time}`

  const sameYear = date.getFullYear() === today.getFullYear()
  const label = date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    ...(sameYear ? {} : { year: 'numeric' }),
  })
  return `${label} · ${time}`
}

export function formatShortDate(value: string | null | undefined): string {
  const date = parseDate(value)
  if (!date) return '—'
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

export function weekdayShort(value: Date): string {
  return value.toLocaleDateString('en-US', { weekday: 'short' })
}

export function toDatetimeLocal(value: string | null | undefined): string {
  const date = parseDate(value)
  if (!date) return ''
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`
}

export function fromDatetimeLocal(value: string): string | null {
  if (!value) return null
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date.toISOString()
}

export function initials(value: string): string {
  const clean = value.trim()
  if (!clean) return 'QT'
  const parts = clean.split(/[\s@._-]+/).filter(Boolean)
  const first = parts[0]?.charAt(0) ?? 'Q'
  const second = parts.length > 1 ? parts[1]?.charAt(0) ?? '' : clean.charAt(1)
  return `${first}${second}`.toUpperCase()
}

export function greeting(date = new Date()): string {
  const hour = date.getHours()
  if (hour < 5) return 'Still up'
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
}

export function errorMessage(cause: unknown, fallback: string): string {
  if (cause instanceof Error && cause.message) return cause.message
  return fallback
}
