# Phase 35 — One engine per person — Report

**Date:** 2026-12-02
**Status:** Done with open items (the real cost of a connected engine, and the update on your server,
are yours to check: section 7)

## 1. Summary

Each person's trading engine now runs independently of everybody else's, and there are tests with two
engines running side by side to prove it: each one's signals become orders on their own broker only,
stopping, switching off or breaking one engine leaves the other trading, a restart brings both back,
and a busy neighbour does not slow an engine down (signal to order: 0.27–0.41 ms with one engine busy,
0.38–0.48 ms with two). While building it I found and fixed a real problem: a person who had stored no
login of their own would have traded on **your** accounts, because the engine filled the gaps from the
server's `.env` and the data folder's session files. Those are now the admin's alone. A new setting,
`MAX_RUNNING_ENGINES` (4 unless you change it), refuses one more engine with a sentence that says why.
Only your account exists, so nothing changes for you today.

## 2. What was done

**The leak that had to be closed** ([logins.py](../../backend/app/engine/logins.py), [workspace.py](../../backend/app/workspace.py))
- The engine was built from the server's settings with the person's stored logins laid over them. For
  anybody who stored nothing, what showed through was the admin's: Quotex, Deriv and Telegram logins from
  `backend/.env`, and the Telegram and Quotex session files in the data folder.
- `person_settings()` gives the admin the settings as they are, and anybody else the same settings with
  every one of those logins removed and a folder of their own (`data/people/<id>`) in place of the data
  folder. It is used for the engine, the login pages (Telegram, Quotex, Deriv) and the engine page, which
  now says "missing" to a person instead of "from .env".

