// The profit of the stretch as a line (Phase 40): the whole line faint, the part already played
// solid, and a vertical mark at the playhead.
import { useMemo } from 'react'
import { profitAt, signed, timeAt, type ReplayModel } from './replayModel'

const W = 320
const H = 84
const PAD = 6

export function ProfitLine({ model, step }: { model: ReplayModel; step: number }) {
  const t = timeAt(model, step)
  const { all, played, zero } = useMemo(() => {
    const span = Math.max(1, model.end - model.start)
    const values = model.curve.map((p) => p.profit)
    const high = Math.max(0, ...values)
    const low = Math.min(0, ...values)
    const range = high - low || 1
    const x = (at: number) => PAD + ((at - model.start) / span) * (W - 2 * PAD)
    const y = (v: number) => PAD + ((high - v) / range) * (H - 2 * PAD)
    // a step line: the profit stays where it is until the next result
    const line = (until: number) => {
      const points: string[] = [`${String(x(model.start))},${String(y(0))}`]
      let last = 0
      for (const p of model.curve) {
        if (p.at > until) break
        points.push(
          `${String(x(p.at))},${String(y(last))}`,
          `${String(x(p.at))},${String(y(p.profit))}`,
        )
        last = p.profit
      }
      points.push(`${String(x(Math.min(until, model.end)))},${String(y(last))}`)
      return points.join(' ')
    }
    return {
      all: line(model.end),
      played: (until: number) => line(until),
      zero: y(0),
    }
  }, [model])
  const now = profitAt(model, step)
  const playhead = PAD + ((t - model.start) / Math.max(1, model.end - model.start)) * (W - 2 * PAD)
  return (
    <figure className="profit-line">
      <figcaption>
        Profit of this stretch so far:{' '}
        <strong className={now > 0 ? 'money-profit' : now < 0 ? 'money-loss' : undefined}>
          {signed(now)}
        </strong>
      </figcaption>
      <svg
        viewBox={`0 0 ${String(W)} ${String(H)}`}
        role="img"
        aria-label={`Profit of the stretch: ${signed(now)} so far`}
        preserveAspectRatio="none"
      >
        <line x1={PAD} x2={W - PAD} y1={zero} y2={zero} className="profit-zero" />
        <polyline points={all} className="profit-all" />
        <polyline points={played(t)} className="profit-played" />
        <line x1={playhead} x2={playhead} y1={0} y2={H} className="profit-head" />
      </svg>
    </figure>
  )
}
