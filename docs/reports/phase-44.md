# Phase 44 — The same simulations on Quotex — Report

**Date:** 2026-12-09
**Status:** Done with open items (your check on your own Quotex demo account; the pricing rule cannot be proven offline)

## 1. Summary

A **Quotex** session can now carry the same simulations as a Deriv one: up to five other strategies or
stakes, trading all through the window or only after a breakout. They place **no order** and count towards no
money, limit or report; their profit is shown beside the real run's, with how often the price rule agreed with
the run's own real trades.

Quotex is harder than Deriv, so this is an *estimate*, and the page says so. Quotex does not tell how it
decides a trade and gives only candles as history, no ticks. The simulation therefore reads Quotex's live
prices, starts each trade when the real one was acknowledged and ends it on the whole minute (how your own
305 Quotex trades ended), and takes the latest price it knew at that moment as the entry. Whether that
matches Quotex to the second can only be found out on a live account, and the *agreed* figure under the
comparison is how you find out.

## 2. What was done

- **Quotex's live prices:** the adapter follows an asset's ticks (`watch_prices`), makes one price a second,
  and estimates how far Quotex's clock is from the PC's. Only the Quotex adapter touches the library
  (`backend/app/quotex/pyquotex_adapter.py`, `pyquotex_client.py`); the architecture test still passes.
- **When a Quotex trade ends:** `backend/app/quotex/expiry.py` copies the library's own formula (the order's
  expiry is the next whole candle, or the one after when more than half of it has gone) and turns an
  acknowledgement time into where the trade's prices are read and when it ends. A test compares it with the
  library's function over many moments and lengths.
- **The simulator asks the broker how its trades are priced** (`TradePricing`, `backend/app/brokers/base.py`)
  instead of assuming Deriv's rule. Deriv behaves exactly as before (all Phase 43 tests unchanged). Quotex
  uses 1.8 s from deciding a pair to the acknowledgement and 0.95 s from a trade's end to the next step, both
  measured on your trades, until the run has taught its own.
- **Breakout simulations on Quotex** learn the market from the live prices alone (`app/sessions/trend.py`
  works without a price history), from the run's start and again after a reconnect.
- **Rules:** a Quotex session may save simulations (also breakout ones, trade lengths up to 15 minutes). A
  *real* session that opens only after a breakout stays Deriv-only, as before.
- **The form** says plainly that on Quotex a simulation is an estimate, and, when a simulation waits for a
  breakout, that it has no past prices to start from. The "not offered on Quotex yet" text and the disabled
  button are gone.
- **The demo** (`scripts/demo_server.py`) now also feeds made-up prices to the fake Quotex, so a Quotex
  session with simulations can be tried on it.
- Docs: D-93 (`docs/DECISIONS.md`), `DOMAIN.md`, `API.md`, `OPERATIONS.md`, `TROUBLESHOOTING.md`,
  `ARCHITECTURE.md`, `README.md`, `PHASES.md`; the API description in `docs/openapi.json` and the dashboard's
  types were regenerated.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| A Quotex session saves simulations, also breakout ones; a real breakout session stays Deriv-only | ✅ | `test_a_quotex_session_can_simulate_too_but_not_open_after_a_breakout`; frontend `sessionSchema.test.ts`, `SessionFormPage.test.tsx` |
| A simulation sends nothing | ✅ | `test_quotex_simulations_are_decided_by_the_prices_and_send_no_order` (only the real pair's 2 orders reach the fake broker) |
| Starts when the real trade was acknowledged, ends on the whole minute, entry and exit from the stream; a gap is never guessed | ✅ | `test_quotex_first_trade_is_priced_from_the_real_one_and_ends_on_the_minute`, `test_quotex_has_no_history_so_a_gap_in_the_stream_cuts_the_chain` |
| The ending rule is the library's own, also `TIMER` mode and a different clock | ✅ | `tests/unit/test_quotex_prices.py` (14), `test_quotex_library_replay.py` (the library's protocol replayed on a local server) |
| Breakout simulation on Quotex from live prices only | ✅ | `test_a_quotex_breakout_simulation_learns_the_market_from_the_live_prices` (13 of the 20 candles, from the breakout) |
| Agreement with the real trades is shown | ✅ | `test_quotex_rule_is_checked_against_the_real_trades`; seen on the demo ("Checked against this run's real trades…") |
| All checks, whole suites, the build; looked at on the demo, also on a phone | ✅ | section 4; screenshots at 1280 px and 390 px, no sideways scrolling |
| That the rule matches **real** Quotex | ⏸ | section 7 |

