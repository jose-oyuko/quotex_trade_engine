import { useId, useState, type ReactNode } from 'react'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { TextField } from '../../components/TextField'
import { errorMessage } from '../../lib/errors'

/**
 * Asks for the owner's password before something that moves money. The password is only sent with
 * this one request: it is not kept anywhere once the dialog closes.
 */
export function PasswordConfirm({
  title,
  confirmLabel,
  danger = false,
  busy,
  error,
  onSubmit,
  onCancel,
  children,
}: {
  title: string
  confirmLabel: string
  danger?: boolean
  busy: boolean
  error: unknown
  onSubmit: (password: string) => void
  onCancel: () => void
  children: ReactNode
}) {
  const id = useId()
  const [password, setPassword] = useState('')
  const [missing, setMissing] = useState(false)
  return (
    <ConfirmDialog
      title={title}
      confirmLabel={confirmLabel}
      danger={danger}
      busy={busy}
      error={error === null || error === undefined ? null : errorMessage(error)}
      onConfirm={() => {
        if (password === '') {
          setMissing(true) // say what is missing and put the cursor there, rather than do nothing
          document.getElementById(id)?.focus()
          return
        }
        onSubmit(password)
      }}
      onCancel={onCancel}
    >
      {children}
      <TextField
        id={id}
        label="Your password"
        type="password"
        autoComplete="current-password"
        value={password}
        onChange={(value) => {
          setPassword(value)
          setMissing(false)
        }}
        required
        error={missing ? 'Type your password to confirm.' : undefined}
      />
    </ConfirmDialog>
  )
}
