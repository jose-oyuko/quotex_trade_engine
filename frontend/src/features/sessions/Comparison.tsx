import { Fragment, useState } from 'react'
import type { SessionRun, Simulation } from '../../api/types'
import { Button } from '../../components/Button'
import { Money } from '../../components/Money'
import { titleCase } from '../../lib/format'
import { END_REASONS } from './runText'
import { SimulationHistory } from './SimulationHistory'

const opensText = (opens: Simulation['opens']) =>
  opens === 'breakout' ? 'After a breakout' : 'All through'

function stateText(one: Simulation): string {
  if (one.state === 'running') return 'Running'
  if (one.state === 'stopping') return 'No new pairs, open chains finish'
  return one.end_reason === null ? 'Ended' : END_REASONS[one.end_reason]
}

/** How far to believe the simulations: the same price rule applied to the real trades. */
function Accuracy({ one }: { one: Simulation }) {
  return (
    <p className="help">
      {one.checked === 0
        ? 'The price rule has not been checked against a real trade of this run yet.'
        : `Checked against this run's real trades: the price rule gave the broker's own result on ${String(one.agreed)} of ${String(one.checked)}.`}
    </p>
  )
}

/** The real run and what was simulated beside it, one line each. */
export function Comparison({
  run,
  simulations,
  real,
}: {
  run: SessionRun
  simulations: Simulation[]
  /** The real run's strategy and way of opening, when they are still known. */
  real?: string
}) {
  const [shown, setShown] = useState<string | null>(null)
  const first = simulations[0]
  if (first === undefined) return null
  return (
    <>
      <div className="table-wrap">
        <table>
          <caption className="sr-only">The real run compared with its simulations</caption>
          <thead>
            <tr>
              <th scope="col">Way of trading</th>
              <th scope="col">Pairs</th>
              <th scope="col">Skipped</th>
              <th scope="col">Trades won</th>
              <th scope="col">Chains lost</th>
              <th scope="col">Profit</th>
              <th scope="col" aria-label="Its trades" />
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <div>
                  <strong>Real</strong>
                  {real !== undefined && (
                    <>
                      <br />
                      <small>{real}</small>
                    </>
                  )}
                </div>
              </td>
              <td>{run.pairs_opened}</td>
              <td>{run.rounds_skipped}</td>
              <td>—</td>
              <td>—</td>
              <td>
                <Money value={run.profit} signed />
              </td>
              <td />
            </tr>
            {simulations.map((one) => (
              <Fragment key={one.id}>
                <tr>
                  <td>
                    <div>
                      <strong>Simulation {one.number}</strong> <small>(no orders)</small>
                      <br />
                      <small>
                        {titleCase(one.strategy)} · {opensText(one.opens)} · base {one.base_stake} ·{' '}
                        {stateText(one)}
                      </small>
                      {one.state === 'running' && one.opens === 'breakout' && one.note !== null && (
                        <>
                          <br />
                          <small>{one.note}</small>
                        </>
                      )}
                    </div>
                  </td>
                  <td>{one.pairs_opened}</td>
                  <td>{one.rounds_skipped}</td>
                  <td>
                    {one.trades_won} of {one.trades}
                  </td>
                  <td>
                    <div>
                      {one.chains_lost}
                      {one.chains_cut > 0 && (
                        <>
                          <br />
                          <small>{one.chains_cut} without a price</small>
                        </>
                      )}
                    </div>
                  </td>
                  <td>
                    <Money value={one.profit} signed />
                  </td>
                  <td>
                    <Button
                      onClick={() => {
                        setShown(shown === one.id ? null : one.id)
                      }}
                      aria-expanded={shown === one.id}
                      aria-label={`${shown === one.id ? 'Hide' : 'Show'} the trades of simulation ${String(one.number)}`}
                    >
                      {shown === one.id ? 'Hide' : 'Trades'}
                    </Button>
                  </td>
                </tr>
                {shown === one.id && (
                  <tr className="history-detail">
                    <td colSpan={7}>
                      <SimulationHistory simulation={one} />
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
      <Accuracy one={first} />
    </>
  )
}
