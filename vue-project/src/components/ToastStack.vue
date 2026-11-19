<script setup lang="ts">
import { useUiStore } from '../stores/ui'
import QtIcon from './QtIcon.vue'

const ui = useUiStore()

function toneClass(tone: string): string {
  if (tone === 'success') return 'border-lime-deep bg-ink text-white'
  if (tone === 'error') return 'border-danger bg-danger text-white'
  return 'border-ink bg-ink text-white'
}
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 bottom-24 z-[70] flex flex-col items-center gap-2 px-4 lg:bottom-8"
  >
    <TransitionGroup name="fade">
      <div
        v-for="toast in ui.toasts"
        :key="toast.id"
        class="pointer-events-auto flex w-full max-w-sm items-center gap-2.5 rounded-2xl border-l-4 px-4 py-3 text-sm font-medium shadow-3"
        :class="toneClass(toast.tone)"
        role="status"
        aria-live="polite"
      >
        <span class="min-w-0 flex-1">{{ toast.message }}</span>
        <button
          type="button"
          class="rounded-full p-1 opacity-70 transition hover:opacity-100"
          aria-label="Dismiss message"
          @click="ui.dismissToast(toast.id)"
        >
          <QtIcon name="x" :size="14" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>
