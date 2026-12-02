import { handleGardenDemo } from './garden-demo'
import { ApiError } from './http'
import { dayKey, startOfDay } from './format'
import type {
  AuthUser,
  InsightDay,
  InsightsSummary,
  Project,
  Subtask,
  Tag,
  Todo,
} from './types'

export const DEMO_DATA_KEY = 'quicktodo.demo.data.v1'
export const DEMO_SESSION_KEY = 'quicktodo.demo.session'

interface TodoTagLink {
  todo_id: number
  tag_id: number
}

interface DemoState {
  user: AuthUser
  projects: Project[]
  tags: Tag[]
  todos: Todo[]
  subtasks: Subtask[]
  todoTags: TodoTagLink[]
}

const DAY_MS = 86_400_000

function at(dayOffset: number, hour: number, minute = 0): string {
  const date = new Date()
  date.setDate(date.getDate() + dayOffset)
  date.setHours(hour, minute, 0, 0)
  return date.toISOString()
}

function seed(): DemoState {
  const nowIso = new Date().toISOString()
  const user: AuthUser = {
    user_id: 1,
    email: 'demo@quicktodo.app',
    username: 'Karthik',
    photo_url: null,
    role: 'user',
    is_active: true,
    is_verified: true,
    last_login: nowIso,
    created_at: at(-42, 9),
    updated_at: nowIso,
  }

  const projects: Project[] = [
    {
      project_id: 1,
      user_id: 1,
      project_name: 'Workload',
      description: 'Client work and the API contract.',
      color: '#0E0E10',
      icon: 'briefcase',
      position: 0,
      archived_at: null,
      created_at: at(-30, 9),
      updated_at: at(-30, 9),
    },
    {
      project_id: 2,
      user_id: 1,
      project_name: 'Morning',
      description: 'The first hour decides the day.',
      color: '#B9D62B',
      icon: 'sun',
      position: 1,
      archived_at: null,
      created_at: at(-30, 9),
      updated_at: at(-30, 9),
    },
    {
      project_id: 3,
      user_id: 1,
      project_name: 'Night',
      description: 'Wind down, prepare tomorrow.',
      color: '#3F3F46',
      icon: 'moon',
      position: 2,
      archived_at: null,
      created_at: at(-30, 9),
      updated_at: at(-30, 9),
    },
    {
      project_id: 4,
      user_id: 1,
      project_name: 'Personal',
      description: null,
      color: '#6B6B74',
      icon: null,
      position: 3,
      archived_at: null,
      created_at: at(-28, 9),
      updated_at: at(-28, 9),
    },
  ]

  const tags: Tag[] = [
    {
      tag_id: 1,
      user_id: 1,
      tag_name: 'Deep work',
      description: null,
      created_at: at(-20, 9),
      updated_at: at(-20, 9),
      task_count: 1,
    },
    {
      tag_id: 2,
      user_id: 1,
      tag_name: 'Quick win',
      description: null,
      created_at: at(-20, 9),
      updated_at: at(-20, 9),
      task_count: 1,
    },
    {
      tag_id: 3,
      user_id: 1,
      tag_name: 'Health',
      description: null,
      created_at: at(-20, 9),
      updated_at: at(-20, 9),
      task_count: 1,
    },
  ]

  const make = (
    id: number,
    title: string,
    projectId: number | null,
    priority: 1 | 2 | 3,
    dueDate: string | null,
    extra: Partial<Todo> = {},
  ): Todo => ({
    todo_id: id,
    user_id: 1,
    title,
    description: extra.description ?? null,
    is_completed: extra.is_completed ?? false,
    priority,
    due_date: dueDate,
    project_id: projectId,
    completed_at: extra.completed_at ?? null,
    deleted_at: null,
    created_at: extra.created_at ?? at(-2, 9),
    updated_at: nowIso,
  })

  const todos: Todo[] = [
    make(1, 'Polish UI components', 1, 1, at(0, 17), {
      description: 'Tighten the design-system edges before the client review: spacing, focus states and the empty screens.',
    }),
    make(2, 'Ship the API contract', 1, 2, at(0, 18), {
      description: 'Freeze the payload shape for v1 and publish the OpenAPI snapshot.',
    }),
    make(3, 'Share update with the client', 1, 3, at(1, 10)),
    make(4, 'Wake up on time', 2, 2, at(0, 7), {
      is_completed: true,
      completed_at: at(0, 7, 12),
    }),
    make(5, 'Gym / workout', 2, 2, at(0, 8), {
      is_completed: true,
      completed_at: at(0, 8, 40),
    }),
    make(6, 'Plan tomorrow’s first task', 3, 3, at(0, 21)),
    make(7, 'No phone 30 min before bed', 3, 3, at(0, 22, 30)),
    make(8, 'Draft onboarding email', 1, 2, at(-1, 16), {
      description: 'Three short paragraphs, one call to action.',
      created_at: at(-3, 11),
    }),
    make(9, 'Book dentist appointment', 4, 3, at(3, 12)),
    make(10, 'Read 20 pages', 4, 3, null),
    make(11, 'Review pull requests', 1, 1, at(-1, 15), {
      is_completed: true,
      completed_at: at(-1, 14, 5),
      created_at: at(-2, 10),
    }),
    make(12, 'Weekly planning', 1, 2, at(-2, 9), {
      is_completed: true,
      completed_at: at(-2, 9, 30),
      created_at: at(-4, 9),
    }),
    make(13, 'Inbox zero', 1, 3, at(-3, 18), {
      is_completed: true,
      completed_at: at(-3, 18, 20),
      created_at: at(-5, 9),
    }),
    make(14, 'Evening walk', 2, 3, at(-4, 19), {
      is_completed: true,
      completed_at: at(-4, 19, 15),
      created_at: at(-5, 9),
    }),
    make(15, 'Renew gym membership', 4, 2, at(2, 10)),
  ]

  const subtasks: Subtask[] = [
    {
      subtask_id: 1,
      todo_id: 1,
      title: 'Audit the 4-pt spacing scale',
      is_completed: true,
      created_at: at(-2, 9),
      updated_at: at(-1, 9),
    },
    {
      subtask_id: 2,
      todo_id: 1,
      title: 'Fix contrast on the chips',
      is_completed: false,
      created_at: at(-2, 9),
      updated_at: at(-2, 9),
    },
    {
      subtask_id: 3,
      todo_id: 1,
      title: 'Document the button states',
      is_completed: false,
      created_at: at(-2, 9),
      updated_at: at(-2, 9),
    },
    {
      subtask_id: 4,
      todo_id: 2,
      title: 'Freeze the payload shape',
      is_completed: false,
      created_at: at(-2, 9),
      updated_at: at(-2, 9),
    },
    {
      subtask_id: 5,
      todo_id: 2,
      title: 'Write contract tests',
      is_completed: false,
      created_at: at(-2, 9),
      updated_at: at(-2, 9),
    },
  ]

  const todoTags: TodoTagLink[] = [
    { todo_id: 1, tag_id: 1 },
    { todo_id: 8, tag_id: 2 },
    { todo_id: 5, tag_id: 3 },
  ]

  return { user, projects, tags, todos, subtasks, todoTags }
}

