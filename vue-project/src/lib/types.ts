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
