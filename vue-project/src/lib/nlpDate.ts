/**
 * Natural-language due-date parsing ("tomorrow 3pm", "fri", "in 2 days").
 * chrono-node is the parser; this module only normalizes its output to the
 * datetime-local strings the forms already use.
 */
import * as chrono from 'chrono-node'

const PAD = (n: number): string => String(n).padStart(2, '0')

/** datetime-local format in the user's local time: YYYY-MM-DDTHH:mm */
function toLocalInput(date: Date): string {
  return `${date.getFullYear()}-${PAD(date.getMonth() + 1)}-${PAD(date.getDate())}T${PAD(
    date.getHours(),
  )}:${PAD(date.getMinutes())}`
}

/** Parse a natural-language date phrase; null when nothing date-like is found. */
export function parseDueDate(text: string, now: Date = new Date()): string | null {
  const phrase = text.trim()
  if (!phrase) return null
  const result = chrono.parse(phrase, now, { forwardDate: true })[0]
  if (!result) return null
  // An implied time ("friday", "tomorrow") keeps the default; keep minutes as given.
  return toLocalInput(result.date())
}

/** True when the text contains anything the parser recognizes as a date. */
export function containsDatePhrase(text: string, now: Date = new Date()): boolean {
  const phrase = text.trim()
  if (!phrase) return false
  return chrono.parse(phrase, now, { forwardDate: true }).length > 0
}
