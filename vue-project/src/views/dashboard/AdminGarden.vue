<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import AdminDialog from '../../components/AdminDialog.vue'
import { errorMessage } from '../../lib/format'
import { useAdminStore } from '../../stores/admin'
import type {
  AdminGardenGrowthStageInput,
  AdminGardenRarity,
  AdminGardenSpecies,
  AdminGardenSpeciesCreateInput,
  AdminGardenSpeciesInput,
} from '../../lib/types'

interface ManifestStage {
  stage_index?: number
  display_name?: string
  moment_threshold?: number
  model_path?: string
  short_description?: string
  lore?: string
}

interface ParsedAssetManifest {
  asset_id?: string
  display_name?: string
  category?: 'tree' | 'pet'
  rarity?: AdminGardenRarity
  short_description?: string
  lore?: string
  model_path?: string
  stages: ManifestStage[]
}

interface DraftStage {
  file: File
  display_name: string
  moment_threshold: number
  short_description?: string
  lore?: string
}

const RARITIES: AdminGardenRarity[] = [
  'common',
  'uncommon',
  'rare',
  'epic',
  'legendary',
  'secret',
]
const STAGE_NAMES = [
  'Seed',
  'Germinating Seed',
  'Sprout',
  'Seedling',
  'Sapling',
  'Young Tree',
  'Mature',
  'Elder',
]
const STAGE_THRESHOLDS = [0, 4, 10, 20, 35, 55, 80, 120]

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null
}

function manifestText(raw: Record<string, unknown>, keys: string[]): string | undefined {
  for (const key of keys) {
    const value = raw[key]
    if (typeof value === 'string' && value.trim()) return value.trim()
  }
  return undefined
}

function manifestNumber(raw: Record<string, unknown>, keys: string[]): number | undefined {
  for (const key of keys) {
    const value = raw[key]
    if (typeof value === 'number' && Number.isFinite(value)) return value
    if (typeof value === 'string' && value.trim() && Number.isFinite(Number(value))) {
      return Number(value)
    }
  }
  return undefined
}

/** Tolerant reader for the model packages admins drop: a species object, a
 * catalog with a species list, or an object exposing growth stages. */
function parseAssetManifest(value: unknown): ParsedAssetManifest {
  const result: ParsedAssetManifest = { stages: [] }
  let raw = asRecord(value)
  if (!raw) return result

  for (const key of ['species', 'assets', 'items']) {
    const list = raw[key]
    if (Array.isArray(list) && list.length) {
      raw = asRecord(list[0])
      break
    }
  }
  const nested = asRecord(raw?.species) ?? asRecord(raw?.asset) ?? asRecord(raw?.data)
  if (nested) raw = nested
  if (!raw) return result

  result.asset_id = manifestText(raw, ['asset_id', 'id', 'slug'])
  result.display_name = manifestText(raw, ['display_name', 'name', 'title'])
  const category = manifestText(raw, ['category'])
  if (category === 'tree' || category === 'pet') result.category = category
  else if (result.asset_id?.startsWith('pet.')) result.category = 'pet'
  const rarity = manifestText(raw, ['rarity'])
  if (rarity && RARITIES.includes(rarity as AdminGardenRarity)) {
    result.rarity = rarity as AdminGardenRarity
  }
  result.short_description = manifestText(raw, ['short_description', 'description'])
  result.lore = manifestText(raw, ['lore'])
  result.model_path = manifestText(raw, ['model_path', 'model', 'glb', 'file'])

  const stageValue = raw.stages ?? raw.growth_stages ?? raw.growth
  const stageList = Array.isArray(stageValue) ? stageValue : []
  result.stages = stageList
    .map((entry, index): ManifestStage | null => {
      const stage = asRecord(entry)
      if (!stage) return null
      return {
        stage_index: manifestNumber(stage, ['stage_index', 'index', 'stage']) ?? index + 1,
        display_name: manifestText(stage, ['display_name', 'name', 'title']),
        moment_threshold: manifestNumber(stage, ['moment_threshold', 'threshold', 'moments']),
        model_path: manifestText(stage, ['model_path', 'model', 'glb', 'path', 'file']),
        short_description: manifestText(stage, ['short_description', 'description']),
        lore: manifestText(stage, ['lore']),
      }
    })
    .filter((stage): stage is ManifestStage => stage !== null)
  return result
}

