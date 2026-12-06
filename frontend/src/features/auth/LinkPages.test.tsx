import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { keys } from '../../api/queries'
import { apiError, json, mockApi } from '../../test/utils'
import { AuthGate } from './AuthGate'
import { InvitePage } from './InvitePage'
import { ResetPage } from './ResetPage'

const SECRET = 'the-secret-code-from-the-link'
const BOB = { username: 'bob', role: 'user', telegram_username: null }
const INVALID = apiError(404, 'link_invalid', 'This link is not valid (any more).')

function openLink(path: '/invite' | '/reset', secret: string | null = SECRET) {
  window.history.replaceState(null, '', secret === null ? path : `${path}#${secret}`)
}

beforeEach(() => {
  window.history.replaceState(null, '', '/')
})
afterEach(() => {
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

function mount(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
  return { client, user: userEvent.setup() }
}

const PREVIEW = json({
  kind: 'invite',
  expires_at: '2026-12-06T12:00:00Z',
  invited_by: 'joseph',
  username: null,
})

describe('the invitation page', () => {
  it('asks for the whole link when the address has no secret', () => {
    openLink('/invite', null)
    mockApi([])
    mount(<InvitePage onDone={vi.fn()} />)
    expect(screen.getByRole('alert')).toHaveTextContent('whole link')
  })

  it('checks the link, says who invited you, and makes the account', async () => {
    openLink('/invite')
    const done = vi.fn()
    const mock = mockApi([
      ['POST', '/auth/invitation/check', PREVIEW],
      ['POST', '/auth/invitation/accept', json(BOB, 201)],
    ])
    const { client, user } = mount(<InvitePage onDone={done} />)
    expect(await screen.findByText('joseph')).toBeVisible()
    expect(screen.getByRole('heading', { name: 'You are invited' })).toBeVisible()

    await user.type(screen.getByLabelText('Username'), ' bob ')
    await user.type(screen.getByLabelText('Password'), 'my own words')
    await user.type(screen.getByLabelText('Repeat the password'), 'my own words')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))

    await vi.waitFor(() => {
      expect(done).toHaveBeenCalledOnce()
    })
    expect(mock.to('POST', '/auth/invitation/accept')[0]?.body).toEqual({
      secret: SECRET,
      username: 'bob',
      password: 'my own words',
    })
    // logged in at once
    expect(client.getQueryData(keys.auth)).toMatchObject({ authenticated: true, user: BOB })
  })

  it('keeps the secret out of every address and out of the address bar', async () => {
    openLink('/invite')
    const mock = mockApi([['POST', '/auth/invitation/check', PREVIEW]])
    mount(<InvitePage onDone={vi.fn()} />)
    await screen.findByText('joseph')
    expect(mock.calls.every((call) => !call.path.includes(SECRET))).toBe(true) // sent in the body
    expect(window.location.hash).toBe('') // not left in the browser's history
  })

  it('accepts a short password: whatever the person chooses is fine', async () => {
    openLink('/invite')
    const mock = mockApi([
      ['POST', '/auth/invitation/check', PREVIEW],
      ['POST', '/auth/invitation/accept', json(BOB, 201)],
    ])
    const { user } = mount(<InvitePage onDone={vi.fn()} />)
    await screen.findByText('joseph')
    await user.type(screen.getByLabelText('Username'), 'bob')
    await user.type(screen.getByLabelText('Password'), 'a')
    await user.type(screen.getByLabelText('Repeat the password'), 'a')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))
    await vi.waitFor(() => {
      expect(mock.to('POST', '/auth/invitation/accept')).toHaveLength(1)
    })
  })

  it('says what is missing, focuses the first field and shows a mismatch on the repeat', async () => {
    openLink('/invite')
    const mock = mockApi([['POST', '/auth/invitation/check', PREVIEW]])
    const { user } = mount(<InvitePage onDone={vi.fn()} />)
    await screen.findByText('joseph')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))
    expect(screen.getByText('Choose a username.')).toBeVisible()
    expect(screen.getByText(/Choose a password/)).toBeVisible()
    expect(screen.getByLabelText('Username')).toHaveFocus()
    await user.type(screen.getByLabelText('Username'), 'bob')
    await user.type(screen.getByLabelText('Password'), 'one')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))
    const repeat = screen.getByLabelText('Repeat the password')
    expect(repeat).toHaveAccessibleDescription('Type the password again to be sure.')
    expect(repeat).toHaveFocus()
    expect(mock.to('POST', '/auth/invitation/accept')).toHaveLength(0)
  })

  it('does not send two passwords that differ, or one of only spaces', async () => {
    openLink('/invite')
    const mock = mockApi([['POST', '/auth/invitation/check', PREVIEW]])
    const { user } = mount(<InvitePage onDone={vi.fn()} />)
    await screen.findByText('joseph')
    await user.type(screen.getByLabelText('Username'), 'bob')
    await user.type(screen.getByLabelText('Password'), 'one')
    await user.type(screen.getByLabelText('Repeat the password'), 'two')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('not the same')
    await user.clear(screen.getByLabelText('Password'))
    await user.clear(screen.getByLabelText('Repeat the password'))
    await user.type(screen.getByLabelText('Password'), '  ')
    await user.type(screen.getByLabelText('Repeat the password'), '  ')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('only spaces')
    expect(mock.to('POST', '/auth/invitation/accept')).toHaveLength(0)
  })

  it('shows the server’s answer when the username is taken, and lets them choose another', async () => {
    openLink('/invite')
    const mock = mockApi([
      ['POST', '/auth/invitation/check', PREVIEW],
      [
        'POST',
        '/auth/invitation/accept',
        apiError(409, 'username_taken', 'Somebody already has that username. Choose another.'),
      ],
    ])
    const { user } = mount(<InvitePage onDone={vi.fn()} />)
    await screen.findByText('joseph')
    await user.type(screen.getByLabelText('Username'), 'owner')
    await user.type(screen.getByLabelText('Password'), 'x')
    await user.type(screen.getByLabelText('Repeat the password'), 'x')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Somebody already has that username')
    expect(screen.getByLabelText('Username')).toHaveValue('owner') // the form is still there
    expect(mock.to('POST', '/auth/invitation/accept')).toHaveLength(1)
  })

  it('says a link is not valid, in the same words whatever was wrong, and shows no form', async () => {
    openLink('/invite')
    mockApi([['POST', '/auth/invitation/check', INVALID]])
    mount(<InvitePage onDone={vi.fn()} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('not valid')
    expect(screen.queryByLabelText('Username')).toBeNull()
    expect(screen.getByText(/new link/)).toBeVisible()
  })
})

