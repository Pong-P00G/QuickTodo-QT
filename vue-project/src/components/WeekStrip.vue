<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import QtIcon from './QtIcon.vue'
import { dayKey, todayKey, weekdayShort } from '../lib/format'

const props = withDefaults(
  defineProps<{
    modelValue: string
    taskDays?: Record<string, number>
  }>(),
  { taskDays: () => ({}) },
)

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const anchor = ref(new Date(`${props.modelValue}T00:00:00`))
const today = todayKey()

watch(
  () => props.modelValue,
  (value) => {
    anchor.value = new Date(`${value}T00:00:00`)
  },
)

function mondayOf(date: Date): Date {
  const copy = new Date(date)
  const offset = (copy.getDay() + 6) % 7
  copy.setDate(copy.getDate() - offset)
  copy.setHours(0, 0, 0, 0)
  return copy
}

const week = computed(() => {
  const start = mondayOf(anchor.value)
  return Array.from({ length: 7 }, (_, index) => {
    const day = new Date(start)
    day.setDate(start.getDate() + index)
    return day
  })
})

const monthLabel = computed(() => {
  const first = week.value[0]
  const last = week.value[6]
  if (!first || !last) return ''
  const format = (date: Date) =>
    date.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
  if (first.getMonth() === last.getMonth()) return format(first)
  return `${first.toLocaleDateString('en-US', { month: 'short' })} – ${format(last)}`
})

function shift(direction: number): void {
  const target = new Date(anchor.value)
  target.setDate(target.getDate() + direction * 7)
  emit('update:modelValue', dayKey(target) ?? props.modelValue)
}

function goToday(): void {
  emit('update:modelValue', today)
  anchor.value = new Date()
}
</script>

<template>
  <section aria-label="Choose a day">
    <div class="mb-2 flex items-center justify-between gap-3">
      <p class="font-mono text-[0.6rem] uppercase tracking-[0.08em] text-ink3">{{ monthLabel }}</p>
      <div class="flex items-center gap-0.5">
        <button
          type="button"
          class="rounded-md px-1.5 py-1 font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3 transition hover:bg-white hover:text-ink"
          @click="goToday"
        >
          Today
        </button>
        <button
          type="button"
          class="grid h-6 w-6 place-items-center rounded-md text-ink3 transition hover:bg-white hover:text-ink"
          aria-label="Previous week"
          @click="shift(-1)"
        >
          <QtIcon name="chevron-left" :size="13" />
        </button>
        <button
          type="button"
          class="grid h-6 w-6 place-items-center rounded-md text-ink3 transition hover:bg-white hover:text-ink"
          aria-label="Next week"
          @click="shift(1)"
        >
          <QtIcon name="chevron-right" :size="13" />
        </button>
      </div>
    </div>

    <div class="flex gap-1">
      <button
        v-for="day in week"
        :key="day.toISOString()"
        type="button"
        class="group flex min-h-[3.1rem] flex-1 flex-col items-center justify-center rounded-[10px] border py-1.5 transition"
        :class="
          dayKey(day) === modelValue
            ? 'border-ink bg-ink text-white shadow-1'
            : 'border-line bg-surface text-ink3 hover:border-ink4 hover:text-ink2'
        "
        :aria-pressed="dayKey(day) === modelValue"
        @click="emit('update:modelValue', dayKey(day) ?? modelValue)"
      >
        <span class="font-mono text-[0.52rem] uppercase tracking-[0.06em]">
          {{ weekdayShort(day) }}
        </span>
        <span
          class="mt-0.5 font-display text-[0.9rem] font-semibold"
          :class="dayKey(day) === modelValue ? 'text-white' : 'text-ink2'"
        >
          {{ day.getDate() }}
        </span>
        <span
          class="mt-1 h-1 w-1 rounded-full"
          :class="[
            taskDays[dayKey(day) ?? ''] ? 'opacity-100' : 'opacity-0',
            dayKey(day) === modelValue ? 'bg-lime' : 'bg-ink4',
          ]"
        />
      </button>
    </div>
  </section>
</template>