function fileName(path: string): string {
  return path.split(/[\\/]/).pop()?.toLowerCase() ?? ''
}

const admin = useAdminStore()
const saving = ref<Set<string>>(new Set())

const showForm = ref(false)
const editing = ref<AdminGardenSpecies | null>(null)
const formSaving = ref(false)
const formError = ref<string | null>(null)
const dropActive = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const droppedFiles = ref<File[]>([])
const manifest = ref<ParsedAssetManifest | null>(null)
const draftStages = ref<DraftStage[]>([])
const mainModelFile = ref<File | null>(null)
const form = reactive({
  asset_id: '',
  display_name: '',
  category: 'tree' as 'tree' | 'pet',
  rarity: 'common' as AdminGardenRarity,
  model_path: '',
  short_description: '',
  lore: '',
  unlock_level: 1,
  cost_moments: 5,
  cost_points: 0,
  sell_value: 1,
  is_enabled: true,
  is_starter: false,
  sort_order: 0,
})

function resetForm(): void {
  form.asset_id = ''
  form.display_name = ''
  form.category = 'tree'
  form.rarity = 'common'
  form.model_path = ''
  form.short_description = ''
  form.lore = ''
  form.unlock_level = 1
  form.cost_moments = 5
  form.cost_points = 0
  form.sell_value = 1
  form.is_enabled = true
  form.is_starter = false
  form.sort_order = 0
  formError.value = null
  dropActive.value = false
  droppedFiles.value = []
  manifest.value = null
  draftStages.value = []
  mainModelFile.value = null
}

function openCreate(): void {
  editing.value = null
  resetForm()
  showForm.value = true
}

function openEdit(species: AdminGardenSpecies): void {
  editing.value = species
  form.asset_id = species.asset_id
  form.display_name = species.display_name
  form.category = species.category === 'pet' ? 'pet' : 'tree'
  form.rarity = species.rarity as AdminGardenRarity
  form.model_path = species.model_path ?? ''
  form.short_description = species.short_description ?? ''
  form.lore = species.lore ?? ''
  form.unlock_level = species.unlock_level
  form.cost_moments = species.cost_moments
  form.cost_points = species.cost_points
  form.sell_value = species.sell_value
  form.is_enabled = species.is_enabled
  form.is_starter = species.is_starter
  form.sort_order = species.sort_order
  formError.value = null
  droppedFiles.value = []
  manifest.value = null
  draftStages.value = []
  mainModelFile.value = null
  showForm.value = true
}

async function addFiles(list: File[]): Promise<void> {
  const supported = list.filter((file) => /\.(glb|json)$/i.test(file.name))
  if (!supported.length) {
    formError.value = 'Drop .glb model files or an assets.json manifest.'
    return
  }

  const known = new Set(droppedFiles.value.map((file) => fileName(file.name)))
  for (const file of supported) {
    const key = fileName(file.name)
    if (known.has(key)) continue
    known.add(key)
    droppedFiles.value.push(file)
  }

  const jsonFile = droppedFiles.value.find((file) => /\.json$/i.test(file.name))
  if (jsonFile) {
    try {
      manifest.value = parseAssetManifest(JSON.parse(await jsonFile.text()))
      const parsed = manifest.value
      if (parsed.asset_id) form.asset_id = parsed.asset_id
      if (parsed.display_name) form.display_name = parsed.display_name
      if (parsed.category) form.category = parsed.category
      if (parsed.rarity) form.rarity = parsed.rarity
      if (parsed.short_description) form.short_description = parsed.short_description
      if (parsed.lore) form.lore = parsed.lore
    } catch {
      manifest.value = null
      formError.value = `${jsonFile.name} is not valid JSON.`
    }
  } else if (manifest.value) {
    // A manifest without an id still suggests a slug from the display name.
    if (!form.asset_id && form.display_name) {
      form.asset_id = `${form.category}.${form.display_name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`
    }
  }

  rebuildDrafts()
}

