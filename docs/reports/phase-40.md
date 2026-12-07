# Phase 40 — Watch a backtest replay, inside the Backtest page — Report

**Date:** 2026-12-06
**Status:** Done with open items (the owner's own look at the page is the check that matters)

## 1. Summary
You asked to run the consolidation idea yourself and to see it, so you can confirm it does what you expect.
A finished backtest now has an optional **"Watch a run, candle by candle"** panel on the Backtest page (and a
"Watch" button under each run of the comparison). Nothing is loaded unless you ask. You pick the run, a start
time and how long to show (1 to 24 hours; 1 by default), and it plays like a video: the consolidation box
appears when the pattern is complete, the breakout arrow when the breakout is known, a green or red band
while trading is ON, a circle for every pair that opens (grey while it runs, then green or red), a line in
words saying what the system is doing, a log of every event, the running profit and the list of pairs. Play,
Pause, Step, Back, Next event, Next pair, speed and a slider. It shows only what was known at that moment.
Nothing is traded.

**Changed after your feedback (2026-12-06):** it first shipped as its own "Replay" menu page; you rightly
said it belongs in the Backtest tab and should be optional. The page, menu item and route are gone. You also
replayed a run and saw "trades placed once, then stopped". On your real "Deriv Trial" backtest the cause is
the run's session window (14:11 to 14:30 UTC each day: a pair every minute for 19 minutes, then nothing for
the other hours), together with a "pause at every pair" box that was ticked by default. Now the pause is off by
default, the status says when the window closed or opens (in UTC), the default stretch is 1 hour, and rounds in
which no pair opened say why (see 2).

**Added 2026-12-07 (you chose this over a live test, which comes later):** next to **Run the backtest** there
is now **Show the replay when it finishes**, ticked by default. When your backtest finishes, the replay opens
by itself, scrolls into view and starts at the first trade (on the "after a breakout" run when the backtest
compares both). Opening it by hand now also starts at the first trade instead of an empty chart; **Start over**
goes back to the beginning of the stretch to watch the consolidation form. Untick the box to get only the
figures.

## 2. What was done
- **Backend, one endpoint:** `GET /api/v1/backtests/{id}/replay?run=&start=&end=`
  (`backend/app/api/routers/backtests.py`). For a finished backtest's run and a stretch of at most 24 hours
  and 1,500 candles it returns the candles, the consolidations, breakouts and trends found with the
  backtest's own rules, **when the run could open pairs**, and every chain that started in the stretch, with
  every trade (stake, entry, exit, result).
  - "When the run could open pairs" is computed with the backtest's own `trend_spans` for a breakout run, and
    is the session window for an always-on run (`BacktestService.replay_view`,
    `backend/app/services/backtests.py`).
  - `BacktestStore.chains_started_between` (`backend/app/backtest/store.py`) reads the chains by start time
    and only for the person who owns the backtest.
  - No change to how a backtest runs or is stored.
- **Rounds without a pair, with the reason** (new): the endpoint also returns the rounds inside "trading ON"
  in which no pair opened, grouped, with `limit` (as many pairs open as allowed), `stopped` (a profit, loss or
  pair limit of the window) or `no_prices`, plus the run's mode and open-pairs limit (`_skipped` in
  `backend/app/services/backtests.py`). It uses the chains from before the stretch that may still be running.
  Their number equals the backtest's own `skipped_rounds` (test).
- **Frontend, the replay panel** (`frontend/src/features/replay/`; shown by `features/backtest/BacktestResult.tsx`):
  - `replayModel.ts`: everything that is shown, as plain functions of the server's answer and the step (the
    events in words, the status, the boxes, arrows, bands and pair marks, the profit, and where "next event"
    goes). `ReplayPlayer.tsx` holds the playhead; `ProfitLine.tsx` draws the profit; `ReplayPanel.tsx` is the
    picker (Phase 39 style: it says what is missing and focuses the field).
  - The chart (`features/market/CandleChart.tsx`) gained `fit` (keep the view on the last N candles, or on the
    whole stretch) and a grey "running" pair mark.
  - No menu item, route or page of its own.
