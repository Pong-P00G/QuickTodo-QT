<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import QtIcon from '../components/QtIcon.vue'
import QtMark from '../components/QtMark.vue'
import { useAuthStore } from '../stores/auth'
import { useUiStore } from '../stores/ui'
import { errorMessage } from '../lib/format'

const auth = useAuthStore()
const ui = useUiStore()
const router = useRouter()
const demoLoading = ref(false)

const features = [
  {
    id: '01',
    title: 'Capture beats organise',
    body: 'New task opens with the title focused. Typing a title and saving takes three seconds, one hand, no project or date required.',
  },
  {
    id: '02',
    title: 'Progress is the only colour',
    body: 'Signal lime is reserved for completion — the ring, the streak, the check. A screen with no lime is telling you something truthful.',
  },
  {
    id: '03',
    title: 'One decision per screen',
    body: 'Today asks “what now?”. Insights asks “is this working?”. Profile holds the setup. Never two of those on one surface.',
  },
]

const loop = [
  {
    step: '01',
    title: 'Capture',
    body: 'Tap the plus, type the thing, save. Due date optional. It lands in today.',
  },
  {
    step: '02',
    title: 'Complete',
    body: 'One tap strikes the row and moves it to Completed. Progress reports itself.',
  },
  {
    step: '03',
    title: 'Review',
    body: 'Insights pre-aggregates the week: rate, streak, tasks per day, on-time work.',
  },
]

