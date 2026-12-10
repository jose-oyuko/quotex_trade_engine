import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { keys, usePatterns } from '../../api/queries'
import { Button } from '../../components/Button'
import { Field } from '../groups/GroupForm'
import { PATTERN_PRESETS, parsePattern, patternFlags } from './pattern'
const CAPITAL = (word: string) => word.charAt(0).toUpperCase() + word.slice(1)

/**
 * The directions of a custom strategy (decision D-93). The owner types them ("buy, sell, buy,
 * buy") or picks a preset, and may save the pattern under a name to fill it in again later.
 * `saved` is on where the form has the room for it (a session, not a backtest row).
 */
export function PatternField({
  value,
  onChange,
  error,
  help,
  saved = false,
}: {
  value: string
  onChange: (text: string) => void
  error?: string | undefined
  help?: string
  saved?: boolean
}) {
  const client = useQueryClient()
  const patterns = usePatterns(saved)
  const [name, setName] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const steps = parsePattern(value)
  const preview = steps === null ? null : steps.map((step) => CAPITAL(step)).join(' → ')

  const save = async () => {
    setMessage(null)
    const flags = patternFlags(value)
    if (flags === null || flags.length < 2) {
      setMessage('Write the directions first, like: buy, sell, buy, buy')
      return
    }
    if (name.trim() === '') {
      setMessage('Give the pattern a name first')
      return
    }
    try {
      await api.patterns.create({ name: name.trim(), pattern: flags })
      await client.invalidateQueries({ queryKey: keys.patterns })
      setName('')
      setMessage('Saved: you can pick it next time.')
    } catch (problem) {
      setMessage(problem instanceof Error ? problem.message : 'Could not save the pattern')
    }
  }

  const load = (id: string) => {
    const found = patterns.data?.find((one) => String(one.id) === id)
    if (found !== undefined) onChange(found.pattern.map((flip) => (flip ? 'sell' : 'buy')).join(', '))
  }

  const remove = async (id: string) => {
    try {
      await api.patterns.remove(Number(id))
      await client.invalidateQueries({ queryKey: keys.patterns })
    } catch (problem) {
      setMessage(problem instanceof Error ? problem.message : 'Could not delete the pattern')
    }
  }

  return (
    <div className="custom-pattern">
      <Field
        label="Directions, one per trade"
        error={error === undefined ? undefined : { message: error, type: 'custom' }}
        help={help ?? 'Buy and sell, separated by commas. The first is the signal’s own direction; the rest may follow it or go the opposite way.'}
      >
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            aria-describedby={describedBy}
            aria-invalid={invalid}
            value={value}
            placeholder="buy, sell, buy, buy"
            onChange={(event) => {
              onChange(event.target.value)
            }}
          />
        )}
      </Field>
      {preview !== null && (
        <p className="help" aria-live="polite">
          {preview} ({steps?.length} trades)
        </p>
      )}
      <div className="row" role="group" aria-label="Ready-made patterns">
        {PATTERN_PRESETS.map((preset) => (
          <Button
            key={preset.text}
            variant="quiet"
            onClick={() => {
              onChange(preset.text)
            }}
          >
            {preset.label}
          </Button>
        ))}
      </div>
      {saved && (
        <div className="row saved-patterns">
          <label>
            Saved patterns
            <select defaultValue="" onChange={(event) => {
              load(event.target.value)
            }}>
              <option value="">Pick one…</option>
              {(patterns.data ?? []).map((one) => (
                <option key={one.id} value={String(one.id)}>
                  {one.name} ({(one.pattern.length)} trades)
                </option>
              ))}
            </select>
          </label>
          <label>
            Save as
            <input
              value={name}
              placeholder="My four steps"
              maxLength={80}
              onChange={(event) => {
                setName(event.target.value)
              }}
            />
          </label>
          <Button onClick={() => {
              void save()
            }}>
              Save pattern
            </Button>
          {(patterns.data ?? []).length > 0 && (
            <select
              aria-label="Delete a saved pattern"
              defaultValue=""
              onChange={(event) => {
                if (event.target.value !== '') void remove(event.target.value)
                event.target.value = ''
              }}
            >
              <option value="">Delete…</option>
              {(patterns.data ?? []).map((one) => (
                <option key={one.id} value={String(one.id)}>
                  {one.name}
                </option>
              ))}
            </select>
          )}
        </div>
      )}
      {message !== null && (
        <p className="help" role="status">
          {message}
        </p>
      )}
    </div>
  )
}
