import { useId } from 'react'

/**
 * A labelled input for the forms (the label is what a screen reader and the tests find). When
 * `error` is set the problem is written under the field and the field is marked invalid, which is
 * also how `useFieldErrors` finds the one to put the cursor in. `required` adds a star after the
 * label (drawn by the stylesheet, so the label's own text stays the same).
 */
export function TextField({
  label,
  value,
  onChange,
  type = 'text',
  autoComplete,
  help,
  error,
  required = false,
  id: given,
  inputMode,
  placeholder,
}: {
  label: string
  value: string
  onChange: (value: string) => void
  type?: 'text' | 'password'
  autoComplete?: string
  help?: string
  error?: string | undefined
  required?: boolean
  /** Only when something else must find the input by its id. */
  id?: string
  inputMode?: 'numeric' | 'text'
  placeholder?: string
}) {
  const made = useId()
  const id = given ?? made
  const describedBy = [error ? `${id}-error` : null, help ? `${id}-help` : null]
    .filter((part) => part !== null)
    .join(' ')
  return (
    <div className="field">
      <label htmlFor={id} data-required={required ? '' : undefined}>
        {label}
      </label>
      <input
        id={id}
        type={type}
        value={value}
        autoComplete={autoComplete}
        inputMode={inputMode}
        placeholder={placeholder}
        aria-required={required || undefined}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy || undefined}
        onChange={(event) => {
          onChange(event.target.value)
        }}
      />
      {error && (
        <small id={`${id}-error`} className="field-error" role="alert">
          {error}
        </small>
      )}
      {help && (
        <small id={`${id}-help`} className="help">
          {help}
        </small>
      )}
    </div>
  )
}