- **Docs:** `docs/PHASES.md` (Phase 40), `docs/STATUS.md`, `docs/openapi.json` and `frontend/src/api/schema.d.ts`
  regenerated.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Stretch's chains are exactly those that started in it | ✅ | `test_api_backtest_replay.py`: `test_the_stretch_holds_…`, `test_two_halves_hold_every_chain_once` |
| ON spans are `trend_spans`' and never begin before a breakout is known; pairs open inside them | ✅ | `test_trading_is_on_only_after_a_breakout_is_known_…`; and on your real prices (section 8) |
| Always-on run shows the session windows | ✅ | `test_the_stretch_holds_…` |
| Rounds without a pair: reasons, and the count equals the backtest's own | ✅ | `test_rounds_without_a_pair_say_why_…`, `test_a_sequential_run_has_no_skipped_rounds`, `replayModel.test.ts` |
| Another person's, unfinished, too long, wrong run, no time zone are refused | ✅ | `test_a_stretch_that_cannot_be_shown_is_refused`, `test_a_backtest_that_is_not_finished_…`, `test_isolation.py` (404 for another person; the route is in the rules table) |
| Events in time order and never shown before they were known | ✅ | `replayModel.test.ts` (11 tests) |
| Play, Step, Next event, Next pair, Back, Start over; chart gets only the candles up to the playhead | ✅ | `ReplayPanel.test.tsx` (10 tests), `BacktestPage.test.tsx` (optional panel) |
| Whole suites, ruff, mypy, eslint, tsc, prettier, build | see section 4 | |
| Checked on your real prices and looked at in a real browser | ✅ | section 8 |
| Your own look on your screen and phone | ⏸ not verifiable by me | section 7 |

## 4. Checks run

```
$ uv run ruff format --check . / ruff check . / mypy       clean (354 files / 184 source files)
$ npm run api:check                                        up to date
$ uv run pytest (first full run, before the changes after your feedback)
      1835 passed, 1 failed (the list of the API's operations, fixed), 1 deselected (the report speed test)
$ uv run pytest tests/integration/test_api_backtest_replay.py test_isolation.py test_api_backtests.py
      tests/unit/test_openapi.py test_architecture_rules.py        75 passed
$ npx prettier --check . / tsc -b --noEmit / eslint .      clean
$ npx vitest run                                           Test Files 52 passed; Tests 610 passed (2026-12-07)
$ npm run build                                            built
```
The full backend suite was not run again after the last changes (it takes about half an hour); the
files above, which hold every test that touches this code, were. `test_every_report_is_fast_on_100k_trades`
(the report speed limit, already on your open list) fails under load and was left out.

After "Show the replay when it finishes" was added (frontend only), prettier, tsc, eslint, the build and the
610 frontend tests were run again, and one backtest was started from the form in a real browser: the replay
opened by itself on the after-a-breakout run, scrolled into view, at the first trade.

## 5. Challenges and how they were resolved
1. **The first look in a real browser showed a bug the simulated browser could not.** The chart kept
   zooming in to the newest candles instead of holding the stretch in view, so a pair that opened was
   shown only in a 15-minute sliver. Cause: the chart library reports the visible time range clipped to
   the candles that exist so far, and the page re-applied that range after each new candle. Fix: a `fit`
   setting that fixes the view in candle positions (the last 60 candles by default, or the whole stretch).
   Seen fixed in the browser.
2. **An off-by-one in the status line**, found by my own test: at the very moment trading was switched ON
   the status still said OFF. Fixed (`start ≤ time < end`) and tested.
3. **The controls were below the chart**, so on a phone you would scroll back and forth to press Play.
   Moved above the chart.
4. **A wrong number in my own test** (the range of three candles); the test was wrong, not the page.
5. **"Trades placed once, then stopped"** (your report): see the top. The run's window is in the
   backtest's own time zone and the page shows UTC, so a window of 17:11 to 17:30 (UTC+3) appears at 14:11 to
   14:30; the page said nothing about the window. It now does.