function rebuildDrafts(): void {
  const glbs = droppedFiles.value.filter((file) => /\.glb$/i.test(file.name))
  if (!glbs.length) {
    draftStages.value = []
    mainModelFile.value = null
    return
  }

  const manifestModel = manifest.value?.model_path
    ? fileName(manifest.value.model_path)
    : ''
  const main: File | null =
    (manifestModel && glbs.find((file) => fileName(file.name) === manifestModel)) ||
    glbs.find((file) => !/growth|stage/i.test(file.name)) ||
    glbs[0] ||
    null
  mainModelFile.value = main
  const growth = glbs.filter((file) => file !== main)

  const stages = manifest.value?.stages ?? []
  const rank = (file: File): number => {
    const index = stages.findIndex(
      (stage) => stage.model_path && fileName(stage.model_path) === fileName(file.name),
    )
    return index === -1 ? 99 : index
  }
  const ordered = [...growth].sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name))

  draftStages.value = ordered.slice(0, 8).map((file, index) => {
    const matched =
      stages.find(
        (stage) => stage.model_path && fileName(stage.model_path) === fileName(file.name),
      ) ?? (stages.length === ordered.length ? stages[index] : undefined)
    return {
      file,
      display_name: matched?.display_name || STAGE_NAMES[index] || `Stage ${index + 1}`,
      moment_threshold: matched?.moment_threshold ?? STAGE_THRESHOLDS[index] ?? (index + 1) * 10,
      short_description: matched?.short_description,
      lore: matched?.lore,
    }
  })

  // The model path comes from the upload response once files are stored.
  form.model_path = ''
}

function onDrop(event: DragEvent): void {
  dropActive.value = false
  void addFiles(Array.from(event.dataTransfer?.files ?? []))
}

function onPickFiles(event: Event): void {
  const input = event.target as HTMLInputElement
  if (input.files) void addFiles(Array.from(input.files))
  input.value = ''
}

function clearFiles(): void {
  droppedFiles.value = []
  manifest.value = null
  draftStages.value = []
  mainModelFile.value = null
  form.model_path = ''
}

async function submitForm(): Promise<void> {
  const hasModelFiles = !editing.value && droppedFiles.value.some((file) => /\.glb$/i.test(file.name))
  if (!form.asset_id.trim() || !form.display_name.trim()) return
  if (!hasModelFiles && !form.model_path.trim()) {
    formError.value = 'Drop a .glb model or enter a model path.'
    return
  }

  let modelPath = form.model_path.trim()
  let growthStages: AdminGardenGrowthStageInput[] = []

  formSaving.value = true
  formError.value = null
  try {
    if (hasModelFiles) {
      const upload = await admin.uploadGardenAssets(form.asset_id.trim(), droppedFiles.value)
      const pathByFile = new Map<string, string>()
      droppedFiles.value.forEach((file, index) => {
        const stored = upload.files[index]
        if (stored?.kind === 'model') pathByFile.set(file.name, stored.path)
      })
      modelPath = upload.model_path ?? modelPath
      growthStages = draftStages.value
        .map((stage, index) => ({
          stage_index: index + 1,
          display_name: stage.display_name,
          moment_threshold: stage.moment_threshold,
          model_path: pathByFile.get(stage.file.name) ?? '',
          short_description: stage.short_description ?? null,
          lore: stage.lore ?? null,
        }))
        .filter((stage) => stage.model_path)
    }

    if (!modelPath) {
      formError.value = 'The upload did not return a model file.'
      return
    }

  const payload: AdminGardenSpeciesInput = {
    display_name: form.display_name.trim(),
    category: form.category,
    rarity: form.rarity,
    model_path: modelPath,
    short_description: form.short_description.trim() || null,
    lore: form.lore.trim() || null,
    unlock_level: Number(form.unlock_level),
    cost_moments: Number(form.cost_moments),
    cost_points: Number(form.cost_points),
    sell_value: Number(form.sell_value),
    is_enabled: form.is_enabled,
    is_starter: form.is_starter,
    sort_order: Number(form.sort_order),
  }

    if (editing.value) {
      await admin.updateGardenSpecies(editing.value.asset_id, payload)
    } else {
      const created: AdminGardenSpeciesCreateInput = {
        ...payload,
        asset_id: form.asset_id.trim(),
        growth_stages: growthStages,
      }
      await admin.createGardenSpecies(created)
    }
    showForm.value = false
  } catch (cause) {
    formError.value = errorMessage(cause, 'Unable to save this species')
  } finally {
    formSaving.value = false
  }
}

