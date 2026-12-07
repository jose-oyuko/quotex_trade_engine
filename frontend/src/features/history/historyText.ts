// What a row of the trade history says in words: how each side ended.
import type { HistoryLeg, HistoryOutcome } from '../../api/types'
import type { Tone } from '../../components/Badge'

export const OUTCOMES: Record<HistoryOutcome, { label: string; tone: Tone }> = {
  profit: { label: 'Profit', tone: 'good' },
  loss: { label: 'Loss', tone: 'bad' },
  even: { label: 'Break even', tone: 'muted' },
  running: { label: 'Running', tone: 'info' },
  unknown: { label: 'Result unknown', tone: 'warn' },
  not_placed: { label: 'Not placed', tone: 'warn' },
}

/** How one side ended, for example "won at step 3". Steps are counted from 1. */
export function legEnd(leg: HistoryLeg): string {
  const last = leg.trades.at(-1)
  const step = `step ${String((last?.step ?? leg.chain.step) + 1)}`
  switch (leg.chain.status) {
    case 'pending':
    case 'open':
      return `running, ${step}`
    case 'completed':
      if (last?.status === 'won' || last?.status === 'lost') return `${last.status} at ${step}`
      return last?.status === 'draw' ? `draw at ${step}` : `ended at ${step}`
    case 'exhausted':
      return `lost at ${step}, no steps left`
    case 'stopped':
      return `stopped at ${step}`
    case 'failed':
      return `order failed at ${step}`
    case 'unknown':
      return `result unknown at ${step}`
  }
}
