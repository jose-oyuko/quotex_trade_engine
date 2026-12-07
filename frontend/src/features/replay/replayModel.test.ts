import { describe, expect, it } from 'vitest'
import { at, fixture } from './replayFixture'
import {
  buildReplay,
  candlesAt,
  clock,
  eventsAt,
  marksAt,
  nextEventStep,
  previousEventStep,
  profitAt,
  signed,
  statusAt,
  stepOf,
} from './replayModel'

const model = () => buildReplay(fixture())

describe('what was known, and when', () => {
  it('has a step per candle and shows only the candles that have closed', () => {
    const m = model()
    expect(m.steps).toBe(20)
    expect(candlesAt(m, 0)).toHaveLength(0)
    expect(candlesAt(m, 5).map((c) => c.time)).toEqual(
      [0, 1, 2, 3, 4].map((i) => at('10:00') + i * 60),
    )
    expect(candlesAt(m, 20)).toHaveLength(20)
  })

  it('lists the events in time order, in words', () => {
    const texts = model().events.map((e) => `${clock(e.at, true)} ${e.text}`)
    expect(texts).toEqual([
      '10:05:00 Consolidation found: the alternating pattern is complete over 3 candles, range 101 to 106',
      '10:07:00 Breakout up: 2 candles closed above 110',
      '10:07:00 Trading ON (up trend): pairs open from now until the next consolidation or 5 candles',
      '10:07:00 Pair 1 opened: up 1.00 and down 1.00',
      '10:08:00 Pair 1, up leg, step 1: up 1.00 lost (−1.00)',
      '10:08:00 Pair 1, down leg, step 1: down 1.00 won (+0.88) — the chain ended on a win, +0.88 in all',
      '10:09:01 Pair 1, up leg, step 2: up 2.20 won (+1.94) — the chain ended on a win, +0.94 in all',
      '10:12:00 Trading OFF: a new consolidation was found',
    ])
  })

  it('shows nothing before it was known', () => {
    const m = model()
    expect(eventsAt(m, 4)).toHaveLength(0) // 10:04: the pattern is not complete yet
    expect(eventsAt(m, 5).map((e) => e.kind)).toEqual(['consolidation'])
    expect(eventsAt(m, 6)).toHaveLength(1) // 10:06: no breakout yet
    expect(eventsAt(m, 7).map((e) => e.kind)).toEqual(['consolidation', 'breakout', 'on', 'pair'])
    // the second step of the up leg ends at 10:09:01: known at the 10:10 step, not at 10:09
    expect(eventsAt(m, 9).some((e) => e.text.includes('step 2'))).toBe(false)
    expect(eventsAt(m, 10).some((e) => e.text.includes('step 2'))).toBe(true)
  })

  it('draws the consolidation as far as it had got, the breakout and the band when they are known', () => {
    const m = model()
    expect(marksAt(m, 4).zones).toEqual([])
    const early = marksAt(m, 6)
    expect(early.zones).toHaveLength(1)
    expect(early.zones[0]).toMatchObject({
      kind: 'consolidation',
      from: at('10:02'),
      to: at('10:06'),
      label: 'Consolidation · 4 candles',
    })
    expect(early.markers).toEqual([])
    const later = marksAt(m, 9)
    expect(later.markers).toEqual([{ time: at('10:06'), direction: 'up' }])
    expect(later.zones.map((z) => z.kind)).toEqual(['consolidation', 'up'])
    expect(later.zones[1]).toMatchObject({ from: at('10:07'), to: at('10:09') })
    expect(marksAt(m, 16).zones[1]).toMatchObject({ to: at('10:12') })
  })

  it('marks a pair grey while it runs and by its result once it is over', () => {
    const m = model()
    expect(marksAt(m, 7).pairs).toEqual([]) // it opens on the 10:07 candle, which has not closed
    expect(marksAt(m, 8).pairs).toEqual([{ time: at('10:07'), result: 'open' }])
    expect(marksAt(m, 9).pairs[0]?.result).toBe('open') // the up leg is still on step 2
    expect(marksAt(m, 10).pairs).toEqual([{ time: at('10:07'), result: 'won' }])
  })
})

