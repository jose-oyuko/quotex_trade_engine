# Phase 45 — The Owner's Custom Strategy with Saved Patterns (D-93)

**Date:** 2026-12-10  
**Branch:** (not committed)  
**Status:** Done — awaiting owner approval

---

## What was done

Implemented a **generalised custom strategy** (`Strategy.CUSTOM`) that lets the owner write the direction of every trade in a chain, and **save it under a name** to reuse later.

- **Pattern format:** one entry per trade (`true` = opposite of the first trade, `false` = same). The first is always `false` because it is the signal's own direction.
- **Primary examples the owner asked for:**
  - `Buy, Sell, Buy, Buy` → `[false, true, false, false]`
  - `Sell, Buy, Sell, Sell` → `[false, true, false, false]` (mirror)
- **Sessions and their simulations** can pick the custom strategy; a Telegram group may not (decision D-93).
- A new **pattern library** (`/api/v1/patterns`) lets the owner create, list, rename and delete named patterns.
- The pattern is **snapshotted** on `group_settings`, `chains`, `simulations`, `backtests` and `StrategySetup` (like the multipliers).

---

## Backend changes

| File | Change |
|------|--------|
| `app/domain/enums.py` | Added `Strategy.CUSTOM = "custom"` |
| `app/engine/strategies.py` | Added `FLIP_STRATEGIES` now includes `CUSTOM`; `check_pattern()` validates a custom pattern; `step_direction()` and `plan_step()` take an optional `pattern` argument |
| `app/engine/chain.py` | `ChainSpec.custom_pattern`, passed through `plan()`, `resume()`, `to_record()` |
| `app/domain/records.py` | Added `custom_pattern` to `GroupSettingsRecord`, `ChainRecord`, `SimulationSpec`, `SimulationRecord`; new `StrategyPatternRecord` |
| `app/db/types.py` | Added `FlagList` (JSON list of bools); extended `SimulationSpecs` to serialise `custom_pattern` |
| `app/db/models.py` | Added `custom_pattern` columns on `group_settings`, `chains`, `simulations`; new `StrategyPattern` table |
| `alembic/versions/0013_custom_strategy.py` | Migration 0013 |
| `app/services/groups.py`, `app/services/sessions.py` | `SettingsValues`, `SessionValues` carry `custom_pattern`; validation uses `check_pattern()` |
| `app/api/schemas/groups.py`, `sessions.py`, `backtests.py` | Strategy fields accept `custom_pattern`; validated against `check_pattern()` |
| `app/api/views.py` | `settings_out()`, `session_out()`, `simulation_out()` include `custom_pattern` |
| `app/engine/manager.py`, `app/sessions/simulate.py` | Pass `settings.custom_pattern` into `ChainSpec` |
| `app/backtest/replay.py`, `app/scripts/backtest.py` | `StrategySetup.custom_pattern`; CLI accepts `custom:BUY-SELL-BUY-BUY:2,2,2` |
| `app/services/patterns.py` | New service: owner-scoped CRUD on saved patterns |
| `app/api/schemas/patterns.py`, `app/api/routers/patterns.py` | REST API: `GET/POST/PUT/DELETE /api/v1/patterns` |
| `app/api/deps.py`, `app/workspace.py`, `app/main.py` | Wired `PatternService` and the patterns router |

---

## Frontend changes

| File | Change |
|------|--------|
| `frontend/src/features/strategies/pattern.ts` | Helpers: `parsePattern()`, `patternFlags()`, `patternText()`, `patternProblem()`, presets |
| `frontend/src/features/strategies/PatternField.tsx` | Reusable component: text input, 4 presets, saved-pattern select/save/delete |
| `frontend/src/features/sessions/sessionSchema.ts` | Added `custom_pattern` to session and simulation zod schemas; `SESSION_STRATEGIES` includes `custom`; auto-derives `max_steps` from pattern length |
| `frontend/src/features/sessions/SessionForm.tsx` | Uses `PatternField` when strategy is `custom`; hides Steps input for custom |
| `frontend/src/features/sessions/SimulationFields.tsx` | Uses `PatternField` for custom simulations |
| `frontend/src/features/groups/groupSchema.ts` | `FLIP_STRATEGIES` includes `custom`; `fromGroup()` maps `custom` → `flip_every_loss` for display |
| `frontend/src/features/backtest/backtestSchema.ts` | Uses `SESSION_STRATEGIES` and `patternFlags()` for custom strategy rows |
| `frontend/src/api/types.ts`, `client.ts`, `queries.ts` | Added `SavedPattern`, `SavedPatternInput`, `usePatterns()`, `api.patterns.*` |

---

## Tests

- Backend: `test_strategies.py` (mirror, validation, errors), `test_migrations.py` (upgrade/downgrade 0013), `test_api_patterns.py` (CRUD), `test_api_sessions.py` (create/read/update with custom, error cases)
- Frontend: `sessionSchema.test.ts`, `SessionFormPage.test.tsx`, `groupSchema.test.ts` — all pass
- Lint/typecheck: `ruff`, `mypy`, `eslint`, `tsc --noEmit` — all pass
- Build: `npm run build` — succeeds

---

## What could not be verified

- Live trading with the custom pattern on a real Quotex/Deriv demo account (needs the owner to run a session with it)
- Backtest replay on the owner's real downloaded prices (the strategy works in the replay code but was not run on real data)

---

## Deviations from the plan

None — the implementation followed the design in the conversation.

---

## Suggestions for the owner

1. **Try the pattern in a session**: Create a session, pick "Custom pattern", type `buy, sell, buy, buy` (or pick the preset), save it as "My four steps", then start the session on demo.
2. **Run a backtest with it**: Add a custom strategy row in the Backtest page and compare it against the others.
3. **Future**: If Telegram groups should also be able to use custom patterns, the group form can be updated to include `PatternField` (currently it shows `custom` as `flip_every_loss` since the strategy itself works).