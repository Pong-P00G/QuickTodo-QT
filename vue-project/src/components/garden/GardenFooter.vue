<script setup lang="ts">
const links = [
  { to: '/garden/world', label: 'The World' },
  { to: '/garden/garden', label: 'Garden' },
  { to: '/garden/browse', label: 'Browse' },
  { to: '/garden/inventory', label: 'Inventory' },
  { to: '/garden/shop', label: 'Shop' },
  { to: '/garden/story', label: 'Story' },
]

const overline = 'font-mono text-[0.62rem] font-semibold uppercase tracking-[0.14em] text-lime-ink'
</script>

<template>
  <footer class="border-t-2 border-ink bg-canvas">
    <div
      class="mx-auto grid w-full max-w-[1190px] gap-8 px-4 py-10 sm:px-6 md:grid-cols-[1.4fr_1fr_1fr]"
    >
      <div>
        <div class="flex items-center gap-2.5">
          <span
            class="grid h-7 w-7 grid-cols-2 gap-[3px] border-2 border-ink bg-ink p-[4px] shadow-[2px_2px_0_var(--color-ink)]"
            aria-hidden="true"
          >
            <span class="bg-lime" />
            <span class="bg-white/25" />
            <span class="bg-white/25" />
            <span class="bg-lime" />
          </span>
          <span class="font-display text-base font-bold tracking-[-0.03em] text-ink">The Garden</span>
        </div>
        <p class="mt-3 max-w-[34ch] text-[0.8rem] leading-relaxed text-ink3">
          A quiet meta-layer for QuickTodo. Small promises become Moments; Moments become
          trees, companions, and secret designs.
        </p>
        <p class="mt-4 font-pixel text-[0.42rem] leading-[1.9] text-ink4">
          40 SPECIES · 320 GROWTH FORMS · 10 RELICS
        </p>
      </div>

      <nav aria-label="Garden pages">
        <p :class="overline">Explore</p>
        <ul class="mt-3 space-y-1.5">
          <li v-for="link in links" :key="link.to">
            <router-link
              :to="link.to"
              class="inline-flex border-b-2 border-transparent text-[0.8rem] font-semibold text-ink2 transition hover:border-lime-deep hover:text-ink"
            >
              {{ link.label }}
            </router-link>
          </li>
        </ul>
      </nav>

      <div>
        <p :class="overline">Keep the loop</p>
        <p class="mt-3 text-[0.8rem] leading-relaxed text-ink3">
          Moments are earned by finishing tasks you chose, and by tending the Grove once a day.
          Nothing here can be bought with money.
        </p>
        <router-link
          to="/home"
          class="mt-3 inline-flex items-center gap-1 border-2 border-ink bg-surface px-3 py-1.5 text-[0.76rem] font-bold text-ink shadow-[2px_2px_0_var(--color-ink)] transition hover:-translate-y-0.5"
        >
          Back to QuickTodo
        </router-link>
      </div>
    </div>
    <div class="border-t-2 border-ink">
      <div
        class="mx-auto flex w-full max-w-[1190px] flex-col gap-2 px-4 py-4 text-[0.68rem] text-ink4 sm:flex-row sm:items-center sm:justify-between sm:px-6"
      >
        <p>© {{ new Date().getFullYear() }} The Garden · Keeper of Little Hours</p>
        <p class="font-pixel text-[0.42rem] leading-[1.9]">
          A CHRONICLE OF THE FIRST PROMISE
        </p>
      </div>
    </div>
  </footer>
</template>
