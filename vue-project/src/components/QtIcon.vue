<script setup lang="ts">
import { computed } from 'vue'

import { icons, type IconName } from '../lib/icons'

const props = withDefaults(defineProps<{ name: IconName; size?: number }>(), { size: 18 })

const content = computed(() => icons[props.name])
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 20 20"
    fill="none"
    aria-hidden="true"
    focusable="false"
    v-html="content"
  />
</template>
