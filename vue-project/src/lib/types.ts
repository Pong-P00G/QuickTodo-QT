export type Priority = 1 | 2 | 3
export type StatusFilter = 'todo' | 'completed' | 'pending'

export interface AuthUser {
  user_id: number
  email: string
  username: string | null
  photo_url: string | null
  role: 'admin' | 'user'
  is_active: boolean
  is_verified: boolean
  last_login: string | null
  created_at: string
  updated_at: string
}

export interface AdminStats {
  total_users: number
  active_users: number
  disabled_users: number
  admin_users: number
  new_users_7d: number
  total_todos: number
  completed_todos: number
  overdue_todos: number
  active_reminders: number
  active_projects: number
}

export interface AdminUserCreateInput {
  email: string
  username?: string | null
  role: 'admin' | 'user'
  is_active: boolean
}

export interface AdminUserUpdateInput {
  email?: string
  username?: string | null
  photo_url?: string | null
  is_verified?: boolean
  role?: 'admin' | 'user'
  is_active?: boolean
}

export interface AdminUserDetail extends AuthUser {
  firebase_uid: string
  todo_count: number
  open_todo_count: number
  completed_todo_count: number
  overdue_todo_count: number
  project_count: number
  tag_count: number
  reminder_count: number
}

export interface AdminSystemStatus {
  status: 'ok' | 'degraded'
  database_ok: boolean
  database_target: string | null
  schema_revision: string | null
  firebase_configured: boolean
  active_sessions: number
  uptime_seconds: number
  server_time: string
  auto_create_schema: boolean
  debug: boolean
  cookie_secure: boolean
  cors_origins: string[]
}

export interface AdminProject {
  project_id: number
  user_id: number
  email: string
  project_name: string
  description: string | null
  color: string
  icon: string | null
  position: number
  archived_at: string | null
  task_count: number
  created_at: string | null
  updated_at: string | null
}

export interface AdminTag {
  tag_id: number
  user_id: number
  email: string
  tag_name: string
  description: string | null
  task_count: number
  created_at: string | null
  updated_at: string | null
}

export interface AdminReminder {
  reminder_id: number
  user_id: number
  email: string
  todo_id: number | null
  project_id: number | null
  title: string
  message: string | null
  remind_at: string
  is_active: boolean
  is_daily: boolean
  sent_at: string | null
  created_at: string | null
}

export interface AdminSession {
  refresh_token_id: number
  user_id: number
  email: string
  device_id: string | null
  user_agent: string | null
  created_at: string | null
  expires_at: string | null
}

export interface AdminNotification {
  notification_id: number
  user_id: number
  email: string
  todo_id: number | null
  title: string
  message: string | null
  is_read: boolean
  remind_at: string | null
  sent_at: string | null
  created_at: string
}

export interface AdminDevice {
  device_id: number
  user_id: number
  email: string
  device_identifier: string
  platform: string | null
  push_token: string | null
  created_at: string | null
  updated_at: string | null
}

export interface AdminTask {
  todo_id: number
  user_id: number
  email: string
  title: string
  description: string | null
  is_completed: boolean
  priority: number
  due_date: string | null
  completed_at: string | null
  project_id: number | null
  project_name: string | null
  created_at: string | null
}

export interface AdminTaskInput {
  title: string
  description?: string | null
  priority: 1 | 2 | 3
  due_date?: string | null
  project_id?: number | null
  is_completed?: boolean
}

export interface AdminTaskCreateInput extends AdminTaskInput {
  user_id: number
}

export type AdminTaskStatus = 'all' | 'open' | 'completed' | 'overdue'

export interface AdminGardenSpecies {
  asset_id: string
  display_name: string
  category: string
  rarity: string
  short_description: string | null
  lore: string | null
  model_path: string | null
  unlock_level: number
  cost_moments: number
  cost_points: number
  sell_value: number
  is_enabled: boolean
  is_starter: boolean
  sort_order: number
  owner_count: number
}

export type AdminGardenCategory = 'tree' | 'pet'
export type AdminGardenRarity =
  | 'common'
  | 'uncommon'
  | 'rare'
  | 'epic'
  | 'legendary'
  | 'secret'

export interface AdminGardenSpeciesInput {
  display_name: string
  category: AdminGardenCategory
  rarity: AdminGardenRarity
  model_path: string
  short_description?: string | null
  lore?: string | null
  unlock_level: number
  cost_moments: number
  cost_points: number
  sell_value: number
  is_enabled: boolean
  is_starter: boolean
  sort_order: number
}

