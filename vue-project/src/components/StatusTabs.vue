<script setup lang="ts">
import type { StatusFilter } from '../lib/types'

defineProps<{
  modelValue: StatusFilter
  counts: Record<StatusFilter, number>
}>()

const emit = defineEmits<{ 'update:modelValue': [value: StatusFilter] }>()

const tabs: { value: StatusFilter; label: string }[] = [
  { value: 'todo', label: 'To do' },
  { value: 'completed', label: 'Completed' },
  { value: 'pending', label: 'Pending' },
]
</script>

<template>
  <div class="flex gap-0.5 rounded-full bg-canvas-deep p-[3px]" role="tablist" aria-label="Task status">
    <button
      v-for="tab in tabs"
      :key="tab.value"
      type="button"
      role="tab"
      :aria-selected="modelValue === tab.value"
      class="flex flex-1 items-center justify-center gap-1.5 rounded-full py-1.5 text-[0.72rem] transition"
      :class="
        modelValue === tab.value
          ? 'bg-ink font-semibold text-white shadow-1'
          : 'font-medium text-ink3 hover:text-ink2'
      "
      @click="emit('update:modelValue', tab.value)"
    >
      {{ tab.label }}
      <span
        class="rounded-full px-1.5 font-mono text-[0.58rem]"
        :class="modelValue === tab.value ? 'bg-white/15 text-white' : 'bg-white text-ink3'"
      >
        {{ counts[tab.value] }}
      </span>
    </button>
  </div>
</template>
