// The custom strategy (decision D-93): the owner writes the direction of every trade, and it is
// stored relative to the chain's first trade, so a session's CALL and PUT legs mirror each other.
import { MAX_STEPS } from '../groups/groupSchema'

export type StepDirection = 'buy' | 'sell'

/** How many trades a pattern may have: the first, plus the global limit of follow-ups. */
export const MAX_PATTERN_TRADES = MAX_STEPS + 1

const WORDS: Record<string, StepDirection> = {
  b: 'buy',
  buy: 'buy',
  c: 'buy',
  call: 'buy',
  s: 'sell',
  sell: 'sell',
  p: 'sell',
  put: 'sell',
}

/** "buy, sell, buy, buy" as its steps; null while something is not a direction. */
export function parsePattern(text: string): StepDirection[] | null {
  const parts = text.trim().toLowerCase().split(/[\s,;]+/).filter(Boolean)
  if (parts.length === 0) return null
  const steps: StepDirection[] = []
  for (const part of parts) {
    const direction = WORDS[part]
    if (direction === undefined) return null
    steps.push(direction)
  }
  return steps
}

/** What the API stores: true when that trade goes the opposite way to the first. */
export function patternFlags(text: string): boolean[] | null {
  const steps = parsePattern(text)
  if (steps === null) return null
  return steps.map((direction) => direction !== steps[0])
}

/** The API's flags back as the words the form shows. */
export function patternText(flags: readonly boolean[] | null | undefined): string {
  if (flags === null || flags === undefined || flags.length === 0) return ''
  return flags.map((flip) => (flip ? 'sell' : 'buy')).join(', ')
}

/** What is wrong with the typed pattern, or null. `maxSteps` is the session's own step count. */
export function patternProblem(text: string, maxSteps: number): string | null {
  const steps = parsePattern(text)
  if (steps === null) return 'Write buy and sell, one per trade, like: buy, sell, buy, buy'
  if (steps.length < 2) return 'A pattern needs at least 2 trades'
  if (steps.length > MAX_PATTERN_TRADES) {
    return `At most ${String(MAX_PATTERN_TRADES)} trades`
  }
  if (steps.length !== maxSteps + 1) {
    return `The pattern has ${String(steps.length)} trades: the steps must be ${String(steps.length - 1)}`
  }
  return null
}

/** Ready-made patterns to start from; the first is the one the owner asked for. */
export const PATTERN_PRESETS = [
  { label: 'Buy, sell, buy, buy', text: 'buy, sell, buy, buy' },
  { label: 'Sell, buy, sell, sell', text: 'sell, buy, sell, sell' },
  { label: 'Buy, sell, buy, sell', text: 'buy, sell, buy, sell' },
  { label: 'Buy, buy, sell, sell', text: 'buy, buy, sell, sell' },
] as const

/** What a form starts with when the owner picks the custom strategy. */
export const DEFAULT_PATTERN_TEXT = 'buy, sell, buy, buy'
