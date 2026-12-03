import { useId, useState } from 'react'
import type { LinkCreated } from '../../api/types'
import { Button } from '../../components/Button'
import { Modal } from '../../components/Modal'
import { formatDateTime } from '../../lib/format'

/**
 * Shows a new link once. It is not stored anywhere (only a hash of its secret is), so this is the only
 * chance to copy it; the admin sends it by hand, with the ready-made message if they like.
 */
export function LinkModal({
  title,
  created,
  message,
  onClose,
}: {
  title: string
  created: LinkCreated
  message: string
  onClose: () => void
}) {
  const linkId = useId()
  const telegramId = useId()
  const messageId = useId()
  const [copied, setCopied] = useState<string | null>(null)

  const copy = async (what: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(what)
    } catch {
      setCopied(null) // the text is on screen: select it and copy it by hand
    }
  }

  return (
    <Modal title={title} onClose={onClose}>
      <div className="modal-body">
        <p role="status" className="form-warning">
          This is the only time the link is shown. It works once and expires on{' '}
          {formatDateTime(created.link.expires_at)}.{' '}
          {created.telegram_url
            ? 'Send either address: the first one that is used uses the invitation up.'
            : 'Send it yourself, for example by Telegram.'}
        </p>
        <div className="field">
          <label htmlFor={linkId}>The link</label>
          <input
            id={linkId}
            readOnly
            value={created.url}
            onFocus={(event) => {
              event.currentTarget.select()
            }}
          />
        </div>
        {created.telegram_url && (
          <div className="field">
            <label htmlFor={telegramId}>The same invitation, opening the Telegram bot</label>
            <input
              id={telegramId}
              readOnly
              value={created.telegram_url}
              onFocus={(event) => {
                event.currentTarget.select()
              }}
            />
            <small className="help">
              The person presses Start and the bot replies with the sign-up link. From then on it
              can send them password links by itself.
            </small>
          </div>
        )}
        <div className="field">
          <label htmlFor={messageId}>A message to paste</label>
          <textarea
            id={messageId}
            readOnly
            rows={5}
            value={message}
            onFocus={(event) => {
              event.currentTarget.select()
            }}
          />
        </div>
        {copied !== null && <p role="status">Copied: {copied}.</p>}
      </div>
      <div className="modal-actions">
        <Button
          variant="primary"
          onClick={() => {
            void copy('the link', created.url)
          }}
        >
          Copy the link
        </Button>
        {created.telegram_url && (
          <Button
            onClick={() => {
              void copy('the Telegram link', created.telegram_url ?? '')
            }}
          >
            Copy the Telegram link
          </Button>
        )}
        <Button
          onClick={() => {
            void copy('the message', message)
          }}
        >
          Copy the message
        </Button>
        <Button onClick={onClose}>Done</Button>
      </div>
    </Modal>
  )
}
