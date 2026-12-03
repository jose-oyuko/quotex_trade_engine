import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { keys } from '../../api/queries'
import type { AccountLink, LinkCreated, People, Person } from '../../api/types'
import { apiError, json, mockApi } from '../../test/utils'
import UsersPage from './UsersPage'

afterEach(() => {
  vi.unstubAllGlobals()
})

function person(overrides: Partial<Person> = {}): Person {
  return {
    id: 2,
    username: 'bob',
    role: 'user',
    active: true,
    created_at: '2026-12-01T10:00:00Z',
    last_seen_at: '2026-12-03T08:30:00Z',
    telegram_username: 'bob_trader',
    telegram_connected: false,
    telegram_blocked: false,
    engine_running: true,
    account_type: 'demo',
    brokers_connected: ['deriv'],
    reset_requested: false,
    ...overrides,
  }
}

const OWNER: Person = person({
  id: 1,
  username: 'joseph',
  role: 'admin',
  telegram_username: null,
  engine_running: false,
  last_seen_at: null,
})

function people(extra: Partial<People> = {}): People {
  return { people: [OWNER, person()], requests: [], ...extra }
}

function invitation(overrides: Partial<AccountLink> = {}): AccountLink {
  return {
    id: 7,
    kind: 'invite',
    note: '@bob_trader',
    created_at: '2026-12-03T09:00:00Z',
    expires_at: '2026-12-06T09:00:00Z',
    state: 'pending',
    created_by: 'joseph',
    user: null,
    used_by: null,
    used_at: null,
    ...overrides,
  }
}

function created(url: string, link: AccountLink, telegramUrl?: string): LinkCreated {
  return { link, url, telegram_url: telegramUrl ?? null }
}

const BOT_OFF = json({ state: 'off', username: null, error: null, token_set: false })
const BOT_ON = json({ state: 'running', username: 'qte_bot', error: null, token_set: true })

/** The backend of this page: the bot is off unless a test says otherwise. */
function mockUsers(routes: Parameters<typeof mockApi>[0]) {
  return mockApi([...routes, ['GET', '/bot', BOT_OFF]])
}

const NOBODY = json({ items: [] })

function setup(role: 'admin' | 'user' = 'admin') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  client.setQueryData(keys.auth, {
    setup_required: false,
    authenticated: true,
    user: { username: 'joseph', role, telegram_username: null },
  })
  render(
    <QueryClientProvider client={client}>
      <UsersPage />
    </QueryClientProvider>,
  )
  return { client, user: userEvent.setup() }
}

