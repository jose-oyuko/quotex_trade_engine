import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { keys, useBot, useInvitations, usePeople } from '../../api/queries'
import type {
  AccountLink,
  LinkCreated,
  Person,
  ResetRequest,
  SendResetAnswer,
} from '../../api/types'
import { Badge } from '../../components/Badge'
import { Button } from '../../components/Button'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { DataState } from '../../components/DataState'
import { errorMessage } from '../../lib/errors'
import { formatDateTime } from '../../lib/format'
import { useIsAdmin } from '../auth/useAuthUser'
import { LinkModal } from './LinkModal'
import { invitationMessage, resetMessage } from './messages'

const LIFETIMES = [
  { hours: 1, label: '1 hour' },
  { hours: 24, label: '1 day' },
  { hours: 72, label: '3 days' },
  { hours: 168, label: '7 days' },
  { hours: 720, label: '30 days' },
] as const

type Shown = { kind: 'invite' | 'reset'; title: string; created: LinkCreated; message: string }

function InviteForm({ onMade }: { onMade: (shown: Shown) => void }) {
  const client = useQueryClient()
  const [note, setNote] = useState('')
  const [hours, setHours] = useState(72)
  const make = useMutation({
    mutationFn: () => api.people.invite({ note: note.trim() === '' ? null : note.trim(), hours }),
    onSuccess: async (created) => {
      setNote('')
      await client.invalidateQueries({ queryKey: keys.people })
      onMade({
        kind: 'invite',
        title: 'Send this invitation',
        created,
        message: invitationMessage(
          created.url,
          created.link.expires_at,
          created.telegram_url ?? null,
        ),
      })
    },
  })
  const submit = (event: FormEvent) => {
    event.preventDefault()
    make.mutate()
  }
  return (
    <form onSubmit={submit} className="inline-form" aria-labelledby="invite-heading">
      <h2 id="invite-heading">Invite someone</h2>
      <p className="lead">
        Make a link and send it yourself. The person opens it, chooses a username and a password,
        and has an account of their own with their own brokers, groups and engine. With the Telegram
        bot on (Settings) you also get a link that opens the bot, which then sends them the sign-up
        link and, later, password links by itself.
      </p>
      <div className="field">
        <label htmlFor="invite-note">Who is it for?</label>
        <input
          id="invite-note"
          value={note}
          maxLength={200}
          onChange={(event) => {
            setNote(event.target.value)
          }}
        />
        <small className="help">Only you see this: their Telegram name, for example.</small>
      </div>
      <div className="field">
        <label htmlFor="invite-hours">How long the link works</label>
        <select
          id="invite-hours"
          value={hours}
          onChange={(event) => {
            setHours(Number(event.target.value))
          }}
        >
          {LIFETIMES.map((option) => (
            <option key={option.hours} value={option.hours}>
              {option.label}
            </option>
          ))}
        </select>
      </div>
      {make.isError && (
        <p role="alert" className="form-error">
          {errorMessage(make.error)}
        </p>
      )}
      <div className="form-actions">
        <Button type="submit" variant="primary" disabled={make.isPending}>
          {make.isPending ? 'Making…' : 'Make an invitation link'}
        </Button>
      </div>
    </form>
  )
}

function Requests({
  requests,
  canSend,
  onMakeLink,
  onSend,
}: {
  requests: ResetRequest[]
  canSend: boolean
  onMakeLink: (id: number, username: string) => void
  onSend: (id: number, username: string) => void
}) {
  const client = useQueryClient()
  const dismiss = useMutation({
    mutationFn: (id: number) => api.people.dismissRequest(id),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.people }),
  })
  if (requests.length === 0) return null
  return (
    <section aria-labelledby="requests-heading" className="notice">
      <h2 id="requests-heading">Waiting for a password link</h2>
      <p>These people used “Forgot password?”. Make them a link and send it.</p>
      <ul>
        {requests.map((request) => (
          <li key={request.id}>
            <strong>{request.username}</strong>
            {request.telegram_username !== null && <> (Telegram: @{request.telegram_username})</>} —
            asked {formatDateTime(request.requested_at)}{' '}
            <Button
              variant="primary"
              onClick={() => {
                onMakeLink(request.user_id, request.username)
              }}
              aria-label={`Make a reset link for ${request.username}`}
            >
              Make a reset link
            </Button>{' '}
            {canSend && request.telegram_connected && (
              <>
                <Button
                  onClick={() => {
                    onSend(request.user_id, request.username)
                  }}
                  aria-label={`Send ${request.username} a reset link by Telegram`}
                >
                  Send by Telegram
                </Button>{' '}
              </>
            )}
            <Button
              onClick={() => {
                dismiss.mutate(request.id)
              }}
              disabled={dismiss.isPending}
              aria-label={`Dismiss the request of ${request.username}`}
            >
              Dismiss
            </Button>
          </li>
        ))}
      </ul>
      {dismiss.isError && (
        <p role="alert" className="form-error">
          {errorMessage(dismiss.error)}
        </p>
      )}
    </section>
  )
}

