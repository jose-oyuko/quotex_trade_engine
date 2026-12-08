import { act, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { keys } from '../../api/queries'
import {
  makeChain,
  makeGroup,
  makeSession,
  makeSessionRun,
  makeSnapshot,
  makeSignal,
  makeTrade,
  page,
} from '../../test/fixtures'
import { json, mockApi, renderWith, testClient } from '../../test/utils'
import LivePage from './LivePage'

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true, now: new Date('2026-11-02T10:00:20Z') })
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const risk = (pnl: string | null) =>
  json({
    controls: makeSnapshot().controls,
    day: pnl === null ? null : { account_type: 'demo', since: '2026-11-02T00:00:00Z', pnl },
    open_trades: 0,
    open_exposure: '0',
  })

function routes(extra: Parameters<typeof mockApi>[0] = []) {
  return [
    ['GET', '/groups', json(page([makeGroup()]))],
    ['GET', '/risk', risk('-3.40')],
    [
      'GET',
      '/trades',
      json(
        page([
          makeTrade({
            latency: { signal_to_order_ms: 0.5, decision_to_order_ms: 0.1, order_ack_ms: 100 },
          }),
          makeTrade({
            id: 't2',
            latency: { signal_to_order_ms: 1.5, decision_to_order_ms: 0.1, order_ack_ms: 100 },
          }),
        ]),
      ),
    ],
    ['GET', '/signals', json(page([makeSignal()]))],
    ...extra,
  ] as const
}

describe('LivePage', () => {
  it('shows the balance, today’s result, what is open and the signal-to-order speed', async () => {
    mockApi(routes())
    renderWith(<LivePage />, {
      client: testClient(makeSnapshot({ open_chains: [makeChain()], open_trades: [makeTrade()] })),
    })
    const stats = screen.getByLabelText('Summary')
    expect(within(stats).getByText('Balance (DEMO)')).toBeInTheDocument()
    expect(within(stats).getByText('1,000.00')).toBeInTheDocument()
    expect(await within(stats).findByText('-3.40')).toHaveClass('money-loss')
    expect(within(stats).getByText('Chains running').nextSibling).toHaveTextContent('1')
    expect(within(stats).getByText('Trades open').nextSibling).toHaveTextContent('1')
    expect(await within(stats).findByText('0.50 ms')).toBeInTheDocument()
    expect(within(stats).getByText(/median 1.0 ms of the last 2/)).toBeInTheDocument()
  })

  it('shows the open chain and the open trade with a live countdown', () => {
    mockApi(routes())
    renderWith(<LivePage />, {
      client: testClient(
        makeSnapshot({
          open_chains: [makeChain({ step: 1 })],
          open_trades: [makeTrade({ expires_at: '2026-11-02T10:01:00Z' })],
        }),
      ),
    })
    expect(screen.getByText('Step 2 of 4')).toBeInTheDocument()
    const openTrades = screen.getByRole('table', { name: 'Trades open now' })
    expect(within(openTrades).getByText('0:40')).toBeInTheDocument() // 10:00:20 -> 10:01:00
    act(() => {
      vi.advanceTimersByTime(15_000)
    })
    expect(within(openTrades).getByText('0:25')).toBeInTheDocument()
    act(() => {
      vi.advanceTimersByTime(30_000)
    })
    expect(within(openTrades).getByText('settling…')).toBeInTheDocument()
  })

  it('has empty states for the lists', () => {
    mockApi(routes())
    renderWith(<LivePage />)
    expect(screen.getByText(/No chains are running/)).toBeInTheDocument()
    expect(screen.getByText('No trades are open.')).toBeInTheDocument()
  })

  it('warns when the engine is not running', () => {
    mockApi(routes([['GET', '/risk', risk(null)]]))
    renderWith(<LivePage />, {
      client: testClient(
        makeSnapshot({ engine: { enabled: false, running: false, state: 'stopped', error: null } }),
      ),
    })
    const notice = screen.getByText(/trading engine is not running/)
    expect(notice).toHaveTextContent('Settings')
    expect(within(notice).getByRole('link', { name: 'Settings' })).toHaveAttribute(
      'href',
      '/settings',
    )
    expect(notice).toHaveAttribute('role', 'status')
  })

  it('follows the cache: a chain that appears in the status appears on the page', async () => {
    mockApi(routes())
    const { client } = renderWith(<LivePage />)
    expect(screen.getByText(/No chains are running/)).toBeInTheDocument()
    act(() => {
      client.setQueryData(
        keys.status,
        makeSnapshot({ open_chains: [makeChain({ asset: 'GBPUSD' })] }),
      )
    })
    expect(await screen.findByText('GBPUSD')).toBeInTheDocument()
  })
})

