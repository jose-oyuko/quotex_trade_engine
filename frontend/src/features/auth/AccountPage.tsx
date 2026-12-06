import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { keys } from '../../api/queries'
import type { AuthState } from '../../api/types'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { passwordErrors } from '../../lib/password'
import { useFieldErrors } from '../../lib/useFieldErrors'
import { TelegramConnect } from './TelegramConnect'
import { TextField } from '../../components/TextField'
import { useLogout } from './useLogout'

export default function AccountPage() {
  const auth = useQuery({
    queryKey: keys.auth,
    queryFn: ({ signal }) => api.auth.state(signal),
    staleTime: Infinity,
  })
  const client = useQueryClient()
  const logout = useLogout()
  const [telegram, setTelegram] = useState<string | null>(null)
  const saveTelegram = useMutation({
    mutationFn: (name: string) => api.auth.profile(name.trim() === '' ? null : name.trim()),
    onSuccess: (user) => {
      client.setQueryData<AuthState>(keys.auth, (old) => (old ? { ...old, user } : old))
      setTelegram(null)
    },
  })
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const { errors, check, bind } = useFieldErrors<'current' | 'next' | 'repeat'>()
  const change = useMutation({
    mutationFn: () => api.auth.changePassword({ current_password: current, new_password: next }),
    onSuccess: () => {
      setCurrent('')
      setNext('')
      setRepeat('')
    },
  })

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const found: typeof errors = current === '' ? { current: 'Type your current password.' } : {}
    const { password: nextProblem, repeat: repeatProblem } = passwordErrors(next, repeat)
    if (nextProblem) found.next = nextProblem
    if (repeatProblem) found.repeat = repeatProblem
    if (check(event, found)) change.mutate()
  }

  const shown = change.isError ? errorMessage(change.error) : null
  return (
    <section aria-labelledby="account-heading">
      <h1 id="account-heading">Account</h1>
      <p className="lead">
        Logged in as <strong>{auth.data?.user?.username ?? '…'}</strong>.
      </p>
      <form onSubmit={submit}>
        <fieldset>
          <legend>Change the password</legend>
          <TextField
            label="Current password"
            type="password"
            value={current}
            onChange={bind('current', setCurrent)}
            autoComplete="current-password"
            required
            error={errors.current}
          />
          <TextField
            label="New password"
            type="password"
            value={next}
            onChange={bind('next', setNext)}
            autoComplete="new-password"
            help="Whatever you like."
            required
            error={errors.next}
          />
          <TextField
            label="Repeat the new password"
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
          {change.isSuccess && (
            <p role="status">
              Password changed. Every other browser that was logged in has been logged out.
            </p>
          )}
          <div className="form-actions">
            <Button type="submit" variant="primary" disabled={change.isPending}>
              {change.isPending ? 'Saving…' : 'Change the password'}
            </Button>
          </div>
        </fieldset>
      </form>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          saveTelegram.mutate(telegram ?? auth.data?.user?.telegram_username ?? '')
        }}
      >
        <fieldset>
          <legend>Where the admin can reach you</legend>
          <TextField
            label="Your Telegram name"
            value={telegram ?? auth.data?.user?.telegram_username ?? ''}
            onChange={setTelegram}
            autoComplete="off"
            help="Without the @. The admin sends you invitation and password links there. Leave it empty if you would rather not say."
          />
          {saveTelegram.isError && (
            <p role="alert" className="form-error">
              {errorMessage(saveTelegram.error)}
            </p>
          )}
          {saveTelegram.isSuccess && telegram === null && <p role="status">Saved.</p>}
          <div className="form-actions">
            <Button type="submit" disabled={saveTelegram.isPending || telegram === null}>
              {saveTelegram.isPending ? 'Saving…' : 'Save'}
            </Button>
          </div>
        </fieldset>
      </form>
      <TelegramConnect />
      <Button
        onClick={() => {
          logout.mutate()
        }}
      >
        Log out
      </Button>
    </section>
  )
}