export interface AdminGardenGrowthStageInput {
  stage_index: number
  display_name: string
  moment_threshold: number
  model_path: string
  short_description?: string | null
  lore?: string | null
}

export interface AdminGardenSpeciesCreateInput extends AdminGardenSpeciesInput {
  asset_id: string
  growth_stages?: AdminGardenGrowthStageInput[]
}

export interface AdminGardenUploadedFile {
  filename: string
  path: string
  kind: 'model' | 'manifest'
  size: number
}

export interface AdminGardenAssetUpload {
  asset_id: string
  model_path: string | null
  files: AdminGardenUploadedFile[]
  manifest: Record<string, unknown> | null
}

export interface AdminGardenTopSpecies {
  asset_id: string
  display_name: string
  owner_count: number
}

export interface AdminGardenTransaction {
  moment_transaction_id: number
  email: string
  amount: number
  source_type: string
  description: string | null
  created_at: string | null
}

export interface AdminGardenOverview {
  species_total: number
  species_enabled: number
  biome_count: number
  character_count: number
  chapter_count: number
  user_profiles: number
  owned_species: number
  placements: number
  moments_total: number
  transactions: number
  top_species: AdminGardenTopSpecies[]
  recent_transactions: AdminGardenTransaction[]
}

export interface AdminAuditEntry {
  audit_id: number
  actor_user_id: number | null
  actor_email: string | null
  action: string
  target_user_id: number | null
  target_type: string | null
  target_id: string | null
  detail: Record<string, unknown>
  created_at: string
}

export interface AdminGardenOwnedSpecies {
  asset_id: string
  display_name: string
  category: string
  rarity: string
  acquisition_type: string
  acquired_at: string | null
  is_favorite: boolean
  growth_moments: number
}

export interface AdminUserGarden {
  user_id: number
  email: string
  has_profile: boolean
  moments_total: number
  balance: number
  streak_days: number
  owned: AdminGardenOwnedSpecies[]
}

export interface AdminMomentAdjustmentResult {
  user_id: number
  applied: number
  balance: number
}

export interface AdminBroadcastResult {
  created: number
}

export type AdminRoleFilter = 'all' | 'admin' | 'user'
export type AdminStatusFilter = 'all' | 'active' | 'disabled'

export interface TokenPair {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
  expires_in: number
}

export interface Todo {
  todo_id: number
  user_id: number
  title: string
  description: string | null
  is_completed: boolean
  priority: Priority
  due_date: string | null
  project_id: number | null
  completed_at: string | null
  deleted_at: string | null
  created_at: string
  updated_at: string
}

export interface TodoCreateInput {
  title: string
  description?: string | null
  is_completed?: boolean
  priority?: Priority
  due_date?: string | null
  project_id?: number | null
  tag_ids?: number[]
}

export interface TodoUpdateInput {
  title?: string
  description?: string | null
  is_completed?: boolean
  priority?: Priority
  due_date?: string | null
  project_id?: number | null
}

export interface TodoFilters {
  from?: string
  to?: string
  status?: StatusFilter | StatusFilter[]
  q?: string
  tag_id?: number
  project_id?: number
}

export interface Project {
  project_id: number
  user_id: number
  project_name: string
  description: string | null
  color: string
  icon: string | null
  position: number
  archived_at: string | null
  created_at: string | null
  updated_at: string | null
  open_count?: number
}

export interface Tag {
  tag_id: number
  user_id: number
  tag_name: string
  description: string | null
  created_at: string | null
  updated_at: string | null
  task_count?: number
}

export interface Subtask {
  subtask_id: number
  todo_id: number
  title: string
  is_completed: boolean
  created_at: string | null
  updated_at: string | null
}

export interface Reminder {
  reminder_id: number
  user_id: number
  todo_id: number | null
  project_id: number | null
  title: string
  message: string | null
  remind_at: string
  is_active: boolean
  is_daily: boolean
  sent_at: string | null
  created_at: string
  updated_at: string
}

export interface ReminderCreateInput {
  todo_id?: number | null
  project_id?: number | null
  title?: string | null
  message?: string | null
  remind_at: string
  is_daily?: boolean
}

export interface ReminderUpdateInput {
  todo_id?: number | null
  project_id?: number | null
  title?: string
  message?: string | null
  remind_at?: string | null
  is_active?: boolean
  is_daily?: boolean
}

export interface InsightDay {
  date: string
  completed: number
}

export interface InsightsSummary {
  range: string
  period_days: number
  total: number
  completed: number
  completion_rate: number
  current_streak: number
  tasks_per_day: number
  overdue: number
  on_time: number
  days: InsightDay[]
}
