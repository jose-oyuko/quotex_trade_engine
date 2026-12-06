import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { keys } from '../../api/queries'
import type { Bot } from '../../api/types'
import { apiError, json, mockApi } from '../../test/utils'
import { BotPanel } from './BotPanel'

afterEach(() => {
  vi.unstubAllGlobals()
})

const TOKEN = '123456789:AAH-the_secret_token_of_the_test_bot_x'
const OFF: Bot = { state: 'off', username: null, error: null, token_set: false }
const ON: Bot = { state: 'running', username: 'qte_bot', error: null, token_set: true }

function setup(bot: Bot) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  client.setQueryData(keys.bot, bot)
  render(
    <QueryClientProvider client={client}>
      <BotPanel bot={bot} />
    </QueryClientProvider>,
  )
  return { client, user: userEvent.setup() }
}

describe('the Telegram bot panel', () => {
  it('says the bot is off and explains what it is for', () => {
    mockApi([])
    setup(OFF)
    expect(screen.getByText('Off')).toBeVisible()
    expect(screen.getByText(/@BotFather/)).toBeVisible()
    expect(screen.getByText(/Never trades or balances/)).toBeVisible()
    expect(screen.queryByRole('button', { name: /forget the token/ })).toBeNull()
  })

  it('says the token is missing, focuses it and sends nothing', async () => {
    const mock = mockApi([])
    const { user } = setup(OFF)
    await user.click(screen.getByRole('button', { name: 'Save the token and start the bot' }))
    expect(screen.getByText('Paste the bot token from @BotFather.')).toBeVisible()
    expect(screen.getByLabelText('Bot token')).toHaveFocus()
    expect(mock.to('PUT', '/bot/token')).toHaveLength(0)
  })

  it('stores the token, clears the field and shows the running bot', async () => {
    const mock = mockApi([
      ['PUT', '/bot/token', json(ON)],
      ['GET', '/account/telegram', json({})],
    ])
    const { client, user } = setup(OFF)
    await user.type(screen.getByLabelText('Bot token'), `  ${TOKEN} `)
    await user.click(screen.getByRole('button', { name: 'Save the token and start the bot' }))
    await vi.waitFor(() => {
      expect(client.getQueryData(keys.bot)).toEqual(ON)
    })
    expect(mock.to('PUT', '/bot/token')[0]?.body).toEqual({ token: TOKEN })
    expect(screen.getByLabelText('Bot token')).toHaveValue('') // not left on the screen
  })

  it('shows Telegram’s refusal and keeps what was typed so a typo can be fixed', async () => {
    mockApi([
      [
        'PUT',
        '/bot/token',
        apiError(422, 'bot_token_refused', 'Telegram does not accept this bot token.'),
      ],
    ])
    const { user } = setup(OFF)
    await user.type(screen.getByLabelText('Bot token'), TOKEN)
    await user.click(screen.getByRole('button', { name: 'Save the token and start the bot' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Telegram does not accept')
    expect(screen.getByLabelText('Bot token')).toHaveValue(TOKEN)
  })

  it('shows a running bot by name, and a problem in words', () => {
    mockApi([])
    setup({
      ...ON,
      state: 'error',
      error: 'Telegram no longer accepts the bot token. Type a new one.',
    })
    expect(screen.getByText('Problem')).toBeVisible()
    expect(screen.getByText('@qte_bot')).toBeVisible()
    expect(screen.getByRole('alert')).toHaveTextContent('no longer accepts')
  })

  it('turns the bot off and forgets the token', async () => {
    const mock = mockApi([
      ['DELETE', '/bot/token', json(OFF)],
      ['GET', '/account/telegram', json({})],
    ])
    const { client, user } = setup(ON)
    expect(screen.getByLabelText('Bot token')).toHaveAttribute(
      'placeholder',
      expect.stringContaining('stored'),
    )
    await user.click(screen.getByRole('button', { name: 'Turn the bot off and forget the token' }))
    await vi.waitFor(() => {
      expect(client.getQueryData(keys.bot)).toEqual(OFF)
    })
    expect(mock.to('DELETE', '/bot/token')).toHaveLength(1)
  })

  it('never puts the stored token anywhere on the page', () => {
    mockApi([])
    setup(ON)
    expect(document.body.textContent).not.toContain(TOKEN)
    expect(screen.getByLabelText('Bot token')).toHaveAttribute('type', 'password')
  })
})
