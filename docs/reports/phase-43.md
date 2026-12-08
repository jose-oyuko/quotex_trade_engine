# Phase 43 — Simulated strategies beside a real session, on Deriv — Report

**Date:** 2026-12-08
**Status:** Done with open items (your check on your own Deriv account)

## 1. Summary

A Deriv session can now carry up to five **simulations**: other strategies or stakes, trading all through the
window or only after a breakout. One session trades for real; the simulations watch the same live market,
decide what they would have bought and how each trade would have ended, and their profit is shown beside the
real one. They place **no order** and count towards no money, limit or report.

A simulation is an estimate. Each result is shown with how often the same price rule agreed with the run's
own real trades, so you can see how far to believe it.

## 2. What was done

- **Setting one up:** at the bottom of a Deriv session's form, *Compare without trading (optional)*. Each
  simulation has its own strategy, base stake, multipliers and way of opening; the rest is the session's.
- **How a simulation trades:** it runs on a copy of the session scheduler, so pacing, targets, pair limit,
  window, breakout watching and stopping are the same code as the real run. Only the part that sends orders
  is replaced by one that reads the prices (`backend/app/sessions/simulate.py`).
- **Same moments:** where the real session traded the same candle, leg and step, the simulation uses that
  trade's start second and payout. Otherwise it uses the delays measured on this run.
- **Where you see it:** the run's panel (*Compared without trading*), a *Still simulating* panel when the real
  run ended first, and **Compare** on a past run. *Trades* lists each simulated trade with its entry and
  exit price.
- **Stored:** migration 0012 adds the simulations of a session, and tables for their results and trades.
  One new address: `GET /api/v1/sessions/simulations/{id}/trades`.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Decides from prices and sends nothing; the real run's result and chains unchanged | ✅ | `test_other_strategies_are_decided_by_the_prices_and_send_no_order` |
| Takes the real trade's start second | ✅ | `test_the_first_trade_starts_when_the_real_one_did` |
| Own targets, pair limit, breakout; Stop and kill switch stop them; a real target leaves them running | ✅ | `test_engine_simulations.py` (loss limit, breakout, stop, kill switch, "go on after the real run") |
| Missing prices come from history or the chain is marked | ✅ | tests for no price, history, and a gap in the stream |
| A failing simulation costs the real run nothing | ✅ | `test_a_simulation_that_cannot_start_does_not_cost_the_real_run` |
| Stored, private to their owner, shown also on a phone | ✅ | `test_writer.py`, `test_isolation.py`, `test_api_sessions.py`; looked at at 390 px and 1280 px |
| All checks and the whole test suite | ✅ (two speed tests failed in the full run and pass alone) | section 4 |
| Your check on your account | ⏸ | section 7 |

## 4. Checks run

```
$ uv run ruff check . ; uv run ruff format --check . ; uv run mypy
All checks passed! / 368 files already formatted / Success: no issues found in 189 source files
$ npm run api:check
docs/openapi.json is up to date. / src/api/schema.d.ts is up to date.
$ npx vitest run ; npm run lint ; typecheck ; format:check ; build   (dashboard)
634 passed (52 files); no lint or type errors; formatted; built
$ uv run pytest -q --deselect tests/integration/test_reports_performance.py::test_every_report_is_fast_on_100k_trades
1934 passed, 2 failed, 1 deselected in 40:52
$ uv run pytest -q  (the two that failed, alone, twice)
2 passed / 2 passed
$ uv run pytest -q  (every session and simulation test, on the final code)
111 passed (sessions) ; 22 passed (simulations)
```

The two failures are speed limits: publishing an event while the database writer is busy took 5.9 ms (limit
5), and storing 100,000 prices held the program for 128 ms (limit 100). I was running the demo app, a
browser and other tests on the PC during that run; with nothing else going both pass. The left-out test is
the report speed test, which runs over its limit on this PC and does not touch this phase.

The full run started before the last small change (a new run stopping older simulations, with its test).
The session and simulation tests above include it.

## 5. Challenges and how they were resolved

1. **The demo's fake results taught the simulator impossible timing.** — The demo settles a "1-minute" trade
   in seconds, so the measured gap between steps came out negative. — Only delays of 0 to 30 seconds are
   learnt; test added.
