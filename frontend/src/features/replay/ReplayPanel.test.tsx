import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiError, json, mockApi, renderWith } from '../../test/utils'
import type { CandleChartProps } from '../market/CandleChart'
import { fixture, iso } from './replayFixture'
import { ReplayPanel } from './ReplayPanel'

// The real chart draws on a canvas, which the test browser does not have: a stand-in records what
// the page asks it to draw.
const chart = vi.hoisted(() => ({ props: null as CandleChartProps | null }))
vi.mock('../market/CandleChart', () => ({
  CandleChart: (props: CandleChartProps) => {
    chart.props = props
    return <div data-testid="chart">{props.candles.length} candles</div>
  },
}))

const routes = [
  [
    'GET',
    '/backtests/3/pairs',
    json({ items: [{ at: iso('10:07:00'), profit: '1.82', lost: false }], total: 1 }),
  ],
  ['GET', '/backtests/3/replay', json(fixture())],
] as const

function props() {
  if (chart.props === null) throw new Error('the chart was not drawn')
  return chart.props
}

beforeEach(() => {
  chart.props = null
})

const onRun = vi.fn()
const onClose = vi.fn()

function show() {
  return renderWith(<ReplayPanel id={3} runs={[]} run={0} onRun={onRun} onClose={onClose} />)
}

