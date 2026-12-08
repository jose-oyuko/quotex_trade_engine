# Phase 32 — Trend sessions live — Report

**Date:** 2026-12-07
**Status:** Done with open items (your check on the Deriv demo)

## 1. Summary

A session can now be set to open pairs **only after a breakout**: it watches the market live, waits
through a consolidation, trades while the trend that follows it is on, and waits again. The Sessions and
Live pages say what the market is doing. It uses the same detector as the Market and Backtest pages.

**Before you use it:** your own backtests (Phase 31, two weeks of Volatility 75 (1s)) did not show that
this does better than opening all through the window. It was built because you asked for it (decision
D-90), not because the figures supported it. Start on the demo.

## 2. What was done

**The choice** (session form): *Open pairs: all through the window* (as before, still the default) or
*only after a breakout*, with the pattern, its candles, the breakout settings and "stop opening after N
candles of a trend" (20; empty for no limit). Existing sessions did not change.

**How it sees the market**
- When the run starts, the last 100 candles are read from Deriv's public price service, then Deriv's live
  price stream is followed (`backend/app/sessions/trend.py`).
- `backend/app/market/watch.py` turns prices into candles of the trade length and gives them to the
  detector one by one: *consolidating* (with its range), *trending up/down*, or still waiting.
- `backend/app/sessions/scheduler.py` asks before each round. No trend: no pair, and it waits for the
  next candle (this does not count as a skipped round).
- Stakes, strategy, targets, maximum pairs, Stop, kill switch, limits and demo/REAL are exactly as for
  any session. Nothing was added between deciding a trade and sending it.

**It opens nothing when it cannot be sure:** prices still being read, the candle that just ended not
complete, no price arriving, or just after a reconnect (the recent prices are read again).

**Elsewhere**
- Database migration `0011` (three new columns on sessions).
- Copying a session into the Backtest form now carries this choice and its settings.
- The demo has a made-up live price stream, so you can try it without Deriv.
- A small fix found on the way: `npm run demo` crashed on start when the demo database held more than
  one account.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Live says "may open" at exactly the backtest's moments, all patterns | ✅ | `test_market_watch.py::test_it_opens_at_exactly_the_moments_a_backtest_opens` (15 cases) |
| No pair before the breakout, pairs in the trend, none after; waiting is not "skipped" | ✅ | `test_engine_trend_sessions.py` |
| Silent stream, reconnect, failed read open nothing until read again | ✅ | `test_engine_trend_sessions.py` |
| Prices followed only while needed; order path untouched | ✅ | `test_prices_are_followed_only_while_a_run_needs_them`, `test_a_session_that_opens_all_through_its_window_never_asks_for_prices` |
| Quotex, or trades over 15 minutes, refused with the reason | ✅ | `test_api_sessions.py`; seen on the demo |
| Existing sessions unchanged by the migration | ✅ | `test_migrations.py` |
| All checks and the whole test suite | ✅ (one speed test left out) | section 4 |
| Self-test on the demo | ✅ | section 7 |
| Your check on the Deriv demo | ⏸ | section 7 |

## 4. Checks run

```
$ uv run ruff check . ; uv run ruff format --check . ; uv run mypy
All checks passed! / 363 files already formatted / Success: no issues found in 188 source files
$ uv run pytest -q --deselect tests/integration/test_reports_performance.py::test_every_report_is_fast_on_100k_trades
1899 passed, 1 deselected in 21:28
$ uv run pytest -q  (engine, session, market watch and OpenAPI tests, on the final code)
221 passed
$ npm run test ; lint ; typecheck ; format:check ; build ; api:check   (dashboard)
620 passed (52 files); no lint or type errors; built; API files up to date
```

The full backend run started before the fix of challenge 1; the 221 tests were run after it, with the
fix's own new test. The left-out test is the report speed test, which runs over its limit on this PC and
does not touch this phase.

## 5. Challenges and how they were resolved

