import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { isBlank, useFieldErrors } from '../../lib/useFieldErrors'
import { AuthCard } from './AuthCard'
import { ForgotForm } from './ForgotForm'
import { setLoginState } from './session'
import { TextField } from '../../components/TextField'

export function LoginPage() {
  const client = useQueryClient()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [forgot, setForgot] = useState(false)
  const { errors, check, bind } = useFieldErrors<'username' | 'password'>()
  const login = useMutation({
    mutationFn: () => api.auth.login({ username: username.trim(), password }),
    onSuccess: (user) => {
      setLoginState(client, user)
    },
  })

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const found: typeof errors = {}
    if (isBlank(username)) found.username = 'Type your username.'
    if (password === '') found.password = 'Type your password.'
    if (check(event, found)) login.mutate()
  }

  if (forgot) {
    return (
      <ForgotForm
        onBack={() => {
          setForgot(false)
        }}
      />
    )
  }

  return (
    <AuthCard title="Log in">
      <form onSubmit={submit}>
        <TextField
          label="Username"
          value={username}
          onChange={bind('username', setUsername)}
          autoComplete="username"
          required
          error={errors.username}
        />
        <TextField
          label="Password"
          type="password"
          value={password}
          onChange={bind('password', setPassword)}
          autoComplete="current-password"
          required
          error={errors.password}
        />
        {login.isError && (
          <p role="alert" className="form-error">
            {errorMessage(login.error)}
          </p>
        )}
        <div className="form-actions">
          <Button type="submit" variant="primary" disabled={login.isPending}>
            {login.isPending ? 'Logging in…' : 'Log in'}
          </Button>
        </div>
        <p className="help">
          <Button
            variant="quiet"
            onClick={() => {
              setForgot(true)
            }}
          >
            Forgot the password?
          </Button>
        </p>
      </form>
    </AuthCard>
  )
}
