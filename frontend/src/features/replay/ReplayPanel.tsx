// Watching a finished backtest (Phase 40), inside the Backtest page: choose one of its runs, a stretch
// of time, and watch it candle by candle: what the system saw, when it decided to trade, and what the
// trades did. The point is to check by eye that the backtest did what was meant.
import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { useBacktestPairs, useBacktestReplay } from '../../api/queries'
import type { StrategyResult } from '../../api/types'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { useFieldErrors } from '../../lib/useFieldErrors'
import { runLabel } from '../backtest/backtestSchema'
import { epochOfInput, epochOf, inputOf, isoOf } from '../market/marketSchema'
import { ReplayPlayer } from './ReplayPlayer'
import { buildReplay, nextEventStep } from './replayModel'

const HOURS = [1, 3, 6, 12, 24] as const
/** Before the first pair, so the consolidation that led to it is on the chart. */
const LEAD_S = 30 * 60

interface Asked {
  start: string
  end: string
}

export function ReplayPanel({
  id,
  runs,
  run,
  onRun,
  onClose,
  scrollIntoView = false,
}: {
  id: number
  runs: readonly StrategyResult[]
  run: number
  onRun: (run: number) => void
  onClose: () => void
  /** Opened by itself (a backtest just finished): bring it into view. */
  scrollIntoView?: boolean
}) {
  // null: not touched, so the field shows the run's first trade
  const [start, setStart] = useState<string | null>(null)
  const [hours, setHours] = useState<number>(1)
  const [asked, setAsked] = useState<Asked | null>(null)
  const { errors, check, clear } = useFieldErrors<'start'>()
  const panel = useRef<HTMLElement>(null)
  useEffect(() => {
    // jsdom (the tests' browser) has no scrollIntoView; real browsers do
    // eslint-disable-next-line @typescript-eslint/no-unnecessary-condition
    if (scrollIntoView) panel.current?.scrollIntoView?.({ block: 'start', behavior: 'smooth' })
  }, [scrollIntoView])

  // the stretch opens at the run's first pair, until a stretch is asked for
  const pairs = useBacktestPairs(id, run).data
  const firstPair = pairs?.items[0]
  const firstTrade = firstPair === undefined ? null : epochOf(firstPair.at)
  const firstFrom = firstTrade === null ? null : Math.floor((firstTrade - LEAD_S) / 60) * 60
  const startShown = start ?? (firstFrom === null ? '' : inputOf(firstFrom))
  const request =
    asked !== null
      ? { id, run, ...asked }
      : firstFrom === null
        ? null
        : { id, run, start: isoOf(firstFrom), end: isoOf(firstFrom + hours * 3600) }

  const loading = useBacktestReplay(request)
  const model = useMemo(
    () => (loading.data === undefined ? null : buildReplay(loading.data)),
    [loading.data],
  )

  const ask = (from: number) => {
    setAsked({ start: isoOf(from), end: isoOf(from + hours * 3600) })
  }
  const goToFirstTrade = () => {
    if (firstFrom === null) return
    setStart(inputOf(firstFrom))
    clear('start')
    ask(firstFrom)
  }
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const from = epochOfInput(startShown)
    const found: { start?: string } = {}
    if (from === null) found.start = 'Choose when to start (UTC), or press “Go to the first trade”.'
    if (!check(event, found) || from === null) return
    ask(from)
  }

  return (
    <section ref={panel} aria-labelledby="replay-heading" className="replay-panel">
      <div className="replay-head">
        <h2 id="replay-heading">Watch a run, candle by candle</h2>
        <Button onClick={onClose}>Close</Button>
      </div>
      <p className="help">
        Check that the backtest did what you meant: when a consolidation was found, when the
        breakout was known, when trading was switched on and off, and what each pair and chain did.
        Only what was known at that moment is shown. Nothing here trades.
      </p>
      <form onSubmit={submit} noValidate aria-label="What to watch">
        <div className="filters">
          <div className="field">
            <label htmlFor="replay-run">Run</label>
            <select
              id="replay-run"
              value={run}
              onChange={(e) => {
                onRun(Number(e.target.value))
              }}
            >
              {runs.length === 0 && <option value={0}>the only run</option>}
              {runs.map((r, i) => (
                <option key={i} value={i}>
                  {runLabel(r, runs)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="replay-start">From (UTC)</label>
            <input
              id="replay-start"
              type="datetime-local"
              value={startShown}
              aria-invalid={errors.start !== undefined}
              aria-describedby={errors.start ? 'replay-start-error' : undefined}
              onChange={(e) => {
                setStart(e.target.value)
                clear('start')
              }}
            />
            {errors.start && (
              <small id="replay-start-error" className="field-error" role="alert">
                {errors.start}
              </small>
            )}
          </div>
          <div className="field">
            <label htmlFor="replay-hours">Show</label>
            <select
              id="replay-hours"
              value={hours}
              onChange={(e) => {
                setHours(Number(e.target.value))
              }}
            >
              {HOURS.map((h) => (
                <option key={h} value={h}>
                  {h} hour{h === 1 ? '' : 's'}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="form-actions">
          <Button type="submit" variant="primary" disabled={loading.isFetching}>
            {loading.isFetching ? 'Loading…' : 'Load this stretch'}
          </Button>
          <Button onClick={goToFirstTrade} disabled={firstTrade === null}>
            Go to the first trade
          </Button>
        </div>
        {pairs?.total === 0 && (
          <p className="help">This run opened no pairs, so there is nothing to follow.</p>
        )}
      </form>
      {loading.isError && <p className="form-error">{errorMessage(loading.error)}</p>}
      {model !== null &&
        (model.candles.length === 0 ? (
          <p className="notice">
            No prices are stored for that stretch. Choose a time inside the backtest’s days.
          </p>
        ) : (
          <ReplayPlayer
            key={`${String(id)}:${String(run)}:${String(model.start)}:${String(model.end)}`}
            model={model}
            // the run's own first stretch opens at its first pair, so the chart is not empty
            startStep={asked === null ? (nextEventStep(model, 0, 'pair') ?? 0) : 0}
          />
        ))}
    </section>
  )
}
