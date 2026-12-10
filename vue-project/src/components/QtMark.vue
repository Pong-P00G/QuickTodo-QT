<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    size?: number
    variant?: 'ink' | 'reversed' | 'accent-check'
  }>(),
  { size: 32, variant: 'ink' },
)

// Tokens resolve per theme, so the mark stays visible in dark mode.
const colors = computed(() => {
  if (props.variant === 'reversed') return { ring: 'var(--color-lime)', check: 'var(--color-ink)' }
  if (props.variant === 'accent-check') return { ring: 'var(--color-ink)', check: 'var(--color-lime)' }
  return { ring: 'var(--color-ink)', check: 'var(--color-ink)' }
})
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 120 120"
    fill="none"
    aria-hidden="true"
    focusable="false"
  >
    <g stroke-linecap="round">
      <circle cx="56.4" cy="57.6" r="39.6" :stroke="colors.ring" stroke-width="13.2" />
      <path d="M84.4 85.6 96.16 97.36" :stroke="colors.ring" stroke-width="13.2" />
      <path
        d="M38.4 57.6 52.8 72 76.8 43.2"
        :stroke="colors.check"
        stroke-width="11.62"
        stroke-linejoin="round"
      />
    </g>
  </svg>
</template>
