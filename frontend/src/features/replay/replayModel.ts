// What the Replay page shows (Phase 40), worked out from one stretch of a backtest's run.
//
// The playhead moves one candle at a time. At step `n` the time is `start + n × candle length`, and
// the page may show only what was known by then: the candles that have closed, a consolidation once
// its pattern was complete, a breakout once its last candle had closed, a pair once it had opened.
// Everything here is a plain function of the server's answer and the step, so it is tested without a
// browser. Nothing is worked out again that the server already decided: where trading was on, and
// every chain, come from the backtest itself.
import type { BacktestChain, BacktestReplay } from '../../api/types'
import type { ChartCandle, ChartMarker, PairMarker } from '../market/CandleChart'
import { epochOf } from '../market/marketSchema'
import type { Zone } from '../market/zones'

export type Tone = 'info' | 'good' | 'bad' | 'plain'
export type EventKind = 'consolidation' | 'breakout' | 'on' | 'off' | 'pair' | 'trade' | 'skip'

export interface ReplayEvent {
  /** Epoch seconds: when it was known. */
  at: number
  kind: EventKind
  tone: Tone
  text: string
}

export interface ReplayPair {
  id: string
  no: number
  /** When its first trades started, and when its last result was known. */
  at: number
  over: number
  profit: number
  /** A leg lost every step. */
  deep: boolean
  /** Trades in the pair, both legs. */
  trades: number
}

export interface Span {
  start: number
  end: number
}

export interface ReplayModel {
  asset: string
  length: number
  start: number
  end: number
  /** Steps from the start to the end of the stretch. */
  steps: number
  breakoutRun: boolean
  candles: ChartCandle[]
  events: ReplayEvent[]
  pairs: ReplayPair[]
  /** The stretch's profit after each trade result, oldest first. */
  curve: { at: number; profit: number }[]
  on: Span[]
  view: BacktestReplay
}

const SIDE = { call: 'up', put: 'down' } as const

/** "up" or "down" for a trade's direction. */
export const sideOf = (direction: string): string =>
  direction === 'call' || direction === 'put' ? SIDE[direction] : direction

export const money = (value: number): string => value.toFixed(2)
export const signed = (value: number): string =>
  `${value >= 0 ? '+' : '−'}${money(Math.abs(value))}`

/** `HH:MM` or `HH:MM:SS` in UTC. */
export function clock(epoch: number, seconds = false): string {
  return new Date(epoch * 1000).toISOString().slice(11, seconds ? 19 : 16)
}

function legName(chain: BacktestChain): string {
  return `${sideOf(chain.origin)} leg`
}

function chainEvents(chain: BacktestChain, no: number): ReplayEvent[] {
  return chain.trades.map((trade, i) => {
    const profit = Number(trade.profit)
    const last = i === chain.trades.length - 1
    let text = `Pair ${String(no)}, ${legName(chain)}, step ${String(i + 1)}: ${sideOf(trade.direction)} ${trade.stake} ${profit > 0 ? 'won' : 'lost'} (${signed(profit)})`
    if (last) {
      const total = Number(chain.profit)
      if (chain.status === 'completed')
        text += ` — the chain ended on a win, ${signed(total)} in all`
      else if (chain.status === 'exhausted')
        text += ` — lost at every step, ${signed(total)} in all`
      else text += ` — the chain ended without a result, ${signed(total)} in all`
    }
    return {
      at: epochOf(trade.end),
      kind: 'trade' as const,
      tone: profit > 0 ? ('good' as const) : ('bad' as const),
      text,
    }
  })
}

