<script setup lang="ts">
import { computed, onMounted } from 'vue'

import AppShell from '../components/AppShell.vue'
import EmptyState from '../components/EmptyState.vue'
import QtIcon from '../components/QtIcon.vue'
import { useInsightsStore, type InsightRange } from '../stores/insights'
import { useProjectStore } from '../stores/projects'
import { useTaskStore } from '../stores/task'
import { useUiStore } from '../stores/ui'
import { errorMessage } from '../lib/format'
import type { InsightDay } from '../lib/types'

const insights = useInsightsStore()
const tasks = useTaskStore()
const projects = useProjectStore()
const ui = useUiStore()

const summary = computed(() => insights.summary)
const visibleDays = computed(() => summary.value?.days ?? [])
const maxCompleted = computed(() =>
  Math.max(1, ...visibleDays.value.map((day) => day.completed)),
)
const trackedDays = computed(() => visibleDays.value.filter((day) => day.completed > 0).length)

const rangeLabel = computed(() => (insights.range === '7d' ? 'This week' : 'Last 30 days'))

const rangeOptions: { value: InsightRange; label: string }[] = [
  { value: '7d', label: 'This week' },
  { value: '30d', label: 'Last 30 days' },
]

const onTimeRate = computed(() => {
  const value = summary.value
  if (!value || !value.completed) return 0
  return Math.round((value.on_time / value.completed) * 100)
})

const bestDay = computed<InsightDay | null>(() => {
  const days = visibleDays.value
  if (!days.length) return null
  return days.reduce((best, day) => (day.completed > best.completed ? day : best), days[0] as InsightDay)
})

const banner = computed(() => {
  const day = bestDay.value
  if (!day || !day.completed) {
    return {
      title: 'Not enough signal yet',
      body: 'Complete a few tasks and this panel will point at your strongest day.',
    }
  }
  const weekday = new Date(`${day.date}T00:00:00`).toLocaleDateString('en-US', {
    weekday: 'long',
  })
  const noun = day.completed === 1 ? 'task' : 'tasks'
  return {
    title: `${weekday} is your strongest day`,
    body: `You finished ${day.completed} ${noun} that day. Move one high-priority task there and the week lands better.`,
  }
})

const workSplit = computed(() => {
  const buckets = new Map<string, { name: string; color: string; count: number }>()
  for (const task of tasks.tasks) {
    if (!task.is_completed) continue
    const project = task.project_id ? projects.byId.get(task.project_id) : null
    const key = project ? String(project.project_id) : 'inbox'
    const row = buckets.get(key) ?? {
      name: project?.project_name ?? 'Inbox',
      color: project?.color ?? '#A1A1AA',
      count: 0,
    }
    row.count += 1
    buckets.set(key, row)
  }
  const rows = [...buckets.values()].sort((a, b) => b.count - a.count).slice(0, 4)
  const total = rows.reduce((sum, row) => sum + row.count, 0)
  return rows.map((row) => ({
    ...row,
    percent: total ? Math.round((row.count / total) * 100) : 0,
  }))
})

const heatColumns = computed(() => Math.min(14, Math.max(1, visibleDays.value.length)))

function shortDate(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
  })
}

function dayLabel(value: string): string {
  const date = new Date(`${value}T00:00:00`)
  return `${date.toLocaleDateString('en-US', { weekday: 'short' })} ${date.getDate()}`
}

function dayHeight(day: InsightDay): number {
  if (!day.completed) return 3
  return Math.max((day.completed / maxCompleted.value) * 100, 8)
}

