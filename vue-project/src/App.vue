<script setup lang="ts">
import { onMounted } from 'vue'

import TaskSheet from './components/TaskSheet.vue'
import TaskDetailSheet from './components/TaskDetailSheet.vue'
import ToastStack from './components/ToastStack.vue'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()

onMounted(() => {
  void auth.init()
})
</script>

<template>
  <div class="min-h-screen bg-canvas font-ui text-ink antialiased">
    <router-view />
    <TaskSheet />
    <TaskDetailSheet />
    <ToastStack />
  </div>
</template>
