// A small made-up stretch for the Replay tests: 20 one-minute candles from 10:00, a consolidation
// found at 10:05 whose breakout (up) is known at 10:07, trading ON from 10:07 to 10:12, and one pair
// opened at 10:07 whose up leg lost at the first step and won at the second.
import type { BacktestReplay } from '../../api/types'

const DAY = '2026-11-18'
export const iso = (hhmm: string) => `${DAY}T${hhmm}Z`
export const at = (hhmm: string) => Date.parse(iso(hhmm.length === 5 ? `${hhmm}:00` : hhmm)) / 1000

export function fixture(opens: 'breakout' | 'window' = 'breakout'): BacktestReplay {
  const minute = (i: number) => iso(`10:${String(i).padStart(2, '0')}:00`)
  return {
    asset: '1HZ75V',
    length: 60,
    start: minute(0),
    end: minute(20),
    run: 1,
    opens,
    rules: {
      pattern: 'alternating',
      candles: 3,
      misses: 1,
      width: 2,
      net_share: 0.2,
      breakout_candles: 2,
      breakout_by: 'close',
    },
    trend_max_candles: 5,
    candles: Array.from({ length: 20 }, (_, i) => ({
      start: minute(i),
      open: 100 + i,
      high: 102 + i,
      low: 99 + i,
      close: 101 + i,
      ticks: 60,
    })),
    consolidations: [
      {
        first: minute(2),
        found: minute(5),
        end: minute(7),
        candles: 5,
        high: 110,
        low: 98,
        breakout: { start: minute(5), known: minute(7), direction: 'up', level: 110, close: 111 },
        ended: 'breakout',
      },
    ],
    trends: [
      {
        start: minute(7),
        end: minute(12),
        stopped: minute(12),
        direction: 'up',
        candles: 5,
        open: 111,
        close: 118,
        move: 7,
        ended: 'consolidation',
      },
    ],
    on:
      opens === 'breakout'
        ? [{ start: minute(7), end: minute(12) }]
        : [{ start: minute(0), end: minute(20) }],
    chains: [
      {
        strategy: 1,
        seq: 1,
        day: DAY,
        pair_no: 1,
        origin: 'call',
        started: minute(7),
        status: 'completed',
        steps: 2,
        profit: '0.94',
        trades: [
          {
            start: minute(7),
            end: minute(8),
            direction: 'call',
            stake: '1.00',
            entry: 111,
            exit: 110,
            profit: '-1.00',
          },
          {
            start: `${DAY}T10:08:01Z`,
            end: `${DAY}T10:09:01Z`,
            direction: 'call',
            stake: '2.20',
            entry: 110,
            exit: 112,
            profit: '1.94',
          },
        ],
      },
      {
        strategy: 1,
        seq: 2,
        day: DAY,
        pair_no: 1,
        origin: 'put',
        started: minute(7),
        status: 'completed',
        steps: 1,
        profit: '0.88',
        trades: [
          {
            start: minute(7),
            end: minute(8),
            direction: 'put',
            stake: '1.00',
            entry: 111,
            exit: 110,
            profit: '0.88',
          },
        ],
      },
    ],
    chains_total: 2,
    mode: 'every_candle',
    max_open_pairs: 5,
    skipped: [],
  }
}