describe('the users page', () => {
  it('is only for the admin', () => {
    const mock = mockUsers([])
    setup('user')
    expect(screen.getByRole('alert')).toHaveTextContent('Only the admin')
    expect(mock.calls).toHaveLength(0)
  })

  it('shows each person’s status and nothing of their trading', async () => {
    mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
    ])
    setup()
    const table = await screen.findByRole('table', { name: 'Everybody who has an account' })
    const bob = within(table).getByRole('row', { name: /bob/ })
    expect(within(bob).getByText('Active')).toBeVisible()
    expect(within(bob).getByText('Running')).toBeVisible()
    expect(within(bob).getByText('Demo')).toBeVisible()
    expect(within(bob).getByText('deriv')).toBeVisible()
    expect(within(bob).getByText('Telegram: @bob_trader')).toBeVisible()
    // the admin is listed but has no actions on themselves
    const admin = within(table).getByRole('row', { name: /joseph/ })
    expect(within(admin).getByText('Admin')).toBeVisible()
    expect(within(admin).queryByRole('button')).toBeNull()
    expect(screen.queryByText(/profit|trades|balance/i, { selector: 'td' })).toBeNull()
  })

  it('marks a person who is on REAL money', async () => {
    mockUsers([
      ['GET', '/users', json(people({ people: [OWNER, person({ account_type: 'real' })] }))],
      ['GET', '/links', NOBODY],
    ])
    setup()
    expect(await screen.findByText('REAL')).toBeVisible()
  })

  it('makes an invitation, shows its link once with a ready-made message, and can copy it', async () => {
    const url = 'https://203-0-113-10.sslip.io/invite#a-long-secret'
    const mock = mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
      ['POST', '/invitations', json(created(url, invitation()), 201)],
    ])
    const { user } = setup()
    await user.type(await screen.findByLabelText('Who is it for?'), '  @bob_trader ')
    await user.selectOptions(screen.getByLabelText('How long the link works'), '24')
    await user.click(screen.getByRole('button', { name: 'Make an invitation link' }))

    const dialog = await screen.findByRole('dialog', { name: 'Send this invitation' })
    expect(mock.to('POST', '/invitations')[0]?.body).toEqual({ note: '@bob_trader', hours: 24 })
    expect(within(dialog).getByLabelText('The link')).toHaveValue(url)
    expect(within(dialog).getByText(/only time the link is shown/)).toBeVisible()
    const message = within(dialog).getByLabelText<HTMLTextAreaElement>('A message to paste')
    expect(message.value).toContain(url)
    expect(message.value).toContain('You are invited to Quotex Trade Engine')
    expect(message.value).toContain('works once')

    await user.click(within(dialog).getByRole('button', { name: 'Copy the link' }))
    expect(await within(dialog).findByText('Copied: the link.')).toBeVisible()
    expect(await navigator.clipboard.readText()).toBe(url)
    await user.click(within(dialog).getByRole('button', { name: 'Copy the message' }))
    expect(await navigator.clipboard.readText()).toBe(message.value)

    await user.click(within(dialog).getByRole('button', { name: 'Done' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    // and the link is gone: the page cannot show it again (only a hash is kept)
    expect(screen.queryByDisplayValue(url)).toBeNull()
  })

  it('asks for the default of three days and no note when nothing is chosen', async () => {
    const mock = mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
      ['POST', '/invitations', json(created('http://x/invite#s', invitation()), 201)],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Make an invitation link' }))
    await screen.findByRole('dialog')
    expect(mock.to('POST', '/invitations')[0]?.body).toEqual({ note: null, hours: 72 })
  })

  it('lists invitations with their state and cancels one that is waiting', async () => {
    let waiting = true
    const mock = mockUsers([
      ['GET', '/users', json(people())],
      [
        'GET',
        '/links',
        () =>
          json({
            items: [
              invitation({ state: waiting ? 'pending' : 'cancelled' }),
              invitation({ id: 6, note: '@old', state: 'used', used_by: 'carol' }),
              invitation({ id: 5, note: null, state: 'expired' }),
            ],
          }),
      ],
      [
        'POST',
        '/links/7/cancel',
        () => {
          waiting = false
          return json(invitation({ state: 'cancelled' }))
        },
      ],
    ])
    const { user } = setup()
    const table = await screen.findByRole('table', { name: 'Invitations and what became of them' })
    expect(within(table).getByText('Waiting')).toBeVisible()
    expect(within(table).getByText('Used by carol')).toBeVisible()
    expect(within(table).getByText('Expired')).toBeVisible()
    expect(within(table).getAllByRole('button', { name: /Cancel the invitation/ })).toHaveLength(1)

    await user.click(
      within(table).getByRole('button', { name: 'Cancel the invitation (@bob_trader)' }),
    )
    expect(await within(table).findByText('Cancelled')).toBeVisible()
    expect(mock.to('POST', '/links/7/cancel')).toHaveLength(1)
  })

  it('answers a “Forgot password?” request with a reset link shown once', async () => {
    const url = 'http://127.0.0.1/reset#reset-secret'
    const request = {
      id: 3,
      user_id: 2,
      username: 'bob',
      telegram_username: 'bob_trader',
      telegram_connected: false,
      requested_at: '2026-12-03T08:00:00Z',
    }
    let answered = false
    const mock = mockUsers([
      ['GET', '/users', () => json(people({ requests: answered ? [] : [request] }))],
      ['GET', '/links', NOBODY],
      [
        'POST',
        '/users/2/reset-link',
        () => {
          answered = true
          return json(
            created(
              url,
              invitation({ id: 9, kind: 'reset', user: 'bob', expires_at: '2026-12-03T13:00:00Z' }),
            ),
            201,
          )
        },
      ],
    ])
    const { user } = setup()
    const waiting = await screen.findByRole('region', { name: 'Waiting for a password link' })
    expect(within(waiting).getByText('bob')).toBeVisible()
    expect(within(waiting).getByText(/Telegram: @bob_trader/)).toBeVisible()
    await user.click(within(waiting).getByRole('button', { name: 'Make a reset link for bob' }))

    const dialog = await screen.findByRole('dialog', { name: 'A new password for bob' })
    expect(within(dialog).getByLabelText('The link')).toHaveValue(url)
    expect(
      within(dialog).getByLabelText<HTMLTextAreaElement>('A message to paste').value,
    ).toContain('choose a new password')
    expect(mock.to('POST', '/users/2/reset-link')[0]?.body).toEqual({ hours: 1 })
    await user.click(within(dialog).getByRole('button', { name: 'Done' }))
    // answering settles the request: it is no longer waiting
    await vi.waitFor(() => {
      expect(screen.queryByRole('region', { name: 'Waiting for a password link' })).toBeNull()
    })
  })

  it('dismisses a request without sending anything', async () => {
    const mock = mockUsers([
      [
        'GET',
        '/users',
        json(
          people({
            requests: [
              {
                id: 3,
                user_id: 2,
                username: 'bob',
                telegram_username: null,
                telegram_connected: false,
                requested_at: '2026-12-03T08:00:00Z',
              },
            ],
          }),
        ),
      ],
      ['GET', '/links', NOBODY],
      ['POST', '/users/requests/3/dismiss', new Response(null, { status: 204 })],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Dismiss the request of bob' }))
    await vi.waitFor(() => {
      expect(mock.to('POST', '/users/requests/3/dismiss')).toHaveLength(1)
    })
    expect(mock.to('POST', '/users/2/reset-link')).toHaveLength(0)
  })

  it('makes a reset link for a person from their row', async () => {
    const mock = mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
      [
        'POST',
        '/users/2/reset-link',
        json(created('http://x/reset#r', invitation({ id: 10, kind: 'reset', user: 'bob' })), 201),
      ],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Make a reset link for bob' }))
    expect(await screen.findByRole('dialog', { name: 'A new password for bob' })).toBeVisible()
    expect(mock.to('POST', '/users/2/reset-link')).toHaveLength(1)
  })

  it('asks before deactivating, says what it does, then does it', async () => {
    let active = true
    const mock = mockUsers([
      ['GET', '/users', () => json(people({ people: [OWNER, person({ active })] }))],
      ['GET', '/links', NOBODY],
      [
        'POST',
        '/users/2/deactivate',
        () => {
          active = false
          return json(person({ active: false, engine_running: false }))
        },
      ],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Deactivate bob' }))
    const dialog = screen.getByRole('dialog', { name: 'Deactivate bob?' })
    expect(within(dialog).getByText(/signed out at once everywhere/)).toBeVisible()
    expect(within(dialog).getByText(/engine is stopped/)).toBeVisible()
    expect(mock.to('POST', '/users/2/deactivate')).toHaveLength(0) // not yet
    await user.click(within(dialog).getByRole('button', { name: 'Deactivate' }))
    expect(await screen.findByText('Deactivated')).toBeVisible()
    expect(screen.queryByRole('dialog')).toBeNull()
    // a deactivated person can be brought back
    expect(screen.getByRole('button', { name: 'Reactivate bob' })).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Deactivate bob' })).toBeNull()
  })

  it('leaves a person alone if the admin cancels the question', async () => {
    const mock = mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Deactivate bob' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(mock.to('POST', '/users/2/deactivate')).toHaveLength(0)
  })

  it('reactivates a person, and signs one out everywhere', async () => {
    const mock = mockUsers([
      ['GET', '/users', json(people({ people: [OWNER, person({ active: false })] }))],
      ['GET', '/links', NOBODY],
      ['POST', '/users/2/reactivate', json(person())],
      ['POST', '/users/2/sign-out', json(person())],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Reactivate bob' }))
    await vi.waitFor(() => {
      expect(mock.to('POST', '/users/2/reactivate')).toHaveLength(1)
    })
    await user.click(screen.getByRole('button', { name: 'Sign bob out everywhere' }))
    await vi.waitFor(() => {
      expect(mock.to('POST', '/users/2/sign-out')).toHaveLength(1)
    })
  })

  it('shows the server’s reason when something is refused', async () => {
    mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
      [
        'POST',
        '/users/2/reset-link',
        apiError(404, 'person_not_found', 'There is no such person.'),
      ],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Make a reset link for bob' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('There is no such person.')
  })

  it('says who is waiting for a password on their row too', async () => {
    mockUsers([
      ['GET', '/users', json(people({ people: [OWNER, person({ reset_requested: true })] }))],
      ['GET', '/links', NOBODY],
    ])
    setup()
    expect(await screen.findByText('Forgot password')).toBeVisible()
  })
})

describe('the users page with the Telegram bot (Phase 37)', () => {
  const tg = 'https://t.me/qte_bot?start=a-long-secret'
  const web = 'https://203-0-113-10.sslip.io/invite#a-long-secret'

  it('shows the invitation twice when the bot works: the web link and the one that opens the bot', async () => {
    mockApi([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
      ['GET', '/bot', BOT_ON],
      ['POST', '/invitations', json(created(web, invitation(), tg), 201)],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Make an invitation link' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByLabelText('The link')).toHaveValue(web)
    expect(
      within(dialog).getByLabelText('The same invitation, opening the Telegram bot'),
    ).toHaveValue(tg)
    expect(within(dialog).getByRole('status')).toHaveTextContent('first one that is used')
    const message = within(dialog).getByLabelText<HTMLTextAreaElement>('A message to paste').value
    expect(message).toContain(web)
    expect(message).toContain(tg)
    expect(within(dialog).getByRole('button', { name: 'Copy the Telegram link' })).toBeVisible()
  })

  it('shows only the web link when the bot is off', async () => {
    mockUsers([
      ['GET', '/users', json(people())],
      ['GET', '/links', NOBODY],
      ['POST', '/invitations', json(created(web, invitation()), 201)],
    ])
    const { user } = setup()
    await user.click(await screen.findByRole('button', { name: 'Make an invitation link' }))
    const dialog = await screen.findByRole('dialog')
    expect(
      within(dialog).queryByLabelText('The same invitation, opening the Telegram bot'),
    ).toBeNull()
    expect(within(dialog).queryByRole('button', { name: 'Copy the Telegram link' })).toBeNull()
  })

  it('offers "Send by Telegram" only for a connected person while the bot works', async () => {
    const connected = person({ telegram_connected: true })
    mockApi([
      [
        'GET',
        '/users',
        json(
          people({
            people: [
              OWNER,
              connected,
              person({ id: 3, username: 'carol', telegram_username: null }),
            ],
          }),
        ),
      ],
      ['GET', '/links', NOBODY],
      ['GET', '/bot', BOT_ON],
    ])
    setup()
    expect(
      await screen.findByRole('button', { name: 'Send bob a reset link by Telegram' }),
    ).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Send carol a reset link by Telegram' })).toBeNull()
    const bob = screen.getByRole('row', { name: /bob/ })
    expect(within(bob).getByText('Bot connected')).toBeVisible()
  })

  it('does not offer it when the bot is off, even for a connected person', async () => {
    mockUsers([
      ['GET', '/users', json(people({ people: [OWNER, person({ telegram_connected: true })] }))],
      ['GET', '/links', NOBODY],
    ])
    setup()
    await screen.findByRole('button', { name: 'Make a reset link for bob' })
    expect(screen.queryByRole('button', { name: /by Telegram/ })).toBeNull()
  })

  it('sends the link by Telegram and says so, without showing any link', async () => {
    const mock = mockApi([
      ['GET', '/users', json(people({ people: [OWNER, person({ telegram_connected: true })] }))],
      ['GET', '/links', NOBODY],
      ['GET', '/bot', BOT_ON],
      [
        'POST',
        '/users/2/reset-link/send',
        json({ outcome: 'sent', message: 'The link was sent to their Telegram.' }),
      ],
    ])
    const { user } = setup()
    await user.click(
      await screen.findByRole('button', { name: 'Send bob a reset link by Telegram' }),
    )
    expect(await screen.findByRole('status')).toHaveTextContent(
      'bob: The link was sent to their Telegram.',
    )
    expect(screen.queryByRole('dialog')).toBeNull() // the admin is never shown the link
    expect(mock.to('POST', '/users/2/reset-link/send')[0]?.body).toEqual({ hours: 1 })
  })

  it('tells the admin to copy a link when Telegram refused', async () => {
    mockApi([
      ['GET', '/users', json(people({ people: [OWNER, person({ telegram_connected: true })] }))],
      ['GET', '/links', NOBODY],
      ['GET', '/bot', BOT_ON],
      [
        'POST',
        '/users/2/reset-link/send',
        json({
          outcome: 'blocked',
          message: 'Telegram refused it: they blocked the bot. Copy a link and send it yourself.',
        }),
      ],
    ])
    const { user } = setup()
    await user.click(
      await screen.findByRole('button', { name: 'Send bob a reset link by Telegram' }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent('Copy a link and send it yourself')
  })

  it('shows who blocked the bot, and offers "Send by Telegram" on a waiting request', async () => {
    mockApi([
      [
        'GET',
        '/users',
        json(
          people({
            people: [OWNER, person({ telegram_connected: true, telegram_blocked: true })],
            requests: [
              {
                id: 3,
                user_id: 2,
                username: 'bob',
                telegram_username: 'bob_trader',
                telegram_connected: true,
                requested_at: '2026-12-03T08:00:00Z',
              },
            ],
          }),
        ),
      ],
      ['GET', '/links', NOBODY],
      ['GET', '/bot', BOT_ON],
    ])
    setup()
    const waiting = await screen.findByRole('region', { name: 'Waiting for a password link' })
    expect(
      within(waiting).getByRole('button', { name: 'Send bob a reset link by Telegram' }),
    ).toBeVisible()
    expect(
      within(screen.getByRole('row', { name: /bob/ })).getByText('Blocked the bot'),
    ).toBeVisible()
  })
})