function PersonRow({
  person,
  canSend,
  onResetLink,
  onSend,
  onDeactivate,
}: {
  person: Person
  canSend: boolean
  onResetLink: (person: Person) => void
  onSend: (person: Person) => void
  onDeactivate: (person: Person) => void
}) {
  const client = useQueryClient()
  const change = useMutation({
    mutationFn: (action: 'reactivate' | 'sign-out') =>
      action === 'reactivate' ? api.people.reactivate(person.id) : api.people.signOut(person.id),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.people }),
  })
  const admin = person.role === 'admin'
  return (
    <>
      <tr>
        <td>
          <strong>{person.username}</strong>
          {admin && <Badge tone="info">Admin</Badge>}
          {person.telegram_username !== null && (
            <>
              <br />
              <small>Telegram: @{person.telegram_username}</small>
            </>
          )}
          {person.telegram_connected && (
            <>
              <br />
              <Badge tone={person.telegram_blocked ? 'warn' : 'good'}>
                {person.telegram_blocked ? 'Blocked the bot' : 'Bot connected'}
              </Badge>
            </>
          )}
        </td>
        <td>
          <Badge tone={person.active ? 'good' : 'bad'}>
            {person.active ? 'Active' : 'Deactivated'}
          </Badge>
          {person.reset_requested && <Badge tone="warn">Forgot password</Badge>}
        </td>
        <td>{person.last_seen_at === null ? 'never' : formatDateTime(person.last_seen_at)}</td>
        <td>
          <Badge tone={person.engine_running ? 'good' : 'muted'}>
            {person.engine_running ? 'Running' : 'Stopped'}
          </Badge>
        </td>
        <td>
          {person.engine_running ? (
            <Badge tone={person.account_type === 'real' ? 'bad' : 'info'}>
              {person.account_type === 'real' ? 'REAL' : 'Demo'}
            </Badge>
          ) : (
            '—'
          )}
        </td>
        <td>{person.brokers_connected.length > 0 ? person.brokers_connected.join(', ') : '—'}</td>
        <td className="actions">
          {!admin && (
            <>
              <Button
                onClick={() => {
                  onResetLink(person)
                }}
                aria-label={`Make a reset link for ${person.username}`}
              >
                Reset link
              </Button>
              {canSend && person.telegram_connected && (
                <Button
                  onClick={() => {
                    onSend(person)
                  }}
                  aria-label={`Send ${person.username} a reset link by Telegram`}
                >
                  Send by Telegram
                </Button>
              )}
              <Button
                onClick={() => {
                  change.mutate('sign-out')
                }}
                disabled={change.isPending}
                aria-label={`Sign ${person.username} out everywhere`}
              >
                Sign out
              </Button>
              {person.active ? (
                <Button
                  variant="danger"
                  onClick={() => {
                    onDeactivate(person)
                  }}
                  aria-label={`Deactivate ${person.username}`}
                >
                  Deactivate…
                </Button>
              ) : (
                <Button
                  variant="primary"
                  onClick={() => {
                    change.mutate('reactivate')
                  }}
                  disabled={change.isPending}
                  aria-label={`Reactivate ${person.username}`}
                >
                  Reactivate
                </Button>
              )}
            </>
          )}
        </td>
      </tr>
      {change.isError && (
        <tr>
          <td colSpan={7}>
            <p role="alert" className="form-error">
              {person.username}: {errorMessage(change.error)}
            </p>
          </td>
        </tr>
      )}
    </>
  )
}

function InvitationRow({ link }: { link: AccountLink }) {
  const client = useQueryClient()
  const cancel = useMutation({
    mutationFn: () => api.people.cancelLink(link.id),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.people }),
  })
  const label = link.note ?? 'no note'
  const tone = { pending: 'info', used: 'good', expired: 'muted', cancelled: 'muted' } as const
  const text = {
    pending: 'Waiting',
    used: link.used_by === null ? 'Used' : `Used by ${link.used_by}`,
    expired: 'Expired',
    cancelled: 'Cancelled',
  } as const
  return (
    <tr>
      <td>{link.note ?? <em>no note</em>}</td>
      <td>{formatDateTime(link.created_at)}</td>
      <td>{formatDateTime(link.expires_at)}</td>
      <td>
        <Badge tone={tone[link.state]}>{text[link.state]}</Badge>
      </td>
      <td className="actions">
        {link.state === 'pending' && (
          <Button
            onClick={() => {
              cancel.mutate()
            }}
            disabled={cancel.isPending}
            aria-label={`Cancel the invitation (${label})`}
          >
            Cancel
          </Button>
        )}
        {cancel.isError && (
          <span role="alert" className="form-error">
            {errorMessage(cancel.error)}
          </span>
        )}
      </td>
    </tr>
  )
}

