<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { useUiStore } from '../stores/ui'

const ui = useUiStore()
const closeButton = ref<HTMLButtonElement | null>(null)

const groups = [
  {
    title: 'Navigation',
    items: [
      { keys: 'g h', label: 'Go to Today' },
      { keys: 'g p', label: 'Go to Projects' },
      { keys: 'g c', label: 'Go to Calendar' },
      { keys: 'g i', label: 'Go to Inbox' },
      { keys: 'g t', label: 'Go to Templates' },
      { keys: 'g g', label: 'Go to the Garden' },
    ],
  },
  {
    title: 'Actions',
    items: [
      { keys: '/', label: 'Search tasks' },
      { keys: 'mod+k', label: 'Search tasks' },
      { keys: 'n', label: 'New task' },
      { keys: '?', label: 'Toggle this help' },
      { keys: 'esc', label: 'Close overlays' },
    ],
  },
]

watch(
  () => ui.shortcutsHelpOpen,
  async (open) => {
    if (!open) return
    await nextTick()
    closeButton.value?.focus()
  },
)
</script>

<template>
  <Teleport to="body">
    <div
      v-if="ui.shortcutsHelpOpen"
      class="fixed inset-0 z-50 grid place-items-center bg-ink/40 p-4"
      @click.self="ui.toggleShortcutsHelp()"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Keyboard shortcuts"
        class="qt-card w-full max-w-md !rounded-[var(--radius-sheet)] p-6"
      >
        <div class="flex items-start justify-between gap-3">
          <div>
            <p class="qt-overline">Keyboard</p>
            <h2 class="mt-1 font-display text-xl font-semibold tracking-[-0.02em] text-ink">
              Shortcuts
            </h2>
          </div>
          <button
            ref="closeButton"
            type="button"
            class="qt-btn qt-btn-ghost !h-8 !w-8 !px-0"
            aria-label="Close shortcut help"
            @click="ui.toggleShortcutsHelp()"
          >
            ✕
          </button>
        </div>

        <div class="mt-4 grid gap-5 sm:grid-cols-2">
          <div v-for="group in groups" :key="group.title">
            <p class="qt-overline">{{ group.title }}</p>
            <ul class="mt-2 space-y-1.5">
              <li
                v-for="item in group.items"
                :key="item.keys"
                class="flex items-center justify-between gap-3 text-[0.8rem] text-ink2"
              >
                <span class="min-w-0">{{ item.label }}</span>
                <kbd
                  class="flex-none rounded border border-line bg-surface px-1.5 py-px font-mono text-[0.62rem] text-ink3"
                >
                  {{ item.keys }}
                </kbd>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>