async function removeSpecies(species: AdminGardenSpecies): Promise<void> {
  const confirmed = window.confirm(
    `Delete ${species.display_name} from the catalog? Species owned by players cannot be deleted. Catalog-seeded entries reappear after the next server boot.`,
  )
  if (!confirmed) return
  try {
    await admin.deleteGardenSpecies(species.asset_id)
  } catch (cause) {
    admin.speciesError = errorMessage(cause, 'Unable to delete this species')
  }
}

onMounted(() => {
  if (!admin.gardenOverview) void admin.fetchGardenOverview().catch(() => undefined)
  if (!admin.gardenSpecies.length) void admin.fetchGardenSpecies().catch(() => undefined)
})

const overview = computed(() => admin.gardenOverview)

const cards = computed(() => [
  {
    key: 'species',
    label: 'Catalog species',
    value: overview.value?.species_total ?? 0,
    note: `${overview.value?.species_enabled ?? 0} enabled · ${
      (overview.value?.species_total ?? 0) - (overview.value?.species_enabled ?? 0)
    } hidden`,
  },
  {
    key: 'players',
    label: 'Garden profiles',
    value: overview.value?.user_profiles ?? 0,
    note: 'players with a garden',
  },
  {
    key: 'owned',
    label: 'Owned plants',
    value: overview.value?.owned_species ?? 0,
    note: 'species in player gardens',
  },
  {
    key: 'placements',
    label: 'World placements',
    value: overview.value?.placements ?? 0,
    note: 'plants placed in biomes',
  },
  {
    key: 'moments',
    label: 'Moments earned',
    value: overview.value?.moments_total ?? 0,
    note: `${overview.value?.transactions ?? 0} ledger entries`,
  },
  {
    key: 'content',
    label: 'World content',
    value: overview.value?.biome_count ?? 0,
    note: `${overview.value?.character_count ?? 0} characters · ${
      overview.value?.chapter_count ?? 0
    } chapters`,
  },
])

function rarityClass(rarity: string): string {
  if (rarity === 'legendary' || rarity === 'secret') return 'bg-lime text-ink'
  if (rarity === 'epic') return 'bg-lime-wash text-lime-ink'
  return 'bg-canvas-deep text-ink2'
}