function heatClass(day: InsightDay): string {
  if (!day.completed) return 'bg-canvas-deep'
  const ratio = day.completed / maxCompleted.value
  if (ratio <= 0.34) return 'bg-lime-wash'
  if (ratio <= 0.67) return 'bg-lime'
  return 'bg-lime-deep'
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
  if (!tasks.loaded) void tasks.fetchTasks().catch(() => undefined)
  if (!projects.loaded) void projects.fetchProjects().catch(() => undefined)
})
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-[1560px] px-4 pb-8 pt-6 sm:px-6 lg:px-9 lg:py-8">
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0">
          <h1
            class="font-display text-[clamp(1.6rem,3vw,1.95rem)] font-semibold tracking-[-0.03em] text-ink"
          >
            Insights
          </h1>
          <p class="mt-1 text-[0.82rem] text-ink3">
            {{ rangeLabel }}
            <template v-if="summary">
              · {{ trackedDays }} of {{ summary.period_days }} days tracked ·
              {{ summary.completed }} of {{ summary.total }} tasks done
            </template>
          </p>
        </div>

        <div class="flex flex-none flex-wrap items-center gap-2">
          <div class="inline-flex items-center gap-1 rounded-full border border-line bg-surface p-1">
            <button
              v-for="option in rangeOptions"
              :key="option.value"
              type="button"
              class="rounded-full px-3 py-1.5 text-[0.7rem] font-semibold transition"
              :class="
                insights.range === option.value
                  ? 'bg-ink text-white'
                  : 'text-ink3 hover:bg-canvas hover:text-ink'
              "
              :aria-pressed="insights.range === option.value"
              @click="load(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
          <button
            type="button"
            class="qt-btn qt-btn-outline h-9 px-4 text-[0.78rem]"
            @click="load()"
          >
            Refresh
          </button>
        </div>
      </header>

      <div v-if="insights.isLoading && !summary" class="mt-5 space-y-3">
        <div class="grid gap-3 sm:grid-cols-3">
          <div v-for="index in 3" :key="index" class="h-28 animate-pulse rounded-xl bg-canvas-deep" />
        </div>
        <div class="h-44 animate-pulse rounded-xl bg-canvas-deep" />
      </div>

      <div
        v-else-if="insights.error && !summary"
        class="mt-5 flex flex-col items-start gap-3 rounded-xl border border-danger/20 bg-danger-wash px-4 py-4 sm:flex-row sm:items-center"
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
        class="mt-5"
        title="Complete your first task to see insights"
        message="The summary appears as soon as there is something to count. Capture a small task and finish it."
      />

      <template v-else-if="summary">
        <div class="mt-5 grid gap-3 sm:grid-cols-3">
          <div class="rounded-xl border border-line-soft bg-surface px-5 py-4">
            <p class="text-[0.78rem] font-semibold text-ink2">Completion</p>
            <p class="mt-2 flex items-baseline gap-1">
              <span
                class="font-display text-[2rem] font-semibold leading-none tracking-[-0.03em] text-ink"
              >
                {{ Math.round(summary.completion_rate) }}
              </span>
              <span class="text-[0.8rem] font-semibold text-ink3">%</span>
            </p>
            <p class="mt-2 text-[0.72rem] text-ink3">
              {{ summary.completed }} of {{ summary.total }} tasks done
            </p>
          </div>

          <div class="rounded-xl border border-line-soft bg-surface px-5 py-4">
            <p class="text-[0.78rem] font-semibold text-ink2">On time</p>
            <p class="mt-2 flex items-baseline gap-1">
              <span
                class="font-display text-[2rem] font-semibold leading-none tracking-[-0.03em] text-ink"
              >
                {{ onTimeRate }}
              </span>
              <span class="text-[0.8rem] font-semibold text-ink3">%</span>
            </p>
            <p class="mt-2 text-[0.72rem] text-ink3">
              {{ summary.overdue }} task{{ summary.overdue === 1 ? '' : 's' }} overdue right now
            </p>
          </div>

          <div class="rounded-xl border border-line-soft bg-surface px-5 py-4">
            <p class="text-[0.78rem] font-semibold text-ink2">Daily pace</p>
            <p class="mt-2 flex items-baseline gap-1">
              <span
                class="font-display text-[2rem] font-semibold leading-none tracking-[-0.03em] text-ink"
              >
                {{ summary.tasks_per_day }}
              </span>
              <span class="text-[0.8rem] font-semibold text-ink3">tasks</span>
            </p>
            <p class="mt-2 text-[0.72rem] text-ink3">
              {{ summary.current_streak }}-day streak · {{ summary.on_time }} on time
            </p>
          </div>
        </div>

        <section class="mt-3 rounded-xl border border-line-soft bg-surface px-5 py-4">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <p class="text-[0.88rem] font-semibold text-ink">Completed per day</p>
            <span class="font-mono text-[0.58rem] uppercase tracking-[0.06em] text-ink4">
              peak {{ maxCompleted }} / day
            </span>
          </div>

          <div class="mt-5 flex h-40 items-end gap-1.5">
            <div
              v-for="(day, index) in visibleDays"
              :key="day.date"
              class="flex h-full flex-1 flex-col items-center justify-end gap-2"
              :title="`${shortDate(day.date)} · ${day.completed} completed`"
            >
              <div class="flex w-full flex-1 items-end">
                <div
                  class="w-full rounded-t-[4px] transition-all"
                  :class="
                    day.completed && day.date === bestDay?.date ? 'bg-lime-deep' : 'bg-canvas-deep'
                  "
                  :style="{ height: `${dayHeight(day)}%` }"
                />
              </div>
              <span
                v-if="visibleDays.length <= 7 || index % 5 === 0"
                class="whitespace-nowrap font-mono text-[0.55rem] text-ink4"
              >
                {{ dayLabel(day.date) }}
              </span>
            </div>
          </div>
        </section>

        <div class="mt-3 grid gap-3 lg:grid-cols-2">
          <section class="rounded-xl border border-line-soft bg-surface px-5 py-4">
            <div class="flex items-baseline justify-between gap-3">
              <p class="text-[0.88rem] font-semibold text-ink">Consistency</p>
              <span class="font-mono text-[0.56rem] uppercase tracking-[0.06em] text-ink4">
                {{ trackedDays }} active days
              </span>
            </div>

            <div
              class="mt-4 grid gap-1.5"
              :style="{ gridTemplateColumns: `repeat(${heatColumns}, minmax(0, 1fr))` }"
            >
              <div
                v-for="day in visibleDays"
                :key="day.date"
                class="aspect-square rounded-[4px] transition"
                :class="heatClass(day)"
                :title="`${shortDate(day.date)} · ${day.completed} completed`"
              />
            </div>

            <div class="mt-4 flex items-center gap-1.5 text-[0.6rem] text-ink4">
              <span>less</span>
              <span class="h-2.5 w-2.5 rounded-[3px] bg-canvas-deep" />
              <span class="h-2.5 w-2.5 rounded-[3px] bg-lime-wash" />
              <span class="h-2.5 w-2.5 rounded-[3px] bg-lime" />
              <span class="h-2.5 w-2.5 rounded-[3px] bg-lime-deep" />
              <span>more</span>
            </div>
          </section>

          <section class="rounded-xl border border-line-soft bg-surface px-5 py-4">
            <div class="flex items-baseline justify-between gap-3">
              <p class="text-[0.88rem] font-semibold text-ink">Where the work went</p>
              <span class="font-mono text-[0.56rem] uppercase tracking-[0.06em] text-ink4">
                completed
              </span>
            </div>

            <div v-if="workSplit.length" class="mt-2 divide-y divide-line-soft">
              <div v-for="row in workSplit" :key="row.name" class="flex items-center gap-2.5 py-2.5">
                <span
                  class="h-1.5 w-1.5 flex-none rounded-full"
                  :style="{ backgroundColor: row.color }"
                  aria-hidden="true"
                />
                <span class="min-w-0 flex-1 truncate text-[0.8rem] text-ink2">{{ row.name }}</span>
                <span class="flex-none font-mono text-[0.66rem] text-ink3">{{ row.percent }}%</span>
              </div>
            </div>
            <p v-else class="mt-2 py-6 text-center text-[0.76rem] text-ink3">
              No completed tasks yet.
            </p>
          </section>
        </div>

        <div class="mt-3 rounded-xl border border-lime-deep/50 bg-lime-wash px-5 py-4">
          <p class="font-display text-[0.95rem] font-semibold text-lime-ink">{{ banner.title }}</p>
          <p class="mt-1 text-[0.76rem] leading-relaxed text-lime-ink/90">{{ banner.body }}</p>
        </div>
      </template>
    </div>
  </AppShell>
</template>
