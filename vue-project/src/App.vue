<script setup lang="ts">
import { onMounted, watch } from 'vue'

import TaskSheet from './components/TaskSheet.vue'
import TaskDetailSheet from './components/TaskDetailSheet.vue'
import ToastStack from './components/ToastStack.vue'
import { syncPushToken } from './lib/push'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()

onMounted(async () => {
  await auth.init()
  // Registers silently when notification permission was granted earlier.
  void syncPushToken(auth)
})

watch(
  () => auth.isAuthenticated,
  (signedIn) => {
    if (signedIn) void syncPushToken(auth)
  },
)
</script>

<template>
  <div class="min-h-screen bg-canvas font-ui text-ink antialiased">
    <router-view />
    <TaskSheet />
    <TaskDetailSheet />
    <ToastStack />
  </div>
</template>
