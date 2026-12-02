<script setup lang="ts">
import AppShell from '../components/AppShell.vue'

withDefaults(
  defineProps<{
    title: string
    overline?: string
    description?: string
  }>(),
  { overline: '', description: '' },
)
</script>

<template>
  <AppShell>
    <div class="mx-auto w-full max-w-295 px-4 pb-6 pt-5 sm:px-6 lg:px-9 lg:py-7">
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="min-w-0">
          <p v-if="overline" class="qt-overline">{{ overline }}</p>
          <h1
            class="mt-1.5 font-display text-[clamp(1.5rem,3.2vw,2rem)] font-semibold tracking-[-0.03em] text-ink"
          >
            {{ title }}
          </h1>
          <p v-if="description" class="mt-1 max-w-2xl text-[0.82rem] text-ink3">
            {{ description }}
          </p>
        </div>
        <div v-if="$slots.actions" class="flex flex-none flex-wrap items-center gap-2">
          <slot name="actions" />
        </div>
      </header>

      <div class="mt-6 grid gap-8 xl:grid-cols-[minmax(0,1fr)_284px]">
        <div class="min-w-0">
          <slot />
        </div>
        <aside v-if="$slots.rail" class="space-y-3">
          <slot name="rail" />
        </aside>
      </div>
    </div>
  </AppShell>
</template>
