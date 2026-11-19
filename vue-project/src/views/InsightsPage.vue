<script setup lang="ts">
import { computed, onMounted } from 'vue'

import AppShell from '../components/AppShell.vue'
import EmptyState from '../components/EmptyState.vue'
import ProgressRing from '../components/ProgressRing.vue'
import QtIcon from '../components/QtIcon.vue'
import { useInsightsStore, type InsightRange } from '../stores/insights'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage } from '../lib/format'

const insights = useInsightsStore()
const tasks = useTaskStore()
const ui = useUiStore()

const summary = computed(() => insights.summary)

const maxCompleted = computed(() =>
  Math.max(1, ...(summary.value?.days.map((day) => day.completed) ?? [1])),
)

const visibleDays = computed(() => summary.value?.days ?? [])

const recentStreak = computed(() => (summary.value?.days ?? []).slice(-7))

const rangeLabel = computed(() =>
  insights.range === '7d' ? 'This week' : 'Last 30 days',
)

function weekdayLetter(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-US', { weekday: 'narrow' })
}

function shortDate(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
  })
}

async function load(range: InsightRange = insights.range): Promise<void> {
  try {
    await insights.fetchSummary(range)
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Unable to load insights'), 'error')
  }
}

onMounted(() => {
  if (!insights.summary) void load()
  if (!tasks.loaded) {
    void tasks.fetchTasks().catch(() => undefined)
  }
})
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-[1080px] px-4 pb-6 pt-6 sm:px-6 lg:px-9 lg:py-9">
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p class="qt-overline">The one question</p>
          <h1 class="mt-1.5 font-display text-[clamp(1.6rem,3.4vw,2rem)] font-semibold tracking-[-0.03em] text-ink">
            Insights
          </h1>
          <p class="mt-1 text-[0.82rem] text-ink3">
            {{ rangeLabel }} · is this working?
          </p>
        </div>

        <div class="flex items-center gap-0.5 rounded-full border border-line bg-surface p-[3px]">
          <button
            v-for="option in (['7d', '30d'] as InsightRange[])"
            :key="option"
            type="button"
            class="rounded-full px-3 py-1.5 text-[0.7rem] font-semibold transition"
            :class="
              insights.range === option ? 'bg-ink text-white' : 'text-ink3 hover:text-ink'
            "
            :aria-pressed="insights.range === option"
            @click="load(option)"
          >
            {{ option }}
          </button>
        </div>
      </header>

      <div v-if="insights.isLoading && !summary" class="mt-6 space-y-3">
        <div class="h-32 animate-pulse rounded-2xl bg-canvas-deep" />
        <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <div v-for="index in 4" :key="index" class="h-20 animate-pulse rounded-2xl bg-canvas-deep" />
        </div>
      </div>

      <div
        v-else-if="insights.error && !summary"
        class="mt-6 flex flex-col items-start gap-3 rounded-2xl border border-danger/20 bg-danger-wash px-4 py-4 sm:flex-row sm:items-center"
      >
        <QtIcon name="alert" :size="18" class="flex-none text-danger" />
        <div class="min-w-0 flex-1">
          <p class="text-[0.82rem] font-semibold text-danger">Could not load insights</p>
          <p class="text-[0.74rem] text-ink2">{{ insights.error }}</p>
        </div>
        <button type="button" class="qt-btn qt-btn-outline h-9 px-4 text-[0.76rem]" @click="load()">
          Retry
        </button>
      </div>

      <EmptyState
        v-else-if="summary && summary.total === 0"
        class="mt-6"
        title="Complete your first task to see insights"
        message="The summary appears as soon as there is something to count. Capture a small task and finish it."
      />

      <template v-else-if="summary">
        <div class="mt-6 grid gap-3 lg:grid-cols-[1.2fr_0.8fr]">
          <div class="qt-card flex items-center gap-4 p-5">
            <ProgressRing
              :value="summary.completion_rate / 100"
              :size="68"
              :stroke="7"
              class="flex-none"
            />
            <div class="min-w-0">
              <p class="font-display text-2xl font-semibold tracking-[-0.03em] text-ink">
                {{ Math.round(summary.completion_rate) }}% completion
              </p>
              <p class="mt-0.5 text-[0.78rem] text-ink3">
                {{ summary.completed }} of {{ summary.total }} tasks this
                {{ insights.range === '7d' ? 'week' : 'month' }}
              </p>
              <p class="mt-2 font-mono text-[0.6rem] uppercase tracking-[0.08em] text-lime-ink">
                Progress, not pressure
              </p>
            </div>
          </div>

          <div class="qt-card grid grid-cols-2 gap-px overflow-hidden bg-line">
            <div class="bg-surface p-4">
              <p class="font-display text-xl font-semibold text-ink">{{ summary.current_streak }}</p>
              <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Day streak</p>
            </div>
            <div class="bg-surface p-4">
              <p class="font-display text-xl font-semibold text-ink">{{ summary.tasks_per_day }}</p>
              <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Tasks / day</p>
            </div>
            <div class="bg-surface p-4">
              <p class="font-display text-xl font-semibold text-ink">{{ summary.overdue }}</p>
              <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">Overdue</p>
            </div>
            <div class="bg-surface p-4">
              <p class="font-display text-xl font-semibold text-ink">{{ summary.on_time }}</p>
              <p class="font-mono text-[0.56rem] uppercase tracking-[0.08em] text-ink3">On time</p>
            </div>
          </div>
        </div>

        <div class="mt-3 grid gap-3 lg:grid-cols-[1.2fr_0.8fr]">
          <div class="qt-card p-5">
            <div class="flex items-center justify-between gap-3">
              <div>
                <p class="qt-overline">Completed per day</p>
                <p class="mt-1 font-display text-base font-semibold text-ink">
                  {{ rangeLabel }}
                </p>
              </div>
              <span class="font-mono text-[0.6rem] text-ink3">max {{ maxCompleted }}</span>
            </div>

            <div class="mt-4 flex h-36 items-end gap-[3px] sm:gap-1.5">
              <div
                v-for="(day, index) in visibleDays"
                :key="day.date"
                class="flex h-full flex-1 flex-col items-center justify-end gap-1"
                :title="`${shortDate(day.date)} · ${day.completed} completed`"
              >
                <div class="flex w-full flex-1 items-end">
                  <div
                    class="w-full rounded-t-[3px] transition-all"
                    :class="day.completed ? 'bg-lime-deep' : 'bg-line'"
                    :style="{
                      height: `${day.completed ? Math.max((day.completed / maxCompleted) * 100, 6) : 3}%`,
                    }"
                  />
                </div>
                <span
                  class="font-mono text-[0.52rem] text-ink4"
                  :class="visibleDays.length > 10 && index % 3 !== 0 ? 'invisible' : ''"
                >
                  {{ weekdayLetter(day.date) }}
                </span>
              </div>
            </div>
          </div>

          <div class="qt-card p-5">
            <p class="qt-overline">Streak</p>
            <p class="mt-1 font-display text-base font-semibold text-ink">
              {{ summary.current_streak }} day{{ summary.current_streak === 1 ? '' : 's' }} running
            </p>
            <p class="mt-1 text-[0.74rem] leading-relaxed text-ink3">
              A day counts when at least one task is completed. Today is allowed to be empty
              until the day is over.
            </p>
            <div class="mt-4 flex gap-1.5">
              <div
                v-for="day in recentStreak"
                :key="day.date"
                class="flex-1"
                :title="`${shortDate(day.date)} · ${day.completed} completed`"
              >
                <div
                  class="h-8 rounded-[6px]"
                  :class="day.completed ? 'bg-lime-deep' : 'bg-line'"
                />
                <p class="mt-1.5 text-center font-mono text-[0.55rem] text-ink4">
                  {{ weekdayLetter(day.date) }}
                </p>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-white/60 px-4 py-3">
          <p class="text-[0.78rem] text-ink2">
            <span class="font-semibold text-ink">{{ summary.total }}</span> tasks counted,
            <span class="font-semibold text-ink">{{ summary.completed }}</span> completed,
            <span class="font-semibold text-ink">{{ summary.on_time }}</span> on time.
          </p>
          <button
            type="button"
            class="inline-flex items-center gap-1 text-[0.74rem] font-semibold text-ink underline decoration-lime-deep decoration-2 underline-offset-4"
            @click="load(insights.range)"
          >
            Refresh
            <QtIcon name="arrow-right" :size="13" />
          </button>
        </div>
      </template>
    </div>
  </AppShell>
</template>