1. **15-minute trades would have lost their first candle.** — Reading 100 candles from the real Deriv
   took 23 s (EUR/USD) to 40 s (Volatility 75 (1s)), and the session only waited 20 s. It would then
   have waited 15 minutes for the next candle. Found by reading the real public service, not by the
   tests. — Now it waits up to a tenth of a candle (90 s for 15-minute trades); test added, and seen to
   fail before the fix. — Remaining: that first pair can start some seconds after the candle does.
2. **"No limit" was saved as 20.** — The database default replaced an empty trend limit. — The default
   was removed; the migration gives existing sessions 20 once.
3. **Re-reading while disconnected.** — The first version read prices again while the broker was still
   away. — It now waits for the connection.

## 6. Deviations from the plan

- **D-90 (new, amends D-85):** built although Phase 31 did not support it, on your decision.
- The old Phase 32 text said "the price stream it already follows"; recent prices are also needed at the
  start, so they are read from the public service first.
- Trade lengths are limited to 15 minutes (as I told you before starting).

## 7. Could not be verified

**What was checked for real:** reading the recent prices from Deriv's public price service (no login)
for Volatility 75, Volatility 75 (1s) and EUR/USD, through the session's own code: all read and gave a
market state.

**Not checked:** a trend session on your Deriv account, that is, Deriv's live price stream feeding it
and real orders. I do not use your login.

**Self-test on the demo** (made-up prices, no real broker): a session was created and started; it showed
*trending, too old*, then *consolidating between 966.07 and 978.41* with no pairs, then *trending down*
with a pair at every candle until a new consolidation appeared (10 pairs, then none), and later traded a
second breakout (15 pairs in the run). Quotex was refused in words. The screens were looked at at 1280 px and
390 px.

### How to test it yourself

On your PC, with made-up prices (nothing can reach a broker):

1. `npm run build`, then `npm run demo -- --port 8765`; open `http://127.0.0.1:8765`, log in as `demo` /
   `demo-password`.
2. **Sessions → Add a session.** Broker *Deriv*, asset `R_75`, trade length *1 minute*, a window that
   includes now (zone `UTC`), **Open pairs: Only after a breakout**, pairs *A pair at every candle*.
3. Press **Start now**. The Sessions and Live pages show the market state. Pairs appear only while it
   says *Trending*; a breakout can take some minutes.
4. Press **Stop…** when done.

On the Deriv demo (the real check):

1. If your app is running, stop it (Ctrl+C) when nothing is trading. Run `npm run backup`, then
   `npm start` (it updates the database by itself). Make sure the badge says **DEMO**. Until this restart
   the app on port 8000 serves the new dashboard with the old program, so editing sessions there can fail.
2. Make the same session, small stake, with a profit target and a loss limit.
3. Success: it reads prices in a few seconds, shows a state that matches what you see on the **Market**
   page for the same asset and settings, and trades only while *Trending*.

## 8. Measurements

Reading the recent prices from Deriv's public service, once each, on this PC:

| Asset, trade length | Time |
|---|---|
| Volatility 75, 1 min | 2.5 s |
| Volatility 75 (1s), 1 min | 3.3 s |
| EUR/USD, 15 min | 22.7 s |
| Volatility 75 (1s), 15 min | 39.5 s |

## 9. New dependencies / files of note

No new dependency.
- `backend/app/market/watch.py` — the detector on live prices: may a pair open now?
- `backend/app/sessions/trend.py` — reads the recent prices and follows the live ones for one run.
- `backend/alembic/versions/0011_trend_sessions.py`
- `frontend/src/features/sessions/MarketState.tsx`, `frontend/src/features/live/MarketPanel.tsx`

## 10. Suggestions and open questions

- Run it on the demo for some days and compare with a window session on the same asset before any real
  money; the History and Reports pages can filter by session.
- The server is not updated. It needs a backup first, because the database changes.

## 11. Git state

Committed and pushed on 2026-12-08, at the owner's request. The server was not updated.
