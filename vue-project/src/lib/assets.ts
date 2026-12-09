/**
 * Garden asset URLs.
 *
 * `model_path` values in the database and catalog seed are relative
 * (`/garden/models/...`) so local development serves them from `public/`.
 * In production the same paths are mirrored to Cloudflare R2, and only
 * `VITE_ASSET_BASE_URL` changes. Absolute URLs (e.g. an external photo) are
 * returned untouched.
 */

const ABSOLUTE_URL = /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i

function trimBase(base: string): string {
  return base.replace(/\/+$/, '')
}

export function joinAssetUrl(base: string, path: string | null | undefined): string {
  if (!path) return ''
  if (ABSOLUTE_URL.test(path)) return path
  const suffix = path.startsWith('/') ? path : `/${path}`
  return `${trimBase(base)}${suffix}`
}

export const ASSET_BASE_URL = trimBase(import.meta.env.VITE_ASSET_BASE_URL ?? '')

export function assetUrl(path: string | null | undefined): string {
  return joinAssetUrl(ASSET_BASE_URL, path)
}
