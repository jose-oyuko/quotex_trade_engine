import { Fragment, useState } from 'react'
import { useSimulationHistory } from '../../api/queries'
import type { Simulation, SimulationEntry, SimulationLeg } from '../../api/types'
import { Badge } from '../../components/Badge'
import { DataState } from '../../components/DataState'
import { Money } from '../../components/Money'
import { Pagination } from '../../components/Pagination'
import { formatDateTime } from '../../lib/format'
import { OUTCOMES } from '../history/historyText'

const COLUMNS = 6

/** How one side ended, for example "won at step 2". Steps are counted from 1, as in the history. */
function legEnd(leg: SimulationLeg): string {
  const step = `step ${String((leg.trades.at(-1)?.step ?? 0) + 1)}`
  switch (leg.end) {
    case 'won':
      return `won at ${step}`
    case 'exhausted':
      return `lost at ${step}, no steps left`
    case 'running':
      return `lost at ${step}, the next step is still to come`
    case 'cut':
      return `ended after ${step}`
  }
}

/** One side of a pair: how it ended, and every trade it would have taken. */
function Leg({ leg }: { leg: SimulationLeg }) {
  const side = leg.origin.toUpperCase()
  return (
    <div className="history-leg">
      <h2>
        Started as {side}: {legEnd(leg)}, <Money value={leg.profit} signed />
      </h2>
      {leg.end === 'cut' && (
        <p className="history-reason">
          No further trade followed: a price could not be read, or the simulation was stopped.
        </p>
      )}
      <div className="table-wrap">
        <table>
          <caption className="sr-only">Simulated trades of the side started as {side}</caption>
          <thead>
            <tr>
              <th scope="col">Time</th>
              <th scope="col">Step</th>
              <th scope="col">Direction</th>
              <th scope="col">Stake</th>
              <th scope="col">Entry → exit</th>
              <th scope="col">Profit</th>
            </tr>
          </thead>
          <tbody>
            {leg.trades.map((trade) => (
              <tr key={trade.id}>
                <td>
                  <div>
                    {formatDateTime(trade.started_at)}
                    {trade.real_timing && (
                      <>
                        <br />
                        <small>same second as the real trade</small>
                      </>
                    )}
                  </div>
                </td>
                <td>{trade.step + 1}</td>
                <td>{trade.direction.toUpperCase()}</td>
                <td>
                  <Money value={trade.stake} />
                </td>
                <td>
                  {trade.entry} → {trade.exit}
                </td>
                <td>
                  <Money value={trade.profit} signed />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function EntriesTable({
  simulation,
  entries,
}: {
  simulation: Simulation
  entries: SimulationEntry[]
}) {
  const [open, setOpen] = useState<ReadonlySet<number>>(new Set())
  const toggle = (pair: number) => {
    setOpen((before) => {
      const next = new Set(before)
      if (!next.delete(pair)) next.add(pair)
      return next
    })
  }
  return (
    <div className="table-wrap">
      <table>
        <caption className="sr-only">
          History of simulation {simulation.number}, one row per pair, newest first. None was sent.
        </caption>
        <thead>
          <tr>
            <th scope="col">Started</th>
            <th scope="col">Pair</th>
            <th scope="col">How it ended</th>
            <th scope="col">Trades</th>
            <th scope="col">Result</th>
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => {
            const expanded = open.has(entry.pair_no)
            const outcome = OUTCOMES[entry.outcome]
            return (
              <Fragment key={entry.pair_no}>
                {/* the button inside is the keyboard's way in; its click reaches the row */}
                <tr
                  className="history-row"
                  onClick={() => {
                    toggle(entry.pair_no)
                  }}
                >
                  <td>
                    <button type="button" className="history-toggle" aria-expanded={expanded}>
                      {formatDateTime(entry.started_at)}
                    </button>
                  </td>
                  <td>{entry.pair_no}</td>
                  <td>
                    <span>
                      {entry.legs.map((leg) => (
                        <span key={leg.origin} className="history-end">
                          {leg.origin.toUpperCase()}: {legEnd(leg)}
                        </span>
                      ))}
                    </span>
                  </td>
                  <td>{entry.legs.reduce((sum, leg) => sum + leg.trades.length, 0)}</td>
                  <td>
                    <Badge tone={outcome.tone}>{outcome.label}</Badge>
                  </td>
                  <td>
                    <Money value={entry.profit} signed />
                  </td>
                </tr>
                {expanded && (
                  <tr className="history-detail">
                    <td colSpan={COLUMNS}>
                      {entry.legs.map((leg) => (
                        <Leg key={leg.origin} leg={leg} />
                      ))}
                    </td>
                  </tr>
                )}
              </Fragment>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

/** What a simulation would have traded: one row per pair, with its sides and their trades, as in
 *  the trade history. */
export function SimulationHistory({ simulation }: { simulation: Simulation }) {
  const [paging, setPaging] = useState({ limit: 20, offset: 0 })
  const history = useSimulationHistory(simulation.id, paging, simulation.state !== 'ended')
  return (
    <DataState
      query={history}
      isEmpty={(page) => page.total === 0}
      empty="No simulated trade has been decided yet."
    >
      {(page) => (
        <>
          <p className="history-reason">
            One row per pair: its first trades and every recovery after them. Open a row to see each
            trade.
          </p>
          <EntriesTable simulation={simulation} entries={page.items} />
          <Pagination
            offset={page.offset}
            limit={page.limit}
            total={page.total}
            onChange={(offset) => {
              setPaging((old) => ({ ...old, offset }))
            }}
          />
        </>
      )}
    </DataState>
  )
}