**The limit on running engines** ([controller.py](../../backend/app/engine/controller.py), [workspace.py](../../backend/app/workspace.py), [config.py](../../backend/app/core/config.py))
- `MAX_RUNNING_ENGINES` (default 4, 1–64), documented in `.env.example`.
- Checked at the moment an engine starts, with nothing awaited between the check and the state change, so
  two starts at once cannot both take the last place. A refusal is `409 engine_limit_reached`, the
  engine page shows the sentence ("This server runs at most N engines at the same time ... ask the admin
  to raise MAX_RUNNING_ENGINES"), and the engine stays *wanted*, so it comes back when there is room.
- At start-up the engines left running come back in the order of the accounts until the limit is reached.
- Restarting your own engine never counts it twice.

**Checked, nothing to change**
- Nothing on the engine side is shared between people: no module-level state (only constant tables), no
  lock, no queue. The Quotex client already uses a private folder per connection.
- The REAL switch already asked for the password of the person who asks, and the permission is stored per
  person; tests now show it.

**Tests** — 11 new in [test_two_engines.py](../../backend/tests/integration/test_two_engines.py) plus 4 in
the logins unit tests and 1 for the setting (16 in all); the test helpers gained `add_person` and `parts_of`.

**Docs:** ARCHITECTURE ("Engines"), API, FAILURE_MODES (2 rows), OPERATIONS ("Several people"),
DECISIONS (D-87 settled in Phase 35), `.env.example`.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Two engines on fake brokers and Telegram, side by side: each one's signals become orders on their own fake broker only | ✅ | `test_each_persons_signals_become_orders_on_their_own_broker_only` (also checks each person's Trades page) |
| Stopping one leaves the other trading | ✅ | `test_stopping_one_engine_leaves_the_other_trading` |
| The kill switch of one leaves the other trading | ✅ | `test_a_kill_switch_stops_only_its_own_persons_orders` |
| Breaking one leaves the other trading | ✅ | `test_a_failure_in_one_engine_does_not_reach_the_other` (their broker library raises on every order) |
| A restart recovers both | ✅ | `test_a_restart_recovers_every_engine_and_nobody_gets_anothers_data` (an open trade for each; after the restart both engines run and each person's chains are their own) |
| Signal-to-order time with two engines busy is no worse than with one | ✅ | `test_a_second_busy_engine_does_not_slow_the_first`: 0.41 → 0.48 ms and 0.27 → 0.38 ms in two runs (section 8) |
| Person B switching to REAL needs B's password, not the owner's, and changes nothing for the owner | ✅ | `test_real_money_needs_the_persons_own_password_and_changes_nothing_for_others` |
| The limit: one more is refused with a sentence | ✅ | `test_one_more_engine_than_the_limit_is_refused_with_a_sentence`, `test_two_starts_at_once_cannot_both_get_the_last_place`, `test_at_start_up_only_as_many_engines_as_the_limit_come_back` |
| A person with no login of their own does not get the admin's | ✅ (added) | `test_the_settings_of_the_server_are_the_admins_logins_nobody_elses`, 4 unit tests of `person_settings` |
| Memory of one, two and four engines measured | ⚠️ partly | On fakes (section 8); a connected engine could not be measured without real logins |
| The whole backend suite and the frontend checks | see section 4 | |
| Several real Quotex, Deriv or Telegram logins at once from the server | ⏸ not verifiable by me | Section 7 |

## 4. Checks run

```
$ uv run ruff check . && uv run ruff format --check . && uv run mypy
All checks passed! / 335 files already formatted / Success: no issues found in 172 source files
$ uv run pytest -q          (whole backend suite)
1745 passed in 899 s (0:14:58), 0 failed
  (an earlier full run, before I removed one of my own tests, had 1745 passed and 1 failed: see section 5, 3)
$ uv run pytest -q tests/integration/test_two_engines.py tests/unit/test_tasks.py     (the order that failed once)
14 passed
$ npm run api:generate      (nothing changed: no route or model was touched)
```

The frontend was not touched in this phase; its checks passed with Phase 34 and nothing in it moved.

## 5. Challenges and how they were resolved

1. **The admin's logins would have leaked to the second person.** Found by reading how the engine's
   settings are built, before writing the tests. *Resolution:* `person_settings` (above), with unit tests
   and an end-to-end test that looks at the settings the engine builder receives for each person.
2. **A benchmark that the system refused.** My first speed test sent the same signal over and over; the
   pipeline's duplicate guard (5 minutes) rightly ignored the repeats. *Resolution:* each benchmark signal
   has a trade length of its own.
3. **A test that polluted another.** My first version had a test that made the task supervisor log an
   error before `tests/unit/test_tasks.py` ran; the supervisor's logger then kept the application's logging
   set-up and that unit test could not capture it (`1745 passed, 1 failed` in the first full run, passing
   alone). The test added nothing the supervisor's own test does not prove, so I removed it and re-ran the
   exact order that failed.
4. **Fakes cost nothing, so they say little about memory.** See section 8.

## 6. Deviations from the plan

- **Memory** was measured in one process on fakes (and the libraries separately), not with `docker stats`
  on the real image: a real engine needs real logins, which I cannot use here. What I could not measure is
  said in section 7.
- **Added beyond the plan:** `person_settings` (the leak above); the setting was added to `.env.example`
  and the operations guide, as the plan's docs line asks.
- **Nothing was changed in the dashboard:** the refusal reaches a person through the engine page's
  existing "why it could not start" line and the API error.
- **No new decision IDs;** D-87 gained a "settled in Phase 35" note.

## 7. Could not be verified

- **A connected engine's real cost, and several real engines at once.** Quotex, Deriv and Telegram clients
  only use memory (and threads, sockets) once connected, which needs real logins. Steps for you the first
  time a second person's engine runs on the server, and what means success:
  1. `docker stats --no-stream` with only your engine running; write down the `app` memory.
  2. Start the second person's engine; wait a minute; `docker stats --no-stream` again.
  3. The difference is one engine's cost. **Success:** the server is not using swap heavily (`free -h`)
     and `docker compose ps` stays healthy. If the difference is large (over about 100 MB), lower
     `MAX_RUNNING_ENGINES` or move to a bigger Linode, and tell me the numbers.
- **The update on your server.** Nothing in this phase touches the database; `git pull && docker compose
  up -d --build` is enough. With only your account, `MAX_RUNNING_ENGINES` is never reached.
- **Quotex from the server** for several people at once (Cloudflare has blocked that address before).

## 8. Measurements

- **Signal to order** (the engine's own clock, from the signal's arrival to the order being sent), median
  over 40 trades, on fake brokers, two runs:

  | | one engine busy | two engines busy |
  |---|---|---|
  | run 1 | 0.41 ms (worst 0.83) | 0.48 ms (worst 0.99) |
  | run 2 | 0.27 ms (worst 0.50) | 0.38 ms (worst 0.80) |

  "Busy" means the second engine takes a signal at the very same moment. The extra 0.1 ms is the second
  engine's own work happening on the same thread; nothing waits for anything else.
- **The existing loopback benchmark** (`place_order` send to ack against a local Quotex server, 20 orders):
  median **1.9 ms**, max 2.4 ms in this phase's full run (it was 2.1 ms in Phase 33). It tests one
  connection, so it does not change with the number of engines.
- **Memory, application with N engines on fakes** (private memory after 20 trades each, one fresh process
  per N, twice): 0 engines 123.4 MB, 1 engine 124.6–125.1 MB, 2 engines 124.5–124.9 MB, 4 engines
  124.6–125.0 MB. An engine's own state is about **1 MB**. The real libraries (Telegram, Quotex) are
  loaded once, about **46 MB**, shared by everybody, and a client that is not connected costs nothing
  (they are created lazily). The part I could not measure is what a *connected* one adds.

## 9. New dependencies / files of note

No new packages.
- Changed: [engine/logins.py](../../backend/app/engine/logins.py) (`person_settings`),
  [engine/controller.py](../../backend/app/engine/controller.py) (the check at start),
  [workspace.py](../../backend/app/workspace.py), [api/deps.py](../../backend/app/api/deps.py),
  [core/config.py](../../backend/app/core/config.py), [engine/errors.py](../../backend/app/engine/errors.py),
  [api/errors.py](../../backend/app/api/errors.py), `.env.example`, 5 docs.
- New: [test_two_engines.py](../../backend/tests/integration/test_two_engines.py), `docs/reports/phase-35.md`.

## 10. Suggestions and open questions

- **Move your own logins out of `.env`** into the dashboard store (`npm run env:import` does it). They
  would then be in the encrypted store like everybody's, and `.env` would hold no broker login at all; the
  server's logins being "the admin's" would then be true by construction, not by a rule.
- **Phase 36's Users page** should show the admin "engines running: N of M", so the limit is visible
  before somebody is refused.
- **Quotex for several people from one address** is a risk worth knowing about: Deriv is the safer broker
  for invited people.
- **Telegram for several people:** each person needs their own Telegram API id and hash (from
  my.telegram.org) and phone number, as you did. Phase 36's "getting started" guide should say so.

## 11. Git state

**No commits were made for Phase 35** (Phase 34 is committed and pushed: `5cb9edf`). Changed and new files
(`git status --short`):

```
 M .env.example
 M backend/app/api/deps.py
 M backend/app/api/errors.py
 M backend/app/core/config.py
 M backend/app/engine/controller.py
 M backend/app/engine/errors.py
 M backend/app/engine/logins.py
 M backend/app/workspace.py
 M backend/tests/api_support.py
 M backend/tests/unit/test_config.py
 M backend/tests/unit/test_engine_logins.py
 M docs/API.md
 M docs/ARCHITECTURE.md
 M docs/DECISIONS.md
 M docs/FAILURE_MODES.md
 M docs/OPERATIONS.md
 M docs/STATUS.md
?? backend/tests/integration/test_two_engines.py
?? docs/reports/phase-35.md
```
