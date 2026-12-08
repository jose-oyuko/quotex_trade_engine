// The Live page's view of a running trend session; nothing when none runs.
import { Link } from 'react-router-dom'
import { useSessions } from '../../api/queries'
import { MarketState } from '../sessions/MarketState'

export function MarketPanel() {
  const sessions = useSessions()
  const trending = (sessions.data?.items ?? []).filter(
    (s) => s.opens === 'breakout' && s.active_run !== null,
  )
  return trending.map((session) => (
    <section key={session.id} aria-label={`Trend session ${session.name}`}>
      <h2>
        Market: {session.asset} <small>(session {session.name})</small>
      </h2>
      <MarketState session={session} />
      <p className="help">
        Pairs open only after a breakout. Settings are on the <Link to="/sessions">Sessions</Link>{' '}
        page.
      </p>
    </section>
  ))
}
