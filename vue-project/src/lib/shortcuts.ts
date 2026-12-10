/**
 * Global keyboard shortcut registry.
 *
 * Pure and framework-free so the matcher is unit-testable: components register
 * chords (optionally multi-key sequences like "g h"), and `handleKeydown`
 * dispatches. Typing contexts (inputs, textareas, contenteditable) never fire.
 */

export interface ShortcutChord {
  /** Space-separated key sequence, lowercase, e.g. "g h", "shift+?", "/", "mod+k". */
  chord: string
  handler: (event: KeyboardEvent) => void
}

const SEQUENCE_TIMEOUT_MS = 900

/** Keys that never trigger shortcuts while a form control has focus. */
const TYPING_TAGS = new Set(['input', 'textarea', 'select'])

export function isTypingContext(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null
  if (!element) return false
  // jsdom does not implement isContentEditable; read the attribute as well.
  if (element.isContentEditable || element.getAttribute('contenteditable') === 'true') return true
  return TYPING_TAGS.has((element.tagName ?? '').toLowerCase())
}

/** Normalized representation of a keydown: "k", "mod+k", "shift+?", "escape". */
export function eventChord(event: KeyboardEvent): string {
  const parts: string[] = []
  // mod covers both platform conventions for ⌘K-style combos.
  if (event.metaKey || event.ctrlKey) parts.push('mod')
  if (event.altKey) parts.push('alt')
  if (event.shiftKey && event.key.length > 1) parts.push('shift')
  const key = event.key === ' ' ? 'space' : event.key.toLowerCase()
  parts.push(key)
  return parts.join('+')
}

export class ShortcutRegistry {
  private chords = new Map<string, (event: KeyboardEvent) => void>()
  private sequencePrefixes = new Set<string>()
  private buffer: string[] = []
  private bufferTimer: ReturnType<typeof setTimeout> | null = null

  register(...entries: ShortcutChord[]): void {
    for (const entry of entries) {
      this.chords.set(entry.chord, entry.handler)
      const keys = entry.chord.split(' ')
      if (keys.length > 1) {
        // Every proper prefix of a multi-key chord can start a sequence.
        for (let end = 1; end < keys.length; end += 1) {
          this.sequencePrefixes.add(keys.slice(0, end).join(' '))
        }
      }
    }
  }

  /** Resolve the current buffer against the registry. Returns true when consumed. */
  handleKeydown(event: KeyboardEvent, isTyping: boolean): boolean {
    if (this.bufferTimer !== null) clearTimeout(this.bufferTimer)

    if (isTyping) {
      this.buffer = []
      return false
    }

    const chord = eventChord(event)
    const candidate = [...this.buffer, chord].join(' ')

    if (this.chords.has(candidate)) {
      this.buffer = []
      this.chords.get(candidate)!(event)
      return true
    }

    if (this.sequencePrefixes.has(candidate)) {
      // The chord opens a sequence ("g …"); swallow it and wait for the next key.
      this.buffer = [chord]
      this.bufferTimer = setTimeout(() => {
        this.buffer = []
      }, SEQUENCE_TIMEOUT_MS)
      return true
    }

    this.buffer = []
    return false
  }

  reset(): void {
    this.buffer = []
    if (this.bufferTimer !== null) clearTimeout(this.bufferTimer)
  }
}
