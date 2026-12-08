# Phase 42 — Several sessions at once — Report

**Date:** 2026-12-08
**Status:** Done with open items (your check on your own account)

## 1. Summary

Trading sessions can now run at the same time, so you can put two strategies, or breakout trading and
all-through-the-window trading, on the same minutes of the live market. Each has its own result. They share
your account, so the kill switch and your risk limits count all of them together.

This is the first of three phases for comparing strategies live. Phase 43 (simulated strategies that place
no orders, Deriv) and Phase 44 (the same on Quotex) wait for your "go on".

## 2. What was done

- **Windows may overlap**, and *Start now* works while other sessions run. A session still has only one run
  at a time.
- **Each run is separate:** targets, loss limit, maximum pairs, counters, chains, market watch, Stop.
- **Shared:** kill switch, balance, max stake, exposure, concurrent trades, daily limits. Switching demo/real
  or switching a broker off is refused while any session uses it.
- **No session waits for another:** the scheduler now reads each asset ahead of time in the background, so a
  slow broker answer for one cannot make another miss its start.
- **Sessions page:** a panel for every running session, and a *Running side by side* table (strategy, how it
  opens pairs, pairs, skipped, profit) when there are two or more.
- The order path is unchanged. No database change.

Main files: `backend/app/sessions/scheduler.py` (one run per session instead of one run in all),
`backend/app/services/sessions.py` (overlap check removed), `frontend/src/features/sessions/SessionsPage.tsx`.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Two sessions with the same window both trade at its start, also on one asset; results apart | ✅ | `test_engine_many_sessions.py` |
| Stopping one, or its target, leaves the other trading; kill switch and engine stop end all | ✅ | `test_engine_many_sessions.py`, `test_api_sessions.py` |
| A broker slow for one asset does not delay the other's first pair | ✅ | `test_a_slow_broker_for_one_asset_does_not_delay_the_other_session` |
| Both runs carry on after a restart | ✅ | `test_both_runs_carry_on_after_a_restart` |
| Order path unchanged, no migration | ✅ | under `app/engine/` only the two checks of "is a session running" and an error's description changed |
| All checks and the whole test suite | ✅ (one speed test left out) | section 4 |
| Self-test on the demo | ✅ | section 7 |
| Your check on your account | ⏸ | section 7 |

## 4. Checks run

```
$ uv run ruff check . ; uv run ruff format --check . ; uv run mypy
All checks passed! / 364 files already formatted / Success: no issues found in 188 source files
$ uv run pytest -q --deselect tests/integration/test_reports_performance.py::test_every_report_is_fast_on_100k_trades
1905 passed, 1 failed, 1 deselected in 36:37
$ uv run pytest -q  (API description and session tests, on the final code)
110 passed
$ npm run test ; lint ; typecheck ; format:check ; build   (dashboard)
623 passed (52 files); no lint or type errors; formatted; built
```

The one failure in the full run was the check that `docs/openapi.json` matches the code: a description
was edited while the run was going. It passes on the final code. The left-out test is the report speed
test, which runs over its limit on this PC and does not touch this phase.

## 5. Challenges and how they were resolved

1. **Two sessions starting together could have cost one its start.** — The scheduler waited for one asset to
   be read before looking at the next window, and gives up on a window more than 5 seconds old. — Assets are
   now read in the background; test added.

## 6. Deviations from the plan

- **D-91 (new)** replaces the "one session at a time" rule of D-71, D-73 and D-77, as you asked.
- The side-by-side table was not asked for in so many words; it is there to serve the comparing.

## 7. Could not be verified

**Not checked:** several sessions on your real Quotex or Deriv account. I do not use your logins.

**On Quotex, two sessions are not a perfectly equal race.** Quotex takes orders one at a time (D-27), so on
the same candle the second session's orders go out after the first's. How much later depends on how fast
Quotex answers each order; I could not measure it. With several sessions the last orders of a candle may
start noticeably late. On Deriv orders go out together.

**Self-test on the demo** (fake Quotex, made-up results): two sessions on EURUSD, flip and martingale, were
started together; both opened a pair every minute; starting one again was refused in words; stopping *Flip*
left *Martingale* trading. The Sessions page was looked at at 1280 px and 390 px.

### How to test it yourself

On your PC, nothing reaching a broker:

1. `npm run build`, then `npm run demo -- --port 8765`; open `http://127.0.0.1:8765`, log in as `demo` /
   `demo-password`.
2. **Sessions → Add a session**, twice: *Quotex*, `EURUSD`, 1 minute, the same window including now (zone
   `UTC`), *A pair at every candle*, with different strategies.
3. Press **Start now** on both. Success: two panels, the side-by-side table, and profits that change on
   their own. Press **Stop…** on one: the other carries on.

On your own account, on **DEMO**:

1. Update (VPS: `Stop-Service qte`, `npm run backup`, `git pull`, `npm start -- --prepare-only`,
   `Start-Service qte`), once this is committed and pushed.
2. Run two sessions with small stakes on the same asset and window. Success: both show their own result, and
   History shows both runs' chains. On Quotex, compare the start times of the two sessions' trades in
   History: that gap is the unfairness described above.
3. If you have an exposure or concurrent-trade limit, raise it to the total of the sessions, or one will
   refuse the other's orders.

## 8. Measurements

None new. Before this phase, your 1,587 real Deriv demo trades of 17–22 November were compared with the
backtest's rule: given the real start second it agreed on 99.1%; one second off, on 95–97%.

## 9. New dependencies / files of note

No new dependency.
- `backend/tests/integration/test_engine_many_sessions.py`

## 10. Suggestions and open questions

- There is no maximum number of sessions. If you often run many on Quotex, a limit may be worth having.
- The restore command in `docs/OPERATIONS.md` looks for the backup in the wrong folder (found on 2026-12-08,
  not part of this phase); `docs/DEPLOY_VPS_WINDOWS.md` has the working form.

## 11. Git state

Committed and pushed on 2026-12-08, at the owner's request.