function pairsOf(chains: readonly BacktestChain[]): {
  pairs: ReplayPair[]
  events: ReplayEvent[]
  results: { at: number; profit: number }[]
} {
  const byKey = new Map<string, BacktestChain[]>()
  for (const chain of chains) {
    const key = `${chain.day}#${String(chain.pair_no)}`
    byKey.set(key, [...(byKey.get(key) ?? []), chain])
  }
  const pairs: ReplayPair[] = []
  const events: ReplayEvent[] = []
  const results: { at: number; profit: number }[] = []
  for (const [id, legs] of byKey) {
    const no = legs[0]?.pair_no ?? 0
    const starts = legs.map((l) => epochOf(l.started))
    const ends = legs.flatMap((l) => l.trades.map((t) => epochOf(t.end)))
    const at = Math.min(...starts)
    const stakes = legs.map((l) => `${sideOf(l.origin)} ${l.trades[0]?.stake ?? '?'}`).join(' and ')
    pairs.push({
      id,
      no,
      at,
      over: Math.max(...ends, at),
      profit: legs.reduce((sum, l) => sum + Number(l.profit), 0),
      deep: legs.some((l) => l.status === 'exhausted'),
      trades: legs.reduce((sum, l) => sum + l.trades.length, 0),
    })
    events.push({ at, kind: 'pair', tone: 'info', text: `Pair ${String(no)} opened: ${stakes}` })
    for (const leg of legs) {
      events.push(...chainEvents(leg, no))
      for (const trade of leg.trades)
        results.push({ at: epochOf(trade.end), profit: Number(trade.profit) })
    }
  }
  return { pairs: pairs.sort((a, b) => a.at - b.at || a.no - b.no), events, results }
}

/** The highest and lowest price of the candles from `from` up to (not including) `to`. */
export function rangeOf(
  candles: readonly ChartCandle[],
  from: number,
  to: number,
): { high: number; low: number } | null {
  let high = -Infinity
  let low = Infinity
  for (const c of candles) {
    if (c.time < from || c.time >= to) continue
    high = Math.max(high, c.high)
    low = Math.min(low, c.low)
  }
  return high === -Infinity ? null : { high, low }
}

function detectorEvents(view: BacktestReplay, candles: readonly ChartCandle[]): ReplayEvent[] {
  const events: ReplayEvent[] = []
  const { breakout_candles: need, breakout_by: by } = view.rules
  for (const c of view.consolidations) {
    const found = epochOf(c.found)
    const seen = rangeOf(candles, epochOf(c.first), found)
    const range = seen ?? { high: c.high, low: c.low }
    events.push({
      at: found,
      kind: 'consolidation',
      tone: 'info',
      text: `Consolidation found: the ${view.rules.pattern} pattern is complete over ${String(
        (found - epochOf(c.first)) / view.length,
      )} candles, range ${String(range.low)} to ${String(range.high)}`,
    })
    const b = c.breakout
    if (b) {
      const above = b.direction === 'up'
      const noun = need === 1 ? 'candle' : 'candles'
      const what = `${String(need)} ${noun} ${by === 'close' ? 'closed' : 'reached'}`
      events.push({
        at: epochOf(b.known),
        kind: 'breakout',
        tone: above ? 'good' : 'bad',
        text: `Breakout ${above ? 'up' : 'down'}: ${what} ${above ? 'above' : 'below'} ${String(b.level)}`,
      })
    }
  }
  return events
}

const SKIP_WHY = {
  limit: (open: number, max: number) =>
    `${String(open)} pair${open === 1 ? ' was' : 's were'} already open and the limit is ${String(max)}`,
  stopped: () => 'the window had reached a stop rule (profit target, loss limit or pair limit)',
  no_prices: () => 'there are no stored prices for those trades',
} as const

function skipEvents(view: BacktestReplay): ReplayEvent[] {
  return view.skipped.map((k) => ({
    at: epochOf(k.start),
    kind: 'skip' as const,
    tone: 'plain' as const,
    text: `No pair opened for ${String(k.rounds)} round${k.rounds === 1 ? '' : 's'}: ${SKIP_WHY[k.reason](k.open, view.max_open_pairs)}`,
  }))
}

