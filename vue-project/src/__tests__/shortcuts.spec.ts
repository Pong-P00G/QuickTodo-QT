import { describe, expect, it, vi } from 'vitest'

import { ShortcutRegistry, eventChord, isTypingContext } from '../lib/shortcuts'

function key(key: string, mods: { mod?: boolean; shift?: boolean } = {}): KeyboardEvent {
  return new KeyboardEvent('keydown', {
    key,
    ctrlKey: mods.mod ?? false,
    metaKey: false,
    shiftKey: mods.shift ?? false,
  })
}

describe('eventChord', () => {
  it('normalizes keys and modifiers', () => {
    expect(eventChord(key('h'))).toBe('h')
    expect(eventChord(key('k', { mod: true }))).toBe('mod+k')
    expect(eventChord(key(' ', {}))).toBe('space')
    expect(eventChord(new KeyboardEvent('keydown', { key: 'Escape' }))).toBe('escape')
  })
})

describe('isTypingContext', () => {
  it('blocks inputs and contenteditable, allows other targets', () => {
    const input = document.createElement('input')
    expect(isTypingContext(input)).toBe(true)
    const editable = document.createElement('div')
    // jsdom does not implement the contentEditable property setter.
    editable.setAttribute('contenteditable', 'true')
    expect(isTypingContext(editable)).toBe(true)
    expect(isTypingContext(document.body)).toBe(false)
  })
})

describe('ShortcutRegistry', () => {
  it('dispatches single chords', () => {
    const registry = new ShortcutRegistry()
    const handler = vi.fn()
    registry.register({ chord: 'n', handler })

    expect(registry.handleKeydown(key('n'), false)).toBe(true)
    expect(handler).toHaveBeenCalledOnce()
  })

  it('does not fire while typing', () => {
    const registry = new ShortcutRegistry()
    const handler = vi.fn()
    registry.register({ chord: 'n', handler })

    expect(registry.handleKeydown(key('n'), true)).toBe(false)
    expect(handler).not.toHaveBeenCalled()
  })

  it('resolves multi-key sequences and swallows the prefix', () => {
    const registry = new ShortcutRegistry()
    const goHome = vi.fn()
    registry.register({ chord: 'g h', handler: goHome })

    // "g" alone starts a sequence: consumed, handler not yet called.
    expect(registry.handleKeydown(key('g'), false)).toBe(true)
    expect(goHome).not.toHaveBeenCalled()

    expect(registry.handleKeydown(key('h'), false)).toBe(true)
    expect(goHome).toHaveBeenCalledOnce()
  })

  it('forgets an abandoned sequence', () => {
    vi.useFakeTimers()
    const registry = new ShortcutRegistry()
    const goHome = vi.fn()
    registry.register({ chord: 'g h', handler: goHome })

    registry.handleKeydown(key('g'), false)
    vi.advanceTimersByTime(1000)
    // The stale "g" is gone, so plain "h" is unconsumed.
    expect(registry.handleKeydown(key('h'), false)).toBe(false)
    expect(goHome).not.toHaveBeenCalled()
    vi.useRealTimers()
  })
})
