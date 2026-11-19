<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import QtIcon from '../components/QtIcon.vue'
import QtMark from '../components/QtMark.vue'
import { firebaseConfigured, useAuthStore } from '../stores/auth'
import { useUiStore } from '../stores/ui'
import { errorMessage } from '../lib/format'

const auth = useAuthStore()
const ui = useUiStore()
const route = useRoute()
const router = useRouter()

const mode = ref<'signin' | 'signup'>('signin')
const email = ref('')
const password = ref('')
const localError = ref<string | null>(null)
const submitting = ref(false)
const online = ref(navigator.onLine)

const OFFLINE_MESSAGE = "You're offline. Sign-in needs a connection."

function syncOnline(): void {
  online.value = navigator.onLine
}

onMounted(() => {
  window.addEventListener('online', syncOnline)
  window.addEventListener('offline', syncOnline)
})

onUnmounted(() => {
  window.removeEventListener('online', syncOnline)
  window.removeEventListener('offline', syncOnline)
})

const heading = computed(() =>
  mode.value === 'signin' ? 'Welcome back' : 'Create your account',
)
const submitLabel = computed(() =>
  submitting.value
    ? 'One moment…'
    : mode.value === 'signin'
      ? 'Sign in'
      : 'Create account',
)

function nextPath(): string {
  const next = route.query.next
  return typeof next === 'string' && next.startsWith('/') ? next : '/home'
}

function switchMode(next: 'signin' | 'signup'): void {
  mode.value = next
  localError.value = null
}

async function submit(): Promise<void> {
  localError.value = null
  if (!online.value) {
    localError.value = OFFLINE_MESSAGE
    return
  }
  if (!email.value.trim() || !password.value) {
    localError.value = 'Enter your email and password.'
    return
  }
  if (mode.value === 'signup' && password.value.length < 6) {
    localError.value = 'Use a password with at least 6 characters.'
    return
  }

  submitting.value = true
  try {
    if (mode.value === 'signin') {
      await auth.signIn(email.value, password.value)
      ui.notify('Welcome back', 'success')
    } else {
      await auth.signUp(email.value, password.value)
      ui.notify('Account created', 'success')
    }
    await router.push(nextPath())
  } catch (cause) {
    localError.value =
      auth.error ?? errorMessage(cause, 'Could not sign you in. Please try again.')
  } finally {
    submitting.value = false
  }
}

async function continueWithGoogle(): Promise<void> {
  localError.value = null
  if (!online.value) {
    localError.value = OFFLINE_MESSAGE
    return
  }
  submitting.value = true
  try {
    await auth.signInWithGoogle()
    ui.notify('Signed in with Google', 'success')
    await router.push(nextPath())
  } catch (cause) {
    localError.value =
      auth.error ?? errorMessage(cause, 'Could not sign in with Google. Please try again.')
  } finally {
    submitting.value = false
  }
}

