<script setup lang="ts">
import type { StatusFilter } from '../lib/types'

defineProps<{
  modelValue: StatusFilter
}>()

const emit = defineEmits<{ 'update:modelValue': [value: StatusFilter] }>()

const tabs: { value: StatusFilter; label: string }[] = [
  { value: 'todo', label: 'To do' },
  { value: 'completed', label: 'Completed' },
  { value: 'pending', label: 'Pending' },
]
</script>

<template>
  <div
    class="inline-flex items-center gap-0.5 rounded-full border border-line bg-surface p-1"
    role="tablist"
    aria-label="Task status"
  >
    <button
      v-for="tab in tabs"
      :key="tab.value"
      type="button"
      role="tab"
      :aria-selected="modelValue === tab.value"
      class="rounded-full px-2.5 py-1.5 text-[0.7rem] transition"
      :class="
        modelValue === tab.value
          ? 'bg-ink font-semibold text-white shadow-1'
          : 'font-medium text-ink3 hover:bg-canvas hover:text-ink'
      "
      @click="emit('update:modelValue', tab.value)"
    >
      {{ tab.label }}
    </button>
  </div>
</template>
