import { describe, expect, it } from 'vitest'

import { containsDatePhrase, parseDueDate } from '../lib/nlpDate'

// Fixed "now" so expectations are stable: Wednesday 2026-06-10, 10:00 local.
const NOW = new Date(2026, 5, 10, 10, 0, 0, 0)

describe('parseDueDate', () => {
  it('parses a time on a named day', () => {
    const parsed = parseDueDate('tomorrow 3pm', NOW)
    expect(parsed).toBe('2026-06-11T15:00')
  })

  it('parses weekday names with forwardDate', () => {
    // Wednesday + "friday" → the upcoming Friday.
    const parsed = parseDueDate('friday', NOW)
    expect(parsed).toBe('2026-06-12T12:00')
  })

  it('parses relative offsets', () => {
    const parsed = parseDueDate('in 2 days', NOW)
    expect(parsed).toBe('2026-06-12T10:00')
  })

  it('parses explicit dates', () => {
    const parsed = parseDueDate('June 20 2026 9:30am', NOW)
    expect(parsed).toBe('2026-06-20T09:30')
  })

  it('returns null for non-date text', () => {
    expect(parseDueDate('Call the dentist', NOW)).toBeNull()
    expect(parseDueDate('', NOW)).toBeNull()
  })
})

describe('containsDatePhrase', () => {
  it('detects date phrases and rejects plain text', () => {
    expect(containsDatePhrase('friday', NOW)).toBe(true)
    expect(containsDatePhrase('Call the dentist', NOW)).toBe(false)
  })
})
