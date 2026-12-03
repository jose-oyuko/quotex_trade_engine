import { useQueryClient } from '@tanstack/react-query'
import { NavLink, Outlet } from 'react-router-dom'
import { keys, useStatus } from '../api/queries'
import type { AuthState, Snapshot } from '../api/types'
import { Badge, type Tone } from '../components/Badge'
import { useIsAdmin } from '../features/auth/useAuthUser'
import { useLogout } from '../features/auth/useLogout'
import { AccountBadge } from '../features/controls/AccountBadge'
import { KillSwitch } from '../features/controls/KillSwitch'
import { BROKER_LABEL, brokersShown } from '../lib/brokers'
import { useLiveStatus } from '../live/liveStatus'
import { ErrorBoundary } from './ErrorBoundary'
import { HealthBanner } from './HealthBanner'

const NAV = [
  { to: '/', label: 'Live', end: true },
  { to: '/signals', label: 'Signals', end: false },
  { to: '/groups', label: 'Groups', end: false },
  { to: '/sessions', label: 'Sessions', end: false },
  { to: '/history', label: 'History', end: false },
  { to: '/reports', label: 'Reports', end: false },
  { to: '/backtest', label: 'Backtest', end: false },
  { to: '/market', label: 'Market', end: false },
  { to: '/settings', label: 'Settings', end: false },
]
// What belongs to the whole installation is the admin's (decision D-87).
const ADMIN_NAV = [{ to: '/users', label: 'Users', end: false }]

function Connection({ name, status }: { name: string; status: Snapshot }) {
  const key = name.toLowerCase()
  const connection = status.connections[key]
  const problem = status.broker_problems?.[key]
  let tone: Tone = 'muted'
  let text = 'not running'
  if ((status.brokers_off ?? []).some((broker) => broker === key)) {
    text = 'off' // switched off by the owner (decision D-81)
  } else if (problem !== undefined) {
    tone = 'bad'
    text = 'needs you'
  } else if (status.engine.running) {
    if (connection === undefined) {
      tone = 'warn'
      text = 'waiting'
    } else if (connection.connected) {
      tone = 'good'
      text = 'connected'
    } else {
      tone = 'bad'
      text = 'disconnected'
    }
  }
  return (
    <Badge tone={tone} title={problem ?? connection?.detail ?? undefined}>
      {name}: {text}
    </Badge>
  )
}

function FeedBadge() {
  const live = useLiveStatus()
  const tone: Tone = live === 'live' ? 'good' : live === 'stopped' ? 'muted' : 'warn'
  const text = live === 'live' ? 'live' : live === 'stopped' ? 'stopped' : 'reconnecting…'
  return <Badge tone={tone}>Feed: {text}</Badge>
}

function Who() {
  const client = useQueryClient()
  const logout = useLogout()
  const user = client.getQueryData<AuthState>(keys.auth)?.user
  return (
    <>
      <NavLink to="/account" className="who">
        {user?.username ?? 'Account'}
      </NavLink>
      <button
        type="button"
        className="btn btn-quiet"
        onClick={() => {
          logout.mutate()
        }}
      >
        Log out
      </button>
    </>
  )
}

export function Layout() {
  const { data: status, isError } = useStatus()
  const real = status?.account_type === 'real'
  const admin = useIsAdmin()
  return (
    <>
      {real && (
        <div className="real-banner" role="alert">
          You are connected to your REAL MONEY account. Trades placed now use real funds.
        </div>
      )}
      <HealthBanner />
      <header className="topbar">
        <div className="brand">Quotex Trade Engine</div>
        <nav aria-label="Main">
          {[...NAV, ...(admin ? ADMIN_NAV : [])].map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="topbar-status">
          {status ? (
            <>
              <AccountBadge account={status.account_type} />
              <Connection name="Telegram" status={status} />
              {brokersShown(status.brokers).map((broker) => (
                <Connection key={broker} name={BROKER_LABEL[broker]} status={status} />
              ))}
            </>
          ) : (
            <Badge tone={isError ? 'bad' : 'muted'}>
              {isError ? 'Backend not reachable' : 'Account: loading…'}
            </Badge>
          )}
          <FeedBadge />
          <KillSwitch />
          <Who />
        </div>
      </header>
      <main>
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>
    </>
  )
}
