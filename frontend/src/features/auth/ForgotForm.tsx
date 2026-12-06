import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { isBlank, useFieldErrors } from '../../lib/useFieldErrors'
import { AuthCard } from './AuthCard'
import { TextField } from '../../components/TextField'

/**
 * "Forgot password?": there is no e-mail, so the admin is told and sends a reset link. The answer is
 * the same for every username, so the page cannot be used to find out who has an account.
 */
export function ForgotForm({ onBack }: { onBack: () => void }) {
  const [username, setUsername] = useState('')
  const { errors, check, bind } = useFieldErrors<'username'>()
  const ask = useMutation({ mutationFn: () => api.auth.forgot(username.trim()) })

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (check(event, isBlank(username) ? { username: 'Type your username.' } : {})) ask.mutate()
  }

  return (
    <AuthCard title="Forgot the password?">
      {ask.isSuccess ? (
        <>
          <p role="status">{ask.data.message}</p>
          <Button onClick={onBack}>Back to log in</Button>
        </>
      ) : (
        <form onSubmit={submit}>
          <p>
            Type your username. The admin is told, and sends you a link to choose a new password
            (for example by Telegram).
          </p>
          <TextField
            label="Username"
            value={username}
            onChange={bind('username', setUsername)}
            autoComplete="username"
            required
            error={errors.username}
          />
          {ask.isError && (
            <p role="alert" className="form-error">
              {errorMessage(ask.error)}
            </p>
          )}
          <div className="form-actions">
            <Button type="submit" variant="primary" disabled={ask.isPending}>
              {ask.isPending ? 'Sending…' : 'Tell the admin'}
            </Button>
            <Button onClick={onBack}>Back to log in</Button>
          </div>
          <p className="help">
            Are you the admin? On the computer that runs the application, run{' '}
            <code>npm run owner:reset</code>.
          </p>
        </form>
      )}
    </AuthCard>
  )
}