function onEvents(view: BacktestReplay, on: readonly Span[]): ReplayEvent[] {
  const events: ReplayEvent[] = []
  const breakoutRun = view.opens === 'breakout'
  const start = epochOf(view.start)
  const end = epochOf(view.end)
  for (const span of on) {
    const trend = view.trends.find(
      (t) => epochOf(t.start) <= span.start && span.start < epochOf(t.end),
    )
    const dir = trend ? trend.direction : null
    if (!breakoutRun) {
      events.push({
        at: span.start,
        kind: 'on',
        tone: 'info',
        text:
          span.start === start
            ? 'Trading is ON: this is inside the session window'
            : 'Trading ON: the session window opens',
      })
      events.push({
        at: span.end,
        kind: 'off',
        tone: 'plain',
        text: span.end === end ? 'The stretch ends' : 'Trading OFF: the session window closes',
      })
      continue
    }
    const limit = view.trend_max_candles
    events.push({
      at: span.start,
      kind: 'on',
      tone: 'info',
      text:
        `Trading ON${dir ? ` (${dir} trend)` : ''}` +
        (trend && epochOf(trend.start) < span.start
          ? ': it was already on when this stretch begins'
          : `: pairs open from now until the next consolidation${
              limit === null ? '' : ` or ${String(limit)} candles`
            }`),
    })
    let reason = 'the trend ended'
    if (trend && span.end >= epochOf(trend.stopped)) reason = 'a new consolidation was found'
    else if (limit !== null && trend && span.end === epochOf(trend.start) + limit * view.length)
      reason = `${String(limit)} candles have passed`
    else if (span.end === end) reason = 'this stretch ends'
    events.push({ at: span.end, kind: 'off', tone: 'plain', text: `Trading OFF: ${reason}` })
  }
  return events
}

export function buildReplay(view: BacktestReplay): ReplayModel {
  const length = view.length
  const start = epochOf(view.start)
  const end = epochOf(view.end)
  const candles: ChartCandle[] = view.candles.map((c) => ({
    time: epochOf(c.start),
    open: c.open,
    high: c.high,
    low: c.low,
    close: c.close,
  }))
  const on = view.on.map((s) => ({ start: epochOf(s.start), end: epochOf(s.end) }))
  const { pairs, events: tradeEvents, results } = pairsOf(view.chains)
  const events = [
    ...detectorEvents(view, candles),
    ...onEvents(view, on),
    ...skipEvents(view),
    ...tradeEvents,
  ].sort((a, b) => a.at - b.at)
  let profit = 0
  const curve = results
    .sort((a, b) => a.at - b.at)
    .map((r) => {
      profit += r.profit
      return { at: r.at, profit }
    })
  return {
    asset: view.asset,
    length,
    start,
    end,
    steps: Math.max(0, Math.ceil((end - start) / length)),
    breakoutRun: view.opens === 'breakout',
    candles,
    events,
    pairs,
    curve,
    on,
    view,
  }
}

/** The moment at a step. */
export const timeAt = (m: ReplayModel, step: number): number => m.start + step * m.length

/** The first step at which something known at `at` may be shown. */
export function stepOf(m: ReplayModel, at: number): number {
  return Math.min(m.steps, Math.max(0, Math.ceil((at - m.start) / m.length)))
}

/** The candles that had closed by a step. */
export function candlesAt(m: ReplayModel, step: number): ChartCandle[] {
  const t = timeAt(m, step)
  return m.candles.filter((c) => c.time + m.length <= t)
}

/** What had happened by a step, oldest first. */
export function eventsAt(m: ReplayModel, step: number): ReplayEvent[] {
  const t = timeAt(m, step)
  return m.events.filter((e) => e.at <= t)
}

/** The next step at which an event (of that kind, when given) becomes known; null if none. */
export function nextEventStep(m: ReplayModel, step: number, kind?: EventKind): number | null {
  const t = timeAt(m, step)
  const next = m.events.find((e) => e.at > t && (kind === undefined || e.kind === kind))
  return next === undefined ? null : stepOf(m, next.at)
}

/** The step before the current one at which an event (of that kind) became known; null if none. */
export function previousEventStep(m: ReplayModel, step: number, kind?: EventKind): number | null {
  let found: number | null = null
  for (const e of m.events) {
    if (kind !== undefined && e.kind !== kind) continue
    const at = stepOf(m, e.at)
    if (at < step) found = at
  }
  return found
}

