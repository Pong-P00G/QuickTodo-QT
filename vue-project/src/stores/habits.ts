import { ref } from 'vue'
import { defineStore } from 'pinia'

import { dayKey, startOfDay } from '../lib/format'

export interface Habit {
  id: string
  name: string
  created_at: string
  checkins: Record<string, boolean>
}

const STORAGE_KEY = 'qt-habits'

function canPersist(): boolean {
  return typeof window !== 'undefined' && typeof window.localStorage !== 'undefined'
}

function readStorage(): Habit[] {
  if (!canPersist()) return []
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(
      (row): row is Habit =>
        typeof row === 'object' &&
        row !== null &&
        typeof (row as Habit).id === 'string' &&
        typeof (row as Habit).name === 'string' &&
        typeof (row as Habit).checkins === 'object' &&
        (row as Habit).checkins !== null,
    )
  } catch {
    return []
  }
}

function writeStorage(rows: Habit[]): void {
  if (!canPersist()) return
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(rows))
  } catch {
    // Storage can be full or blocked; habits keep working for this session.
  }
}

export function habitStreak(checkins: Record<string, boolean>, from = new Date()): number {
  const cursor = startOfDay(from)
  if (!checkins[dayKey(cursor) ?? '']) cursor.setDate(cursor.getDate() - 1)
  let streak = 0
  while (checkins[dayKey(cursor) ?? '']) {
    streak += 1
    cursor.setDate(cursor.getDate() - 1)
  }
  return streak
}

function newId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

export const useHabitStore = defineStore('habits', () => {
  const habits = ref<Habit[]>(readStorage())

  function persist(): void {
    writeStorage(habits.value)
  }

  function addHabit(name: string): Habit | null {
    const clean = name.trim()
    if (!clean) return null
    const habit: Habit = {
      id: newId(),
      name: clean,
      created_at: new Date().toISOString(),
      checkins: {},
    }
    habits.value = [...habits.value, habit]
    persist()
    return habit
  }

  function removeHabit(id: string): void {
    habits.value = habits.value.filter((habit) => habit.id !== id)
    persist()
  }

  function renameHabit(id: string, name: string): void {
    const clean = name.trim()
    if (!clean) return
    habits.value = habits.value.map((habit) =>
      habit.id === id ? { ...habit, name: clean } : habit,
    )
    persist()
  }

  function toggleCheckin(id: string, dateKey: string): void {
    habits.value = habits.value.map((habit) => {
      if (habit.id !== id) return habit
      const checkins = { ...habit.checkins }
      if (checkins[dateKey]) delete checkins[dateKey]
      else checkins[dateKey] = true
      return { ...habit, checkins }
    })
    persist()
  }

  function isChecked(id: string, dateKey: string): boolean {
    return habits.value.find((habit) => habit.id === id)?.checkins[dateKey] === true
  }

  return {
    habits,
    addHabit,
    removeHabit,
    renameHabit,
    toggleCheckin,
    isChecked,
  }
})
