# Phase 41 — The trade history, one row per chain — Report

**Date:** 2026-12-07
**Status:** Done with open items (your own look at the page)

## 1. Summary
The History page now shows one row per chain as you described it: the opening buy and sell and every recovery
after them, sorted by the time it started, with the total profit or loss and how each side ended ("CALL: won
at step 5", "PUT: won at step 1"). Click a row to see every trade, one table for each side. On your history,
1,020 stored chains become 545 rows. Nothing changes in how trades are placed or stored.

## 2. What was done
- **What counts as one row** (`backend/app/services/history.py`):
  - a trading session's pair: both sides, found by the session run and pair number;
  - a Telegram flip group's opposite pair (D-70): the database does not mark it, so it is recognised by the
    rule that allowed it (opposite direction, same asset and group, started while the first was running);
  - any other signal: its own chain.
- **One endpoint**, `GET /api/v1/history` (`backend/app/api/routers/history.py`). The database groups the
  session pairs itself; Python only handles the page being shown (and the signals' chains).
- **The page** (`frontend/src/features/history/`): the rows, the opening and closing, and the words for how
  a side ended (`historyText.ts`). It refreshes as trades happen, like before.
- **The "Result" filter changed meaning:** it was one trade's result (won, lost, …); it is now how the whole
  row ended: **Profit, Loss, Break even, Running, Result unknown, Not placed**.
- **Phone layout:** the code that turns tables into cards now reads only a table's own rows, because a
  trades table sits inside a history row (`frontend/src/app/useStackedTables.ts`).

The single-trade list (`GET /trades`) is still there; the Live page uses it. The Reports page's CSV download
still has one line per trade.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Every chain in exactly one row; totals add up; newest first | ✅ | your real history, section 8; `test_api_history_grouped.py`, `test_history_grouping.py` |
| Filter agrees with the row | ✅ | `test_the_filter_agrees_with_what_each_row_says`; section 8 |
| Never another person's rows | ✅ | `test_isolation.py` |
| Does not hold the engine's thread for long | ✅ | section 8 |
| Phone | ✅ in a headless browser at 390 px | your own phone not checked |
| Whole suites and checks | ✅ | section 4 |
| Your own look | ⏸ not verifiable by me | section 7 |

## 4. Checks run

```
$ uv run ruff format --check . / ruff check . / mypy       clean
$ npm run api:check                                        up to date
$ uv run pytest (all but the report speed test)            1857 passed, 1 deselected
$ npx prettier --check . / tsc -b --noEmit / eslint .      clean
$ npx vitest run                                           Test Files 52 passed; Tests 611 passed
$ npm run build                                            built
```
`test_every_report_is_fast_on_100k_trades` (already on your open list) fails when the PC is busy and was
left out.

## 5. Challenges and how they were resolved
1. **The first version would have slowed the engine as history grew.** It read every chain into Python on
   each refresh, on the same thread that sends orders: about 1 second at 50 times your history. The database
   now does the grouping of session pairs; the longest hold at that size is 0.075 s. The remaining part grows
   only with the signals' chains.
2. **The two sides of an opposite pair could swap places** when both signals were stored at the same moment
   (found by a test). A tie now shows CALL first.
3. **The open/close arrow showed as a box with "B8"** (a slip while writing the style). Only the real browser
   showed it; fixed and looked at again.
4. **Found after the commit** (a test that failed about 1 run in 10): two opposite chains stored with the
   same start time, one of which also ended in that instant, showed as two rows. Fixed the same day;
   `test_two_that_start_in_one_instant_are_a_pair_even_if_one_ends_in_it`. No stored chain on your PC was
   affected.

## 6. Deviations from the plan
None. No new decision (D-number) was needed.

## 7. Could not be verified
- **Your look on your screen and phone.** Restart the app, open **History**: each pair should be one row.
  Click one with several trades and check the steps against what you remember. If a row groups trades that
  you think are separate, or the other way round, tell me its time.
- The page was looked at in a headless browser with a copy of your history (logins removed, copy deleted
  afterwards).

## 8. Measurements
On a copy of your real database (1,020 chains, 1,910 trades):

| | |
|---|---|
| Rows | 545: 462 session pairs, 12 opposite pairs (one of them with three chains), 71 single chains |
| Chains in rows | 1,020, each once |
| Profit over all rows / over all stored trades | 202.12 / 202.12 |
| By result | 508 profit, 8 loss, 23 result unknown, 6 not placed |
| Longest hold of the engine's thread per step | about 0.015 s (the timer's own resolution), except 0.037 s once |

With the history multiplied by 50 (51,000 chains, 95,500 trades): a first page takes 0.7 to 1.2 s in all,
of which the longest hold of the engine's thread is 0.075 s; filtering by result takes up to 4 s.

## 9. New dependencies / files of note
No new dependency. New: `backend/app/services/history.py`, `backend/app/api/routers/history.py`,
`frontend/src/features/history/historyText.ts`, `backend/tests/unit/test_history_grouping.py`,
`backend/tests/integration/test_api_history_grouped.py`.

## 10. Suggestions and open questions
- **A row that reads "Profit" can include a side that lost** (the other side's win was larger). The row
  shows both, so this is visible; tell me if you would like losing sides marked in red.
- **If your history grows very large** and filtering feels slow, an index on the session columns would help
  (a small database change).
- **The same view on the Live page** for chains that are running now, if you would like it.

## 11. Git state
Committed and pushed when you asked, together with Phase 40 (`0df0585`).