/** The boxes, bands, arrows and pair marks to draw at a step. */
export function marksAt(
  m: ReplayModel,
  step: number,
): { zones: Zone[]; markers: ChartMarker[]; pairs: PairMarker[] } {
  const t = timeAt(m, step)
  const closed = candlesAt(m, step)
  const zones: Zone[] = []
  const markers: ChartMarker[] = []
  for (const c of m.view.consolidations) {
    if (epochOf(c.found) > t) continue
    const from = epochOf(c.first)
    const to = Math.min(epochOf(c.end), t)
    const range = rangeOf(closed, from, to) ?? { high: c.high, low: c.low }
    zones.push({
      from,
      to,
      top: range.high,
      bottom: range.low,
      kind: 'consolidation',
      selected: false,
      label: `Consolidation · ${String((to - from) / m.length)} candles`,
    })
    if (c.breakout && epochOf(c.breakout.known) <= t)
      markers.push({
        time: epochOf(c.breakout.known) - m.length,
        direction: c.breakout.direction,
      })
  }
  if (m.breakoutRun) {
    for (const span of m.on) {
      if (span.start >= t) continue
      const trend = m.view.trends.find(
        (x) => epochOf(x.start) <= span.start && span.start < epochOf(x.end),
      )
      if (!trend) continue
      zones.push({
        from: span.start,
        to: Math.min(span.end, t),
        top: null,
        bottom: null,
        kind: trend.direction,
        selected: false,
      })
    }
  }
  const pairs: PairMarker[] = m.pairs
    .filter((p) => p.at < t)
    .map((p) => ({
      time: p.at - (p.at % m.length),
      result: p.over > t ? 'open' : p.deep ? 'deep' : p.profit > 0 ? 'won' : 'lost',
    }))
  return { zones, markers, pairs }
}

export interface Status {
  state: 'before' | 'waiting' | 'forming' | 'on'
  text: string
  /** Pairs still running. */
  running: number
}

/** In words: what the system is doing at a step. */
export function statusAt(m: ReplayModel, step: number): Status {
  const t = timeAt(m, step)
  const running = m.pairs.filter((p) => p.at <= t && p.over > t).length
  if (step === 0) {
    return { state: 'before', text: 'Press Play, or Step, to begin.', running }
  }
  const span = m.on.find((s) => s.start <= t && t < s.end)
  if (span) {
    const skipping = m.view.skipped.find((k) => {
      const from = epochOf(k.start)
      return from <= t && t < from + k.rounds * m.length
    })
    const why = skipping
      ? ` No new pair is opening: ${SKIP_WHY[skipping.reason](skipping.open, m.view.max_open_pairs)}.`
      : ''
    if (!m.breakoutRun)
      return { state: 'on', text: `Trading is ON: inside the session window.${why}`, running }
    const trend = m.view.trends.find(
      (x) => epochOf(x.start) <= span.start && span.start < epochOf(x.end),
    )
    const dir = trend ? trend.direction : null
    return {
      state: 'on',
      text: `Trading is ON since ${clock(span.start)}${dir ? ` (${dir} trend)` : ''}; it stops at ${clock(span.end)} at the latest, or at the next consolidation.${why}`,
      running,
    }
  }
  const forming = m.view.consolidations.find(
    (c) =>
      epochOf(c.found) <= t &&
      t <= epochOf(c.end) &&
      !(c.breakout && epochOf(c.breakout.known) <= t),
  )
  if (forming)
    return {
      state: 'forming',
      text: `A consolidation was found at ${clock(epochOf(forming.found))}: waiting for a breakout${m.breakoutRun ? '; trading is OFF' : ''}.`,
      running,
    }
  let text = 'Trading is OFF: waiting for a consolidation and its breakout.'
  if (!m.breakoutRun) {
    // the session window is in the backtest's own time zone: say when it is, in UTC like the rest
    const closed = [...m.on].reverse().find((s) => s.end <= t)
    const next = m.on.find((s) => s.start > t)
    text = 'Trading is OFF: outside the session window'
    if (closed) text += `, which closed at ${clock(closed.end)} UTC`
    else if (next) text += `, which opens at ${clock(next.start)} UTC`
    text += '.'
  }
  return { state: 'waiting', text, running }
}

/** The profit of the stretch by a step. */
export function profitAt(m: ReplayModel, step: number): number {
  const t = timeAt(m, step)
  let profit = 0
  for (const point of m.curve) {
    if (point.at > t) break
    profit = point.profit
  }
  return profit
}
