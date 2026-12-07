import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { HistoryEntry, HistoryLeg } from '../../api/types'
import { makeChain, makeGroup, makeTrade, page } from '../../test/fixtures'
import { apiError, json, mockApi, renderWith } from '../../test/utils'
import HistoryPage from './HistoryPage'
import { legEnd } from './historyText'

afterEach(() => {
  vi.unstubAllGlobals()
})

const GROUPS = [
  'GET',
  '/groups',
  json(page([makeGroup(), makeGroup({ id: 2, title: 'Beta' })])),
] as const

function entry(overrides: Partial<HistoryEntry> = {}, legs?: HistoryLeg[]): HistoryEntry {
  return {
    id: 'chain-1',
    started_at: '2026-11-02T10:00:00Z',
    ended_at: '2026-11-02T10:01:00Z',
    outcome: 'profit',
    profit: '0.85',
    legs: legs ?? [
      {
        chain: makeChain({ status: 'completed' }),
        trades: [makeTrade({ status: 'won', profit: '0.85' })],
        profit: '0.85',
      },
    ],
    ...overrides,
  }
}

/** A session pair: the CALL won at once, the PUT lost, flipped and won on its second step. */
function pair(): HistoryEntry {
  return entry({ profit: '1.45' }, [
    {
      chain: makeChain({ id: 'c', status: 'completed', pair_no: 3, session_run_id: 'run' }),
      trades: [makeTrade({ id: 't1', status: 'won', profit: '0.85' })],
      profit: '0.85',
    },
    {
      chain: makeChain({
        id: 'p',
        status: 'completed',
        origin_direction: 'put',
        step: 1,
        pair_no: 3,
        session_run_id: 'run',
      }),
      trades: [
        makeTrade({ id: 't2', direction: 'put', status: 'lost', profit: '-1.00' }),
        makeTrade({ id: 't3', step: 1, stake: '2.00', status: 'won', profit: '1.60' }),
      ],
      profit: '0.60',
    },
  ])
}

/** A fake server holding `total` rows, answering each page the way the real one does. */
function historyServer(total: number) {
  const all = Array.from({ length: total }, (_, i) =>
    entry({ id: `e${String(i)}` }, [
      {
        chain: makeChain({ id: `e${String(i)}`, asset: `ASSET${String(i)}`, status: 'completed' }),
        trades: [makeTrade({ status: 'won', profit: '0.85' })],
        profit: '0.85',
      },
    ]),
  )
  return [
    'GET',
    '/history',
    (call: { path: string }) => {
      const query = new URLSearchParams(call.path.split('?')[1])
      const limit = Number(query.get('limit'))
      const offset = Number(query.get('offset'))
      return json({ items: all.slice(offset, offset + limit), total: all.length, limit, offset })
    },
  ] as const
}

const dataRows = () => screen.getAllByRole('row').slice(1) // without the header row

