<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ priority: number }>()

const activeCount = computed(() => 4 - Math.min(3, Math.max(1, props.priority)))
const heights = ['h-2', 'h-[11px]', 'h-[14px]'] as const
</script>

<template>
  <span
    class="flex flex-none items-end gap-[2.5px]"
    :title="priority === 1 ? 'High priority' : priority === 2 ? 'Medium priority' : 'Low priority'"
    :aria-label="priority === 1 ? 'High priority' : priority === 2 ? 'Medium priority' : 'Low priority'"
  >
    <span
      v-for="(height, index) in heights"
      :key="height"
      class="w-[2.6px] rounded-full transition-colors"
      :class="[height, index < activeCount ? 'bg-ink2' : 'bg-line']"
    />
  </span>
</template>
