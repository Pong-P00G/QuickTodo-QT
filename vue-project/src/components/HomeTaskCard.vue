<script setup lang="ts">
import { computed } from 'vue'

import PriorityMeter from './PriorityMeter.vue'
import QtIcon from './QtIcon.vue'
import { formatDue, initials, isOverdue, pad, parseDate } from '../lib/format'
import type { Todo } from '../lib/types'

const props = withDefaults(
  defineProps<{
    task: Todo
    projectName?: string
    projectColor?: string
    variant?: 'list' | 'board'
    subtaskDone?: number
    subtaskTotal?: number
  }>(),
  {
    projectName: 'Inbox',
    projectColor: '#A1A1AA',
    variant: 'list',
    subtaskDone: 0,
    subtaskTotal: 0,
  },
)

const emit = defineEmits<{ toggle: [id: number]; open: [id: number] }>()

const projectLabel = computed(() => initials(props.projectName))
const overdue = computed(() => isOverdue(props.task))
const dueTime = computed(() => {
  const date = parseDate(props.task.due_date)
  if (!date) return 'Anytime'
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`
})
const dueLabel = computed(() => {
  if (props.variant === 'board' || overdue.value) return formatDue(props.task.due_date)
  return dueTime.value
})
const avatarStyle = computed(() => ({ backgroundColor: `${props.projectColor}1f`, color: props.projectColor }))
</script>

<template>
  <article
    v-if="variant === 'list'"
    class="group flex items-start gap-3 rounded-xl border border-line bg-surface px-3 py-2.5 transition hover:border-ink4 hover:shadow-1"
  >
    <button
      type="button"
      role="checkbox"
      :aria-checked="task.is_completed"
      :aria-label="task.is_completed ? `Reopen ${task.title}` : `Complete ${task.title}`"
      class="mt-0.5 grid h-6 w-6 flex-none place-items-center rounded-md transition"
      @click.stop="emit('toggle', task.todo_id)"
    >
      <span
        class="grid h-[18px] w-[18px] place-items-center rounded-[5px] border-[1.5px] transition"
        :class="
          task.is_completed
            ? 'border-ink bg-ink text-lime'
            : 'border-ink4 text-transparent group-hover:border-ink group-hover:text-ink'
        "
      >
        <QtIcon name="check" :size="10" />
      </span>
    </button>

    <button type="button" class="min-w-0 flex-1 text-left" @click="emit('open', task.todo_id)">
      <p
        class="text-[0.84rem] font-medium leading-snug"
        :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink'"
      >
        {{ task.title }}
      </p>
      <span class="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[0.66rem]">
        <span
          class="inline-flex items-center gap-1"
          :class="overdue ? 'font-medium text-danger' : 'text-ink3'"
        >
          <QtIcon name="clock" :size="11" />
          {{ dueLabel }}
        </span>
        <span
          class="inline-flex items-center gap-1 rounded-full bg-canvas px-1.5 py-0.5 text-[0.62rem] text-ink2"
        >
          <span
            class="h-1.5 w-1.5 rounded-full"
            :style="{ backgroundColor: projectColor }"
            aria-hidden="true"
          />
          {{ projectName }}
        </span>
      </span>
    </button>

    <div class="flex flex-none items-center gap-2">
      <PriorityMeter :priority="task.priority" />
      <span
        class="grid h-6 w-6 place-items-center rounded-full bg-canvas-deep font-mono text-[0.52rem] text-ink3"
        aria-hidden="true"
      >
        {{ projectLabel }}
      </span>
    </div>
  </article>

  <article
    v-else
    class="group grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-x-2.5 rounded-[14px] border border-line-soft bg-surface px-3 py-2.5 transition hover:border-ink4 hover:shadow-1"
  >
    <button
      type="button"
      role="checkbox"
      :aria-checked="task.is_completed"
      :aria-label="task.is_completed ? `Reopen ${task.title}` : `Complete ${task.title}`"
      class="mt-0.5 grid h-5 w-5 flex-none place-items-center rounded-md transition"
      @click.stop="emit('toggle', task.todo_id)"
    >
      <span
        class="grid h-[18px] w-[18px] place-items-center rounded-[5px] border-[1.5px] transition"
        :class="
          task.is_completed
            ? 'border-ink bg-ink text-lime'
            : 'border-ink4 text-transparent group-hover:border-ink group-hover:text-ink'
        "
      >
        <QtIcon name="check" :size="10" />
      </span>
    </button>

    <button
      type="button"
      class="min-w-0 text-left"
      :class="overdue ? 'text-danger' : ''"
      @click="emit('open', task.todo_id)"
    >
      <p
        class="truncate text-[0.86rem] font-semibold leading-snug"
        :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink'"
      >
        {{ task.title }}
      </p>
      <span class="mt-1 flex min-w-0 flex-wrap items-center gap-x-1.5 gap-y-1 text-[0.68rem] text-ink3">
        <QtIcon name="clock" :size="11" class="flex-none text-ink4" />
        <span
          class="flex-none tabular-nums"
          :class="overdue ? 'font-medium text-danger' : ''"
        >
          {{ dueTime }}
        </span>
        <span
          class="inline-flex min-w-0 items-center gap-1 rounded-full bg-canvas px-1.5 py-px text-[0.64rem] text-ink2"
        >
          <span
            class="h-1.5 w-1.5 flex-none rounded-full"
            :style="{ backgroundColor: projectColor }"
            aria-hidden="true"
          />
          <span class="truncate">{{ projectName }}</span>
        </span>
        <span
          v-if="subtaskTotal"
          class="flex-none tabular-nums text-ink3"
          :title="`${subtaskDone} of ${subtaskTotal} subtasks done`"
        >
          {{ subtaskDone }}/{{ subtaskTotal }} subtasks
        </span>
        <span
          v-if="overdue"
          class="flex-none font-mono text-[0.58rem] uppercase tracking-[0.06em] text-danger"
        >
          Overdue
        </span>
      </span>
    </button>

    <span class="flex flex-none items-center gap-2 pt-1">
      <PriorityMeter :priority="task.priority" />
      <span
        class="grid h-7 w-7 place-items-center rounded-full font-mono text-[0.56rem] font-medium"
        :style="avatarStyle"
        :title="projectName"
        aria-hidden="true"
      >
        {{ projectLabel }}
      </span>
    </span>
  </article>
</template>
