<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

import { gardenModelThumbnail } from '../../lib/garden-thumbnails'

const props = defineProps<{ src: string; alt?: string }>()

const host = ref<HTMLDivElement | null>(null)
const image = ref('')
const failed = ref(false)
let observer: IntersectionObserver | null = null
let started = false

async function start() {
  if (started) return
  started = true
  const url = await gardenModelThumbnail(props.src)
  if (url) image.value = url
  else failed.value = true
}

onMounted(() => {
  if (typeof IntersectionObserver === 'undefined' || !host.value) {
    void start()
    return
  }
  observer = new IntersectionObserver(
    (entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return
      observer?.disconnect()
      observer = null
      void start()
    },
    { rootMargin: '240px' },
  )
  observer.observe(host.value)
})

onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div ref="host" class="absolute inset-0 flex items-center justify-center">
    <span
      class="pointer-events-none absolute bottom-[8%] left-1/2 h-[10%] w-[46%] -translate-x-1/2 rounded-[50%] bg-[radial-gradient(closest-side,rgba(29,48,45,0.26),transparent)]"
      aria-hidden="true"
    />
    <img
      v-if="image"
      :src="image"
      :alt="alt ?? ''"
      draggable="false"
      class="relative z-10 h-full w-full object-contain px-[8%] pb-[10%] pt-[6%] drop-shadow-[0_10px_10px_rgba(29,48,45,0.12)]"
    />
    <span
      v-else-if="failed"
      class="font-pixel text-3xl leading-none text-ink/30"
      aria-hidden="true"
    >
      {{ alt?.charAt(0) ?? '?' }}
    </span>
    <span
      v-else
      class="h-[42%] w-[42%] animate-pulse border-2 border-dashed border-ink/25"
      aria-hidden="true"
    />
  </div>
</template>

<style scoped>
/* Added scoped styles for the model thumbnail container */
.host {
  position: relative;
  width: 100%;
  height: 100%;
}
</style>