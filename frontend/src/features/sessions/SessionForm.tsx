import { zodResolver } from '@hookform/resolvers/zod'
import { useEffect, useState } from 'react'
import { useFieldArray, useForm, useWatch } from 'react-hook-form'
import { useDerivAssets, useMarketPatterns } from '../../api/queries'
import type { Pattern } from '../../api/types'
import { Button } from '../../components/Button'
import { BROKER_LABEL, BROKERS } from '../../lib/brokers'
import { formatMoney } from '../../lib/format'
import { Field } from '../groups/GroupForm'
import { PATTERNS, PATTERN_TEXT, marketFields } from '../market/marketSchema'
import { PatternField } from '../strategies/PatternField'
import { parsePattern } from '../strategies/pattern'
import { describeLengths, groupAssets, lengthWarning, offers } from './derivOffer'
import { SimulationFields } from './SimulationFields'
import {
  DEFAULT_MULTIPLIER,
  MAX_STEPS,
  MODES,
  REPEATS,
  SESSION_OPENS,
  SESSION_STRATEGIES,
  TRADE_LENGTHS,
  WEEKDAYS,
  boundaryWarning,
  serverProblems,
  sessionSchema,
  usesBreakout,
  worstCase,
  type SessionFormValues,
} from './sessionSchema'

/**
 * Create or edit a trading session. There is exactly one multiplier input per step. Below the
 * stakes the form says in figures what the most is that can be at stake, and warns when the start
 * is not on a candle boundary. `onSubmit` may throw the API's error: its field problems (an
 * name too long, say) are shown on the matching inputs.
 */
