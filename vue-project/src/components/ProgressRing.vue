<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    value: number
    size?: number
    stroke?: number
  }>(),
  { size: 20, stroke: 3.4 },
)

const clamped = computed(() => Math.min(1, Math.max(0, Number.isFinite(props.value) ? props.value : 0)))
const radius = computed(() => (props.size - props.stroke) / 2)
const circumference = computed(() => 2 * Math.PI * radius.value)
const dash = computed(() => circumference.value * clamped.value)
const showDot = computed(() => clamped.value > 0 && clamped.value < 0.08)
const center = computed(() => props.size / 2)
</script>

<template>
  <svg
    :width="size"
    :height="size"
    :viewBox="`0 0 ${size} ${size}`"
    fill="none"
    aria-hidden="true"
    focusable="false"
  >
    <circle
      :cx="center"
      :cy="center"
      :r="radius"
      stroke="var(--color-line)"
      :stroke-width="stroke"
    />
    <circle
      v-if="clamped > 0 && !showDot"
      :cx="center"
      :cy="center"
      :r="radius"
      stroke="var(--color-lime-deep)"
      :stroke-width="stroke"
      :stroke-dasharray="`${dash} ${circumference}`"
      stroke-linecap="round"
      :transform="`rotate(-90 ${center} ${center})`"
    />
    <circle
      v-else-if="showDot"
      :cx="center"
      :cy="center"
      :r="stroke / 2"
      fill="var(--color-lime-deep)"
    />
  </svg>
</template>
