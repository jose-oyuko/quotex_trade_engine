import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/client'
import { keys } from '../../api/queries'
import type { Bot } from '../../api/types'
import { Badge } from '../../components/Badge'
import { Button } from '../../components/Button'
import { TextField } from '../../components/TextField'
import { errorMessage } from '../../lib/errors'
import { isBlank, useFieldErrors } from '../../lib/useFieldErrors'

const STATE = {
  off: { tone: 'muted', text: 'Off' },
  starting: { tone: 'info', text: 'Starting…' },
  running: { tone: 'good', text: 'Running' },
  error: { tone: 'bad', text: 'Problem' },
} as const

/**
 * The Telegram bot that sends invitation and password links (the admin's: one bot for everybody).
 * The token is typed here, goes to the encrypted store and never comes back. With no token the bot
 * is off and links are copied by hand, as before.
 */
export function BotPanel({ bot }: { bot: Bot }) {
  const client = useQueryClient()
  const [token, setToken] = useState('')
  const { errors, check, bind } = useFieldErrors<'token'>()
  const done = (next: Bot) => {
    client.setQueryData(keys.bot, next)
    void client.invalidateQueries({ queryKey: keys.telegramConnection })
  }
  const save = useMutation({
    mutationFn: () => api.bot.setToken(token.trim()),
    onSuccess: (next) => {
      setToken('')
      done(next)
    },
  })
  const remove = useMutation({ mutationFn: () => api.bot.removeToken(), onSuccess: done })
  const state = STATE[bot.state]
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const found = isBlank(token) ? { token: 'Paste the bot token from @BotFather.' } : {}
    if (check(event, found)) save.mutate()
  }
  return (
    <form onSubmit={submit} aria-labelledby="bot-heading">
      <fieldset>
        <legend id="bot-heading">Telegram bot for invitations and password links</legend>
        <p className="lead">
          Make a bot with <strong>@BotFather</strong> in Telegram (send it /newbot), then paste the
          token it gives you. The bot only sends account messages: sign-up links, password links and
          “your account was deactivated”. Never trades or balances. It cannot message anybody who
          has not pressed <em>Start</em> in it, so the first invitation is still sent by hand, once.
        </p>
        <p>
          Status: <Badge tone={state.tone}>{state.text}</Badge>
          {bot.username !== null && (
            <>
              {' '}
              <strong>@{bot.username}</strong>
            </>
          )}
        </p>
        {bot.error !== null && (
          <p role="alert" className="form-error">
            {bot.error}
          </p>
        )}
        <TextField
          id="bot-token"
          label="Bot token"
          type="password"
          autoComplete="off"
          value={token}
          onChange={bind('token', setToken)}
          placeholder={bot.token_set ? 'stored (type a new one to replace it)' : '123456789:AAH…'}
          help="Stored encrypted; it is never shown again. Needs SECRET_KEY in backend/.env, like the other logins."
          required
          error={errors.token}
        />
        {save.isError && (
          <p role="alert" className="form-error">
            {errorMessage(save.error)}
          </p>
        )}
        {remove.isError && (
          <p role="alert" className="form-error">
            {errorMessage(remove.error)}
          </p>
        )}
        <div className="form-actions">
          <Button type="submit" variant="primary" disabled={save.isPending}>
            {save.isPending ? 'Checking with Telegram…' : 'Save the token and start the bot'}
          </Button>
          {bot.token_set && (
            <Button
              onClick={() => {
                remove.mutate()
              }}
              disabled={remove.isPending}
            >
              Turn the bot off and forget the token
            </Button>
          )}
        </div>
      </fieldset>
    </form>
  )
}
