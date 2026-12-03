import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { AuthCard } from './AuthCard'
import { ForgotForm } from './ForgotForm'
import { setLoginState } from './session'
import { TextField } from './TextField'

export function LoginPage() {
  const client = useQueryClient()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [forgot, setForgot] = useState(false)
  const login = useMutation({
    mutationFn: () => api.auth.login({ username: username.trim(), password }),
    onSuccess: (user) => {
      setLoginState(client, user)
    },
  })

  const submit = (event: FormEvent) => {
    event.preventDefault()
    login.mutate()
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
          onChange={setUsername}
          autoComplete="username"
        />
        <TextField
          label="Password"
          type="password"
          value={password}
          onChange={setPassword}
          autoComplete="current-password"
        />
        {login.isError && (
          <p role="alert" className="form-error">
            {errorMessage(login.error)}
          </p>
        )}
        <div className="form-actions">
          <Button
            type="submit"
            variant="primary"
            disabled={login.isPending || username.trim() === '' || password === ''}
          >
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
