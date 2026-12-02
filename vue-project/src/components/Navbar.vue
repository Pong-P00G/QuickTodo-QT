<script setup lang="ts">
import { useRoute } from 'vue-router'

import type { IconName } from '../lib/icons'
import QtIcon from './QtIcon.vue'
import { useUiStore } from '../stores/ui'

const route = useRoute()
const ui = useUiStore()

const tabs: { name: string; to: string; label: string; icon: IconName }[] = [
    { name: 'home', to: '/home', label: 'Home', icon: 'home' },
    { name: 'insights', to: '/insights', label: 'Insights', icon: 'chart' },
    { name: 'garden', to: '/garden', label: 'Garden', icon: 'garden' },
    { name: 'profile', to: '/profile', label: 'Profile', icon: 'user' },
]

function isActive(name: string, to: string): boolean {
    if (to === '/garden') return route.path.startsWith('/garden')
    return route.name === name
}
</script>

<template>
    <nav class="fixed inset-x-0 bottom-0 z-40 px-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-1 lg:hidden"
        aria-label="Primary">
        <div
            class="mx-auto flex max-w-md items-center gap-0.5 rounded-full border border-line bg-canvas/95 p-1 shadow-2 backdrop-blur">
            <router-link v-for="tab in tabs" :key="tab.name" :to="tab.to"
                class="flex flex-1 items-center justify-center gap-1.5 rounded-full py-2.5 text-[0.6rem] font-medium transition"
                :class="isActive(tab.name, tab.to)
                        ? 'bg-white font-semibold text-ink shadow-1'
                        : 'text-ink3 hover:text-ink2'
                    " :aria-current="isActive(tab.name, tab.to) ? 'page' : undefined">
                <QtIcon :name="tab.icon" :size="15" />
                {{ tab.label }}
            </router-link>
            <button type="button"
                class="ml-1 flex h-10 w-10 flex-none items-center justify-center rounded-full bg-ink text-white shadow-2"
                aria-label="Create task" @click="ui.openCreate()">
                <QtIcon name="plus" :size="17" />
            </button>
        </div>
    </nav>
</template>