describe('LivePage with two brokers (decision D-75)', () => {
  it('shows one balance and one day’s result per broker, never added up', async () => {
    mockApi([
      ...routes().filter(([, path]) => path !== '/risk'),
      [
        'GET',
        '/risk',
        json({
          controls: makeSnapshot().controls,
          day: {
            account_type: 'demo',
            since: '2026-11-02T00:00:00Z',
            pnl: '-2.12',
            by_broker: { quotex: '-3.00', deriv: '0.88' },
          },
          open_trades: 0,
          open_exposure: '0',
        }),
      ],
    ])
    renderWith(<LivePage />, {
      client: testClient(
        makeSnapshot({
          brokers: ['quotex', 'deriv'],
          balances: [
            {
              account_type: 'demo',
              balance: '1000.00',
              taken_at: '2026-11-02T10:00:00Z',
              broker: 'quotex',
            },
            {
              account_type: 'demo',
              balance: '9998.04',
              taken_at: '2026-11-02T10:00:00Z',
              broker: 'deriv',
            },
          ],
          open_chains: [makeChain({ broker: 'deriv', asset: 'R_75' })],
        }),
      ),
    })
    const stats = screen.getByLabelText('Summary')
    expect(within(stats).getByText('Quotex balance (DEMO)').nextSibling).toHaveTextContent(
      '1,000.00',
    )
    expect(within(stats).getByText('Deriv balance (DEMO)').nextSibling).toHaveTextContent(
      '9,998.04',
    )
    expect(await within(stats).findByText('-3.00')).toHaveClass('money-loss')
    expect(within(stats).getByText('Deriv today').nextSibling).toHaveTextContent('+0.88')
    expect(within(stats).queryByText('-2.12')).toBeNull() // the two are not added up
    expect(within(stats).queryByText('Balance (DEMO)')).toBeNull()

    const chains = screen.getByRole('table', { name: /Chains running/i })
    expect(within(chains).getByRole('columnheader', { name: 'Broker' })).toBeInTheDocument()
    expect(within(chains).getByText('Deriv')).toBeInTheDocument()
  })
})

describe('LivePage with a trend session', () => {
  const session = makeSession({
    broker: 'deriv',
    asset: 'R_75',
    opens: 'breakout',
    market_now: {
      phase: 'searching',
      may_open: false,
      text: 'no consolidation yet: waiting for one to break out',
      high: null,
      low: null,
      direction: null,
      since: null,
      until: null,
    },
  })

  it('shows what the market is doing while the session runs', async () => {
    const running = { ...session, active_run: makeSessionRun() }
    mockApi(routes([['GET', '/sessions', json(page([running]))]]))
    renderWith(<LivePage />, { client: testClient(makeSnapshot()) })

    const panel = await screen.findByRole('region', { name: 'Trend session London open' })
    expect(within(panel).getByRole('heading')).toHaveTextContent('Market: R_75')
    expect(within(panel).getByRole('status')).toHaveTextContent('No consolidation yet')
  })

  it('shows nothing about the market when no trend session runs', async () => {
    const api = mockApi(routes([['GET', '/sessions', json(page([session]))]]))
    renderWith(<LivePage />, { client: testClient(makeSnapshot()) })

    await screen.findByRole('heading', { name: 'Chains running' })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100)
    })
    expect(api.to('GET', '/sessions').length).toBeGreaterThan(0)
    expect(screen.queryByRole('region', { name: /Trend session/ })).not.toBeInTheDocument()
  })
})
