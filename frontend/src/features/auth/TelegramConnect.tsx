import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { keys, useTelegramConnection } from '../../api/queries'
import type { TelegramConnect as Code } from '../../api/types'
import { Badge } from '../../components/Badge'
import { Button } from '../../components/Button'
import { errorMessage } from '../../lib/errors'
import { formatDateTime } from '../../lib/format'

/**
 * "Connect Telegram" on the Account page: the person opens the bot with a one-time code and presses
 * Start, and from then on password links reach them there without anybody copying them. It only
 * appears to do something when the admin has set a bot up (Phase 37).
 */
export function TelegramConnect() {
  const client = useQueryClient()
  const [code, setCode] = useState<Code | null>(null)
  const connection = useTelegramConnection(code !== null)
  const connect = useMutation({ mutationFn: () => api.botConnection.connect(), onSuccess: setCode })
  const disconnect = useMutation({
    mutationFn: () => api.botConnection.disconnect(),
    onSuccess: (next) => {
      setCode(null)
      client.setQueryData(keys.telegramConnection, next)
    },
  })
  if (!connection.isSuccess) return null // a failure here must not get in the way of the page
  const info = connection.data
  const connected = info.connected
  return (
    <fieldset aria-labelledby="telegram-bot-heading">
      <legend id="telegram-bot-heading">Password links by Telegram</legend>
      {connected ? (
        <>
          <p>
            <Badge tone={info.blocked ? 'warn' : 'good'}>
              {info.blocked ? 'Bot blocked' : 'Connected'}
            </Badge>
            {info.telegram_username !== null && <> as @{info.telegram_username}</>}. If you forget
            your password, the new-password link is sent to you there.
          </p>
          {info.blocked && (
            <p role="alert" className="form-error">
              Telegram says you blocked the bot, so it cannot write to you. Unblock it in Telegram,
              or the admin has to send you links another way.
            </p>
          )}
          <div className="form-actions">
            <Button
              onClick={() => {
                disconnect.mutate()
              }}
              disabled={disconnect.isPending}
            >
              Disconnect Telegram
            </Button>
          </div>
        </>
      ) : !info.available ? (
        <p className="help">
          The Telegram bot is not switched on on this server. If the admin sets one up, you can
          connect your Telegram here to receive password links without asking anybody.
        </p>
      ) : (
        <>
          <p>
            Connect your Telegram and, if you forget your password, the link to choose a new one is
            sent to you there at once.
          </p>
          {code !== null && (
            <p role="status">
              Open{' '}
              <a href={code.url} target="_blank" rel="noreferrer">
                the bot in Telegram
              </a>{' '}
              and press <strong>Start</strong>. This works once, until{' '}
              {formatDateTime(code.expires_at)}. This page notices when you are connected.
            </p>
          )}
          <div className="form-actions">
            <Button
              variant="primary"
              onClick={() => {
                connect.mutate()
              }}
              disabled={connect.isPending}
            >
              {code === null ? 'Connect Telegram' : 'Make a new code'}
            </Button>
          </div>
        </>
      )}
      {(connect.isError || disconnect.isError) && (
        <p role="alert" className="form-error">
          {errorMessage(connect.error ?? disconnect.error)}
        </p>
      )}
    </fieldset>
  )
}