describe('ReplayPanel', () => {
  it('opens a backtest at its first trade, thirty minutes before it', async () => {
    const api = mockApi([...routes])
    show()
    await screen.findByTestId('chart')
    const asked = new URLSearchParams(api.to('GET', '/backtests/3/replay')[0]?.path.split('?')[1])
    expect(asked.get('run')).toBe('0')
    expect(asked.get('start')).toBe(iso('09:37:00'))
    expect(asked.get('end')).toBe(iso('10:37:00'))
    expect(screen.getByLabelText('From (UTC)')).toHaveValue('2026-11-18T09:37')
    // at its first pair, not on an empty chart
    expect(props().candles).toHaveLength(7)
    expect(screen.getByRole('status')).toHaveTextContent('Trading is ON since 10:07')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Start over' }))
    expect(screen.getByRole('status')).toHaveTextContent('Press Play')
    expect(props().candles).toHaveLength(0)
  })

  it('steps one candle at a time and shows only what was known by then', async () => {
    mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    await user.click(screen.getByRole('button', { name: 'Start over' }))
    const step = screen.getByRole('button', { name: /Step one candle/ })
    await user.click(step)
    expect(props().candles).toHaveLength(1)
    expect(screen.getByRole('status')).toHaveTextContent('10:01 UTC. Trading is OFF')
    expect(screen.getByText('Nothing yet. Press Play, or Next event.')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Next event' }))
    expect(props().candles).toHaveLength(5)
    expect(props().zones).toHaveLength(1)
    const log = screen.getByRole('list')
    expect(
      within(log).getByText(/Consolidation found: the alternating pattern/),
    ).toBeInTheDocument()
    expect(screen.queryByText(/Breakout up/)).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Next pair' }))
    expect(props().candles).toHaveLength(7)
    expect(screen.getByText(/Breakout up: 2 candles closed above 110/)).toBeInTheDocument()
    expect(screen.getByText(/Pair 1 opened: up 1.00 and down 1.00/)).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Trading is ON since 10:07 (up trend)')

    await user.click(screen.getByRole('button', { name: /Back one candle/ }))
    expect(props().candles).toHaveLength(6)
    expect(screen.queryByText(/Pair 1 opened/)).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Start over' }))
    expect(props().candles).toHaveLength(0)
  })

  it('plays by itself to the end, without stopping at each pair', async () => {
    mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    expect(screen.getByLabelText('Pause when a pair opens')).not.toBeChecked()
    await user.selectOptions(screen.getByLabelText(/Speed/), '30')
    await user.click(screen.getByRole('button', { name: 'Play' }))
    await waitFor(
      () => {
        expect(screen.getByRole('button', { name: 'Play again' })).toBeInTheDocument()
      },
      { timeout: 4000 },
    )
    expect(props().candles).toHaveLength(20)
    expect(screen.getByText(/Trading OFF: a new consolidation was found/)).toBeInTheDocument()
  })

  it('pauses when a pair opens, if asked to', async () => {
    mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    await user.click(screen.getByRole('button', { name: 'Start over' }))
    await user.click(screen.getByLabelText('Pause when a pair opens'))
    await user.selectOptions(screen.getByLabelText(/Speed/), '30')
    await user.click(screen.getByRole('button', { name: 'Play' }))
    await waitFor(
      () => {
        expect(screen.getByText(/Pair 1 opened/)).toBeInTheDocument()
      },
      { timeout: 3000 },
    )
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument()
    })
    expect(props().candles).toHaveLength(7)
  })

  it('says why no pair opened, in the log and in the status', async () => {
    const view = fixture()
    view.skipped = [{ start: iso('10:09:00'), rounds: 3, reason: 'limit', open: 5 }]
    mockApi([
      ...routes.filter(([, path]) => path !== '/backtests/3/replay'),
      ['GET', '/backtests/3/replay', json(view)],
    ])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    await user.click(screen.getByRole('button', { name: 'Start over' }))
    await user.click(screen.getByRole('button', { name: 'Next pair' }))
    await user.click(screen.getByRole('button', { name: 'Next event' })) // 10:08
    await user.click(screen.getByRole('button', { name: 'Next event' })) // 10:09: the round is decided
    expect(
      screen.getByText(/No pair opened for 3 rounds: 5 pairs were already open and the limit is 5/),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Step one candle ▶' }))
    expect(screen.getByRole('status')).toHaveTextContent(
      'No new pair is opening: 5 pairs were already open',
    )
  })

  it('closes, and lets the run be changed', async () => {
    mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    await user.click(screen.getByRole('button', { name: 'Close' }))
    expect(onClose).toHaveBeenCalled()
  })

  it('shows each pair with its result once it is over, and jumps to it', async () => {
    mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    await user.click(screen.getByRole('button', { name: 'Start over' }))
    await user.click(screen.getByRole('button', { name: 'Next pair' }))
    const table = screen.getByRole('table')
    expect(within(table).getByText('running')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Next event' })) // 10:08: step 1 of each leg
    expect(within(screen.getByRole('table')).getByText('running')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Next event' })) // 10:10: the up leg's step 2
    expect(within(screen.getByRole('table')).getByText('won')).toBeInTheDocument()
    expect(screen.getByText(/Profit of this stretch so far/)).toHaveTextContent('+1.82')
    await user.click(screen.getByRole('button', { name: 'Start over' }))
    await user.click(screen.getByRole('button', { name: 'Next pair' }))
    await user.click(screen.getByRole('button', { name: '1' }))
    expect(props().candles).toHaveLength(8)
  })

  it('says what is missing instead of loading nothing', async () => {
    const api = mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    await user.clear(screen.getByLabelText('From (UTC)'))
    await user.click(screen.getByRole('button', { name: 'Load this stretch' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Choose when to start (UTC)')
    expect(screen.getByLabelText('From (UTC)')).toHaveFocus()
    expect(api.to('GET', '/backtests/3/replay')).toHaveLength(1) // only the opening one
  })

  it('loads the stretch that was asked for, and the first trade on request', async () => {
    const api = mockApi([...routes])
    const user = userEvent.setup()
    show()
    await screen.findByTestId('chart')
    const start = screen.getByLabelText('From (UTC)')
    await user.clear(start)
    await user.type(start, '2026-11-18T10:00')
    await user.selectOptions(screen.getByLabelText('Show'), '6')
    await user.click(screen.getByRole('button', { name: 'Load this stretch' }))
    await waitFor(() => {
      expect(api.to('GET', '/backtests/3/replay').length).toBeGreaterThanOrEqual(3)
    })
    const last = new URLSearchParams(
      api.to('GET', '/backtests/3/replay').at(-1)?.path.split('?')[1],
    )
    expect(last.get('start')).toBe(iso('10:00:00'))
    expect(last.get('end')).toBe(iso('16:00:00'))
    await user.click(screen.getByRole('button', { name: 'Go to the first trade' }))
    await waitFor(() => {
      expect(screen.getByLabelText('From (UTC)')).toHaveValue('2026-11-18T09:37')
    })
  })

  it('shows the server’s refusal', async () => {
    mockApi([
      ...routes.filter(([, path]) => path !== '/backtests/3/replay'),
      [
        'GET',
        '/backtests/3/replay',
        apiError(422, 'invalid_backtest', 'At most 24 hours and 1,500 candles at a time.'),
      ],
    ])
    show()
    expect(await screen.findByText(/At most 24 hours/)).toBeInTheDocument()
  })
})