describe('the status in words', () => {
  it('says what the system is doing', () => {
    const m = model()
    expect(statusAt(m, 0).state).toBe('before')
    expect(statusAt(m, 3).text).toMatch(/OFF: waiting for a consolidation/)
    expect(statusAt(m, 6).text).toMatch(
      /consolidation was found at 10:05: waiting for a breakout; trading is OFF/,
    )
    const on = statusAt(m, 8)
    expect(on.state).toBe('on')
    expect(on.text).toMatch(/ON since 10:07 \(up trend\); it stops at 10:12/)
    expect(on.running).toBe(1)
    expect(statusAt(m, 14).state).toBe('waiting')
    expect(statusAt(m, 14).running).toBe(0)
  })

  it('says the session window for an always-on run', () => {
    const m = buildReplay(fixture('window'))
    expect(statusAt(m, 3).text).toMatch(/ON: inside the session window/)
    expect(statusAt(m, 20).text).toMatch(/ON|OFF/)
    expect(marksAt(m, 10).zones.map((z) => z.kind)).toEqual(['consolidation']) // no trend band
  })
})

describe('moving the playhead', () => {
  it('finds the next event, and the next pair', () => {
    const m = model()
    expect(nextEventStep(m, 0)).toBe(5)
    expect(nextEventStep(m, 5)).toBe(7)
    expect(nextEventStep(m, 0, 'pair')).toBe(7)
    expect(nextEventStep(m, 7, 'pair')).toBeNull()
    expect(nextEventStep(m, 20)).toBeNull()
    expect(nextEventStep(m, 8)).toBe(10) // the up leg's second step, known at 10:09:01
  })

  it('finds the previous event', () => {
    const m = model()
    expect(previousEventStep(m, 7)).toBe(5)
    expect(previousEventStep(m, 5)).toBeNull()
    expect(previousEventStep(m, 20, 'pair')).toBe(7)
  })

  it('turns a time into the first step that may show it', () => {
    const m = model()
    expect(stepOf(m, at('10:07:00'))).toBe(7)
    expect(stepOf(m, at('10:08:01'))).toBe(9)
    expect(stepOf(m, at('09:00:00'))).toBe(0)
    expect(stepOf(m, at('12:00:00'))).toBe(20)
  })
})

describe('the profit of the stretch', () => {
  it('adds each trade when its result is known', () => {
    const m = model()
    expect(profitAt(m, 7)).toBe(0)
    expect(profitAt(m, 8)).toBeCloseTo(-0.12) // -1.00 and +0.88 at 10:08
    expect(profitAt(m, 9)).toBeCloseTo(-0.12)
    expect(profitAt(m, 10)).toBeCloseTo(1.82)
    expect(m.pairs).toHaveLength(1)
    expect(m.pairs[0]).toMatchObject({ no: 1, trades: 3, deep: false })
    expect(m.pairs[0]?.profit).toBeCloseTo(1.82)
    expect(signed(-0.12)).toBe('−0.12')
  })
})

describe('rounds without a pair', () => {
  it('say why, when the round was decided, and in the status', () => {
    const view = fixture()
    view.skipped = [
      { start: '2026-11-18T10:09:00Z', rounds: 1, reason: 'limit', open: 1 },
      { start: '2026-11-18T10:10:00Z', rounds: 2, reason: 'stopped', open: 0 },
    ]
    const m = buildReplay(view)
    const texts = m.events.filter((e) => e.kind === 'skip').map((e) => e.text)
    expect(texts).toEqual([
      'No pair opened for 1 round: 1 pair was already open and the limit is 5',
      'No pair opened for 2 rounds: the window had reached a stop rule (profit target, loss limit or pair limit)',
    ])
    expect(eventsAt(m, 8).some((e) => e.kind === 'skip')).toBe(false)
    expect(eventsAt(m, 9).filter((e) => e.kind === 'skip')).toHaveLength(1)
    expect(statusAt(m, 8).text).not.toMatch(/No new pair/)
    expect(statusAt(m, 9).text).toMatch(/No new pair is opening: 1 pair was already open/)
    expect(statusAt(m, 11).text).toMatch(/stop rule/)
  })
})

describe('an always-on run outside its window', () => {
  it('says when the window is, in UTC', () => {
    const view = fixture('window')
    view.on = [{ start: '2026-11-18T10:05:00Z', end: '2026-11-18T10:12:00Z' }]
    const m = buildReplay(view)
    expect(statusAt(m, 2).text).toMatch(/outside the session window, which opens at 10:05 UTC\./)
    expect(statusAt(m, 15).text).toMatch(/outside the session window, which closed at 10:12 UTC\./)
  })
})
