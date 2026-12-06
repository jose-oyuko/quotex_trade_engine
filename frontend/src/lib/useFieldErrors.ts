import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'

export type FieldErrors<K extends string> = Partial<Record<K, string>>

/** True when a text field has nothing in it (spaces only count as nothing). */
export function isBlank(value: string): boolean {
  return value.trim() === ''
}

/**
 * What a form that checks its own fields needs (Phase 39).
 *
 * A form never greys out its button to say "something is missing": it says *what*. On submit,
 * `check` is given the problems found, shows each under its field, and puts the cursor in the
 * first one (scrolling it into view), so a person always sees where to look. A problem goes away
 * as soon as that field is edited (`bind` wraps the field's setter to do it).
 *
 * The first field in the page that is marked `aria-invalid="true"` is the one focused, so every
 * field the form shows with an error (see `TextField`) takes part without any wiring.
 */
export function useFieldErrors<K extends string>() {
  const form = useRef<HTMLFormElement | null>(null)
  const [errors, setErrors] = useState<FieldErrors<K>>({})
  const [round, setRound] = useState(0)

  useEffect(() => {
    if (round === 0) return
    const first = form.current?.querySelector<HTMLElement>('[aria-invalid="true"]')
    if (!first) return
    first.focus()
    // jsdom (the tests' browser) has no scrollIntoView; real browsers do
    // eslint-disable-next-line @typescript-eslint/no-unnecessary-condition
    first.scrollIntoView?.({ block: 'center', behavior: 'smooth' })
  }, [round])

  /** Shows `found` and focuses the first problem; returns true when there is none. */
  const check = useCallback((event: FormEvent<HTMLFormElement>, found: FieldErrors<K>): boolean => {
    form.current = event.currentTarget
    setErrors(found)
    const clean = Object.keys(found).length === 0
    if (!clean) setRound((was) => was + 1)
    return clean
  }, [])

  const clear = useCallback((key: K) => {
    setErrors((was) => {
      if (was[key] === undefined) return was
      const rest = { ...was }
      // eslint-disable-next-line @typescript-eslint/no-dynamic-delete
      delete rest[key]
      return rest
    })
  }, [])

  /** A setter that also removes that field's problem when the person edits it. */
  const bind = useCallback(
    (key: K, set: (value: string) => void) => (value: string) => {
      set(value)
      clear(key)
    },
    [clear],
  )

  return { errors, check, clear, bind }
}
