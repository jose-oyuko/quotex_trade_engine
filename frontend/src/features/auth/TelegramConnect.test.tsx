import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { TelegramConnection } from '../../api/types'
import { apiError, json, mockApi } from '../../test/utils'
import { TelegramConnect } from './TelegramConnect'

afterEach(() => {
  vi.unstubAllGlobals()
})

const START = 'https://t.me/qte_bot?start=a-one-time-code'
const IDLE: TelegramConnection = {
  available: true,
  bot_username: 'qte_bot',
  connected: false,
  blocked: false,
  telegram_username: null,
}
const CONNECTED: TelegramConnection = { ...IDLE, connected: true, telegram_username: 'bob_tg' }

function setup() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <TelegramConnect />
    </QueryClientProvider>,
  )
  return { client, user: userEvent.setup() }
}

describe('Connect Telegram', () => {
  it('says nothing is possible while the bot is off, and offers no button', async () => {
    mockApi([['GET', '/account/telegram', json({ ...IDLE, available: false, bot_username: null })]])
    setup()
    expect(await screen.findByText(/not switched on/)).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Connect Telegram' })).toBeNull()
  })

  it('shows nothing at all if the answer cannot be had', async () => {
    mockApi([
      ['GET', '/account/telegram', apiError(500, 'internal_error', 'Something went wrong.')],
    ])
    setup()
    await vi.waitFor(() => {
      expect(screen.queryByText('Password links by Telegram')).toBeNull()
    })
  })

  it('gives a link that opens the bot with a one-time code', async () => {
    const mock = mockApi([
      ['GET', '/account/telegram', json(IDLE)],
      [
        'POST',
        '/account/telegram/connect',
        json({ url: START, expires_at: '2026-12-03T10:15:00Z' }),
      ],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Connect Telegram' }))
    const link = await screen.findByRole('link', { name: 'the bot in Telegram' })
    expect(link).toHaveAttribute('href', START)
    expect(link).toHaveAttribute('rel', 'noreferrer')
    expect(screen.getByRole('status')).toHaveTextContent('press Start')
    expect(mock.to('POST', '/account/telegram/connect')).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Make a new code' })).toBeVisible()
  })

  it('shows the server’s reason when the bot went off in between', async () => {
    mockApi([
      ['GET', '/account/telegram', json(IDLE)],
      [
        'POST',
        '/account/telegram/connect',
        apiError(
          503,
          'bot_unavailable',
          'The Telegram bot is not running. Ask the person who runs this server.',
        ),
      ],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Connect Telegram' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('not running')
  })

  it('shows a connected account and can disconnect it', async () => {
    const mock = mockApi([
      ['GET', '/account/telegram', json(CONNECTED)],
      ['DELETE', '/account/telegram', json({ ...IDLE })],
    ])
    const { user } = setup()
    expect(await screen.findByText('Connected')).toBeVisible()
    expect(screen.getByText(/@bob_tg/)).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Disconnect Telegram' }))
    expect(await screen.findByRole('button', { name: 'Connect Telegram' })).toBeVisible()
    expect(mock.to('DELETE', '/account/telegram')).toHaveLength(1)
  })

  it('warns a person who blocked the bot', async () => {
    mockApi([['GET', '/account/telegram', json({ ...CONNECTED, blocked: true })]])
    setup()
    expect(await screen.findByText('Bot blocked')).toBeVisible()
    expect(screen.getByRole('alert')).toHaveTextContent('Unblock it in Telegram')
  })
})
