import { assetUrl } from './assets'

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(
  /\/+$/,
  '',
)

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export type DemoAdapter = (path: string, init: RequestInit) => Promise<unknown>

let demoAdapter: DemoAdapter | null = null

export function setDemoAdapter(adapter: DemoAdapter | null): void {
  demoAdapter = adapter
}

export function demoActive(): boolean {
  return demoAdapter !== null
}

/**
 * Uploaded garden assets are served by the API, not the SPA build. They are
 * already absolute on the API origin, so the R2 base in `assetUrl` must not
 * prefix them again.
 */
export function resolveMediaUrl(path: string): string {
  if (path.startsWith('/garden-assets/')) return `${API_BASE_URL}${path}`
  return assetUrl(path)
}

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) {
      const first = body.detail[0] as { msg?: string } | undefined
      if (first?.msg) return first.msg
    }
  } catch {
    // Keep the status-based message when the response is not JSON.
  }
  return `Request failed (${response.status})`
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  token?: string | null,
): Promise<T> {
  if (demoAdapter) {
    return (await demoAdapter(path, init)) as T
  }

  const headers = new Headers(init.headers)
  if (
    init.body &&
    !(init.body instanceof FormData) &&
    !headers.has('Content-Type')
  ) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) headers.set('Authorization', `Bearer ${token}`)

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })
  } catch {
    throw new ApiError('Cannot reach the API. Is the server running?', 0)
  }

  if (!response.ok) throw new ApiError(await readError(response), response.status)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
