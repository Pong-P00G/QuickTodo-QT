<script setup lang="ts">
import { computed } from 'vue'

import PriorityMeter from './PriorityMeter.vue'
import QtIcon from './QtIcon.vue'
import { formatDue, isOverdue } from '../lib/format'
import type { Todo } from '../lib/types'

const props = defineProps<{ task: Todo; projectName?: string }>()
const emit = defineEmits<{ toggle: [id: number]; open: [id: number] }>()

const overdue = computed(() => isOverdue(props.task))
</script>

<template>
  <div
    class="group flex min-h-12 items-center gap-3 rounded-xl px-2 py-2 transition hover:bg-white"
  >
    <button
      type="button"
      role="checkbox"
      :aria-checked="task.is_completed"
      :aria-label="task.is_completed ? `Mark ${task.title} as to do` : `Complete ${task.title}`"
      class="grid h-5 w-5 flex-none place-items-center rounded-md border-[1.5px] transition"
      :class="
        task.is_completed
          ? 'border-ink bg-ink text-lime'
          : 'border-ink4 text-transparent hover:border-ink hover:text-ink'
      "
      @click.stop="emit('toggle', task.todo_id)"
    >
      <QtIcon name="check" :size="11" />
    </button>

    <button type="button" class="min-w-0 flex-1 text-left" @click="emit('open', task.todo_id)">
      <span
        class="block truncate text-[0.9rem] font-medium leading-snug"
        :class="task.is_completed ? 'text-ink4 line-through' : 'text-ink2 group-hover:text-ink'"
      >
        {{ task.title }}
      </span>
      <span class="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-[0.68rem] text-ink3">
        <span v-if="projectName" class="truncate">{{ projectName }}</span>
        <span v-if="projectName" class="h-0.5 w-0.5 rounded-full bg-ink4" aria-hidden="true" />
        <span :class="overdue ? 'font-medium text-danger' : ''">
          {{ overdue ? 'Overdue · ' : '' }}{{ formatDue(task.due_date) }}
        </span>
      </span>
    </button>

    <PriorityMeter :priority="task.priority" class="hidden sm:flex" />
  </div>
</template>