function load(): DemoState {
  const raw = localStorage.getItem(DEMO_DATA_KEY)
  if (raw) {
    try {
      return JSON.parse(raw) as DemoState
    } catch {
      // Fall through to a fresh seed when the saved blob is unreadable.
    }
  }
  const fresh = seed()
  save(fresh)
  return fresh
}

function save(state: DemoState): void {
  localStorage.setItem(DEMO_DATA_KEY, JSON.stringify(state))
}

function nextId<T extends object>(rows: T[], key: keyof T): number {
  return rows.reduce((max, row) => Math.max(max, Number(row[key] ?? 0)), 0) + 1
}

function timestamp(): string {
  return new Date().toISOString()
}

function compareTodos(a: Todo, b: Todo): number {
  if (!a.due_date && !b.due_date) return b.created_at.localeCompare(a.created_at)
  if (!a.due_date) return 1
  if (!b.due_date) return -1
  return a.due_date.localeCompare(b.due_date) || b.created_at.localeCompare(a.created_at)
}

function activeTodos(state: DemoState): Todo[] {
  return state.todos.filter((todo) => !todo.deleted_at)
}

function matchesStatus(todo: Todo, wanted: Set<string>): boolean {
  const overdue =
    !todo.is_completed && todo.due_date !== null && new Date(todo.due_date).getTime() < Date.now()
  if (wanted.has('completed') && todo.is_completed) return true
  if (wanted.has('todo') && !todo.is_completed) return true
  if (wanted.has('pending') && overdue) return true
  return false
}

