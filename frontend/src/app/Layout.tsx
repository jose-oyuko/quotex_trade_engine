import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState, type RefObject } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { keys, useStatus } from '../api/queries'
import type { AuthState, Snapshot } from '../api/types'
import { Badge, type Tone } from '../components/Badge'
import { NavIcon, type IconName } from '../components/NavIcon'
import { useIsAdmin } from '../features/auth/useAuthUser'
import { useLogout } from '../features/auth/useLogout'
import { AccountBadge } from '../features/controls/AccountBadge'
import { KillSwitch } from '../features/controls/KillSwitch'
import { BROKER_LABEL, brokersShown } from '../lib/brokers'
import { useLiveStatus } from '../live/liveStatus'
import { ErrorBoundary } from './ErrorBoundary'
import { HealthBanner } from './HealthBanner'
import { useStackedTables } from './useStackedTables'

type NavItem = { to: string; label: string; icon: IconName; end?: boolean }

// On a computer the groups are one row of links; in the phone menu each has its heading.
const NAV_GROUPS: { heading: string; items: NavItem[] }[] = [
  {
    heading: 'Trading',
    items: [
      { to: '/', label: 'Live', icon: 'live', end: true },
      { to: '/signals', label: 'Signals', icon: 'signals' },
      { to: '/groups', label: 'Groups', icon: 'groups' },
      { to: '/sessions', label: 'Sessions', icon: 'sessions' },
    ],
  },
  {
    heading: 'Results',
    items: [
      { to: '/history', label: 'History', icon: 'history' },
      { to: '/reports', label: 'Reports', icon: 'reports' },
      { to: '/backtest', label: 'Backtest', icon: 'backtest' },
      { to: '/market', label: 'Market', icon: 'market' },
    ],
  },
  { heading: 'Manage', items: [{ to: '/settings', label: 'Settings', icon: 'settings' }] },
]
// What belongs to the whole installation is the admin's (decision D-87).
const ADMIN_ITEMS: NavItem[] = [{ to: '/users', label: 'Users', icon: 'users' }]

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
  const name = user?.username ?? 'Account'
  return (
    <div className="who-row">
      <NavLink to="/account" className="who">
        <span className="avatar" aria-hidden="true">
          {name.charAt(0).toUpperCase()}
        </span>
        <span>{name}</span>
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
    </div>
  )
}

const FOCUSABLE = 'a[href], button:not([disabled])'

/**
 * The phone menu: open or closed, closing on Escape, on a tap outside, and when a page is chosen;
 * focus goes into it when it opens, stays inside while it is open and returns to its button after.
 */
function useMenuBehaviour(
  open: boolean,
  setOpen: (open: boolean) => void,
  panel: RefObject<HTMLDivElement | null>,
  toggle: RefObject<HTMLButtonElement | null>,
) {
  const { pathname } = useLocation()

  useEffect(() => {
    setOpen(false)
  }, [pathname, setOpen])

  useEffect(() => {
    if (!open) return
    document.body.classList.add('menu-open')
    panel.current?.querySelector<HTMLElement>('nav a')?.focus()
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false)
        return
      }
      if (event.key !== 'Tab' || !panel.current) return
      const items = Array.from(panel.current.querySelectorAll<HTMLElement>(FOCUSABLE))
      const [firstItem, lastItem] = [items[0], items[items.length - 1]]
      if (!firstItem || !lastItem) return
      if (event.shiftKey && document.activeElement === firstItem) {
        event.preventDefault()
        lastItem.focus()
      } else if (!event.shiftKey && document.activeElement === lastItem) {
        event.preventDefault()
        firstItem.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    const button = toggle.current
    return () => {
      document.body.classList.remove('menu-open')
      document.removeEventListener('keydown', onKey)
      button?.focus()
    }
  }, [open, setOpen, panel, toggle])
}

export function Layout() {
  const { data: status, isError } = useStatus()
  const real = status?.account_type === 'real'
  const admin = useIsAdmin()
  const [menuOpen, setMenuOpen] = useState(false)
  const toggle = useRef<HTMLButtonElement>(null)
  const panel = useRef<HTMLDivElement>(null)
  useMenuBehaviour(menuOpen, setMenuOpen, panel, toggle)
  const main = useRef<HTMLElement>(null)
  useStackedTables(main)
  const groups = NAV_GROUPS.map((group) =>
    admin && group.heading === 'Manage'
      ? { ...group, items: [...group.items, ...ADMIN_ITEMS] }
      : group,
  )
  return (
    <>
      {real && (
        <div className="real-banner" role="alert">
          You are connected to your REAL MONEY account. Trades placed now use real funds.
        </div>
      )}
      <HealthBanner />
      <header className="topbar">
        <button
          type="button"
          ref={toggle}
          className="menu-toggle"
          aria-label="Menu"
          aria-expanded={menuOpen}
          aria-controls="site-menu"
          onClick={() => {
            setMenuOpen((was) => !was)
          }}
        >
          <NavIcon name="menu" />
        </button>
        <div className="brand">Quotex Trade Engine</div>
        <div className="topbar-quick">
          {status && <AccountBadge account={status.account_type} />}
          <KillSwitch />
        </div>
        {menuOpen && (
          <div
            className="menu-backdrop"
            aria-hidden="true"
            onClick={() => {
              setMenuOpen(false)
            }}
          />
        )}
        <div className="topbar-panel" id="site-menu" ref={panel} data-open={menuOpen}>
          <div className="menu-head">
            <span className="menu-title">Menu</span>
            <button
              type="button"
              className="menu-close"
              aria-label="Close the menu"
              onClick={() => {
                setMenuOpen(false)
              }}
            >
              <NavIcon name="close" />
            </button>
          </div>
          <nav aria-label="Main">
            {groups.map((group) => (
              <div className="nav-group" key={group.heading}>
                <span className="nav-heading">{group.heading}</span>
                {group.items.map((item) => (
                  <NavLink key={item.to} to={item.to} end={item.end}>
                    <NavIcon name={item.icon} />
                    <span>{item.label}</span>
                  </NavLink>
                ))}
              </div>
            ))}
          </nav>
          <div className="topbar-status">
            {status ? (
              <>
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
            <Who />
          </div>
        </div>
      </header>
      <main ref={main}>
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>
    </>
  )
}
