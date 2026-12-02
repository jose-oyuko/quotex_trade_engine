# Phase 34 — Every record belongs to a person — Report

**Date:** 2026-12-02
**Status:** Done with open items (one speed test sits at its limit on this PC; the update on your
server is yours to run: section 7)

## 1. Summary

The application is now built for several people. Every group, signal, chain, trade, balance, risk event,
trading session, stored login and backtest has an owner, and everything that reads or changes them works
for one person at a time: lists, reports, the CSV downloads, the live feed, the engine, the limits and
the stored logins. Your existing data is all yours (checked on a copy of your real database: every row
kept, every row now belongs to your account). Nothing about how you use the dashboard changes, and only
your account exists, so nobody else can log in yet. What changed is the foundation: when Phase 36 lets
other people in, they cannot see, change or hear anything of yours, and there are tests that try every
way to do it.

## 2. What was done

**The database** ([0008_owners.py](../../backend/alembic/versions/0008_owners.py), [models.py](../../backend/app/db/models.py))
- A required `user_id` on `groups`, `signals`, `chains`, `trades`, `risk_events`, `balance_snapshots`,
  `trading_sessions`, `session_runs` and `secrets`. The migration gives every existing row to the admin,
  checks first that there is an account to give them to (otherwise it stops and says why), and can go back.
- The settings that are a person's (engine on/off, REAL allowed, brokers off, risk limits, kill switch,
  paused groups) moved to a new table, `user_settings`. `app_settings` keeps the installation's.
- Two people may follow the same Telegram chat (`unique per person`, not for everybody).
- The indexes that the reports and lists use now start with `user_id`, so they stay fast with the extra
  filter (section 8).

**Reading and writing** ([repositories](../../backend/app/db/repositories/))
- Every repository is made for a person: `TradeRepository(session, owner)`. Reads filter by it, inserts
  stamp it, and an upsert of an id that belongs to someone else raises `OwnershipError` instead of taking
  the row over. Forgetting the person is a missing argument, not a leak.
- `ReportFilter` requires `user_id`: no report spans people. The trading-session filter of a report looks
  only at the person's own sessions.

**Events and the live feed** ([bus.py](../../backend/app/events/bus.py), [hub.py](../../backend/app/api/hub.py), [writer.py](../../backend/app/db/writer.py))
- `EventBus.scoped(user_id)` is the bus a person's engine gets: it stamps their number on every event
  (an engine cannot publish as someone else) and a subscriber on it hears only that person's events.
- The database writer stores an event under its person and **refuses one with none** (counted in
  `writer.stats.failed`): it never has to guess.
- One WebSocket hub per person, each with its own live picture, numbering and clients. It passes only
  its person's events (and price-download progress, which is everybody's).

**Stored logins** ([crypto.py](../../backend/app/vault/crypto.py), [store.py](../../backend/app/vault/store.py))
- Sealed as `v2`: the person and the secret's name are bound to the ciphertext, so a value copied into
  somebody else's row cannot be decrypted. Your existing logins (`v1`) are sealed again for you at
  start-up, once, and are read as nobody's until then.

**Workspaces and the API** ([workspace.py](../../backend/app/workspace.py), [deps.py](../../backend/app/api/deps.py), [main.py](../../backend/app/main.py))
- A **workspace** is one person's bundle: engine and controller, live picture, hub, stored logins and the
  services behind the pages. `WorkspaceRegistry` builds it on first use, and at start-up for everybody
  with an account, and starts the engine of whoever left theirs running.
- Handlers get the workspace of the person who made the request. Another person's group, chain, trade,
  signal, session or backtest is a `404`, as if it did not exist.
- Admin only (`403 admin_only` for anybody else): the installation's settings (`/settings`), importing the
  server's `.env` logins, and deleting stored prices. A new `UserRole.USER` exists for the next phases.
- `/health` says less to strangers: `status`, the version and the database. A logged-in person gets their
  own engine's state; the server's own checks (localhost, the Docker health check) get the admin's.
- Backtests: each belongs to the person who ran it (the price file gets a `user_id` and an older file is
  upgraded, then claimed by the admin). One backtest runs on the server at a time, whoever started it.

**Tools** ([scripts/](../../backend/scripts/))
- `deriv:check`, `quotex:diagnose`, `telegram:*`, `backtest` and `latency` take `--user NAME` (the admin
  by default). The demo creates its own account before it starts its engine.

**Tests**
- New: [test_isolation.py](../../backend/tests/integration/test_isolation.py) (33),
  [test_vault_legacy.py](../../backend/tests/integration/test_vault_legacy.py) (6),
  [test_scoped_bus.py](../../backend/tests/unit/test_scoped_bus.py) (7), 4 in the migration tests, 2 more
  in the vault tests and 1 for the latency tool: 53 new tests.
