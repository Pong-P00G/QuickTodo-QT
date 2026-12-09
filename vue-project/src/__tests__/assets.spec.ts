import { describe, expect, it } from 'vitest'

import { joinAssetUrl } from '../lib/assets'

describe('joinAssetUrl', () => {
  it('leaves a path alone when no base is configured', () => {
    expect(joinAssetUrl('', '/garden/models/species/tree_oak.glb')).toBe(
      '/garden/models/species/tree_oak.glb',
    )
  })

  it('prefixes a rooted path with the base origin', () => {
    expect(joinAssetUrl('https://assets.example.com', '/garden/models/species/tree_oak.glb')).toBe(
      'https://assets.example.com/garden/models/species/tree_oak.glb',
    )
  })

  it('normalises a trailing slash on the base and a missing leading slash on the path', () => {
    expect(joinAssetUrl('https://assets.example.com/', 'garden/models/seed.glb')).toBe(
      'https://assets.example.com/garden/models/seed.glb',
    )
  })

  it('keeps absolute, protocol-relative and data URLs untouched', () => {
    expect(joinAssetUrl('https://assets.example.com', 'https://cdn.example.com/a.glb')).toBe(
      'https://cdn.example.com/a.glb',
    )
    expect(joinAssetUrl('https://assets.example.com', '//cdn.example.com/a.glb')).toBe(
      '//cdn.example.com/a.glb',
    )
    expect(joinAssetUrl('https://assets.example.com', 'data:model/gltf-binary;base64,AA')).toBe(
      'data:model/gltf-binary;base64,AA',
    )
  })

  it('returns an empty string for a missing path', () => {
    expect(joinAssetUrl('https://assets.example.com', null)).toBe('')
    expect(joinAssetUrl('https://assets.example.com', undefined)).toBe('')
    expect(joinAssetUrl('https://assets.example.com', '')).toBe('')
  })
})
