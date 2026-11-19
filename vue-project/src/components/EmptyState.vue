<script setup lang="ts">
import QtMark from './QtMark.vue'

withDefaults(
  defineProps<{
    title: string
    message: string
    compact?: boolean
  }>(),
  { compact: false },
)
</script>

<template>
  <div
    class="flex flex-col items-center justify-center rounded-2xl text-center"
    :class="compact ? 'gap-2 py-8' : 'gap-3 border border-dashed border-line bg-white/60 px-6 py-14'"
  >
    <div
      class="grid place-items-center rounded-2xl bg-lime shadow-1"
      :class="compact ? 'h-10 w-10' : 'h-14 w-14'"
    >
      <QtMark :size="compact ? 22 : 30" />
    </div>
    <div>
      <p class="font-display font-semibold text-ink" :class="compact ? 'text-sm' : 'text-lg'">
        {{ title }}
      </p>
      <p class="mt-1 max-w-xs text-[0.8rem] leading-relaxed text-ink3">{{ message }}</p>
    </div>
    <slot />
  </div>
</template>