function formatDate(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

async function toggleSpecies(species: AdminGardenSpecies): Promise<void> {
  saving.value.add(species.asset_id)
  try {
    await admin.updateGardenSpecies(species.asset_id, { is_enabled: !species.is_enabled })
  } catch {
    // Error text is surfaced by the store.
  } finally {
    saving.value.delete(species.asset_id)
  }
}

function refresh(): void {
  void admin.fetchGardenOverview().catch(() => undefined)
  void admin.fetchGardenSpecies().catch(() => undefined)
}
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <p class="qt-overline">Admin · Garden</p>
      <h1 class="mt-1 font-display text-xl font-semibold tracking-[-0.03em] text-ink sm:text-2xl">
        Garden
      </h1>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <button type="button" class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]" @click="openCreate">
        Add species
      </button>
      <button
        type="button"
        class="qt-btn qt-btn-outline !h-9 !text-[0.8rem]"
        :disabled="admin.isLoadingGarden || admin.isLoadingSpecies"
        @click="refresh"
      >
        Refresh
      </button>
    </div>
  </header>

  <p v-if="admin.gardenError" class="mt-4 text-[0.85rem] text-danger" role="alert">
    {{ admin.gardenError }}
  </p>

  <div v-else-if="!overview" class="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
    <div v-for="index in 6" :key="index" class="h-28 animate-pulse rounded-xl bg-canvas-deep" />
  </div>

  <template v-else>
    <div class="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <div v-for="card in cards" :key="card.key" class="qt-card p-5">
        <p class="text-[0.78rem] font-semibold text-ink2">{{ card.label }}</p>
        <p
          class="mt-2 font-display text-3xl font-semibold text-ink [font-variant-numeric:tabular-nums]"
        >
          {{ card.value }}
        </p>
        <p class="mt-1 text-[0.72rem] text-ink3">{{ card.note }}</p>
      </div>
    </div>

    <section class="mt-8" aria-labelledby="admin-garden-species">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="admin-garden-species" class="qt-overline">Species catalog</h2>
        <p class="text-[0.72rem] text-ink3">Disabling hides a species from the shop.</p>
      </div>

      <p v-if="admin.speciesError" class="mt-2 text-[0.85rem] text-danger" role="alert">
        {{ admin.speciesError }}
      </p>

      <div class="qt-card admin-scroll mt-2">
        <table class="w-full min-w-[46rem] border-collapse text-left text-[0.85rem]">
          <thead>
            <tr class="border-b border-line text-ink3">
              <th scope="col" class="px-4 py-3 font-medium">Species</th>
              <th scope="col" class="px-4 py-3 font-medium">Category</th>
              <th scope="col" class="px-4 py-3 font-medium">Rarity</th>
              <th scope="col" class="px-4 py-3 font-medium">Unlock</th>
              <th scope="col" class="px-4 py-3 font-medium">Cost</th>
              <th scope="col" class="px-4 py-3 font-medium">Owners</th>
              <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">Visibility</span></th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="species in admin.gardenSpecies"
              :key="species.asset_id"
              class="border-b border-line-soft last:border-0"
              :class="{ 'opacity-60': !species.is_enabled }"
            >
              <td class="min-w-0 px-4 py-3">
                <p class="truncate font-medium text-ink">{{ species.display_name }}</p>
                <p class="truncate font-mono text-[0.66rem] text-ink4">{{ species.asset_id }}</p>
              </td>
              <td class="px-4 py-3 capitalize text-ink2">{{ species.category }}</td>
              <td class="px-4 py-3">
                <span
                  class="inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[0.66rem] font-semibold uppercase tracking-[0.08em]"
                  :class="rarityClass(species.rarity)"
                >
                  {{ species.rarity }}
                </span>
              </td>
              <td class="px-4 py-3 text-ink2">Lv {{ species.unlock_level }}</td>
              <td class="px-4 py-3 text-ink2 [font-variant-numeric:tabular-nums]">
                {{ species.cost_moments }} moments
              </td>
              <td class="px-4 py-3 text-ink2 [font-variant-numeric:tabular-nums]">
                {{ species.owner_count }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right">
                <button
                  type="button"
                  class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem]"
                  @click="openEdit(species)"
                >
                  Edit
                </button>
                <button
                  type="button"
                  class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem]"
                  :class="{ '!text-danger': species.is_enabled }"
                  :disabled="saving.has(species.asset_id)"
                  @click="toggleSpecies(species)"
                >
                  {{ species.is_enabled ? 'Disable' : 'Enable' }}
                </button>
                <button
                  type="button"
                  class="qt-btn qt-btn-ghost !h-10 !px-3 py-1 sm:!h-8 !text-[0.75rem] !text-danger"
                  @click="removeSpecies(species)"
                >
                  Delete
                </button>
              </td>
            </tr>
            <tr v-if="!admin.isLoadingSpecies && !admin.gardenSpecies.length">
              <td colspan="7" class="px-4 py-10 text-center text-[0.82rem] text-ink3">
                The catalog is empty. Boot the API to run the seeder.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div class="mt-8 grid gap-4 lg:grid-cols-2">
      <section aria-labelledby="admin-garden-top">
        <h2 id="admin-garden-top" class="qt-overline">Most owned species</h2>
        <div class="qt-card mt-2 divide-y divide-line-soft">
          <div
            v-for="species in overview.top_species"
            :key="species.asset_id"
            class="flex items-center justify-between gap-3 px-5 py-3"
          >
            <span class="min-w-0 truncate text-[0.82rem] text-ink2">
              {{ species.display_name }}
            </span>
            <span class="flex-none font-mono text-[0.7rem] text-ink3">
              {{ species.owner_count }} owner{{ species.owner_count === 1 ? '' : 's' }}
            </span>
          </div>
          <p v-if="!overview.top_species.length" class="px-5 py-6 text-center text-[0.8rem] text-ink3">
            No species owned yet.
          </p>
        </div>
      </section>

      <section aria-labelledby="admin-garden-ledger">
        <h2 id="admin-garden-ledger" class="qt-overline">Recent moment ledger</h2>
        <div class="qt-card mt-2 divide-y divide-line-soft">
          <div
            v-for="entry in overview.recent_transactions"
            :key="entry.moment_transaction_id"
            class="flex items-center justify-between gap-3 px-5 py-3"
          >
            <div class="min-w-0">
              <p class="truncate text-[0.8rem] text-ink2">{{ entry.email }}</p>
              <p class="truncate text-[0.68rem] text-ink4">
                {{ entry.source_type }} · {{ formatDate(entry.created_at) }}
              </p>
            </div>
            <span
              class="flex-none font-mono text-[0.75rem] font-semibold [font-variant-numeric:tabular-nums]"
              :class="entry.amount >= 0 ? 'text-lime-ink' : 'text-danger'"
            >
              {{ entry.amount > 0 ? '+' : '' }}{{ entry.amount }}
            </span>
          </div>
          <p
            v-if="!overview.recent_transactions.length"
            class="px-5 py-6 text-center text-[0.8rem] text-ink3"
          >
            No garden activity yet.
          </p>
        </div>
      </section>
    </div>
  </template>

  <AdminDialog
    v-if="showForm"
    :title="editing ? 'Edit species' : 'Add species'"
    :description="
      editing
        ? 'Catalog values save immediately. The boot seeder restores the display name and pricing of seeded species.'
        : 'Drop the model package and we fill in the id, name, model and growth stages for you.'
    "
    wide
    @close="showForm = false"
  >
    <form id="admin-species-form" class="space-y-3" @submit.prevent="submitForm">
      <div v-if="!editing" class="rounded-xl border border-dashed border-line-soft bg-canvas-deep/40 p-3">
        <input
          ref="fileInput"
          type="file"
          multiple
          accept=".glb,.json,application/json"
          class="sr-only"
          @change="onPickFiles"
        />
        <div
          role="button"
          tabindex="0"
          class="rounded-lg px-3 py-6 text-center transition-colors"
          :class="dropActive ? 'bg-lime-wash' : 'hover:bg-canvas-deep/60'"
          @click="fileInput?.click()"
          @keydown.enter.prevent="fileInput?.click()"
          @keydown.space.prevent="fileInput?.click()"
          @dragover.prevent="dropActive = true"
          @dragleave.self="dropActive = false"
          @drop.prevent="onDrop"
        >
          <p class="text-[0.85rem] font-semibold text-ink">Drag &amp; drop the model package</p>
          <p class="mt-1 text-[0.74rem] text-ink3">
            Species .glb · growth .glb files · assets.json — or click to choose files
          </p>
        </div>

        <div v-if="droppedFiles.length" class="mt-3 space-y-1 text-[0.74rem] text-ink2">
          <p>
            <span class="font-semibold">Model:</span>
            {{ mainModelFile?.name ?? 'not detected' }}
          </p>
          <p v-if="draftStages.length">
            <span class="font-semibold">Growth:</span>
            {{ draftStages.length }} stage{{ draftStages.length === 1 ? '' : 's' }} detected
          </p>
          <p v-if="manifest"><span class="font-semibold">Manifest:</span> assets.json read</p>
          <ul v-if="draftStages.length" class="mt-2 max-h-32 space-y-1 overflow-y-auto">
            <li
              v-for="(stage, index) in draftStages"
              :key="stage.file.name"
              class="flex items-baseline justify-between gap-2 border-b border-line-soft/60 pb-1"
            >
              <span class="truncate">{{ index + 1 }}. {{ stage.display_name }}</span>
              <span class="flex-none font-mono text-[0.66rem] text-ink4">
                {{ stage.moment_threshold }}m · {{ stage.file.name }}
              </span>
            </li>
          </ul>
          <button
            type="button"
            class="qt-btn qt-btn-ghost !h-7 !px-2 !text-[0.7rem]"
            @click="clearFiles"
          >
            Clear files
          </button>
        </div>
      </div>

      <div class="grid gap-3 sm:grid-cols-2">
        <label class="block">
          <span class="qt-overline">Asset ID</span>
          <input
            v-model="form.asset_id"
            type="text"
            required
            maxlength="100"
            :disabled="Boolean(editing)"
            class="qt-input mt-1 !h-9 !py-0 font-mono !text-[0.8rem] disabled:opacity-60"
            placeholder="tree.maple"
          />
        </label>
        <label class="block">
          <span class="qt-overline">Display name</span>
          <input
            v-model="form.display_name"
            type="text"
            required
            maxlength="120"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
            placeholder="Maple"
          />
        </label>
      </div>

      <div class="grid gap-3 sm:grid-cols-2">
        <label class="block">
          <span class="qt-overline">Category</span>
          <select v-model="form.category" class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]">
            <option value="tree">Tree</option>
            <option value="pet">Pet</option>
          </select>
        </label>
        <label class="block">
          <span class="qt-overline">Rarity</span>
          <select v-model="form.rarity" class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]">
            <option value="common">Common</option>
            <option value="uncommon">Uncommon</option>
            <option value="rare">Rare</option>
            <option value="epic">Epic</option>
            <option value="legendary">Legendary</option>
            <option value="secret">Secret</option>
          </select>
        </label>
      </div>

      <label v-if="editing || !mainModelFile" class="block">
        <span class="qt-overline">Model path</span>
        <input
          v-model="form.model_path"
          type="text"
          required
          maxlength="500"
          class="qt-input mt-1 !h-9 !py-0 font-mono !text-[0.8rem]"
          placeholder="/garden/models/growth/growth_maple.glb"
        />
      </label>
      <p v-else class="text-[0.74rem] text-ink3">
        The dropped model uploads to the API when you create the species.
      </p>

      <div class="grid gap-3 sm:grid-cols-2">
        <label class="block">
          <span class="qt-overline">Short description</span>
          <textarea v-model="form.short_description" rows="2" class="qt-input mt-1 text-[0.85rem]" />
        </label>
        <label class="block">
          <span class="qt-overline">Lore</span>
          <textarea v-model="form.lore" rows="2" class="qt-input mt-1 text-[0.85rem]" />
        </label>
      </div>

      <div class="grid gap-3 sm:grid-cols-3">
        <label class="block">
          <span class="qt-overline">Unlock level</span>
          <input
            v-model.number="form.unlock_level"
            type="number"
            min="1"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          />
        </label>
        <label class="block">
          <span class="qt-overline">Cost (moments)</span>
          <input
            v-model.number="form.cost_moments"
            type="number"
            min="0"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          />
        </label>
        <label class="block">
          <span class="qt-overline">Cost (points)</span>
          <input
            v-model.number="form.cost_points"
            type="number"
            min="0"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          />
        </label>
        <label class="block">
          <span class="qt-overline">Sell value</span>
          <input
            v-model.number="form.sell_value"
            type="number"
            min="0"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          />
        </label>
        <label class="block">
          <span class="qt-overline">Sort order</span>
          <input
            v-model.number="form.sort_order"
            type="number"
            min="0"
            class="qt-input mt-1 !h-9 !py-0 !text-[0.85rem]"
          />
        </label>
      </div>

      <div class="flex flex-wrap items-center gap-4">
        <label class="flex items-center gap-2">
          <input v-model="form.is_enabled" type="checkbox" class="accent-lime" />
          <span class="text-[0.82rem] text-ink2">Enabled in the shop</span>
        </label>
        <label class="flex items-center gap-2">
          <input v-model="form.is_starter" type="checkbox" class="accent-lime" />
          <span class="text-[0.82rem] text-ink2">Starter species</span>
        </label>
      </div>

      <p v-if="formError" class="text-[0.82rem] text-danger" role="alert">{{ formError }}</p>
    </form>

    <template #footer>
      <button type="button" class="qt-btn qt-btn-ghost !h-9 !text-[0.8rem]" @click="showForm = false">
        Cancel
      </button>
      <button
        type="submit"
        form="admin-species-form"
        class="qt-btn qt-btn-lime !h-9 !text-[0.8rem]"
        :disabled="formSaving"
      >
        {{ formSaving ? 'Saving…' : editing ? 'Save changes' : 'Create species' }}
      </button>
    </template>
  </AdminDialog>
</template>
