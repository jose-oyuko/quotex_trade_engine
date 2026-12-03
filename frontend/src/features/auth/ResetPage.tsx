import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { passwordProblem } from '../../lib/password'
import { AuthCard } from './AuthCard'
import { goHome, useLinkSecret } from './publicPages'
import { setLoginState } from './session'
import { TextField } from './TextField'

/**
 * Where a reset link leads: the person chooses a new password and is logged in. Every other
 * browser of theirs is logged out (the server does that when the link is used).
 */
export function ResetPage({ onDone = goHome }: { onDone?: () => void }) {
  const client = useQueryClient()
  const secret = useLinkSecret()
  const check = useQuery({
    queryKey: ['reset-link', secret],
    queryFn: () => api.auth.checkReset(secret),
    enabled: secret !== '',
    retry: false,
    staleTime: Infinity,
  })
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [problem, setProblem] = useState<string | null>(null)
  const reset = useMutation({
    mutationFn: () => api.auth.useReset({ secret, password }),
    onSuccess: (user) => {
      setLoginState(client, user)
      onDone()
    },
  })

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const found = passwordProblem(password, repeat)
    setProblem(found)
    if (found === null) reset.mutate()
  }

  if (secret === '') {
    return (
      <AuthCard title="A new password">
        <p role="alert" className="form-error">
          This page needs the whole link you were sent: it ends with a long code after a #. Open the
          link again from the message you received.
        </p>
      </AuthCard>
    )
  }
  if (check.isPending) {
    return (
      <AuthCard title="A new password">
        <p role="status">Checking the link…</p>
      </AuthCard>
    )
  }
  if (check.isError) {
    return (
      <AuthCard title="A new password">
        <p role="alert" className="form-error">
          {errorMessage(check.error)}
        </p>
        <p className="help">Ask the admin for a new link.</p>
      </AuthCard>
    )
  }

  const shown = problem ?? (reset.isError ? errorMessage(reset.error) : null)
  return (
    <AuthCard title="Choose a new password">
      <p>
        New password for <strong>{check.data.username ?? 'your account'}</strong>. Every other
        browser you were logged in with will be logged out.
      </p>
      <form onSubmit={submit}>
        <TextField
          label="New password"
          type="password"
          value={password}
          onChange={setPassword}
          autoComplete="new-password"
          help="Whatever you like."
        />
        <TextField
          label="Repeat the new password"
          type="password"
          value={repeat}
          onChange={setRepeat}
          autoComplete="new-password"
        />
        {shown !== null && (
          <p role="alert" className="form-error">
            {shown}
          </p>
        )}
        <div className="form-actions">
          <Button type="submit" variant="primary" disabled={reset.isPending || password === ''}>
            {reset.isPending ? 'Saving…' : 'Set the password and log in'}
          </Button>
        </div>
      </form>
    </AuthCard>
  )
}