2. **On a phone the comparison's first column was crushed into slivers.** — Cells with several lines were laid
   out side by side by the card style. — Each is wrapped so it stays one block; looked at again.
3. **Removing a session's simulations and starting it again would have left the old ones running.** — Found
   while writing the rules down. — A new run now stops them either way; test added.
4. **The list of a simulation's trades failed with an error.** — It used the market page's up/down instead of
   CALL/PUT. — Caught by a test and fixed.

## 6. Deviations from the plan

- **D-92 (new)** records the design.
- Not asked for in so many words: the **list of each simulation's trades** and the **agreement figure**. A
  profit figure with nothing behind it would have to be taken on trust.
- Also corrected: `docs/OPERATIONS.md` still said overlapping sessions are refused (not true since Phase 42).

## 7. Could not be verified

**Not checked: your real Deriv account and its live price stream.** I do not use your logins. Everything ran
on the fake Deriv with made-up prices. So the agreement figure seen in the demo (for example "3 of 6") means
nothing: the fake broker's results are random. On Deriv it should be close to all of them; your 1,587 real
trades agreed with the rule 99.1% of the time.

**What a simulation cannot know:**
- whether Deriv would have refused an order, or answered slowly;
- the exact start second of a trade the real session did not make. One second can change a result, and in a
  deep chain that changes the whole chain;
- your risk limits are **not** applied, so a simulation may stake what your limits would have blocked.

### How to test it yourself

On your PC, nothing reaching a broker (I walked these steps in a headless browser):

1. `npm run build`, then `npm run demo -- --port 8765`; open `http://127.0.0.1:8765`, log in as `demo` /
   `demo-password`.
2. **Sessions → Add a session:** broker *Deriv*, asset `R_75`, *1 minute*, a window that includes now (zone
   `UTC`), *A pair at every candle*, open pairs at most **3**, strategy *Flip every loss*.
3. At the bottom, **Add a simulation** twice: one *Growing flip*; one *Martingale* with *Only after a
   breakout*. **Create session**, then **Start now**.
4. Wait three minutes with the page open. Success: *Compared without trading* shows three rows that fill in
   by themselves; **Trades** lists simulated trades with entry and exit prices. In this demo the real session
   opens more pairs than the simulations, because its fake results arrive within seconds.

On your own Deriv account, on **DEMO**:

1. Update (VPS: `Stop-Service qte`, `npm run backup`, `git pull`, `npm --prefix frontend install`,
   `npm start -- --prepare-only`, `Start-Service qte`), once this is committed and pushed. **Back up first:**
   this version changes the database.
2. Make a Deriv session on `R_75` with small stakes. Add one simulation with **the same strategy and stakes
   as the session** and one with another strategy. Let it run for 20 to 30 minutes.
3. Success: the sentence under the table says the rule agreed on nearly all real trades, and the
   same-strategy simulation's profit is close to the real one. That difference is the error to expect from
   the others. Send me both figures.

## 8. Measurements

- Setting up five simulations when a run starts: median 2.3 ms, most 5.4 ms (20 runs on this PC, fake
  brokers). It happens once, just before the run's first order, with no disk or network wait.
- Telegram signal orders are not touched.

## 9. New dependencies / files of note

No new dependency.
- `backend/app/sessions/simulate.py`: the simulator
- `backend/alembic/versions/0012_simulations.py`
- `backend/tests/integration/test_engine_simulations.py`, `backend/tests/unit/test_simulation_timing.py`
- `frontend/src/features/sessions/SimulationFields.tsx`, `Comparison.tsx`

## 10. Suggestions and open questions

- **Phase 44** (the same on Quotex) waits for your "go on".
- A real session's row shows no "trades won" or "chains lost" (it shows —). They could be added from the
  stored chains.
- The restore command in `docs/OPERATIONS.md` still looks for the backup in the wrong folder (found on
  2026-12-08, not part of this phase); `docs/DEPLOY_VPS_WINDOWS.md` has the working form.

## 11. Git state

Committed and pushed on 2026-12-08, at the owner's request.
