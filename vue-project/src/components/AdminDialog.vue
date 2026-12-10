<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'

defineProps<{
  title: string
  description?: string
  wide?: boolean
}>()

const emit = defineEmits<{ close: [] }>()

const titleId = `admin-dialog-${Math.random().toString(36).slice(2)}`

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') emit('close')
}

onMounted(() => document.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))
</script>

<template>
  <Teleport to="body">
    <div
      class="fixed inset-0 z-50 flex items-end justify-center overflow-y-auto bg-ink/45 p-0 sm:items-center sm:p-4"
      @click.self="emit('close')"
    >
      <div
        role="dialog"
        aria-modal="true"
        :aria-labelledby="titleId"
        class="qt-card my-auto flex max-h-[calc(100svh-2rem)] w-full flex-col rounded-b-none sm:rounded-b-[var(--radius-card)]"
        :class="wide ? 'max-w-2xl' : 'max-w-lg'"
      >
        <div class="flex flex-none items-start justify-between gap-4 border-b border-line-soft px-5 py-4">
          <div class="min-w-0">
            <h2 :id="titleId" class="font-display text-lg font-semibold tracking-[-0.02em] text-ink">
              {{ title }}
            </h2>
            <p v-if="description" class="mt-1 text-[0.78rem] text-ink3">{{ description }}</p>
          </div>
          <button
            type="button"
            class="qt-btn qt-btn-ghost -mr-2 !h-10 !w-10 !text-[0.9rem]"
            aria-label="Close"
            @click="emit('close')"
          >
            ✕
          </button>
        </div>

        <div         class="min-h-0 flex-1 overflow-y-auto px-4 py-4 sm:px-5">
          <slot />
        </div>

        <div
          v-if="$slots.footer"
          class="flex flex-none flex-wrap items-center justify-end gap-2 border-t border-line-soft px-4 py-3 sm:px-5"
        >
          <slot name="footer" />
        </div>
      </div>
    </div>
  </Teleport>
</template>
