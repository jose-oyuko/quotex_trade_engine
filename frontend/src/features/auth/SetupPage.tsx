import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { passwordErrors } from '../../lib/password'
import { isBlank, useFieldErrors } from '../../lib/useFieldErrors'
import { AuthCard } from './AuthCard'
import { setLoginState } from './session'
import { TextField } from '../../components/TextField'

/** First run: there is no owner account yet, so one is created with the code from the log. */
export function SetupPage() {
  const client = useQueryClient()
  const [code, setCode] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const { errors, check, bind } = useFieldErrors<'code' | 'username' | 'password' | 'repeat'>()
  const setup = useMutation({
    mutationFn: () =>
      api.auth.setup({ setup_code: code.trim(), username: username.trim(), password }),
    onSuccess: (user) => {
      setLoginState(client, user)
    },
  })

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const found: typeof errors = {}
    if (isBlank(code)) found.code = 'Type the setup code from the log.'
    if (isBlank(username)) found.username = 'Choose a username.'
    if (check(event, { ...found, ...passwordErrors(password, repeat) })) setup.mutate()
  }

  return (
    <AuthCard title="Create the owner account">
      <p className="lead">
        This is the first start. Create the account that protects this dashboard: it can place
        trades and, soon, holds your Telegram and Quotex logins.
      </p>
      <form onSubmit={submit}>
        <TextField
          label="Setup code"
          value={code}
          onChange={bind('code', setCode)}
          autoComplete="off"
          required
          error={errors.code}
          help="Printed once in the window or log where the application runs, on the line 'owner_setup_required'. It changes every time the application starts."
        />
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
        {setup.isError && (
          <p role="alert" className="form-error">
            {errorMessage(setup.error)}
          </p>
        )}
        <div className="form-actions">
          <Button type="submit" variant="primary" disabled={setup.isPending}>
            {setup.isPending ? 'Creating…' : 'Create the account'}
          </Button>
        </div>
      </form>
    </AuthCard>
  )
}