## 4. Checks run

```
$ uv run ruff check . ; uv run ruff format --check . ; uv run mypy
All checks passed! / 370 files already formatted / Success: no issues found in 190 source files
$ npm run api:check
docs/openapi.json and src/api/schema.d.ts are up to date.
$ npx vitest run ; npm run lint ; npx tsc --noEmit ; npx prettier --check src ; npm run build
635 passed ; no lint or type errors ; formatted ; built
$ uv run pytest -q --deselect tests/integration/test_reports_performance.py::test_every_report_is_fast_on_100k_trades
1955 passed, 5 skipped, 1 failed, 1 deselected in 34:31
$ uv run pytest tests/unit/test_quotex_prices.py  (the one that failed, alone, 8 times)
5 of 8 runs passed: a real race, found and fixed below (challenge 7); 12 of 12 passed after the fix
$ uv run pytest  (Quotex adapter, replay, connection loss, simulations, contract and architecture tests, after the fix)
142 passed
```

The one failure of the full run was a test I wrote for this phase
(`test_a_new_connection_starts_the_prices_again`); the cause was real (challenge 7). After the fix I
re-ran the suites that touch the changed file, not the whole 35-minute suite again; that is the only part of
the code changed since the full run.

The left-out test is the report speed test, which runs over its limit on this PC and does not touch this
phase (as in Phase 43). Before the full run: sessions, simulations, trend, adapters, contract and
architecture tests together: 187 passed after the refactor, then 59 passed (API sessions and simulations)
with the new Quotex tests, 7 passed (timing, prices tape).

## 5. Challenges and how they were resolved

1. **Quotex's prices are in Quotex's clock, not the PC's.** — The library's ticks carry the server's time, and
   a trade's end is a boundary in that clock. — The adapter estimates the offset from the ticks and applies
   it only to the start of a trade; the end comes from the library's formula in Quotex's own clock. Tested
   with a replay server whose clock is two seconds off.
2. **No tick history on Quotex.** — Deriv's simulations fill gaps from its public history; Quotex has none. —
   A gap ends the chain as *without a price*, never a guess. This is also why a breakout simulation on Quotex
   has to warm up from the run's start (deviation below).
3. **The first trade of every run could not be priced on Quotex.** — Found on the demo: the demo showed
   "cut 2" at once. The prices are followed from the moment a pair is decided, the real order is acknowledged
   a second or two later, and its entry second falls just *before* the first price seen. — A first trade may
   begin up to 2 seconds before the first price and then takes that price (`START_SLACK_S`), only when there
   is no history; unit-tested. Deriv is unchanged (its history fills the gap).
4. **A subtle test hang.** — A new test that waited for prices with a clock that never moves looped forever. —
   Removed that case; the wait is covered elsewhere.
5. **Moving the price-stream members into the shared fake broker** broke nothing: all contract, Deriv and
   Phase 43 tests were re-run (187 passed) before going on.
6. **Port 8765 is reserved by Windows on this PC** (it sits inside an excluded range), so the demo for this
   phase ran on 8777; nothing in the project depends on that port.

7. **A reconnect could go unnoticed by the price follower.** — The full run failed one of my new tests about
   half the time when run alone. The adapter told "a new connection" from "the same one" by its start time;
   on Windows two connections made within a millisecond or so can carry the same time, so the new one was
   not noticed and its prices were not asked for again. In real life a reconnect is seconds later, so this
   was unlikely to bite, but it was a real flaw. — The adapter now counts its connections and compares the
   counts. 12 of 12 runs pass.

## 6. Deviations from the plan

- `PHASES.md` said Quotex's "live **and recent** prices". There are no recent *ticks*: Quotex's library gives
  only candles (and its live tick buffer holds what has arrived since the connection). So no history
  fallback, and breakout simulations start from live prices. Recorded in D-93.
- New decision: **D-93** (`docs/DECISIONS.md`).

## 7. Could not be verified