describe('the password reset page', () => {
  const RESET_PREVIEW = json({
    kind: 'reset',
    expires_at: '2026-12-03T13:00:00Z',
    invited_by: 'joseph',
    username: 'bob',
  })

  it('says whose password it sets and logs them in with the new one', async () => {
    openLink('/reset')
    const done = vi.fn()
    const mock = mockApi([
      ['POST', '/auth/reset/check', RESET_PREVIEW],
      ['POST', '/auth/reset/use', json(BOB)],
    ])
    const { client, user } = mount(<ResetPage onDone={done} />)
    expect(await screen.findByText('bob')).toBeVisible()
    await user.type(screen.getByLabelText('New password'), 'n3w')
    await user.type(screen.getByLabelText('Repeat the new password'), 'n3w')
    await user.click(screen.getByRole('button', { name: 'Set the password and log in' }))
    await vi.waitFor(() => {
      expect(done).toHaveBeenCalledOnce()
    })
    expect(mock.to('POST', '/auth/reset/use')[0]?.body).toEqual({ secret: SECRET, password: 'n3w' })
    expect(client.getQueryData(keys.auth)).toMatchObject({ authenticated: true })
    expect(mock.calls.every((call) => !call.path.includes(SECRET))).toBe(true)
  })

  it('says what is missing on the reset page and focuses it', async () => {
    openLink('/reset')
    const mock = mockApi([['POST', '/auth/reset/check', RESET_PREVIEW]])
    const { user } = mount(<ResetPage onDone={vi.fn()} />)
    await screen.findByText('bob')
    await user.click(screen.getByRole('button', { name: 'Set the password and log in' }))
    expect(screen.getByLabelText('New password')).toHaveFocus()
    expect(screen.getByLabelText('New password')).toHaveAttribute('aria-invalid', 'true')
    expect(mock.to('POST', '/auth/reset/use')).toHaveLength(0)
  })

  it('refuses two passwords that differ without asking the server', async () => {
    openLink('/reset')
    const mock = mockApi([['POST', '/auth/reset/check', RESET_PREVIEW]])
    const { user } = mount(<ResetPage onDone={vi.fn()} />)
    await screen.findByText('bob')
    await user.type(screen.getByLabelText('New password'), 'a')
    await user.type(screen.getByLabelText('Repeat the new password'), 'b')
    await user.click(screen.getByRole('button', { name: 'Set the password and log in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('not the same')
    expect(mock.to('POST', '/auth/reset/use')).toHaveLength(0)
  })

  it('says a used or expired link is not valid', async () => {
    openLink('/reset')
    mockApi([['POST', '/auth/reset/check', INVALID]])
    mount(<ResetPage onDone={vi.fn()} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('not valid')
    expect(screen.getByText(/new link/)).toBeVisible()
    expect(screen.queryByLabelText('New password')).toBeNull()
  })
})

describe('the pages that open without a login', () => {
  function gate() {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    render(
      <QueryClientProvider client={client}>
        <AuthGate>
          <p>the dashboard</p>
        </AuthGate>
      </QueryClientProvider>,
    )
  }

  it('shows the invitation to somebody who is not logged in, not the login page', async () => {
    openLink('/invite')
    mockApi([
      ['GET', '/auth/state', json({ setup_required: false, authenticated: false, user: null })],
      ['POST', '/auth/invitation/check', PREVIEW],
    ])
    gate()
    expect(await screen.findByRole('heading', { name: 'You are invited' })).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Log in' })).toBeNull()
  })

  it('shows the reset page the same way', async () => {
    openLink('/reset')
    mockApi([
      ['GET', '/auth/state', json({ setup_required: false, authenticated: false, user: null })],
      [
        'POST',
        '/auth/reset/check',
        json({
          kind: 'reset',
          expires_at: '2026-12-03T13:00:00Z',
          invited_by: 'joseph',
          username: 'bob',
        }),
      ],
    ])
    gate()
    expect(await screen.findByRole('heading', { name: 'Choose a new password' })).toBeVisible()
  })

  it('shows the login page at every other address', async () => {
    mockApi([
      ['GET', '/auth/state', json({ setup_required: false, authenticated: false, user: null })],
    ])
    gate()
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeVisible()
  })
})