async function startDemo(): Promise<void> {
  localError.value = null
  submitting.value = true
  try {
    await auth.startDemo()
    ui.notify('Demo workspace ready', 'success')
    await router.push('/home')
  } catch (cause) {
    localError.value = errorMessage(cause, 'Could not start the demo workspace.')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="grid min-h-screen lg:grid-cols-[1fr_1.05fr]">
    <aside class="relative hidden flex-col justify-between overflow-hidden bg-ink p-10 text-white lg:flex">
      <div
        class="pointer-events-none absolute -bottom-24 -left-20 h-80 w-80 rounded-full bg-[radial-gradient(circle,rgba(217,244,92,0.32),transparent_62%)]"
        aria-hidden="true"
      />
      <router-link to="/" class="relative flex items-center gap-2.5">
        <QtMark :size="30" variant="reversed" />
        <span class="font-display text-xl font-semibold tracking-[-0.04em]">
          Quick<span class="text-lime">Todo</span>
        </span>
      </router-link>

      <div class="relative max-w-md">
        <p class="font-mono text-[0.63rem] uppercase tracking-[0.12em] text-lime">
          Three-second capture
        </p>
        <h1 class="mt-3 font-display text-[clamp(2rem,3.4vw,3rem)] font-semibold leading-[1.02] tracking-[-0.04em]">
          Thought to task, before the thought leaves.
        </h1>
        <p class="mt-4 text-[0.9rem] leading-relaxed text-white/60">
          Sign in to sync across devices. Your session is exchanged once with the QuickTodo
          API, then renewed with a rotating refresh token — no Firebase hop on every request.
        </p>

        <ul class="mt-8 space-y-3">
          <li class="flex items-start gap-2.5 text-[0.82rem] text-white/80">
            <span class="mt-0.5 grid h-4 w-4 flex-none place-items-center rounded-full bg-lime text-ink">
              <QtIcon name="check" :size="9" />
            </span>
            Tasks, projects and tags stay in one place.
          </li>
          <li class="flex items-start gap-2.5 text-[0.82rem] text-white/80">
            <span class="mt-0.5 grid h-4 w-4 flex-none place-items-center rounded-full bg-lime text-ink">
              <QtIcon name="check" :size="9" />
            </span>
            Progress, streak and on-time rate come from one summary call.
          </li>
          <li class="flex items-start gap-2.5 text-[0.82rem] text-white/80">
            <span class="mt-0.5 grid h-4 w-4 flex-none place-items-center rounded-full bg-lime text-ink">
              <QtIcon name="check" :size="9" />
            </span>
            The demo workspace needs no account at all.
          </li>
        </ul>
      </div>

      <p class="relative font-mono text-[0.6rem] uppercase tracking-widest text-white/35">
        FastAPI · PostgreSQL · Firebase Auth
      </p>
    </aside>

    <main class="flex flex-col bg-canvas">
      <div class="flex items-center justify-between px-5 py-5 lg:hidden">
        <router-link to="/" class="flex items-center gap-2">
          <QtMark :size="26" />
          <span class="font-display text-lg font-semibold tracking-[-0.04em]">
            Quick<span class="text-lime-ink">Todo</span>
          </span>
        </router-link>
        <router-link to="/" class="text-[0.75rem] font-medium text-ink3 hover:text-ink">
          Back
        </router-link>
      </div>

      <div class="flex flex-1 items-center justify-center px-5 py-8 sm:px-8">
        <div class="w-full max-w-md">
          <div
            v-if="!online"
            class="mb-3 flex items-start gap-2 rounded-xl bg-danger-wash px-3 py-2.5 text-[0.76rem] font-medium leading-relaxed text-danger"
            role="status"
          >
            <QtIcon name="alert" :size="14" class="mt-0.5 flex-none" />
            <p>You're offline. Sign-in needs a connection — the demo workspace still works.</p>
          </div>

          <div class="qt-card p-5 sm:p-6">
            <div class="flex gap-0.5 rounded-full bg-canvas-deep p-0.75" role="tablist">
              <button
                type="button"
                role="tab"
                :aria-selected="mode === 'signin'"
                class="flex-1 rounded-full py-1.5 text-[0.78rem] transition"
                :class="
                  mode === 'signin'
                    ? 'bg-ink font-semibold text-white shadow-1'
                    : 'font-medium text-ink3 hover:text-ink2'
                "
                @click="switchMode('signin')"
              >
                Sign in
              </button>
              <button
                type="button"
                role="tab"
                :aria-selected="mode === 'signup'"
                class="flex-1 rounded-full py-1.5 text-[0.78rem] transition"
                :class="
                  mode === 'signup'
                    ? 'bg-ink font-semibold text-white shadow-1'
                    : 'font-medium text-ink3 hover:text-ink2'
                "
                @click="switchMode('signup')"
              >
                Create account
              </button>
            </div>

            <h2 class="mt-5 font-display text-2xl font-semibold tracking-[-0.03em] text-ink">
              {{ heading }}
            </h2>
            <p class="mt-1 text-[0.8rem] leading-relaxed text-ink3">
              {{
                mode === 'signin'
                  ? 'Pick up where you left off. Your tasks are waiting.'
                  : 'One account, every device, one place for the day.'
              }}
            </p>

            <button
              type="button"
              class="qt-btn qt-btn-outline mt-5 w-full"
              :disabled="submitting || auth.isLoading || !online"
              @click="continueWithGoogle"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <path
                  fill="#4285F4"
                  d="M23.49 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47a5.53 5.53 0 0 1-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z"
                />
                <path
                  fill="#34A853"
                  d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09A11.99 11.99 0 0 0 12 24z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.27 14.29a7.2 7.2 0 0 1 0-4.58V6.62H1.29a12 12 0 0 0 0 10.76l3.98-3.09z"
                />
                <path
                  fill="#EA4335"
                  d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.7 0 3.99 2.47 1.29 6.62l3.98 3.09C6.22 6.86 8.87 4.75 12 4.75z"
                />
              </svg>
              Continue with Google
            </button>

            <div class="my-4 flex items-center gap-3 text-[0.65rem] uppercase tracking-widest text-ink4">
              <span class="h-px flex-1 bg-line" />
              or use email
              <span class="h-px flex-1 bg-line" />
            </div>

            <form class="mt-5 space-y-3.5" @submit.prevent="submit">
              <div>
                <label for="auth-email" class="qt-label">Email</label>
                <input
                  id="auth-email"
                  v-model="email"
                  type="email"
                  autocomplete="email"
                  class="qt-input"
                  placeholder="you@example.com"
                  required
                />
              </div>
              <div>
                <label for="auth-password" class="qt-label">Password</label>
                <input
                  id="auth-password"
                  v-model="password"
                  type="password"
                  :autocomplete="mode === 'signin' ? 'current-password' : 'new-password'"
                  class="qt-input"
                  placeholder="At least 6 characters"
                  required
                />
              </div>

              <p
                v-if="localError"
                class="flex items-start gap-2 rounded-xl bg-danger-wash px-3 py-2.5 text-[0.76rem] font-medium text-danger"
                role="alert"
              >
                <QtIcon name="alert" :size="14" class="mt-0.5 flex-none" />
                {{ localError }}
              </p>

              <button
                type="submit"
                class="qt-btn qt-btn-ink w-full"
                :disabled="submitting || auth.isLoading || !online"
              >
                {{ submitLabel }}
              </button>
            </form>

            <div class="my-4 flex items-center gap-3 text-[0.65rem] uppercase tracking-widest text-ink4">
              <span class="h-px flex-1 bg-line" />
              or
              <span class="h-px flex-1 bg-line" />
            </div>

            <button
              type="button"
              class="qt-btn qt-btn-outline w-full"
              :disabled="submitting"
              @click="startDemo"
            >
              <QtMark :size="16" />
              Continue in demo mode
            </button>

            <p v-if="!firebaseConfigured" class="mt-3 rounded-xl bg-lime-wash px-3 py-2.5 text-[0.7rem] leading-relaxed text-lime-ink">
              Email sign-in needs a Firebase web key. Add
              <code class="font-mono">VITE_FIREBASE_API_KEY</code> to
              <code class="font-mono">vue-project/.env</code> and restart Vite. Demo mode works
              right now.
            </p>
          </div>

          <p class="mt-4 text-center text-[0.7rem] leading-relaxed text-ink3">
            By continuing you agree to keep your own tasks in order. Nothing is shared
            without you.
          </p>
        </div>
      </div>
    </main>
  </div>
</template>
