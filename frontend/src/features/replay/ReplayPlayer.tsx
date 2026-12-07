// The player (Phase 40): the chart showing only what was known at the playhead, the controls, the
// status in words, the log of what happened, and the pairs. Everything it shows comes from
// `replayModel`; this file only holds the playhead and draws.
import { useEffect, useMemo, useState } from 'react'
import { Button } from '../../components/Button'
import { CandleChart, type ChartFit } from '../market/CandleChart'
import { ProfitLine } from './ProfitLine'
import {
  candlesAt,
  clock,
  eventsAt,
  marksAt,
  nextEventStep,
  previousEventStep,
  signed,
  statusAt,
  stepOf,
  timeAt,
  type ReplayModel,
} from './replayModel'

const SPEEDS = [1, 2, 5, 10, 30] as const
const LOG_SHOWN = 40
const FOLLOW = [30, 60, 120] as const

function noop() {
  /* the chart is not scrolled to load more: the whole stretch is already here */
}

export function ReplayPlayer({ model, startStep = 0 }: { model: ReplayModel; startStep?: number }) {
  const [step, setStep] = useState(startStep)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState<number>(2)
  const [stopAtPair, setStopAtPair] = useState(false)
  const [follow, setFollow] = useState<number | null>(60)

  // One candle per tick: the next step is set after the last one has been drawn.
  useEffect(() => {
    if (!playing) return
    const timer = window.setTimeout(() => {
      const next = Math.min(model.steps, step + 1)
      setStep(next)
      const opened = model.events.some((e) => e.kind === 'pair' && stepOf(model, e.at) === next)
      if (next >= model.steps || (stopAtPair && opened)) setPlaying(false)
    }, 1000 / speed)
    return () => {
      window.clearTimeout(timer)
    }
  }, [playing, step, speed, stopAtPair, model])

  const goTo = (to: number | null) => {
    if (to === null) return
    setPlaying(false)
    setStep(Math.max(0, Math.min(model.steps, to)))
  }

  const candles = useMemo(() => candlesAt(model, step), [model, step])
  const marks = useMemo(() => marksAt(model, step), [model, step])
  const status = statusAt(model, step)
  const log = useMemo(() => eventsAt(model, step).slice(-LOG_SHOWN).reverse(), [model, step])
  const t = timeAt(model, step)
  const fit = useMemo<ChartFit>(
    () => ({
      count: model.candles.length,
      follow,
      key: `replay:${String(model.start)}:${String(model.end)}:${String(follow)}`,
    }),
    [model, follow],
  )
  const opened = model.pairs.filter((p) => p.at <= t)
  const atEnd = step >= model.steps

  return (
    <section aria-labelledby="player-heading" className="replay">
      <h2 id="player-heading" className="sr-only">
        The replay
      </h2>
      <p className={`replay-status replay-${status.state}`} role="status">
        <strong>{clock(t)} UTC.</strong> {status.text}
        {status.running > 0 &&
          ` ${String(status.running)} pair${status.running === 1 ? ' is' : 's are'} running.`}
      </p>
      <div className="replay-controls" role="group" aria-label="Replay controls">
        <Button
          onClick={() => {
            goTo(0)
          }}
          disabled={step === 0}
        >
          Start over
        </Button>
        <Button
          onClick={() => {
            goTo(step - 1)
          }}
          disabled={step === 0}
        >
          ◀ Back one candle
        </Button>
        <Button
          variant="primary"
          onClick={() => {
            if (atEnd) setStep(0)
            setPlaying(!playing)
          }}
        >
          {playing ? 'Pause' : atEnd ? 'Play again' : 'Play'}
        </Button>
        <Button
          onClick={() => {
            goTo(step + 1)
          }}
          disabled={atEnd}
        >
          Step one candle ▶
        </Button>
        <Button
          onClick={() => {
            goTo(nextEventStep(model, step))
          }}
          disabled={nextEventStep(model, step) === null}
        >
          Next event
        </Button>
        <Button
          onClick={() => {
            goTo(nextEventStep(model, step, 'pair'))
          }}
          disabled={nextEventStep(model, step, 'pair') === null}
        >
          Next pair
        </Button>
        <Button
          onClick={() => {
            goTo(previousEventStep(model, step, 'pair'))
          }}
          disabled={previousEventStep(model, step, 'pair') === null}
        >
          Previous pair
        </Button>
      </div>
      <div className="replay-controls">
        <label>
          Position{' '}
          <input
            type="range"
            min={0}
            max={model.steps}
            value={step}
            aria-valuetext={`${clock(t)} UTC, candle ${String(step)} of ${String(model.steps)}`}
            onChange={(e) => {
              goTo(Number(e.target.value))
            }}
          />
        </label>
        <label>
          Speed{' '}
          <select
            value={speed}
            onChange={(e) => {
              setSpeed(Number(e.target.value))
            }}
          >
            {SPEEDS.map((s) => (
              <option key={s} value={s}>
                {s} candle{s === 1 ? '' : 's'} a second
              </option>
            ))}
          </select>
        </label>
        <label>
          Chart shows{' '}
          <select
            value={follow ?? 'all'}
            onChange={(e) => {
              setFollow(e.target.value === 'all' ? null : Number(e.target.value))
            }}
          >
            {FOLLOW.map((n) => (
              <option key={n} value={n}>
                the last {n} candles
              </option>
            ))}
            <option value="all">the whole stretch</option>
          </select>
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={stopAtPair}
            onChange={(e) => {
              setStopAtPair(e.target.checked)
            }}
          />{' '}
          Pause when a pair opens
        </label>
      </div>

      <CandleChart
        candles={candles}
        length={model.length}
        zones={marks.zones}
        markers={marks.markers}
        pairs={marks.pairs}
        focus={null}
        fit={fit}
        onVisibleChange={noop}
        label={`Replay of ${model.asset}: candles up to ${clock(t)} UTC, with what was known by then`}
      />
      <p className="help">
        Amber boxes: consolidations, as far as they had got. Arrows: breakouts. Green or red band:
        trading is ON, in an up or down trend. Circles: pairs opened; grey while they run, then
        green (made money) or red (lost); a red square lost at every step.
      </p>

      <div className="replay-columns">
        <section aria-labelledby="log-heading">
          <h3 id="log-heading">What happened</h3>
          {log.length === 0 ? (
            <p className="help">Nothing yet. Press Play, or Next event.</p>
          ) : (
            <ol className="replay-log" reversed>
              {log.map((e, i) => (
                <li key={`${String(e.at)}:${String(i)}`} className={`tone-${e.tone}`}>
                  <button
                    type="button"
                    className="link-button"
                    onClick={() => {
                      goTo(stepOf(model, e.at))
                    }}
                  >
                    {clock(e.at, true)}
                  </button>{' '}
                  {e.text}
                </li>
              ))}
            </ol>
          )}
        </section>
        <div>
          <ProfitLine model={model} step={step} />
          <h3>Pairs opened so far</h3>
          {opened.length === 0 ? (
            <p className="help">None yet.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Pair</th>
                    <th scope="col">Opened (UTC)</th>
                    <th scope="col">Trades</th>
                    <th scope="col">Result</th>
                    <th scope="col">Profit</th>
                  </tr>
                </thead>
                <tbody>
                  {opened.map((p) => (
                    <tr key={p.id}>
                      <th scope="row">
                        <button
                          type="button"
                          className="link-button"
                          onClick={() => {
                            goTo(stepOf(model, p.at) + 1)
                          }}
                        >
                          {p.no}
                        </button>
                      </th>
                      <td>{clock(p.at, true)}</td>
                      <td>{p.trades}</td>
                      <td>
                        {p.over > t
                          ? 'running'
                          : p.deep
                            ? 'a leg lost at every step'
                            : p.profit > 0
                              ? 'won'
                              : 'lost'}
                      </td>
                      <td>{p.over > t ? '…' : signed(p.profit)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="help">
            In all, this stretch has {model.pairs.length} pair{model.pairs.length === 1 ? '' : 's'}{' '}
            (
            {model.view.chains_total > model.view.chains.length
              ? `the first ${String(model.view.chains.length)} of ${String(model.view.chains_total)} chains are loaded`
              : `${String(model.view.chains.length)} chains`}
            ).
          </p>
        </div>
      </div>
    </section>
  )
}