async function openDemo(): Promise<void> {
  demoLoading.value = true
  try {
    await auth.startDemo()
    ui.notify('Demo workspace ready', 'success')
    await router.push('/home')
  } catch (cause) {
    ui.notify(errorMessage(cause, 'Could not start the demo'), 'error')
  } finally {
    demoLoading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen overflow-x-hidden bg-canvas">
    <div
      class="pointer-events-none absolute inset-x-0 top-0 h-120 bg-[radial-gradient(circle_at_78%_-10%,rgba(217,244,92,0.35),transparent_45%),radial-gradient(circle_at_5%_0%,rgba(255,255,255,0.9),transparent_38%)] dark:bg-[radial-gradient(circle_at_78%_-10%,rgba(214,243,106,0.18),transparent_45%),radial-gradient(circle_at_5%_0%,rgba(214,243,106,0.07),transparent_38%)]"
      aria-hidden="true"
    />

    <header class="relative mx-auto flex max-w-6xl items-center justify-between px-5 py-6 sm:px-8">
      <router-link to="/" class="flex items-center gap-2.5" aria-label="QuickTodo home">
        <QtMark :size="30" />
        <span class="font-display text-xl font-semibold tracking-[-0.04em]">
          Quick<span class="text-lime-ink">Todo</span>
        </span>
      </router-link>
      <div class="flex items-center gap-1.5">
        <router-link
          to="/garden"
          class="qt-btn qt-btn-ghost hidden h-10 px-3 text-[0.8rem] sm:inline-flex"
        >
          The Garden
        </router-link>
        <router-link
          v-if="auth.isAuthenticated"
          to="/home"
          class="qt-btn qt-btn-ink h-10 px-4 text-[0.8rem]"
        >
          Open your tasks
        </router-link>
        <template v-else>
          <router-link to="/auth" class="qt-btn qt-btn-ghost hidden h-10 px-3 text-[0.8rem] sm:inline-flex">
            Sign in
          </router-link>
          <router-link to="/auth" class="qt-btn qt-btn-ink h-10 px-4 text-[0.8rem]">
            Get started
            <QtIcon name="arrow-right" :size="14" />
          </router-link>
        </template>
      </div>
    </header>

    <main class="relative mx-auto max-w-6xl px-5 pb-16 sm:px-8">
      <section class="grid items-end gap-10 pb-16 pt-8 sm:pt-14 lg:grid-cols-[1.15fr_0.85fr] lg:gap-14">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <span
              class="inline-flex items-center gap-1.5 rounded-full border border-lime-deep bg-lime px-2.5 py-1 font-mono text-[0.62rem] uppercase tracking-[0.08em] text-ink"
            >
              <QtMark :size="11" />
              Task capture &amp; daily review
            </span>
            <span
              class="rounded-full border border-line bg-white px-2.5 py-1 font-mono text-[0.62rem] uppercase tracking-[0.08em] text-ink2"
            >
              Web · Android · iOS
            </span>
          </div>

          <h1
            class="mt-6 max-w-[18ch] font-display text-[clamp(2.6rem,7vw,4.9rem)] font-semibold leading-[0.94] tracking-tighter text-ink"
          >
            Every task,
            <span class="bg-[linear-gradient(transparent_60%,var(--color-lime)_60%)]">three seconds</span>
            from your thumb.
          </h1>

          <p class="mt-5 max-w-[52ch] text-[1.05rem] leading-relaxed text-ink2">
            QuickTodo is a calm place to capture what is on your mind and see the day move.
            One accent, one decision per screen, and a daily review that answers the only
            question that matters: is this working?
          </p>

          <div class="mt-7 flex flex-wrap items-center gap-2.5">
            <router-link :to="auth.isAuthenticated ? '/home' : '/auth'" class="qt-btn qt-btn-ink px-6">
              {{ auth.isAuthenticated ? 'Open your tasks' : 'Get started free' }}
              <QtIcon name="arrow-right" :size="15" />
            </router-link>
            <button
              type="button"
              class="qt-btn qt-btn-outline px-5"
              :disabled="demoLoading || auth.isLoading"
              @click="openDemo"
            >
              {{ demoLoading ? 'Preparing…' : 'Explore the demo' }}
            </button>
          </div>

          <p class="mt-4 flex items-center gap-1.5 text-[0.75rem] text-ink3">
            <QtIcon name="check" :size="12" class="text-lime-ink" />
            Guest workspace included · no credit card · title-only capture
          </p>
        </div>

        <aside class="relative overflow-hidden rounded-[34px] bg-ink p-6 text-white shadow-3 sm:p-7">
          <div
            class="pointer-events-none absolute -bottom-24 -right-16 h-64 w-64 rounded-full bg-[radial-gradient(circle,rgba(217,244,92,0.38),transparent_62%)]"
            aria-hidden="true"
          />
          <div class="relative flex items-center gap-3">
            <div class="grid h-16 w-16 place-items-center rounded-[19px] bg-lime shadow-2">
              <QtMark :size="42" />
            </div>
            <div>
              <p class="font-display text-2xl font-semibold tracking-[-0.04em]">
                Quick<span class="text-lime">Todo</span>
              </p>
              <p class="font-mono text-[0.6rem] uppercase tracking-widest text-white/50">
                The QT mark
              </p>
            </div>
          </div>

          <dl class="relative mt-7 grid grid-cols-[auto_1fr] gap-x-4 gap-y-2.5 text-[0.75rem]">
            <dt class="font-mono text-[0.6rem] uppercase tracking-[0.08em] text-white/45">Product</dt>
            <dd class="text-white/90">Task capture &amp; daily review</dd>
            <dt class="font-mono text-[0.6rem] uppercase tracking-[0.08em] text-white/45">Accent</dt>
            <dd class="flex items-center gap-2 text-white/90">
              <span class="h-2.5 w-2.5 rounded-[3px] bg-lime" /> Signal Lime #D9F45C
            </dd>
            <dt class="font-mono text-[0.6rem] uppercase tracking-[0.08em] text-white/45">Type</dt>
            <dd class="text-white/90">Bricolage Grotesque / Inter</dd>
            <dt class="font-mono text-[0.6rem] uppercase tracking-[0.08em] text-white/45">Stack</dt>
            <dd class="text-white/90">Vue 3 · Tailwind · FastAPI</dd>
          </dl>

          <div class="relative mt-7 rounded-2xl border border-white/10 bg-white/6 p-3.5">
            <div class="flex items-center justify-between text-[0.67rem] text-white/55">
              <span class="font-mono uppercase tracking-[0.08em]">Today</span>
              <span>2 of 4 done</span>
            </div>
            <div class="mt-2 h-1 overflow-hidden rounded-full bg-white/15">
              <div class="h-full w-1/2 rounded-full bg-lime" />
            </div>
            <div class="mt-3 space-y-2">
              <div class="flex items-center gap-2 text-[0.76rem] text-white/85">
                <span class="h-3.5 w-3.5 rounded-sm border border-white/30" />
                Ship the API contract
              </div>
              <div class="flex items-center gap-2 text-[0.76rem] text-white/40 line-through">
                <span class="grid h-3.5 w-3.5 place-items-center rounded-sm bg-lime text-ink">
                  <QtIcon name="check" :size="9" />
                </span>
                Gym / workout
              </div>
            </div>
          </div>
        </aside>
      </section>

      <section class="grid gap-3 sm:grid-cols-3">
        <article v-for="feature in features" :key="feature.id" class="qt-card p-5">
          <div class="flex items-center justify-between">
            <span class="font-mono text-[0.62rem] uppercase tracking-widest text-lime-ink">
              {{ feature.id }}
            </span>
            <span class="h-1.5 w-1.5 rounded-xs bg-lime-deep" />
          </div>
          <h2 class="mt-4 font-display text-lg font-semibold tracking-[-0.02em] text-ink">
            {{ feature.title }}
          </h2>
          <p class="mt-2 text-[0.8rem] leading-relaxed text-ink3">{{ feature.body }}</p>
        </article>
      </section>

      <section class="mt-16 border-t border-ink pt-6">
        <p class="font-mono text-[0.63rem] uppercase tracking-[0.12em] text-lime-ink">The daily loop</p>
        <div class="mt-5 grid gap-3 sm:grid-cols-3">
          <article
            v-for="item in loop"
            :key="item.step"
            class="rounded-2xl border border-line bg-white/70 p-5"
          >
            <div class="flex items-center gap-2.5">
              <span
                class="grid h-8 w-8 place-items-center rounded-full border-2 border-ink bg-white font-mono text-[0.65rem]"
              >
                {{ item.step }}
              </span>
              <h3 class="font-display text-base font-semibold text-ink">{{ item.title }}</h3>
            </div>
            <p class="mt-2.5 text-[0.8rem] leading-relaxed text-ink3">{{ item.body }}</p>
          </article>
        </div>
      </section>

      <section class="mt-16 overflow-hidden rounded-[34px] bg-lime px-6 py-10 sm:px-10">
        <div class="flex flex-col items-start justify-between gap-6 lg:flex-row lg:items-center">
          <div>
            <p class="font-mono text-[0.63rem] uppercase tracking-[0.12em] text-lime-ink">
              Start with a title
            </p>
            <h2 class="mt-2 max-w-[24ch] font-display text-[clamp(1.7rem,3.5vw,2.6rem)] font-semibold leading-[1.02] tracking-[-0.04em] text-ink">
              The rest can wait for when you have a minute.
            </h2>
          </div>
          <div class="flex flex-wrap gap-2.5">
            <router-link to="/auth" class="qt-btn qt-btn-ink px-6">
              Create your account
            </router-link>
            <button
              type="button"
              class="qt-btn border border-ink/25 bg-transparent px-5 text-ink hover:bg-white/30"
              @click="openDemo"
            >
              Try the demo
            </button>
          </div>
        </div>
      </section>
    </main>

    <footer class="border-t border-ink">
      <div
        class="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-7 text-[0.75rem] text-ink3 sm:flex-row sm:items-center sm:justify-between sm:px-8"
      >
        <div class="flex items-center gap-2.5">
          <QtMark :size="22" />
          <span class="font-display text-sm font-semibold tracking-[-0.03em] text-ink">QuickTodo</span>
          <span class="text-ink4">Design &amp; build blueprint v3</span>
          <router-link
            to="/garden"
            class="font-semibold text-ink underline decoration-lime-deep decoration-2 underline-offset-4"
          >
            The Garden →
          </router-link>
        </div>
        <p class="font-mono text-[0.62rem] uppercase tracking-[0.08em]">
          Vue 3 · Tailwind · FastAPI · PostgreSQL
        </p>
      </div>
    </footer>
  </div>
</template>