export default function UsersPage() {
  const admin = useIsAdmin()
  const people = usePeople(admin)
  const invitations = useInvitations(admin)
  const bot = useBot(admin)
  const canSend = bot.data?.state === 'running'
  const client = useQueryClient()
  const [sent, setSent] = useState<{ username: string; answer: SendResetAnswer } | null>(null)
  const [shown, setShown] = useState<Shown | null>(null)
  const [deactivating, setDeactivating] = useState<Person | null>(null)
  const makeReset = useMutation({
    mutationFn: ({ id }: { id: number; username: string }) => api.people.resetLink(id, 1),
    onSuccess: async (created, { username }) => {
      await client.invalidateQueries({ queryKey: keys.people })
      setShown({
        kind: 'reset',
        title: `A new password for ${username}`,
        created,
        message: resetMessage(created.url, created.link.expires_at),
      })
    },
  })
  const sendReset = useMutation({
    mutationFn: ({ id }: { id: number; username: string }) => api.people.sendResetLink(id, 1),
    onSuccess: async (answer, { username }) => {
      setSent({ username, answer })
      await client.invalidateQueries({ queryKey: keys.people })
    },
  })
  const deactivate = useMutation({
    mutationFn: (person: Person) => api.people.deactivate(person.id),
    onSuccess: async () => {
      setDeactivating(null)
      await client.invalidateQueries({ queryKey: keys.people })
    },
  })

  if (!admin) {
    return (
      <section aria-labelledby="users-heading">
        <h1 id="users-heading">Users</h1>
        <p role="alert" className="form-error">
          Only the admin manages people.
        </p>
      </section>
    )
  }

  return (
    <section aria-labelledby="users-heading">
      <h1 id="users-heading">Users</h1>
      <p className="lead">
        Each person trades on their own accounts and decides alone between demo and real money. You
        see only whether an account is active and whether their engine runs: never their trades,
        balances or logins.
      </p>

      <InviteForm onMade={setShown} />

      <DataState query={people}>
        {(data) => (
          <>
            <Requests
              requests={data.requests}
              canSend={canSend}
              onMakeLink={(id, username) => {
                makeReset.mutate({ id, username })
              }}
              onSend={(id, username) => {
                sendReset.mutate({ id, username })
              }}
            />
            {makeReset.isError && (
              <p role="alert" className="form-error">
                {errorMessage(makeReset.error)}
              </p>
            )}
            {sendReset.isError && (
              <p role="alert" className="form-error">
                {errorMessage(sendReset.error)}
              </p>
            )}
            {sent !== null && (
              <p
                role={sent.answer.outcome === 'sent' ? 'status' : 'alert'}
                className={sent.answer.outcome === 'sent' ? undefined : 'form-error'}
              >
                {sent.username}: {sent.answer.message}
              </p>
            )}
            <h2>People</h2>
            <div className="table-wrap">
              <table>
                <caption className="sr-only">Everybody who has an account</caption>
                <thead>
                  <tr>
                    <th scope="col">Person</th>
                    <th scope="col">Account</th>
                    <th scope="col">Last seen</th>
                    <th scope="col">Engine</th>
                    <th scope="col">Money</th>
                    <th scope="col">Brokers connected</th>
                    <th scope="col">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {data.people.map((person) => (
                    <PersonRow
                      key={person.id}
                      person={person}
                      canSend={canSend}
                      onResetLink={(p) => {
                        makeReset.mutate({ id: p.id, username: p.username })
                      }}
                      onSend={(p) => {
                        sendReset.mutate({ id: p.id, username: p.username })
                      }}
                      onDeactivate={setDeactivating}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </DataState>

      <h2>Invitations</h2>
      <DataState
        query={invitations}
        isEmpty={(data) => data.items.length === 0}
        empty="No invitations yet."
      >
        {(data) => (
          <div className="table-wrap">
            <table>
              <caption className="sr-only">Invitations and what became of them</caption>
              <thead>
                <tr>
                  <th scope="col">For</th>
                  <th scope="col">Made</th>
                  <th scope="col">Expires</th>
                  <th scope="col">State</th>
                  <th scope="col">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((link) => (
                  <InvitationRow key={link.id} link={link} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </DataState>

      {shown !== null && (
        <LinkModal
          title={shown.title}
          created={shown.created}
          message={shown.message}
          onClose={() => {
            setShown(null)
          }}
        />
      )}
      {deactivating !== null && (
        <ConfirmDialog
          title={`Deactivate ${deactivating.username}?`}
          confirmLabel="Deactivate"
          danger
          busy={deactivate.isPending}
          error={deactivate.isError ? errorMessage(deactivate.error) : null}
          onConfirm={() => {
            deactivate.mutate(deactivating)
          }}
          onCancel={() => {
            setDeactivating(null)
            deactivate.reset()
          }}
        >
          <p>
            {deactivating.username} is signed out at once everywhere, their engine is stopped
            (trades already open at the broker settle there) and they cannot log in. Their data
            stays, and reactivating brings the account back with the engine off.
          </p>
        </ConfirmDialog>
      )}
    </section>
  )
}
