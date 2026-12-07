import { Fragment, useState } from 'react'
import { useGroups, useHistory } from '../../api/queries'
import type {
  AccountType,
  Broker,
  HistoryEntry,
  HistoryLeg,
  HistoryOutcome,
  Trade,
  TradeStatus,
} from '../../api/types'
import { Badge, type Tone } from '../../components/Badge'
import { DataState } from '../../components/DataState'
import { Money } from '../../components/Money'
import { Pagination } from '../../components/Pagination'
import { BROKER_LABEL, BROKERS } from '../../lib/brokers'
import { formatDateTime, formatMs, titleCase } from '../../lib/format'
import { useGroupNames } from '../controls/useGroupNames'
import { legEnd, OUTCOMES } from './historyText'

const TONES: Record<TradeStatus, Tone> = {
  won: 'good',
  lost: 'bad',
  draw: 'muted',
  open: 'info',
  pending: 'info',
  failed: 'warn',
  unknown: 'warn',
}
const COLUMNS = 9

function TradesTable({ trades, caption }: { trades: Trade[]; caption: string }) {
  return (
    <div className="table-wrap">
      <table>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Time</th>
            <th scope="col">Step</th>
            <th scope="col">Direction</th>
            <th scope="col">Stake</th>
            <th scope="col">Payout</th>
            <th scope="col">Result</th>
            <th scope="col">Profit</th>
            <th scope="col">Order sent after</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((trade) => (
            <tr key={trade.id}>
              <td>{formatDateTime(trade.created_at)}</td>
              <td>{trade.step + 1}</td>
              <td>{trade.direction.toUpperCase()}</td>
              <td>
                <Money value={trade.stake} />
              </td>
              <td>{trade.payout_pct === null ? '—' : `${String(trade.payout_pct)}%`}</td>
              <td>
                <Badge tone={TONES[trade.status]} title={trade.error ?? undefined}>
                  {titleCase(trade.status)}
                </Badge>
              </td>
              <td>
                <Money value={trade.profit} signed />
              </td>
              <td>
                {formatMs(trade.latency.signal_to_order_ms ?? trade.latency.decision_to_order_ms)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/** One side of a row: how it ended, and every trade it took. */
function Leg({ leg }: { leg: HistoryLeg }) {
  const side = leg.chain.origin_direction.toUpperCase()
  const unusual = leg.chain.status !== 'completed' && leg.chain.end_reason
  return (
    <div className="history-leg">
      <h2>
        Started as {side}: {legEnd(leg)}, <Money value={leg.profit} signed />
      </h2>
      {unusual && <p className="history-reason">{leg.chain.end_reason}</p>}
      {leg.trades.length === 0 ? (
        <p className="history-reason">No trade was placed.</p>
      ) : (
        <TradesTable trades={leg.trades} caption={`Trades of the side started as ${side}`} />
      )}
    </div>
  )
}

function HistoryTable({ entries }: { entries: HistoryEntry[] }) {
  const groupName = useGroupNames()
  const [open, setOpen] = useState<ReadonlySet<string>>(new Set())
  const toggle = (id: string) => {
    setOpen((before) => {
      const next = new Set(before)
      if (!next.delete(id)) next.add(id)
      return next
    })
  }

  return (
    <div className="table-wrap">
      <table>
        <caption className="sr-only">Trade history, one row per chain, newest first</caption>
        <thead>
          <tr>
            <th scope="col">Started</th>
            <th scope="col">Account</th>
            <th scope="col">Group</th>
            <th scope="col">Broker</th>
            <th scope="col">Asset</th>
            <th scope="col">How it ended</th>
            <th scope="col">Trades</th>
            <th scope="col">Result</th>
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => {
            const first = entry.legs[0]?.chain
            if (!first) return null
            const expanded = open.has(entry.id)
            const outcome = OUTCOMES[entry.outcome]
            return (
              <Fragment key={entry.id}>
                {/* the button inside is the keyboard's way in; its click reaches the row */}
                <tr
                  className="history-row"
                  onClick={() => {
                    toggle(entry.id)
                  }}
                >
                  <td>
                    <button type="button" className="history-toggle" aria-expanded={expanded}>
                      {formatDateTime(entry.started_at)}
                    </button>
                  </td>
                  <td>
                    <Badge tone={first.account_type === 'real' ? 'bad' : 'info'}>
                      {first.account_type.toUpperCase()}
                    </Badge>
                  </td>
                  <td>
                    {groupName(first.group_id)}
                    {first.pair_no !== null && `, pair ${String(first.pair_no)}`}
                  </td>
                  <td>{BROKER_LABEL[first.broker]}</td>
                  <td>{first.asset}</td>
                  <td>
                    <span>
                      {entry.legs.map((leg) => (
                        <span key={leg.chain.id} className="history-end">
                          {leg.chain.origin_direction.toUpperCase()}: {legEnd(leg)}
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
                        <Leg key={leg.chain.id} leg={leg} />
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

export default function HistoryPage() {
  const [groupId, setGroupId] = useState<number | undefined>(undefined)
  const [outcome, setOutcome] = useState<HistoryOutcome | undefined>(undefined)
  const [account, setAccount] = useState<AccountType | undefined>(undefined)
  const [broker, setBroker] = useState<Broker | undefined>(undefined)
  const [limit, setLimit] = useState(50)
  const [offset, setOffset] = useState(0)
  const groups = useGroups()
  const history = useHistory({
    limit,
    offset,
    group_id: groupId,
    outcome,
    account_type: account,
    broker,
  })

  const reset = (apply: () => void) => {
    apply()
    setOffset(0)
  }

  return (
    <section aria-labelledby="history-heading">
      <h1 id="history-heading">Trade history</h1>
      <p className="history-reason">
        One row per chain: the first trade or pair and every recovery after it. Open a row to see
        each trade.
      </p>
      <div className="filters">
        <label>
          Group{' '}
          <select
            value={groupId ?? ''}
            onChange={(event) => {
              reset(() => {
                setGroupId(event.target.value === '' ? undefined : Number(event.target.value))
              })
            }}
          >
            <option value="">All groups</option>
            {(groups.data?.items ?? []).map((group) => (
              <option key={group.id} value={group.id}>
                {group.title}
              </option>
            ))}
          </select>
        </label>
        <label>
          Result{' '}
          <select
            value={outcome ?? ''}
            onChange={(event) => {
              reset(() => {
                setOutcome(
                  event.target.value === '' ? undefined : (event.target.value as HistoryOutcome),
                )
              })
            }}
          >
            <option value="">All</option>
            {Object.entries(OUTCOMES).map(([value, { label }]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Account{' '}
          <select
            value={account ?? ''}
            onChange={(event) => {
              reset(() => {
                setAccount(
                  event.target.value === '' ? undefined : (event.target.value as AccountType),
                )
              })
            }}
          >
            <option value="">Demo and real</option>
            <option value="demo">Demo</option>
            <option value="real">Real</option>
          </select>
        </label>
        <label>
          Broker{' '}
          <select
            value={broker ?? ''}
            onChange={(event) => {
              reset(() => {
                setBroker(event.target.value === '' ? undefined : (event.target.value as Broker))
              })
            }}
          >
            <option value="">All brokers</option>
            {BROKERS.map((value) => (
              <option key={value} value={value}>
                {BROKER_LABEL[value]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <DataState
        query={history}
        isEmpty={(page) => page.total === 0}
        empty="No trades match. Trades appear here as soon as the engine places them."
      >
        {(page) => (
          <>
            <HistoryTable entries={page.items} />
            <Pagination
              offset={offset}
              limit={limit}
              total={page.total}
              onChange={setOffset}
              onLimitChange={(next) => {
                reset(() => {
                  setLimit(next)
                })
              }}
            />
          </>
        )}
      </DataState>
    </section>
  )
}