export function SessionForm({
  initial,
  mode,
  onSubmit,
  onCancel,
}: {
  initial: SessionFormValues
  mode: 'create' | 'edit'
  onSubmit: (values: SessionFormValues) => Promise<void>
  onCancel: () => void
}) {
  const form = useForm<SessionFormValues>({
    resolver: zodResolver(sessionSchema),
    defaultValues: initial,
    mode: 'onBlur',
  })
  const { register, control, handleSubmit, setValue, setError, formState } = form
  const { fields, replace } = useFieldArray({ control, name: 'multipliers' })
  const [formError, setFormError] = useState<string | null>(null)

  const values = useWatch({ control }) as SessionFormValues
  const strategy = values.strategy
  const steps = values.max_steps
  const noFollowUps = strategy === 'no_martingale'
  const custom = strategy === 'custom'
  // A custom pattern says how many trades there are, so it decides the steps (decision D-93).
  const patternTrades = parsePattern(values.custom_pattern)?.length ?? null
  const everyCandle = values.mode === 'every_candle'
  // Deriv: its list of assets and the trade lengths each allows, while the engine knows them
  const onDeriv = values.broker === 'deriv'
  const deriv = useDerivAssets(onDeriv)
  const derivList = deriv.data?.available === true ? deriv.data.items : null
  const derivReason =
    deriv.data?.reason !== undefined && deriv.data.reason !== null
      ? `Deriv's own list appears here while the engine is connected to it (now: ${deriv.data.reason})`
      : ''
  const pickedAsset = onDeriv ? derivList?.find((a) => a.asset === values.asset) : undefined
  const lengthProblem = lengthWarning(pickedAsset, values.duration_s)
  // the session, or one of its simulations: either way the pattern has to be said
  const afterBreakout = usesBreakout(values)
  const patterns = useMarketPatterns(afterBreakout)
  const opensHelp = SESSION_OPENS.find((o) => o.value === values.opens)?.help

  /** A new pattern starts from its own settings; the breakout stays as chosen. */
  const choosePattern = (pattern: Pattern) => {
    const own = patterns.data?.items.find((rules) => rules.pattern === pattern)
    if (own === undefined) return
    const fields = marketFields(own)
    setValue('pattern_candles', fields.pattern_candles)
    setValue('misses', fields.misses)
    setValue('width', fields.width)
    setValue('net_share', fields.net_share)
  }

  useEffect(() => {
    if (noFollowUps) setValue('max_steps', 0)
  }, [noFollowUps, setValue])

  useEffect(() => {
    if (!custom || patternTrades === null) return
    const wanted = Math.min(patternTrades - 1, MAX_STEPS)
    if (form.getValues('max_steps') !== wanted) setValue('max_steps', wanted)
  }, [custom, patternTrades, form, setValue])

  useEffect(() => {
    if (!Number.isInteger(steps) || steps < 0 || steps > MAX_STEPS) return
    const current = form.getValues('multipliers')
    if (current.length === steps) return
    replace(
      steps > current.length
        ? [
            ...current,
            ...Array.from({ length: steps - current.length }, () => ({
              value: DEFAULT_MULTIPLIER,
            })),
          ]
        : current.slice(0, steps),
    )
  }, [steps, form, replace])

  const submit = handleSubmit(async (checked) => {
    setFormError(null)
    try {
      await onSubmit(checked)
    } catch (error) {
      const { fields: problems, message } = serverProblems(error)
      let general = message
      for (const problem of problems) {
        if (problem.name === 'root') general = problem.message
        else setError(problem.name, { type: 'server', message: problem.message })
      }
      setFormError(general)
    }
  })

  const errors = formState.errors
  const multiplierErrors = errors.multipliers
  const help = SESSION_STRATEGIES.find((s) => s.value === strategy)?.help
  const modeHelp = MODES.find((m) => m.value === values.mode)?.help
  const startWarning = boundaryWarning(values)
  const worst = worstCase(values)
  const days = values.weekdays

  const numberField = (
    name:
      | 'pattern_candles'
      | 'misses'
      | 'width'
      | 'net_share'
      | 'breakout_candles'
      | 'trend_max_candles',
    label: string,
    fieldHelp?: string,
  ) => (
    <Field label={label} error={errors[name]} {...(fieldHelp ? { help: fieldHelp } : {})}>
      {({ id, describedBy, invalid }) => (
        <input
          id={id}
          inputMode="decimal"
          aria-describedby={describedBy}
          aria-invalid={invalid}
          {...register(name)}
        />
      )}
    </Field>
  )

  return (
    <form onSubmit={(event) => void submit(event)} noValidate aria-label="Session settings">
      {formError !== null && (
        <p role="alert" className="form-error">
          {formError}
        </p>
      )}

      <fieldset>
        <legend>Session</legend>
        <Field label="Name" error={errors.name}>
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('name')}
            />
          )}
        </Field>
        <label className="check">
          <input type="checkbox" {...register('enabled')} />
          Enabled (it starts by itself at its start time)
        </label>
      </fieldset>

      <fieldset>
        <legend>What to trade</legend>
        <Field
          label="Broker"
          error={errors.broker}
          help="Where the trades are placed. Its money and daily limits are counted apart from the other broker's."
        >
          {({ id, describedBy }) => (
            <select id={id} aria-describedby={describedBy} {...register('broker')}>
              {BROKERS.map((broker) => (
                <option key={broker} value={broker}>
                  {BROKER_LABEL[broker]}
                </option>
              ))}
            </select>
          )}
        </Field>
        {onDeriv && derivList !== null ? (
          <Field
            label="Asset"
            error={errors.asset}
            help="Deriv's list, as the running engine knows it. Forex Rise/Fall starts at 15 minutes; the synthetic indices also offer shorter trades."
          >
            {({ id, describedBy, invalid }) => (
              <select
                id={id}
                aria-describedby={describedBy}
                aria-invalid={invalid}
                {...register('asset')}
              >
                {!derivList.some((a) => a.asset === values.asset) && (
                  <option value={values.asset}>
                    {values.asset === '' ? 'Choose an asset' : `${values.asset} (not listed)`}
                  </option>
                )}
                {groupAssets(derivList).map((group) => (
                  <optgroup key={group.label} label={group.label}>
                    {group.assets.map((a) => (
                      <option key={a.asset} value={a.asset}>
                        {a.name} ({a.asset}){a.is_open ? '' : ', closed now'}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            )}
          </Field>
        ) : (
          <Field
            label="Asset"
            error={errors.asset}
            help={
              onDeriv
                ? `Deriv's name: EURUSD, or a synthetic index like R_75. ${derivReason}`
                : 'The Quotex name: EURUSD, or EURUSD_otc for the over-the-counter market (the only one open at the weekend).'
            }
          >
            {({ id, describedBy, invalid }) => (
              <input
                id={id}
                aria-describedby={describedBy}
                aria-invalid={invalid}
                {...register('asset')}
              />
            )}
          </Field>
        )}
        <Field
          label="Trade length"
          error={errors.duration_s}
          help={
            pickedAsset?.lengths
              ? `Every trade lasts this long, and so does a candle. Deriv offers ${describeLengths(pickedAsset)} on ${pickedAsset.asset}.`
              : 'Every trade lasts this long, and so does a candle.'
          }
        >
          {({ id, describedBy }) => (
            <select
              id={id}
              aria-describedby={describedBy}
              {...register('duration_s', { valueAsNumber: true })}
            >
              {TRADE_LENGTHS.map((t) => (
                <option
                  key={t.value}
                  value={t.value}
                  disabled={pickedAsset !== undefined && offers(pickedAsset, t.value) === false}
                >
                  {t.label}
                  {pickedAsset !== undefined && offers(pickedAsset, t.value) === false
                    ? ' (not offered)'
                    : ''}
                </option>
              ))}
            </select>
          )}
        </Field>
        {lengthProblem !== null && (
          <p className="form-error" role="alert">
            {lengthProblem}
          </p>
        )}
      </fieldset>

      <fieldset>
        <legend>When</legend>
        <Field label="Starts at" error={errors.start_time}>
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              type="time"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('start_time')}
            />
          )}
        </Field>
        <Field
          label="Ends at"
          error={errors.end_time}
          help="An end before the start means the window crosses midnight."
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              type="time"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('end_time')}
            />
          )}
        </Field>
        <Field
          label="Time zone"
          error={errors.timezone}
          help="The zone the two times above are in: UTC-3, UTC+5:30 or a name like Africa/Nairobi."
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('timezone')}
            />
          )}
        </Field>
        {startWarning !== null && (
          <p role="note" className="form-warning">
            {startWarning}
          </p>
        )}
        <Field label="How often" error={errors.repeat}>
          {({ id, describedBy }) => (
            <select id={id} aria-describedby={describedBy} {...register('repeat')}>
              {REPEATS.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        {values.repeat === 'chosen' && (
          <div className="field" role="group" aria-label="Days of the week">
            <div className="days">
              {WEEKDAYS.map((day) => (
                <label key={day.value} className="check">
                  <input
                    type="checkbox"
                    checked={days.includes(day.value)}
                    onChange={(event) => {
                      setValue(
                        'weekdays',
                        event.target.checked
                          ? [...days, day.value]
                          : days.filter((d) => d !== day.value),
                        { shouldValidate: true, shouldDirty: true },
                      )
                    }}
                  />
                  {day.label}
                </label>
              ))}
            </div>
            {errors.weekdays?.message !== undefined && (
              <small className="field-error" role="alert">
                {errors.weekdays.message}
              </small>
            )}
          </div>
        )}
      </fieldset>

      <fieldset>
        <legend>How pairs are opened</legend>
        <Field label="Open pairs" error={errors.opens} {...(opensHelp ? { help: opensHelp } : {})}>
          {({ id, describedBy, invalid }) => (
            <select
              id={id}
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('opens')}
            >
              {SESSION_OPENS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        {afterBreakout && (
          <>
            {values.opens !== 'breakout' && (
              <p className="help">
                Used by the simulation that opens after a breakout; the session itself opens all
                through the window.
              </p>
            )}
            <Field
              label="A consolidation is"
              error={errors.pattern}
              help="The same definitions as on the Market and Backtest pages."
            >
              {({ id, describedBy }) => (
                <select
                  id={id}
                  aria-describedby={describedBy}
                  {...register('pattern', {
                    onChange: (event: { target: { value: Pattern } }) => {
                      choosePattern(event.target.value)
                    },
                  })}
                >
                  {PATTERNS.map((p) => (
                    <option key={p} value={p}>
                      {PATTERN_TEXT[p]}
                    </option>
                  ))}
                </select>
              )}
            </Field>
            {numberField('pattern_candles', 'Candles in the pattern')}
            {values.pattern === 'mixed' && numberField('misses', 'Candles that may not alternate')}
            {values.pattern === 'tight' &&
              numberField(
                'width',
                'Range at most (average candles)',
                'Like 2: two average candles.',
              )}
            {values.pattern === 'choppy' &&
              numberField(
                'net_share',
                'Net move at most (share)',
                'Like 0.2: a fifth of all the moves.',
              )}
            {numberField('breakout_candles', 'Breakout candles in a row')}
            <Field label="Breakout by" error={errors.breakout_by}>
              {({ id, describedBy }) => (
                <select id={id} aria-describedby={describedBy} {...register('breakout_by')}>
                  <option value="close">their close beyond the range</option>
                  <option value="touch">any part beyond the range</option>
                </select>
              )}
            </Field>
            {numberField(
              'trend_max_candles',
              'Stop opening after (candles of a trend)',
              'Or earlier, at the next consolidation. Empty: only at the next consolidation.',
            )}
          </>
        )}
        <Field label="Pairs" error={errors.mode} {...(modeHelp ? { help: modeHelp } : {})}>
          {({ id, describedBy }) => (
            <select id={id} aria-describedby={describedBy} {...register('mode')}>
              {MODES.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        {everyCandle ? (
          <Field
            label="Open pairs at most"
            error={errors.max_open_pairs}
            help="A pair is open while one of its two trades is running. More open pairs means more at stake at once."
          >
            {({ id, describedBy, invalid }) => (
              <input
                id={id}
                type="number"
                min={1}
                max={50}
                aria-describedby={describedBy}
                aria-invalid={invalid}
                {...register('max_open_pairs', { valueAsNumber: true })}
              />
            )}
          </Field>
        ) : (
          <Field
            label="Pause after a pair (seconds)"
            error={errors.pause_s}
            help="Waited once both trades of a pair have ended; the next pair then opens on the next candle."
          >
            {({ id, describedBy, invalid }) => (
              <input
                id={id}
                type="number"
                min={0}
                max={86400}
                aria-describedby={describedBy}
                aria-invalid={invalid}
                {...register('pause_s', { valueAsNumber: true })}
              />
            )}
          </Field>
        )}
        <Field
          label="Stop after this many pairs"
          error={errors.max_pairs}
          help="Optional. Leave empty for no limit."
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              inputMode="numeric"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('max_pairs')}
            />
          )}
        </Field>
      </fieldset>

      <fieldset>
        <legend>Strategy</legend>
        <Field label="Strategy" error={errors.strategy} {...(help ? { help } : {})}>
          {({ id, describedBy }) => (
            <select id={id} aria-describedby={describedBy} {...register('strategy')}>
              {SESSION_STRATEGIES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        {custom && (
          <PatternField
            value={values.custom_pattern}
            onChange={(text) => {
              setValue('custom_pattern', text)
            }}
            error={errors.custom_pattern?.message}
            saved
          />
        )}
        <p className="help">
          Each pair is a CALL and a PUT at once. The one that wins ends; the one that loses follows
          this strategy until it wins or runs out of steps.
        </p>
        <Field label="Base stake" error={errors.base_stake} help="The first trade of each leg.">
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              inputMode="decimal"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('base_stake')}
            />
          )}
        </Field>
        {custom ? (
          <p className="help">
            The steps follow the pattern: {patternTrades === null ? 'write it above' : `${String(Math.max(patternTrades - 1, 0))} follow-up trades`}.
            One multiplier appears for each.
          </p>
        ) : (
          <Field
            label="Steps"
            error={errors.max_steps}
            help="How many follow-up trades after a loss. One multiplier input appears for each."
          >
            {({ id, describedBy, invalid }) => (
              <input
                id={id}
                type="number"
                min={0}
                max={MAX_STEPS}
                disabled={noFollowUps}
                aria-describedby={describedBy}
                aria-invalid={invalid}
                {...register('max_steps', { valueAsNumber: true })}
              />
            )}
          </Field>
        )}
        {!noFollowUps && fields.length > 0 && (
          <div className="multipliers" role="group" aria-label="Multipliers, one per step">
            {fields.map((field, index) => (
              <Field
                key={field.id}
                label={`Multiplier for step ${String(index + 1)}`}
                error={multiplierErrors?.[index]?.value}
              >
                {({ id, describedBy, invalid }) => (
                  <input
                    id={id}
                    inputMode="decimal"
                    aria-describedby={describedBy}
                    aria-invalid={invalid}
                    {...register(`multipliers.${String(index) as `${number}`}.value`)}
                  />
                )}
              </Field>
            ))}
          </div>
        )}
        <Field
          label="Minimum payout (%)"
          error={errors.min_payout_pct}
          help="A round where the asset pays less than this is skipped, and nothing is sent. 0 turns the check off."
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              type="number"
              min={0}
              max={100}
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('min_payout_pct', { valueAsNumber: true })}
            />
          )}
        </Field>
      </fieldset>

      <fieldset>
        <legend>When to stop</legend>
        <Field
          label="Profit target"
          error={errors.profit_target}
          help="Optional. The session stops opening pairs when its profit reaches this."
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              inputMode="decimal"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('profit_target')}
            />
          )}
        </Field>
        <Field
          label="Loss limit"
          error={errors.loss_limit}
          help="Optional. The session stops opening pairs when its loss reaches this."
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              inputMode="decimal"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              {...register('loss_limit')}
            />
          )}
        </Field>
        <p className="help">
          Stopping never cuts a trade off: no new pair opens, but a chain that is recovering keeps
          going until it wins or runs out of steps. So the loss limit is <strong>not</strong> a cap
          on the loss.
        </p>
        {worst !== null && (
          <div className="worst-case" role="note" aria-label="The most that can be at stake">
            <p>
              <strong>The most that can be at stake.</strong> One pair can have staked up to{' '}
              <strong>{formatMoney(worst.perPair.toFixed(2))}</strong> (both first trades, then
              every step of the leg that keeps losing).
              {worst.pairsAtOnce > 1 && (
                <>
                  {' '}
                  With {worst.pairsAtOnce} pairs open at once, up to{' '}
                  <strong>{formatMoney(worst.together.toFixed(2))}</strong> together.
                </>
              )}{' '}
              This counts stakes only, not what the wins pay back. Make sure your maximum stake
              limits allow the last steps, or the chain ends early.
            </p>
          </div>
        )}
      </fieldset>

      <SimulationFields form={form} values={values} />

      <div className="form-actions">
        <Button type="submit" variant="primary" disabled={formState.isSubmitting}>
          {formState.isSubmitting
            ? 'Saving…'
            : mode === 'create'
              ? 'Create session'
              : 'Save changes'}
        </Button>
        <Button onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  )
}
