import { useFieldArray, type UseFormReturn } from 'react-hook-form'
import { Button } from '../../components/Button'
import { Field } from '../groups/GroupForm'
import { PatternField } from '../strategies/PatternField'
import {
  MAX_SIMULATIONS,
  SESSION_OPENS,
  SESSION_STRATEGIES,
  multiplierList,
  multipliersProblem,
  type SessionFormValues,
  type SimulationValues,
} from './sessionSchema'

/** Short words for the two ways of opening pairs. */
const OPENS_SHORT = {
  window: SESSION_OPENS[0].label,
  breakout: SESSION_OPENS[1].label,
} as const

/** The stakes a chain of these settings would place, in words; null while they cannot be read. */
function stakesText(one: SimulationValues): string | null {
  const base = Number(one.base_stake)
  if (!(base > 0) || multipliersProblem(one) !== null) return null
  const factors = one.strategy === 'no_martingale' ? [] : multiplierList(one.multipliers)
  return [1, ...factors.map(Number)].map((m) => (base * m).toFixed(2)).join(', ')
}

/** A new simulation starts from the session's own settings with another strategy, so that the
 *  strategy is the one thing that differs. */
function another(values: SessionFormValues): SimulationValues {
  return {
    opens: values.opens,
    strategy: values.strategy === 'flip_every_loss' ? 'martingale' : 'flip_every_loss',
    base_stake: values.base_stake,
    multipliers: values.multipliers.map((m) => m.value).join(', '),
    custom_pattern: values.custom_pattern,
  }
}

export function SimulationFields({
  form,
  values,
}: {
  form: UseFormReturn<SessionFormValues>
  values: SessionFormValues
}) {
  const { register, control, formState, setValue } = form
  const { fields, append, remove } = useFieldArray({ control, name: 'simulations' })
  const onQuotex = values.broker === 'quotex'
  const waitsForBreakout = values.simulations.some((one) => one.opens === 'breakout')

  return (
    <fieldset>
      <legend>Compare without trading (optional)</legend>
      <p className="help">
        A simulation watches the same live market as the session and shows what another way of
        trading would have done. It places <strong>no order</strong> and touches no money, limit or
        report. Its asset, trade length, window, pairs, targets and minimum payout are the
        session&apos;s.
      </p>
      {onQuotex && (
        <p className="help">
          On Quotex a simulation is an <strong>estimate</strong>: it reads Quotex&apos;s live prices
          and works out where each trade would have started and ended, which can differ by a second
          from a real trade. The comparison shows how often it agreed with your real trades.
          {waitsForBreakout &&
            ' A simulation that opens after a breakout has no past prices to start from on Quotex: it learns the market from the moment the run starts, so it opens its first pair only after enough candles have passed.'}
        </p>
      )}
      {fields.map((field, index) => {
        const path = `simulations.${String(index) as `${number}`}` as const
        const one = values.simulations[index]
        const errors = formState.errors.simulations?.[index]
        const title = `Simulation ${String(index + 1)}`
        const stakes = one === undefined ? null : stakesText(one)
        return (
          <div key={field.id} className="simulation" role="group" aria-label={title}>
            <div className="page-head">
              <h3>{title}</h3>
              <Button
                onClick={() => {
                  remove(index)
                }}
                aria-label={`Remove simulation ${String(index + 1)}`}
              >
                Remove
              </Button>
            </div>
            <Field label="Strategy" error={errors?.strategy}>
              {({ id, describedBy }) => (
                <select id={id} aria-describedby={describedBy} {...register(`${path}.strategy`)}>
                  {SESSION_STRATEGIES.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              )}
            </Field>
            <Field label="Open pairs" error={errors?.opens}>
              {({ id, describedBy, invalid }) => (
                <select
                  id={id}
                  aria-describedby={describedBy}
                  aria-invalid={invalid}
                  {...register(`${path}.opens`)}
                >
                  <option value="window">{OPENS_SHORT.window}</option>
                  <option value="breakout">{OPENS_SHORT.breakout}</option>
                </select>
              )}
            </Field>
            <Field label="Base stake" error={errors?.base_stake}>
              {({ id, describedBy, invalid }) => (
                <input
                  id={id}
                  inputMode="decimal"
                  aria-describedby={describedBy}
                  aria-invalid={invalid}
                  {...register(`${path}.base_stake`)}
                />
              )}
            </Field>
            {one?.strategy === 'custom' && (
              <PatternField
                value={one.custom_pattern}
                onChange={(text) => {
                  setValue(`${path}.custom_pattern`, text)
                }}
                error={errors?.custom_pattern?.message}
                help="Buy and sell, one per trade: one more than the multipliers above."
              />
            )}
            {one?.strategy !== 'no_martingale' && (
              <Field
                label="Multipliers"
                error={errors?.multipliers}
                help={`One for each step, like 2, 2.5, 3.${stakes === null ? '' : ` Stakes of a chain: ${stakes}.`}`}
              >
                {({ id, describedBy, invalid }) => (
                  <input
                    id={id}
                    aria-describedby={describedBy}
                    aria-invalid={invalid}
                    {...register(`${path}.multipliers`)}
                  />
                )}
              </Field>
            )}
          </div>
        )
      })}
      <Button
        onClick={() => {
          append(another(values))
        }}
        disabled={fields.length >= MAX_SIMULATIONS}
      >
        Add a simulation
      </Button>
    </fieldset>
  )
}
