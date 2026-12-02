<script setup lang="ts">
import { computed, ref } from 'vue'

import QtIcon from '../components/QtIcon.vue'
import WorkspaceLayout from '../layouts/WorkspaceLayout.vue'
import { useHabitStore, habitStreak } from '../stores/habits'
import { useUiStore } from '../stores/ui'
import { dayKey, todayKey } from '../lib/format'

const habits = useHabitStore()
const ui = useUiStore()

const draft = ref('')
const today = todayKey()

const week = computed(() => {
  const start = new Date()
  start.setHours(0, 0, 0, 0)
  const offset = (start.getDay() + 6) % 7
  start.setDate(start.getDate() - offset)

  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(start)
    date.setDate(start.getDate() + index)
    return {
      key: dayKey(date) ?? '',
      weekday: date.toLocaleDateString('en-US', { weekday: 'narrow' }),
      day: date.getDate(),
      isToday: (dayKey(date) ?? '') === today,
    }
  })
})

const todayDone = computed(
  () => habits.habits.filter((habit) => habit.checkins[today]).length,
)

const bestStreak = computed(() =>
  habits.habits.reduce((best, habit) => Math.max(best, habitStreak(habit.checkins)), 0),
)

const weekTotal = computed(() =>
  habits.habits.reduce(
    (total, habit) =>
      total + week.value.filter((day) => habit.checkins[day.key]).length,
    0,
  ),
)

function submitHabit(): void {
  const habit = habits.addHabit(draft.value)
  if (!habit) {
    ui.notify('Give the habit a name first', 'error')
    return
  }
  draft.value = ''
  ui.notify('Habit added')
}

function removeHabit(id: string, name: string): void {
  habits.removeHabit(id)
  ui.notify(`Removed ${name}`, 'info')
}
</script>

<template>
  <WorkspaceLayout
    overline="Small loops"
    title="Habits"
    description="A habit is a task that comes back. Tick the day, keep the chain, and skip the guilt."
  >
    <form class="qt-card flex flex-col gap-2 p-3 sm:flex-row sm:items-center" @submit.prevent="submitHabit">
      <input
        v-model="draft"
        type="text"
        class="qt-input h-10 flex-1 text-[0.84rem]"
        placeholder="e.g. Walk for 10 minutes"
        aria-label="New habit name"
      />
      <button type="submit" class="qt-btn qt-btn-lime h-10 px-4 text-[0.8rem]">
        <QtIcon name="plus" :size="14" />
        Add habit
      </button>
    </form>

    <section v-if="habits.habits.length" class="qt-card mt-3 p-4 sm:p-5">
      <div class="mb-3 flex items-center justify-between gap-3">
        <p class="qt-overline">This week</p>
        <p class="font-mono text-[0.58rem] text-ink3">{{ weekTotal }} check-ins</p>
      </div>

      <div class="overflow-x-auto">
        <div class="min-w-[34rem]">
          <div class="grid grid-cols-[minmax(0,1fr)_repeat(7,2.3rem)] items-center gap-1.5 px-1">
            <span />
            <div v-for="day in week" :key="day.key" class="text-center">
              <p class="font-mono text-[0.54rem] uppercase tracking-[0.08em] text-ink4">
                {{ day.weekday }}
              </p>
              <p
                class="mt-0.5 grid h-6 w-6 place-items-center rounded-full text-[0.66rem] font-semibold"
                :class="day.isToday ? 'bg-ink text-white' : 'text-ink2'"
              >
                {{ day.day }}
              </p>
            </div>
          </div>

          <div class="mt-2 divide-y divide-line-soft">
            <div
              v-for="habit in habits.habits"
              :key="habit.id"
              class="group grid grid-cols-[minmax(0,1fr)_repeat(7,2.3rem)] items-center gap-1.5 py-2.5"
            >
              <div class="flex min-w-0 items-center gap-2 pl-1">
                <div class="min-w-0">
                  <p class="truncate text-[0.85rem] font-medium text-ink">{{ habit.name }}</p>
                  <p class="text-[0.62rem] text-ink3">
                    {{ habitStreak(habit.checkins) }} day streak
                  </p>
                </div>
                <button
                  type="button"
                  class="ml-auto grid h-6 w-6 flex-none place-items-center rounded-md text-ink4 opacity-0 transition hover:bg-canvas hover:text-danger group-hover:opacity-100 focus-visible:opacity-100"
                  :aria-label="`Remove ${habit.name}`"
                  @click="removeHabit(habit.id, habit.name)"
                >
                  <QtIcon name="trash" :size="13" />
                </button>
              </div>

              <button
                v-for="day in week"
                :key="day.key"
                type="button"
                role="checkbox"
                :aria-checked="Boolean(habit.checkins[day.key])"
                :aria-label="`${habit.name} on ${day.key}`"
                class="mx-auto grid h-7 w-7 place-items-center rounded-full border-[1.5px] transition"
                :class="
                  habit.checkins[day.key]
                    ? 'border-lime-deep bg-lime text-ink'
                    : 'border-line text-transparent hover:border-ink4'
                "
                @click="habits.toggleCheckin(habit.id, day.key)"
              >
                <QtIcon name="check" :size="11" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <p
      v-else
      class="mt-3 rounded-2xl border border-dashed border-line bg-white/60 px-6 py-12 text-center text-[0.82rem] text-ink3"
    >
      No habits yet. Start with one small thing you can do today.
    </p>

    <template #rail>
      <div class="qt-card p-5">
        <p class="qt-overline">Today</p>
        <p class="mt-1 font-display text-2xl font-semibold text-ink">
          {{ todayDone }}<span class="text-ink4">/{{ habits.habits.length }}</span>
        </p>
        <p class="mt-0.5 text-[0.72rem] text-ink3">habits checked in</p>
        <div class="mt-3 h-2 overflow-hidden rounded-full bg-canvas-deep">
          <div
            class="h-full rounded-full bg-lime-deep transition-all"
            :style="{
              width: `${habits.habits.length ? (todayDone / habits.habits.length) * 100 : 0}%`,
            }"
          />
        </div>
      </div>

      <div class="qt-card p-5">
        <p class="qt-overline">Longest chain</p>
        <p class="mt-1 font-display text-lg font-semibold text-ink">
          {{ bestStreak }} day{{ bestStreak === 1 ? '' : 's' }}
        </p>
        <p class="mt-1 text-[0.74rem] leading-relaxed text-ink3">
          A streak breaks when a day is missed. One missed day is a data point, not a verdict.
        </p>
      </div>

      <div class="rounded-2xl bg-ink p-5 text-white">
        <p class="font-mono text-[0.6rem] uppercase tracking-[0.1em] text-lime">Keep it small</p>
        <p class="mt-1.5 font-display text-base font-semibold">Two minutes beats zero.</p>
        <p class="mt-1 text-[0.73rem] leading-relaxed text-white/60">
          Shrink the habit until it is easier to do it than to skip it.
        </p>
      </div>
    </template>
  </WorkspaceLayout>
</template>