- About 40 existing test files were updated: they now build their data for a person (a shared test
  database with two people, a test bus that stamps the owner). No check was weakened.

**Docs:** ARCHITECTURE ("People"), API, FAILURE_MODES, OPERATIONS, TROUBLESHOOTING, DEPLOY_VPS_DOCKER
(back up before this update), DECISIONS (D-87 settled), `docs/openapi.json` and the frontend types
(regenerated: the only change is the new `user` role).

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| The migration on a database shaped like a real one: every row is the owner's, nothing lost; downgrade works | ✅ | Run on a **copy of your real database** (`quotex.db`, revision 0007): groups 5, signals 1,038, chains 1,020, trades 1,910, balance snapshots 2,697, sessions 4, runs 27, stored logins 6 — the same count before and after, every row `user_id = 1`; your 3 settings moved to `user_settings`, `config.*` stayed; `foreign_key_check` empty, `integrity_check` ok. Tests: `test_every_existing_row_becomes_the_admins_when_owners_arrive`, `test_going_back_gives_the_first_accounts_data_back_to_the_installation`, `test_a_database_with_data_but_no_account_cannot_be_given_an_owner`, `test_models_and_migrations_agree` |
| Every API route is listed with its rule, and a test fails if a new route has none | ✅ | `test_every_route_has_a_rule_about_whose_it_is` (compares with the OpenAPI document) |
| For every route that takes an id, the other person gets `404`; every list, report and CSV is empty for them | ✅ | `test_the_owners_things_are_not_found_by_somebody_else` (9 routes), `test_every_list_is_empty_for_somebody_else`, `test_reports_never_span_people`, `test_a_download_of_trades_holds_only_the_askers_own`, `test_a_backtest_belongs_to_the_person_who_ran_it`, `test_a_group_of_somebody_else_cannot_be_changed` — each first shows the owner *does* get the data |
| The other person's WebSocket receives none of the owner's events | ✅ | `test_each_person_hears_only_their_own_events`, `test_an_event_with_nobodys_number_reaches_nobodys_feed` |
| A secret copied from one person's row into another's cannot be decrypted | ✅ | `test_a_login_copied_into_somebody_elses_row_cannot_be_read`, `test_a_value_moved_to_another_person_does_not_decrypt` |
| Everything works as before for the owner: the whole backend suite | ⚠️ 1728 of 1729 | One failure, a wall-clock speed test (section 4 and 8). Same test failed on the old code in Phase 33's report. |
| The frontend checks | ✅ | lint, type check, 514 tests, build, `api:check` |
| `npm run demo` | ✅ | Ran it: login 200, 3 groups, trades placed, engine running on demo, `401` without a login |

## 4. Checks run

```
$ uv run ruff check . && uv run ruff format --check . && uv run mypy
All checks passed! / 334 files already formatted / Success: no issues found in 172 source files
$ uv run pytest -q          (whole backend suite, the PC busy)
1728 passed, 1 failed in 2044 s
  failed: test_reports_performance.py::test_every_report_is_fast_on_100k_trades (timing, see below)
$ npm run lint && npm run typecheck && npm test && npm run build        (frontend)
no lint or type errors / 514 passed / built
$ npm run api:check
docs/openapi.json and src/api/schema.d.ts are up to date
$ python scripts/migrate_copy.py   (the migration on a copy of the real database; counts only)
NOTHING LOST: True
```

**The one failing test** times 13 reports on 100,000 trades against a limit of 4 s each. On this PC it
is at the edge for **both** versions of the code: the CSV export took 4.1, 4.9 and 6.3 s on the code from
before this phase, and 5.5, 4.7 and 9.3 s on this one, in alternating runs. It passed on a quieter moment
earlier today. I did not raise the limit: that is your call (section 10).

## 5. Challenges and how they were resolved

1. **Where "whose" had to live.** Nothing in the application said whose a row was, and everything was
   built once (one engine, one live picture, one set of logins). *Resolution:* a workspace per person,
   built with the person's number, so the handlers' code barely changed and nothing in a workspace can
   name another person.
2. **The engines publish on a bus the writer reads.** The writer has to know the person without the
   engine's code changing everywhere (about 50 places publish). *Resolution:* the bus stamps (`scoped`).
3. **A rule test caught me.** The API layer may not import Quotex or Telegram (an architecture test);
   my first workspace module lived there. It moved next to `main.py`.
4. **About 220 places in the tests** built data for nobody. *Resolution:* a script for the repetitive
   edits (repositories, report filters), a shared test database with two people, and by hand for the
   rest (the API harness creates the owner before it fills the database).
5. **Several tests silently depended on the old shape:** one cleared the settings table between two
   variants, one expected the old `v1.` text, one logged in as the wrong demo user. All fixed by
   updating what they look at, not by loosening them.
6. **The speed test.** Tested old against new, alternating, best of five: no consistent difference
   (section 8).

