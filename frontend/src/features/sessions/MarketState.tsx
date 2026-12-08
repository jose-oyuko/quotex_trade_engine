// What a running trend session sees in the market (decision D-90): consolidating, trending or still
// reading prices, and so whether it is opening pairs.
import type { Session } from '../../api/types'
import { Badge } from '../../components/Badge'
import { formatDateTime } from '../../lib/format'

type MarketNow = NonNullable<Session['market_now']>

function label(now: MarketNow): string {
  switch (now.phase) {
    case 'loading':
      return 'Reading prices'
    case 'waiting':
      return 'Waiting for prices'
    case 'searching':
      return 'No consolidation yet'
    case 'consolidating':
      return 'Consolidating'
    case 'trending':
      return now.direction === 'down' ? 'Trending down' : 'Trending up'
  }
}

export function MarketState({ session }: { session: Session }) {
  const now = session.market_now
  if (now === null) {
    return (
      <p className="help">What the market is doing is not known while the engine is stopped.</p>
    )
  }
  return (
    <p role="status" aria-label={`Market of ${session.name}`}>
      <Badge tone={now.may_open ? 'good' : 'warn'}>{label(now)}</Badge>{' '}
      {now.may_open ? 'Opening pairs.' : 'Not opening pairs.'} <small>{now.text}</small>
      {now.since !== null && (
        <small>
          {' '}
          · broke out at {formatDateTime(now.since)}
          {now.may_open && now.until !== null && `, opens until ${formatDateTime(now.until)}`}
        </small>
      )}
    </p>
  )
}