6. **A confusing sentence in the log:** "the chain won, −0.92 in all" for a growing-flip chain that ended on
   a win but, by the strategy's own multipliers, did not win back everything. It now reads "the chain ended
   on a win, −0.92 in all". That is a feature of the strategy, not a bug, but it is the kind of thing this
   page makes visible.

## 6. Deviations from the plan
- Candles, the detector's findings, the ON spans and the chains come from **one** endpoint instead of the
  existing candle and scan endpoints plus a new one, so the page cannot disagree with the backtest.
- The ON spans for a stretch are worked out from 100 candles before it (the same warm-up the backtest
  uses), not from the start of the whole period. On your prices this gave exactly the backtest's spans
  (section 8); on prices where it might differ, the difference can only be at the very start of a stretch.
- You asked "to backtest this by myself": **you already could** (Backtest page; the options "after a
  breakout" and the second period). What was missing was seeing it, so that is what this phase adds. The replay
  now sits under the backtest's own result, and is optional.
- No new decision (D-number) was needed.

## 7. Could not be verified
- **Your look on your own screen and phone.** I looked at the real page in a real (headless) browser, logged
  in to a demo copy of the application that used a copy of your stored prices and backtests, at 1280 px and
  500 px wide. Steps for you, on the dashboard (after the server update):
  1. Backtest page → open a finished backtest → **Watch a run, candle by candle** (or **Watch** under a run).
  2. Choose the run "… after a breakout". It opens 30 minutes before its first pair.
  3. Press **Next event**: a consolidation box appears; once more: the breakout arrow and the green band;
     **Next pair**: a pair opens. Press **Play**; tick "Pause when a pair opens" to stop at each one.
  4. Check each thing against what you expect: Is that a consolidation by your definition? Did trading
     start only after the breakout? Did the pairs open only while the band was on?
  Tell me what looks wrong, on which time, and what you expected.
- Only what a backtest can show: it cannot show Quotex (no price history there) and it uses Deriv's prices.
- The live Phase 32 question (trading these live) is not touched.

## 8. Measurements
On a copy of your real database, backtests 6 (1-minute) and 7 (5-minute): 24 stretches of 3 hours each per
run, on the two "after a breakout" runs of period 1.

| | 1-minute (backtest 6) | 5-minute (backtest 7) |
|---|---|---|
| Stretches compared | 48 | 48 |
| ON spans different from the backtest's own | 0 | 0 |
| Chains starting outside an ON span | 0 of 6,804 | 0 of 1,314 |
| Time for one stretch | 0.03 to 0.06 s | not measured |

(The backtest's own spans were recomputed over the whole period with the same code and compared with the
endpoint's.)

## 9. New dependencies / files of note
No new dependency. New: `backend/tests/integration/test_api_backtest_replay.py`,
`frontend/src/features/replay/` (`ReplayPanel`, `ReplayPlayer`, `ProfitLine`, `replayModel`, `replayFixture`,
two test files). The helper scripts I used to check on your real data are in my scratch folder, not in the
repository.

## 10. Suggestions and open questions
- **Later, as you said: a live test on prices as they arrive** (candles built from Deriv's stream, the
  detector run live, the trades it would open shown without placing them, or on demo). It would be its own
  phase, planned before it is built.
- **Showing session windows in the backtest's own time zone** (not only UTC) on the replay: today times are
  UTC everywhere; the window is described in UTC in the status.
- **Your own "where I see a consolidation"**: marking by hand on the chart and having the backtest trade
  after *your* breakout, to compare your eye with the detector. You declined this for now; it is the natural
  next step if the detector and your eye disagree in the replay.
- **A Playwright test run** against the running application would catch layout slips (like the zoom bug)
  that jsdom cannot; still not added.

## 11. Git state
The agent made no commits while building. Committed on 2026-12-07 when you asked, and pushed the same day.

## 12. Update steps for the server
Back up, `git pull`, `docker compose up -d --build` (see `docs/DEPLOY_VPS_DOCKER.md`, "Updating to new
code"). Phases 34 to 40 are not on the server yet.