## 6. Deviations from the plan

- **The workspace arrived in Phase 34, not 35.** The filters needed something per person to attach to.
  Phase 35 keeps what makes several engines safe together: the limit on running engines, tests with two
  engines running, the speed check. Because of this, any person's engine can be built and started; there
  is still only one account, so nothing runs for anybody else.
- **Added beyond the plan:** `UserRole.USER` (the second person in the tests needs a role); the `--user`
  option on the tools; `403 admin_only` for the installation's settings; a shared slot so only one
  backtest runs at a time; the price file upgrades itself.
- **Not changed (Phase 36):** the 10-character password rule; no invitations.
- **No new decision IDs.** D-87 gained a "settled in Phase 34" note in `docs/DECISIONS.md`.

## 7. Could not be verified

- **The update on your server.** The migration was tested on a copy of your PC's database, not on the
  server's. Steps (and what means success):
  1. On the server: take a backup (DEPLOY_VPS_DOCKER.md, "Backups"). **Do this first.**
  2. `git pull && docker compose up -d --build && docker compose ps` — `app` **healthy**.
  3. `docker compose logs app | grep -E "secrets_resealed|recovery_loaded|backtests_claimed"` — you should
     see `secrets_resealed` (your logins sealed again), `recovery_loaded ... user=1`.
  4. Open the dashboard: **Settings** shows your logins as set and readable; **Reports** and **Trades**
     show your history; the engine page works as before.
  5. From outside: `curl.exe https://<your name>/api/v1/health` should say only `status`, `version`,
     `database` and empty details; logged in, the dashboard's banner works as before.
- **Your real Quotex or Deriv connection with the migrated data.** I did not start the application on a
  copy of your real database: your engine is switched on there and would have logged in to the broker.
  After step 4 above, start the engine on the **demo** account and watch one trade settle.
- **Two real engines at once** (Phase 35).

## 8. Measurements

- **Stamping an event with the person** costs about **2.6 µs** (3.2 µs against 0.6 µs for an unstamped
  publish), measured over 200,000 publishes. A trade publishes a handful of events, so about 15–20 µs per
  trade, against an order's ~2 ms round trip on loopback. It is CPU work only: no database, no waiting.
- **Reports on 100,000 trades**, best of five, old code against this one (this PC, a little busy):

  | | summary | daily curve | chain depth | CSV export |
  |---|---|---|---|---|
  | before, round 1 | 2.04 s | 1.24 s | 3.45 s | 4.66 s |
  | after, round 1 | 1.70 s | 1.09 s | 3.27 s | 4.63 s |
  | before, round 2 | 1.54 s | 1.22 s | 3.29 s | 3.83 s |
  | after, round 2 | 1.72 s | 1.15 s | 3.27 s | 4.72 s |

  No consistent difference: the gaps are within run-to-run noise.
- Memory (on this PC): not remeasured; one workspace holds the same parts the application held before.

## 9. New dependencies / files of note

No new packages.
- New: [app/workspace.py](../../backend/app/workspace.py) (one person's parts, and the registry),
  [0008_owners.py](../../backend/alembic/versions/0008_owners.py),
  [test_isolation.py](../../backend/tests/integration/test_isolation.py),
  [test_vault_legacy.py](../../backend/tests/integration/test_vault_legacy.py),
  [test_scoped_bus.py](../../backend/tests/unit/test_scoped_bus.py), `docs/reports/phase-34.md`.
- Changed: 35 files in `app/`, 7 in `scripts/`, about 42 in `tests/`, 8 docs, `docs/openapi.json` and
  the frontend's generated types.

## 10. Suggestions and open questions

- **Decide about the speed test's limit.** 4 s per report is at the edge on this PC for the old code too.
  Raising the CSV and chain-depth limit (say to 8 s) would stop it failing for noise; I did not change it.
- **Phase 35 will need:** the limit on running engines, two engines running at once in a test, and the
  signal-to-order benchmark run both ways.
- **Phase 36 will need** a Settings page that works for a person who is not the admin: today the
  installation's settings answer `403` to them, and the page would show an error until it is split.
- **Downloads of prices** can be started and cancelled by any person (they are shared public data).
  Fine for 2–4 people; worth a look if more come.
- **The password rule** (10 characters) is untouched: you decided to remove it in Phase 36.
- **The legal check** before inviting anyone is still yours (see the plan).

## 11. Git state

**No commits were made for Phase 34.** The plan for Phases 34–37 was committed at your word
(`feb894e`, not pushed). Changed and new files: `git status --short` (97 entries). New files:

```
?? backend/alembic/versions/0008_owners.py
?? backend/app/workspace.py
?? backend/tests/integration/test_isolation.py
?? backend/tests/integration/test_vault_legacy.py
?? backend/tests/unit/test_scoped_bus.py
?? docs/reports/phase-34.md
```