describe('HistoryPage', () => {
  it('shows a loading state, then the rows', async () => {
    mockApi([GROUPS, historyServer(3)])
    renderWith(<HistoryPage />)
    expect(screen.getByRole('status')).toHaveTextContent('Loading')
    expect(await screen.findByText('ASSET0')).toBeInTheDocument()
    expect(dataRows()).toHaveLength(3)
  })

  it('shows a pair and its recoveries as one row: how each side ended and the total', async () => {
    mockApi([GROUPS, ['GET', '/history', json(page([pair()]))]])
    renderWith(<HistoryPage />)
    const row = (await screen.findByText('+1.45')).closest('tr') as HTMLElement
    expect(dataRows()).toHaveLength(1)
    expect(within(row).getByText('CALL: won at step 1')).toBeInTheDocument()
    expect(within(row).getByText('PUT: won at step 2')).toBeInTheDocument()
    expect(within(row).getByText('3')).toBeInTheDocument() // trades
    expect(within(row).getByText('Profit')).toBeInTheDocument()
    expect(row).toHaveTextContent('pair 3')
    expect(screen.queryByText('Order sent after')).not.toBeInTheDocument()
  })

  it('opens a row into every trade, side by side, and closes it again', async () => {
    mockApi([GROUPS, ['GET', '/history', json(page([pair()]))]])
    const user = userEvent.setup()
    renderWith(<HistoryPage />)
    const toggle = await screen.findByRole('button', { expanded: false })

    await user.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const put = screen.getByRole('table', { name: 'Trades of the side started as PUT' })
    const [, lost, won] = within(put).getAllByRole('row') as [HTMLElement, HTMLElement, HTMLElement]
    expect(within(lost).getByText('Lost')).toBeInTheDocument()
    expect(within(lost).getByText('-1.00')).toBeInTheDocument()
    expect(within(lost).getByText('85%')).toBeInTheDocument()
    expect(within(lost).getByText('0.40 ms')).toBeInTheDocument()
    expect(within(won).getByText('+1.60')).toBeInTheDocument()
    expect(within(won).getByText('2.00')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /Started as CALL: won at step 1/ })).toBeVisible()

    await user.click(toggle)
    expect(screen.queryByRole('table', { name: /Trades of the side/ })).not.toBeInTheDocument()
  })

  it('opens a row when the row itself is clicked, and says why a side did not finish', async () => {
    const refused = entry({ outcome: 'not_placed', profit: '0.00' }, [
      {
        chain: makeChain({ status: 'failed', end_reason: 'the asset is closed' }),
        trades: [],
        profit: '0.00',
      },
    ])
    mockApi([GROUPS, ['GET', '/history', json(page([refused]))]])
    const user = userEvent.setup()
    renderWith(<HistoryPage />)
    await user.click(await screen.findByText('EURUSD'))
    expect(screen.getByText('the asset is closed')).toBeInTheDocument()
    expect(screen.getByText('No trade was placed.')).toBeInTheDocument()
  })

  it('says when there is nothing to show', async () => {
    mockApi([GROUPS, ['GET', '/history', json(page([]))]])
    renderWith(<HistoryPage />)
    expect(await screen.findByText(/No trades match/)).toBeInTheDocument()
  })

  it('says what went wrong, and tries again on request', async () => {
    let fail = true
    mockApi([
      GROUPS,
      [
        'GET',
        '/history',
        () =>
          fail
            ? apiError(500, 'internal_error', 'Something went wrong; see the server log.')
            : json(page([entry()])),
      ],
    ])
    const user = userEvent.setup()
    renderWith(<HistoryPage />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong')
    fail = false
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('EURUSD')).toBeInTheDocument()
  })

  describe('with 600 rows (more than a screen can sensibly show)', () => {
    it('draws only one page, and moves through the pages', async () => {
      const api = mockApi([GROUPS, historyServer(600)])
      const user = userEvent.setup()
      renderWith(<HistoryPage />)
      await screen.findByText('ASSET0')
      expect(dataRows()).toHaveLength(50)
      expect(screen.getByText('1–50 of 600')).toBeInTheDocument()

      await user.click(screen.getByRole('button', { name: 'Next' }))
      expect(await screen.findByText('ASSET50')).toBeInTheDocument()
      expect(screen.queryByText('ASSET0')).not.toBeInTheDocument()
      expect(api.calls.at(-1)?.path).toContain('offset=50')
    })

    it('goes back to the first page when a filter changes', async () => {
      const api = mockApi([GROUPS, historyServer(600)])
      const user = userEvent.setup()
      renderWith(<HistoryPage />)
      await screen.findByText('ASSET0')
      await user.click(screen.getByRole('button', { name: 'Next' }))
      await screen.findByText('ASSET50')
      await user.selectOptions(screen.getByLabelText('Result'), 'Loss')
      await waitFor(() => {
        expect(api.calls.at(-1)?.path).toMatch(/outcome=loss/)
      })
      expect(api.calls.at(-1)?.path).toContain('offset=0')
    })
  })

  it('filters by group and account', async () => {
    const api = mockApi([GROUPS, historyServer(2)])
    const user = userEvent.setup()
    renderWith(<HistoryPage />)
    await screen.findByText('ASSET0')
    await user.selectOptions(await screen.findByLabelText('Group'), 'Beta')
    await user.selectOptions(screen.getByLabelText('Account'), 'real')
    await waitFor(() => {
      expect(api.calls.at(-1)?.path).toMatch(/group_id=2/)
    })
    expect(api.calls.at(-1)?.path).toMatch(/account_type=real/)
  })
})

describe('legEnd', () => {
  const leg = (status: HistoryLeg['chain']['status'], ...results: ('won' | 'lost' | 'draw')[]) => ({
    chain: makeChain({ status }),
    trades: results.map((result, step) => makeTrade({ step, status: result })),
    profit: '0.00',
  })

  it('says how a side ended, counting steps from 1', () => {
    expect(legEnd(leg('completed', 'lost', 'lost', 'won'))).toBe('won at step 3')
    expect(legEnd(leg('completed', 'lost'))).toBe('lost at step 1')
    expect(legEnd(leg('completed', 'draw'))).toBe('draw at step 1')
    expect(legEnd(leg('exhausted', 'lost', 'lost'))).toBe('lost at step 2, no steps left')
    expect(legEnd(leg('open', 'lost'))).toBe('running, step 1')
    expect(legEnd(leg('stopped', 'lost'))).toBe('stopped at step 1')
    expect(legEnd(leg('failed'))).toBe('order failed at step 1')
    expect(legEnd(leg('unknown', 'lost'))).toBe('result unknown at step 1')
  })
})
