import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { passwordErrors } from '../../lib/password'
import { isBlank, useFieldErrors } from '../../lib/useFieldErrors'
import { AuthCard } from './AuthCard'
import { goHome, useLinkSecret } from './publicPages'
import { setLoginState } from './session'
import { TextField } from '../../components/TextField'

/**
 * Where an invitation link leads. Nobody is logged in yet: the page checks the link, and a person
 * who chooses a username and a password gets an account and is logged in at once.
 */
export function InvitePage({ onDone = goHome }: { onDone?: () => void }) {
  const client = useQueryClient()
  const secret = useLinkSecret()
  const check = useQuery({
    queryKey: ['invitation', secret],
    queryFn: () => api.auth.checkInvitation(secret),
    enabled: secret !== '',
    retry: false,
    staleTime: Infinity,
  })
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const { errors, check: checkFields, bind } = useFieldErrors<'username' | 'password' | 'repeat'>()
  const accept = useMutation({
    mutationFn: () => api.auth.acceptInvitation({ secret, username: username.trim(), password }),
    onSuccess: (user) => {
      setLoginState(client, user)
      onDone()
    },
  })

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const found: typeof errors = isBlank(username) ? { username: 'Choose a username.' } : {}
    if (checkFields(event, { ...found, ...passwordErrors(password, repeat) })) accept.mutate()
  }

  if (secret === '') {
    return (
      <AuthCard title="Your invitation">
        <p role="alert" className="form-error">
          This page needs the whole link you were sent: it ends with a long code after a #. Open the
          link again from the message you received.
        </p>
      </AuthCard>
    )
  }
  if (check.isPending) {
    return (
      <AuthCard title="Your invitation">
        <p role="status">Checking the link…</p>
      </AuthCard>
    )
  }
  if (check.isError) {
    return (
      <AuthCard title="Your invitation">
        <p role="alert" className="form-error">
          {errorMessage(check.error)}
        </p>
        <p className="help">Ask whoever invited you for a new link.</p>
      </AuthCard>
    )
  }

  const shown = accept.isError ? errorMessage(accept.error) : null
  return (
    <AuthCard title="You are invited">
      <p>
        <strong>{check.data.invited_by}</strong> invited you to Quotex Trade Engine. Choose a
        username and a password for your own account. Your groups, trades and logins are yours
        alone: the admin sees only whether your account is active and your engine is running.
      </p>
      <form onSubmit={submit}>
        <TextField
          label="Username"
          value={username}
          onChange={bind('username', setUsername)}
          autoComplete="username"
          required
          error={errors.username}
          help="3 to 64 letters, digits, dots, dashes or underscores."
        />
        <TextField
          label="Password"
          type="password"
          value={password}
          onChange={bind('password', setPassword)}
          autoComplete="new-password"
          required
          error={errors.password}
          help="Whatever you like. A few random words make a good one."
        />
        <TextField
          label="Repeat the password"
          type="password"
          value={repeat}
          onChange={bind('repeat', setRepeat)}
          autoComplete="new-password"
          required
          error={errors.repeat}
        />
        {shown !== null && (
          <p role="alert" className="form-error">
            {shown}
          </p>
        )}
        <div className="form-actions">
          <Button type="submit" variant="primary" disabled={accept.isPending}>
            {accept.isPending ? 'Creating…' : 'Create my account'}
          </Button>
        </div>
        <p className="help">
          The link works once. New accounts start on the demo account, with nothing connected: you
          add your own broker and Telegram logins under Settings.
        </p>
      </form>
    </AuthCard>
  )
}