function buildInsights(state: DemoState, days: number): InsightsSummary {
  const now = new Date()
  const start = startOfDay(new Date(now.getTime() - (days - 1) * DAY_MS))
  const created = activeTodos(state).filter((todo) => new Date(todo.created_at) >= start)
  const open = activeTodos(state).filter((todo) => !todo.is_completed)

  const completedByDay = new Map<string, number>()
  for (const todo of activeTodos(state)) {
    if (!todo.is_completed || !todo.completed_at) continue
    if (new Date(todo.completed_at) < start) continue
    const key = dayKey(todo.completed_at) ?? ''
    completedByDay.set(key, (completedByDay.get(key) ?? 0) + 1)
  }

  const completed = created.filter((todo) => todo.is_completed).length
  const total = created.length
  const overdue = open.filter(
    (todo) => todo.due_date !== null && new Date(todo.due_date).getTime() < now.getTime(),
  ).length
  const onTime = created.filter(
    (todo) =>
      todo.is_completed &&
      todo.completed_at !== null &&
      todo.due_date !== null &&
      new Date(todo.completed_at) <= new Date(todo.due_date),
  ).length

  const cursor = new Date(startOfDay(now))
  if (!completedByDay.has(dayKey(cursor) ?? '')) cursor.setDate(cursor.getDate() - 1)
  let streak = 0
  while (completedByDay.has(dayKey(cursor) ?? '')) {
    streak += 1
    cursor.setDate(cursor.getDate() - 1)
  }

  const buckets: InsightDay[] = []
  for (let offset = days - 1; offset >= 0; offset -= 1) {
    const key = dayKey(new Date(now.getTime() - offset * DAY_MS)) ?? ''
    buckets.push({ date: key, completed: completedByDay.get(key) ?? 0 })
  }

  return {
    range: `${days}d`,
    period_days: days,
    total,
    completed,
    completion_rate: total ? Math.round((completed / total) * 1000) / 10 : 0,
    current_streak: streak,
    tasks_per_day: Math.round((completed / days) * 10) / 10,
    overdue,
    on_time: onTime,
    days: buckets,
  }
}