Everything here needs your live Quotex account (the demo one is fine). Nothing live was run: your `.env` has a
real login and no live script was used as a check.

1. **The shape of the live ticks and the clock difference.** From the library's source the ticks are
   `[asset, time, price]` in Quotex's clock; unconfirmed on a live connection. If the clock estimate is
   wrong the trade start is a second off.
2. **The entry-price convention.** The simulation takes the latest price known when the order was accepted
   (about 0.35 s before the acknowledgement). Quotex may use another moment.
3. **How well it fits your account.** Only the *agreed* figure shows it.

**How to test it yourself (about 15 minutes, on your Quotex *demo* account):**
1. Update and restart (the update adds no migration), log in to Quotex on *Settings*.
2. *Sessions → New session*: broker Quotex, an open asset (for example `EURUSD_otc`), trade length 1 minute,
   a window starting in two minutes and ending in 15, *A pair every candle*, up to 2 open pairs, base 1.00.
3. At the bottom, *Compare without trading → Add a simulation*: another strategy (e.g. Martingale), all
   through the window. Add a second that opens only after a breakout. Save and *Start now*.
4. On the run's panel, *Compared without trading* shows the real result and both simulations. After a few
   real trades look at the line under the table. **Success:** "the price rule gave the broker's own result
   on N of M" with N close to M (above about 90% is good; 99% on Deriv). A lot lower means the Quotex rule is
   off: tell me which trades (their times are in the history) and I adjust it.
5. Open *Trades* of the first simulation: the first trade of each pair should start within about a second of
   the real one, and every entry and exit price should be a plausible price of that asset at those times.
6. The breakout simulation shows "no consolidation yet…" for the first minutes: expected, it has no past
   prices; it opens pairs only after a consolidation and a breakout it has seen itself.

## 8. Measurements

From your own trade history (a read-only copy; nothing was changed or kept in the project):

- Quotex, 305 trades: order sent to acknowledged, median 0.69 s. A trade ends at the next whole minute and
  its result reaches the engine within a second of that (median +0.04 s; 10th–90th percentile −0.45 s to
  +1.02 s). The trade's real length: median 58.84 s. The gap from a trade's end to the next step's
  acknowledgement: median 0.95 s. From deciding a session's first pair to its acknowledgement: median 1.8 s.
- Deriv (Phase 43): 1,587 trades, the rule agreed on 99.1%. For Quotex no such figure exists yet.

## 9. Suggestions (not built)

- After the first live runs, set the Quotex defaults from what the *agreed* figure and the trades show.
- Keeping Quotex's candle history for a *real* breakout session on Quotex (warm-up from past candles instead
  of waiting) would be a separate phase: the library gives candles, not ticks, so the detector's inputs would
  differ from the backtest's.

## 10. Follow-up of 2026-12-09 (asked by the owner after the commit): simulation trades grouped like the history

The list of a simulation's trades was flat, one row per trade. It is now the same shape as the *History* page:
**one row per pair**, with how each side ended (for example "CALL: won at step 2"), the number of trades, a
result badge and the total; opening a row shows each side with its own table of trades (step, direction,
stake, entry → exit, profit).

- Backend: `GET /sessions/simulations/{id}/history` replaces `.../trades` (same owner and 404 rules);
  `backend/app/services/simulation_history.py` builds the entries. A simulation stores trades, not chains, so a
  side's ending is read from its trades: a win, a loss of the last step (`exhausted`), a loss with the next step
  still to come while the simulation runs (`running`), or a loss with nothing after it once the simulation is
  over (`cut`: a price was missing, or it was stopped; the page says both).
- Frontend: `SimulationHistory.tsx`, used by the comparison's *Trades* button; also on a phone.
- Other lists: *Open trades* on the Live page shows what is running now, not history, so it stays flat; the
  backtest's *The chains* list is already one row per chain with its trades inside (but a pair's two sides are
  two rows: see suggestions).
- Checks: new `test_simulation_history.py` (10 tests), the API test with two pairs and three outcomes, a
  frontend test; ruff, mypy, `api:check`, vitest, eslint, tsc, prettier; looked at on the demo at 1280 px and
  390 px.
- Suggestion: show a backtest pair as one row with its two sides, as the history does (it pages by chain
  today, so that needs a change in the backtest's chain list).
