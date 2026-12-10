<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { errorMessage } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type { AdminTag } from '../../lib/types'

const admin = useAdminStore()
const search = ref('')
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void admin.fetchTags().catch(() => undefined)
})

watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    void admin.fetchTags(search.value).catch(() => undefined)
  }, 250)
})

onBeforeUnmount(() => clearTimeout(searchTimer))

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}

async function remove(tag: AdminTag): Promise<void> {
  const confirmed = window.confirm(
    `Delete the tag “${tag.tag_name}” owned by ${tag.email}? It is removed from ${tag.task_count} task(s).`,
  )
  if (!confirmed) return
  try {
    await admin.removeTag(tag.tag_id)
  } catch (cause) {
    admin.tagsError = errorMessage(cause, 'Unable to delete this tag')
  }
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · Moderation</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">Tags</h1>
    </div>
    <button
      type="button"
      class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
      :disabled="admin.isLoadingTags"
      @click="admin.fetchTags(search)"
    >
      Refresh
    </button>
  </header>

  <div class="mt-5 flex flex-wrap items-end gap-2">
    <label class="min-w-0 flex-1 sm:max-w-xs">
      <span class="sr-only">Search tags</span>
      <input
        v-model="search"
        type="search"
        class="qt-input !h-9 !py-0 !text-[0.82rem]"
        placeholder="Search tag or owner email"
      />
    </label>
    <p class="text-[0.75rem] text-ink3" aria-live="polite">
      <template v-if="admin.isLoadingTags">Loading tags…</template>
      <template v-else>{{ admin.tags.length }} tag{{ admin.tags.length === 1 ? '' : 's' }}</template>
    </p>
  </div>

  <p v-if="admin.tagsError" class="mt-3 text-[0.85rem] text-danger" role="alert">
    {{ admin.tagsError }}
  </p>
  <p v-else-if="admin.notice" class="mt-3 text-[0.85rem] text-ink2" role="status">
    {{ admin.notice }}
  </p>

  <div class="qt-card admin-scroll mt-4">
    <table class="w-full min-w-[46rem] border-collapse text-left text-[0.85rem]">
      <thead>
        <tr class="border-b border-line text-ink3">
          <th scope="col" class="px-4 py-3 font-medium">Tag</th>
          <th scope="col" class="px-4 py-3 font-medium">Owner</th>
          <th scope="col" class="px-4 py-3 font-medium">Tasks</th>
          <th scope="col" class="px-4 py-3 font-medium">Created</th>
          <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="tag in admin.tags"
          :key="tag.tag_id"
          class="border-b border-line-soft last:border-0"
        >
          <td class="min-w-0 px-4 py-3">
            <p class="truncate font-medium text-ink">#{{ tag.tag_name }}</p>
            <p class="truncate text-[0.72rem] text-ink3">{{ tag.description || '—' }}</p>
          </td>
          <td class="min-w-0 px-4 py-3">
            <RouterLink
              :to="`/admin/users/${tag.user_id}`"
              class="block max-w-[14rem] truncate text-ink2 hover:text-ink hover:underline"
            >
              {{ tag.email }}
            </RouterLink>
          </td>
          <td class="px-4 py-3 text-ink2 [font-variant-numeric:tabular-nums]">
            {{ tag.task_count }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-ink3 [font-variant-numeric:tabular-nums]">
            {{ formatDate(tag.created_at) }}
          </td>
          <td class="whitespace-nowrap px-4 py-3 text-right">
            <button
              type="button"
              class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
              @click="remove(tag)"
            >
              Delete
            </button>
          </td>
        </tr>
        <tr v-if="!admin.isLoadingTags && !admin.tags.length">
          <td colspan="5" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
            No tags match this search.
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