export function createDemoAdapter(): (path: string, init: RequestInit) => Promise<unknown> {
  return async (path: string, init: RequestInit): Promise<unknown> => {
    const state = load()
    const method = (init.method ?? 'GET').toUpperCase()
    const [rawPath = '', rawQuery = ''] = path.split('?')
    const query = new URLSearchParams(rawQuery)
    const body = init.body
      ? (JSON.parse(String(init.body)) as Record<string, unknown>)
      : ({} as Record<string, unknown>)
    const now = timestamp()

    // The Garden keeps its own slice of demo storage.
    if (rawPath === '/garden' || rawPath.startsWith('/garden/')) {
      return handleGardenDemo(rawPath, method, body, query)
    }

    if (rawPath === '/auth/firebase' && method === 'POST') {
      return {
        access_token: 'demo-access-token',
        refresh_token: 'demo-refresh-token',
        token_type: 'bearer',
        expires_in: 900,
      }
    }
    if (rawPath === '/auth/refresh' && method === 'POST') {
      return {
        access_token: 'demo-access-token',
        refresh_token: 'demo-refresh-token',
        token_type: 'bearer',
        expires_in: 900,
      }
    }
    if (rawPath === '/auth/logout' && method === 'POST') return { ok: true }
    if ((rawPath === '/auth/me' || rawPath === '/me') && method === 'GET') return state.user
    if (rawPath === '/me' && method === 'PATCH') {
      const patch = body as Partial<AuthUser>
      state.user = { ...state.user, ...patch, updated_at: now }
      save(state)
      return state.user
    }
    if (rawPath === '/me/export' && method === 'POST') {
      return {
        exported_at: now,
        user: state.user,
        todos: state.todos,
        projects: state.projects,
        tags: state.tags,
        subtasks: state.subtasks,
        todo_tags: state.todoTags,
      }
    }
    if (rawPath === '/me' && method === 'DELETE') {
      const fresh = seed()
      save(fresh)
      return { detail: 'Account deleted. A confirmation email will follow.', accepted: true }
    }

    if (rawPath === '/todos' && method === 'GET') {
      let rows = activeTodos(state)
      const from = query.get('from')
      const to = query.get('to')
      if (from) rows = rows.filter((todo) => todo.due_date !== null && todo.due_date >= from)
      if (to) rows = rows.filter((todo) => todo.due_date !== null && todo.due_date <= to)
      const status = query.get('status')
      if (status) {
        const wanted = new Set(status.split(',').map((item) => item.trim()))
        rows = rows.filter((todo) => matchesStatus(todo, wanted))
      }
      const q = query.get('q')
      if (q) rows = rows.filter((todo) => todo.title.toLowerCase().includes(q.toLowerCase()))
      const projectId = query.get('project_id')
      if (projectId) rows = rows.filter((todo) => todo.project_id === Number(projectId))
      const tagId = query.get('tag_id')
      if (tagId) {
        const ids = new Set(
          state.todoTags.filter((link) => link.tag_id === Number(tagId)).map((link) => link.todo_id),
        )
        rows = rows.filter((todo) => ids.has(todo.todo_id))
      }
      return [...rows].sort(compareTodos)
    }

    if (rawPath === '/todos' && method === 'POST') {
      const title = String(body.title ?? '').trim()
      if (!title) throw new ApiError('Title is required', 422)
      const todo: Todo = {
        todo_id: nextId(state.todos, 'todo_id'),
        user_id: 1,
        title,
        description: (body.description as string | null | undefined) ?? null,
        is_completed: Boolean(body.is_completed),
        priority: (body.priority as 1 | 2 | 3 | undefined) ?? 2,
        due_date: (body.due_date as string | null | undefined) ?? null,
        project_id: (body.project_id as number | null | undefined) ?? null,
        completed_at: body.is_completed ? now : null,
        deleted_at: null,
        created_at: now,
        updated_at: now,
      }
      state.todos.push(todo)
      const tagIds = Array.isArray(body.tag_ids) ? (body.tag_ids as number[]) : []
      for (const tagId of tagIds) {
        if (state.tags.some((tag) => tag.tag_id === tagId)) {
          state.todoTags.push({ todo_id: todo.todo_id, tag_id: tagId })
        }
      }
      save(state)
      return todo
    }

    const todoMatch = rawPath.match(/^\/todos\/(\d+)$/)
    if (todoMatch) {
      const todoId = Number(todoMatch[1])
      const index = state.todos.findIndex(
        (todo) => todo.todo_id === todoId && todo.deleted_at === null,
      )
      const todo = state.todos[index]
      if (index === -1 || !todo) throw new ApiError('Todo not found', 404)

      if (method === 'GET') return todo
      if (method === 'PATCH') {
        const patch = body as Record<string, unknown>
        if ('title' in patch) todo.title = String(patch.title)
        if ('description' in patch) todo.description = (patch.description as string | null) ?? null
        if ('priority' in patch) todo.priority = patch.priority as 1 | 2 | 3
        if ('due_date' in patch) todo.due_date = (patch.due_date as string | null) ?? null
        if ('project_id' in patch) todo.project_id = (patch.project_id as number | null) ?? null
        if ('is_completed' in patch) {
          todo.is_completed = Boolean(patch.is_completed)
          todo.completed_at = todo.is_completed ? now : null
        }
        todo.updated_at = now
        save(state)
        return todo
      }
      if (method === 'DELETE') {
        todo.deleted_at = now
        todo.updated_at = now
        save(state)
        return undefined
      }
    }

    const subtaskListMatch = rawPath.match(/^\/todos\/(\d+)\/subtasks$/)
    if (subtaskListMatch) {
      const todoId = Number(subtaskListMatch[1])
      if (method === 'GET') return state.subtasks.filter((row) => row.todo_id === todoId)
      if (method === 'POST') {
        const title = String(body.title ?? '').trim()
        if (!title) throw new ApiError('Title is required', 422)
        const row: Subtask = {
          subtask_id: nextId(state.subtasks, 'subtask_id'),
          todo_id: todoId,
          title,
          is_completed: Boolean(body.is_completed),
          created_at: now,
          updated_at: now,
        }
        state.subtasks.push(row)
        save(state)
        return row
      }
    }

    const subtaskMatch = rawPath.match(/^\/subtasks\/(\d+)$/)
    if (subtaskMatch) {
      const subtaskId = Number(subtaskMatch[1])
      const index = state.subtasks.findIndex((row) => row.subtask_id === subtaskId)
      const row = state.subtasks[index]
      if (index === -1 || !row) throw new ApiError('Subtask not found', 404)
      if (method === 'PATCH') {
        if ('title' in body) row.title = String(body.title)
        if ('is_completed' in body) row.is_completed = Boolean(body.is_completed)
        row.updated_at = now
        save(state)
        return row
      }
      if (method === 'DELETE') {
        state.subtasks.splice(index, 1)
        save(state)
        return undefined
      }
    }

    const tagLinkMatch = rawPath.match(/^\/todos\/(\d+)\/tags\/(\d+)$/)
    if (tagLinkMatch) {
      const todoId = Number(tagLinkMatch[1])
      const tagId = Number(tagLinkMatch[2])
      if (method === 'POST') {
        if (!state.todoTags.some((link) => link.todo_id === todoId && link.tag_id === tagId)) {
          state.todoTags.push({ todo_id: todoId, tag_id: tagId })
          save(state)
        }
        return { todo_tag_id: state.todoTags.length, todo_id: todoId, tag_id: tagId, created_at: now }
      }
      if (method === 'DELETE') {
        state.todoTags = state.todoTags.filter(
          (link) => !(link.todo_id === todoId && link.tag_id === tagId),
        )
        save(state)
        return undefined
      }
    }

    if (rawPath === '/projects' && method === 'GET') {
      const includeArchived = query.get('include_archived') === 'true'
      return state.projects
        .filter((project) => includeArchived || project.archived_at === null)
        .map((project) => ({
          ...project,
          open_count: state.todos.filter(
            (todo) =>
              todo.project_id === project.project_id && !todo.is_completed && !todo.deleted_at,
          ).length,
        }))
        .sort((a, b) => a.position - b.position || a.project_id - b.project_id)
    }

    if (rawPath === '/projects' && method === 'POST') {
      const name = String(body.project_name ?? '').trim()
      if (!name) throw new ApiError('Project name is required', 422)
      if (
        state.projects.some(
          (project) => project.project_name.toLowerCase() === name.toLowerCase(),
        )
      ) {
        throw new ApiError('Project name already exists', 409)
      }
      const project: Project = {
        project_id: nextId(state.projects, 'project_id'),
        user_id: 1,
        project_name: name,
        description: (body.description as string | null | undefined) ?? null,
        color: (body.color as string | undefined) ?? '#0E0E10',
        icon: (body.icon as string | null | undefined) ?? null,
        position: state.projects.length,
        archived_at: null,
        created_at: now,
        updated_at: now,
      }
      state.projects.push(project)
      save(state)
      return project
    }

    const projectMatch = rawPath.match(/^\/projects\/(\d+)$/)
    if (projectMatch && method === 'PATCH') {
      const projectId = Number(projectMatch[1])
      const project = state.projects.find((row) => row.project_id === projectId)
      if (!project) throw new ApiError('Project not found', 404)
      if ('project_name' in body) project.project_name = String(body.project_name)
      if ('description' in body) project.description = (body.description as string | null) ?? null
      if ('color' in body) project.color = String(body.color)
      if ('archived' in body) project.archived_at = body.archived ? now : null
      project.updated_at = now
      save(state)
      return project
    }

    if (rawPath === '/tags' && method === 'GET') {
      return state.tags
        .map((tag) => ({
          ...tag,
          task_count: state.todoTags.filter((link) => link.tag_id === tag.tag_id).length,
        }))
        .sort((a, b) => a.tag_name.localeCompare(b.tag_name))
    }

    if (rawPath === '/tags' && method === 'POST') {
      const name = String(body.tag_name ?? '').trim()
      if (!name) throw new ApiError('Tag name is required', 422)
      if (state.tags.some((tag) => tag.tag_name.toLowerCase() === name.toLowerCase())) {
        throw new ApiError('Tag name already exists', 409)
      }
      const tag: Tag = {
        tag_id: nextId(state.tags, 'tag_id'),
        user_id: 1,
        tag_name: name,
        description: null,
        created_at: now,
        updated_at: now,
        task_count: 0,
      }
      state.tags.push(tag)
      save(state)
      return tag
    }

    const tagMatch = rawPath.match(/^\/tags\/(\d+)$/)
    if (tagMatch) {
      const tagId = Number(tagMatch[1])
      const index = state.tags.findIndex((tag) => tag.tag_id === tagId)
      const tag = state.tags[index]
      if (index === -1 || !tag) throw new ApiError('Tag not found', 404)
      if (method === 'PATCH') {
        if ('tag_name' in body) tag.tag_name = String(body.tag_name)
        tag.updated_at = now
        save(state)
        return tag
      }
      if (method === 'DELETE') {
        state.tags.splice(index, 1)
        state.todoTags = state.todoTags.filter((link) => link.tag_id !== tagId)
        save(state)
        return undefined
      }
    }

    if (rawPath === '/insights/summary' && method === 'GET') {
      const match = (query.get('range') ?? '7d').match(/^(\d{1,3})d$/)
      const days = match ? Math.min(Math.max(Number(match[1]), 1), 365) : 7
      return buildInsights(state, days)
    }

    throw new ApiError(`Demo mode: ${method} ${rawPath} is not available.`, 404)
  }
}
