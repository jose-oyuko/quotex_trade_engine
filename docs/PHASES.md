# Development Phases

The agent executes **one phase at a time**. After each phase it stops, writes
`docs/reports/phase-<N>.md` (see `docs/REPORT_TEMPLATE.md`), updates `docs/STATUS.md`, and waits for
the owner. **No commits** unless the owner says so.

Every phase also has to satisfy the global "Definition of done" in `CLAUDE.md`.
Items marked *(live)* need a real Telegram/Quotex account; if you cannot run them, say so in the
report and provide the exact manual test steps for the owner instead of claiming success.

---

## Phase 0 — Foundation and tooling

**Goal:** an empty but properly wired project that builds, lints, tests and runs.

**Scope**
- Repo hygiene: `.gitignore` (venvs, `node_modules`, `data/`, `.env`, `*.session`, `session.json`,
  build output, caches), `.env.example`, `README.md` (what it is, how to run, security note).
- Backend: `backend/pyproject.toml` (Python 3.12), choose and record package manager (`uv` or pip);
  dependencies: fastapi, uvicorn, pydantic-settings, sqlalchemy[asyncio], aiosqlite, alembic,
  telethon, structlog (or stdlib logging with JSON formatter); dev: ruff, mypy, pytest,
  pytest-asyncio, httpx. Add **pyquotex as a pinned git dependency** (resolve the current upstream
  commit, record hash + date in `docs/DECISIONS.md` D-5) and confirm it installs on Python 3.12.
- App skeleton: `app/main.py` with lifespan, `core/config.py` (pydantic-settings), `core/logging.py`,
  `core/tasks.py` (supervised background-task helper), `GET /api/v1/health`.
  Default bind `127.0.0.1`; refuse non-loopback bind unless `ALLOW_PUBLIC_BIND=true`.
- Frontend: Vite + React + TypeScript (strict) scaffold, ESLint, Prettier, Vitest; dev proxy for
  `/api` and `/ws`; one page that calls `/health` and shows the result.
- Scripts (cross-platform where possible): run backend, run frontend, run tests, lint, type-check.

**Acceptance criteria**
- Fresh clone → documented setup steps → backend and frontend start; the page shows health OK.
- `ruff check`, `ruff format --check`, `mypy`, `pytest`, `eslint`, `tsc --noEmit`, `vitest` all pass.
- `pip`/`uv` can import `pyquotex` in the venv (import only; no network calls).
- Starting with `HOST=0.0.0.0` and no flag is refused with a clear message (test).
- No secrets or generated junk in the tree.

---

## Phase 1 — Database and domain models

**Goal:** persistent storage that cannot slow the trading path.

**Scope**
- Decide and record the money representation.
- SQLAlchemy 2.x async models + Alembic initial migration for: `groups`, `group_settings`,
  `signals`, `chains`, `trades` (including latency timestamps and `account_type`), `risk_events`,
  `balance_snapshots`, `app_settings`. Indexes for the dashboard/report queries.
- SQLite connection setup: WAL, `synchronous=NORMAL`, busy timeout, foreign keys on.
- Repository layer (thin, async) for each aggregate.
- `EventBus` (in-memory, typed events) and `DBWriter` (queue → batch → commit, graceful flush on
  shutdown, bounded queue with a documented overflow policy).
- Startup recovery query: load open chains and unsettled trades.

**Acceptance criteria**
- `alembic upgrade head` on an empty DB works; `alembic downgrade base` works.
- Tests: repositories CRUD; `DBWriter` batches and flushes on shutdown; event published → row exists.
- A benchmark test shows publishing 10,000 events does not block the publisher beyond a stated limit
  (record the number in the report).
- Schema uses no SQLite-only constructs (note anything unavoidable).

---

## Phase 2 — Quotex adapter

**Goal:** a clean, testable interface over the unofficial library, plus a fake for everything else.

**Scope**
- `app/quotex/base.py`: `QuotexAdapter` protocol — `connect`, `disconnect`, `account_type`/
  `set_account_type`, `balance` (cached snapshot + refresh), `payout(asset, minutes)`,
  `is_open(asset)`, `place_order(asset, direction, duration_s, amount) -> OrderAck`,
  `await_result(order_id, timeout) -> TradeResult`, connection-state events.
- `pyquotex_adapter.py` implementing it on pyquotex 1.1.0: host configurable (default `quotex.com`),
  session persisted in `data/`, reconnect with backoff, **no blocking calls on the loop**, server-time
  offset cached and warmed at startup, payout sanity checks (0–100), result awaited by event/poll ≤0.2 s.
- `fake.py`: deterministic and scriptable (win/loss sequences, delays, failures, disconnects).
- Read the actual 1.1.0 source to learn its real API; do not assume the old 1.0.3 behaviour.
- A small CLI/diagnostic script: connect to **demo**, print balance and one payout, optionally place
  one minimal demo order *(live)*.

**Acceptance criteria**
- Contract tests run against the fake and define the behaviour the real adapter must match.
- Unit tests for reconnect/backoff, timeout on missing result, payout sanity check.
- *(live)* Diagnostic script connects to demo, shows balance and payout; one demo order is placed and
  settled; **measured latency of `place_order` is recorded in the report** (and compared to the old
  bot's problem described in D-14).
- No module outside `app/quotex/` imports `pyquotex` (checked by a test or lint rule).

---

## Phase 3 — Telegram listener and parser

**Goal:** many groups in, structured signals out, every message recorded.

**Scope**
- `TelegramListener`: one Telethon client, session stored in `data/`, login flow documented
  (phone in international format `+<country code>…`, code, optional 2FA), list dialogs, subscribe to
  the chats of all enabled groups, add/remove subscriptions at runtime, reconnect handling.
- Parser interface `SignalParser` + registry (per-group parser choice). Port the existing parser from
  the old `trading_bot_V2.py` (read-only reference) with its formats, then fix weaknesses
  (`docs/DOMAIN.md` §4). Add `quotex` asset-name normalisation incl. OTC handling as a per-group option.
- `SignalPipeline`: parse → validate → dedupe (same message edited/forwarded) → emit `Signal` or an
  "ignored" record with a reason. **Every** received message is recorded in the signal inbox
  (off the hot path) with parsed/not-parsed/ignored status and reason.
- Entry-time handling: signals with an entry time are scheduled (timezone-aware; the old bot used
  naive local time and rolled the day with `day + 1`, which breaks at month end — do not repeat that).

**Acceptance criteria**
- Parser test suite from real example messages (collect them from the owner / `docs/fixtures`), covering
  every supported format and several non-signals. Messages from the owner's examples include:
  `💰5 minutes expiry USD/BDT;15:00;PUT 🟥 …` and `ASSET: USD/JPY (OTC) | EXPIRATION: M1 | DIRECTION: BUY | ENTRY: 07:29`.
- Two groups can be listened to at once with different parsers (test with a fake Telegram source).
- Scheduling tests: month-end, midnight, DST-safe, past-time-today behaviour documented.
- *(live)* Login and message receipt from a test group are demonstrated, or the manual steps are given.

---

## Phase 4 — Strategy and chain engine

**Goal:** the heart of the system: per-group strategies, concurrent chains, fast execution.

**Scope**
- `strategies.py`: pure functions/classes implementing the rules in `docs/DOMAIN.md` §2
  (no_martingale, martingale, flip_every_loss, two_step_flip) — exhaustively unit-tested,
  including multi-step tables.
- `chain.py` state machine (`pending → open → won/lost → next step … → completed/exhausted/stopped/failed`).
- `ChainManager`: creates chains from signals, keeps them independent per `(group_id, asset)`, applies
  decision D-9, publishes events, persists through the event bus, recovers open chains on startup.
- `Executor` hot path exactly as in `docs/ARCHITECTURE.md` §4, with latency timestamps recorded.
- Result handling by awaitable event; follow-up created immediately on a loss.
- Wire Telegram → pipeline → manager → executor → adapter using the **fake adapter** end to end.

**Acceptance criteria**
- Strategy tables match `docs/DOMAIN.md` examples exactly (tests named after the examples).
- Integration test: three groups, mixed strategies, overlapping chains, scripted wins/losses with the
  fake adapter → correct directions, stakes, independence, and final states.
- Test: new signal during an active flip chain is ignored and recorded with a reason.
- Test: restart mid-chain recovers and continues correctly (or marks `unknown` safely).
- Latency test with the fake adapter shows the engine's own overhead (signal → `place_order` call) in
  microseconds/milliseconds; the figure goes in the report.
- No `sleep(duration + N)` or equivalent anywhere (grep check in the report).

---

## Phase 5 — Safety and control

**Goal:** the system can be limited and stopped quickly and safely.

**Scope**
- `RiskGuard` (in-memory, synchronous): max stake per trade, max concurrent trades, total exposure cap,
  per-group and global daily stop-loss and profit target, minimum payout per group, max chain length.
- Controls (engine-level, exposed via API in Phase 6): pause/resume group, **kill switch**
  (stop new orders, optionally stop all chains), *stop after current trade*, *skip to base / end chain*.
- A tripped limit publishes a `risk.tripped` event, is persisted, and states clearly what was blocked.
- Account-type guard: REAL requires an explicit setting; switching account type with open chains is refused.

**Acceptance criteria**
- Each limit has tests for "just below", "at", "above" the threshold.
- Kill switch test: no order can be placed after it is engaged (including follow-ups already queued).
- Daily limits reset at a documented time/timezone (tested).
- The hot-path overhead of `RiskGuard` is measured and reported.

---

## Phase 6 — API and realtime events

**Goal:** a stable, typed interface for the dashboard.

**Scope**
- REST routers under `/api/v1` (groups & settings CRUD, chains, trades, signals, controls, reports
  placeholders, app status), Pydantic request/response models, consistent error format, pagination
  and filtering for lists, OpenAPI schema.
- WebSocket `/ws`: snapshot on connect, then sequenced events; heartbeat; re-sync protocol;
  per-client bounded queue (a slow client must never slow the engine).
- Typed API client for the frontend (generated from OpenAPI or hand-written with matching types).
- Input validation and safe defaults; bind rules from Phase 0 still enforced.

**Acceptance criteria**
- API tests with `httpx.AsyncClient` for every endpoint (happy path + validation errors).
- WebSocket tests: snapshot, ordered events, gap detection, slow-consumer handling.
- OpenAPI schema committed to the working tree (or generated in a script) and the frontend types
  compile against it.

---

## Phase 7 — Dashboard v1 (React)

**Goal:** the live control room.

**Scope**
- App shell, routing, layout, error boundaries, loading/empty/error states, accessible components.
- **Live**: open chains with step progress, open trades with countdown, balance, connection status for
  Telegram/Quotex, signal → order latency.
- **Signal inbox**: every message, parse result and reason.
- **Groups**: add/edit/enable/disable groups; per-group strategy, base stake, max steps and a
  multiplier input per step (validated), payout minimum.
- **Controls**: pause group, stop-after-current, skip-to-base, kill switch (with confirmation),
  clear DEMO/REAL indicator everywhere.
- **History**: trades table with filters and pagination.
- Data via TanStack Query; WebSocket events update the cache; reconnect/re-sync handled.

**Acceptance criteria**
- Component tests for the forms (multiplier-per-step validation) and the controls (confirmation flow).
- A manual walkthrough script (steps + expected result) using the fake adapter in the report;
  screenshots if possible.
- `eslint`, `tsc`, `vitest`, and a production `vite build` pass; the bundle is served by FastAPI.
- Dashboard stays responsive with 500+ rows (virtualised or paginated).

---

## Phase 8 — Reports

**Goal:** answer "is this really working?"

**Scope**
- SQL aggregations: profit/loss, win rate, average payout, drawdown, by group / asset / strategy /
  hour of day / weekday; chain-depth distribution (how often chains reach each step and what they cost);
  streaks; expected-vs-actual; demo and real reported separately.
- Report endpoints with date range filters; CSV export.
- Dashboard report pages with charts (choose and record the chart library); clear labelling of sample
  size so small samples are not over-read.

**Acceptance criteria**
- Aggregation tests against a seeded database with hand-computed expected values.
- Report queries stay fast on a seeded database of 100k trades (record the timings).
- CSV export opens correctly in Excel (UTF-8 BOM / delimiters verified).

---

## Phase 9 — Hardening and packaging

**Goal:** dependable day-to-day use on the owner's PC, ready to move to a VPS.

**Scope**
- Reconnection and failure-mode review (Telegram drop, Quotex drop, DB locked, queue full); chaos tests
  with the fake adapter.
- Startup recovery verified end to end; graceful shutdown; log rotation.
- One-command start on Windows (script) and a documented VPS deployment (systemd/Docker optional,
  decide with the owner), environment-based configuration.
- Documentation: README, operations guide (login flows, domain change procedure for Quotex, backups of
  `data/`), troubleshooting (phone number format, DNS/`getaddrinfo` errors, session reset).
- Performance review: measure signal → order latency with the real adapter on demo *(live)* and report.

**Acceptance criteria**
- Failure-mode tests pass; documented behaviour for each failure.
- A clean-machine setup following the README works (describe how it was verified).
- Final report lists known limitations and the "Later" backlog.

---

## Phases 10-15 — Everything the owner types moves into the dashboard

**Why (owner's request, decision D-58):** logging in to Telegram and Quotex needs a terminal command,
and every setting needs an edit of `backend/.env` and a restart. From here the dashboard does it: the
logins are typed there and stored **encrypted in the database**, and settings such as "engine on" live in
the database. `.env` keeps only what the application needs *before* it can read the database (bind
address, data folder, environment) plus the **master key** that encrypts the stored logins.

Because the dashboard will then hold the keys to a trading account, **login comes first**: no secret is
accepted by the dashboard until a login protects it (D-59). One owner account (the admin) for now; the
design leaves room to invite more people later (see "Not in these phases" below).

The command-line logins (`npm run telegram:login`, `npm run quotex:diagnose`) stay as a fallback.

**Outcome: all six phases are done** (reports `docs/reports/phase-10.md` to `phase-15.md`; decisions D-58 to D-67).

### Phase 10 — Owner account and login

**Goal:** the API and the dashboard are behind a login. No secrets are stored yet.

**Scope**
- Tables `users` (id, username, password hash, role = `admin`, timestamps) and `auth_sessions`
  (hash of the session token, user, created / last seen / expires). Migration `0002`.
- First run: no account exists, so the application prints a one-time **setup code** in its log; the
  dashboard's setup page asks for the code, a username and a password. The first visitor cannot take it
  over without the code.
- Login, logout, "who am I", change password (which ends the other sessions). Passwords are hashed with
  scrypt in a worker thread (D-60); sessions are random tokens in an HttpOnly, SameSite=Strict cookie,
  only their hash is stored.
- Every API route and the WebSocket need a session, except `/health`, `/auth/*` and the static dashboard.
  Failed logins are throttled (per username and overall).
- Command `npm run owner:reset` (create the account, or reset its password, on the machine itself).
- Dashboard: setup page, login page, logout and change password; the app shows them instead of the
  pages when there is no session; a 401 from the API sends the owner back to the login.
- All existing tests keep passing (they log in through a helper); new tests for every rule above.

**Acceptance criteria**
- A request without a session gets 401 on every protected route and on `/ws`; with one it works.
- Setup works only with the right code and only while no account exists; then it is closed for good.
- Wrong password, unknown user and throttled attempts are tested; the error never says which part was wrong.
- A changed password ends the other sessions; logout ends this one.
- The password and the session token never appear in the database in clear, in a log line or in an API
  response (tests).

### Phase 11 — Encrypted store and settings in the database

**Scope:** the master key (`SECRET_KEY` in `.env`, generated by a command if missing) and a small
encryption layer; an encrypted `secrets` table (write-only through the API: it can say "set / not set",
never return a value); a `settings` service for the choices that today live in `.env` (log level, Quotex
host and time mode, ...), with a dashboard Settings page; `.env.example` shrinks to the bootstrap values.
**Acceptance:** a stored secret is unreadable without the key and does not appear in a backup made
`--no-secrets`; wrong or missing key gives a clear message, never a crash or wrong data; no endpoint ever
returns a secret.

### Phase 12 — Engine control from the dashboard

**Scope:** start and stop the engine (Quotex and Telegram together) at run time, with its state on the
dashboard; `ENGINE_ENABLED` and `QUOTEX_ALLOW_REAL` leave `.env` (demo or real is a setting that asks for
the password again and is written to the risk log). The engine is built from the stored logins.
**Acceptance:** start, stop and restart without restarting the application; no trade on REAL without the
confirmed switch; the execution path is unchanged (benchmark/test).

### Phase 13 — Telegram login in the dashboard

**Scope:** enter the API id and hash; phone, then the code (with the resend option), then the two-step
password; the session is stored encrypted instead of a `.session` file; log out of Telegram; flood waits
and wrong codes explained in plain words. **Acceptance:** the whole flow tested with the fake source;
the half-finished login survives a page reload.

### Phase 14 — Quotex login in the dashboard

**Scope:** enter email and password; the email PIN step; the session stored encrypted; the adapter reads
and writes it through the store (the library wants a file: the adapter gives it a private temporary one
and removes it); a clear message when Quotex answers with a block (HTTP 403) instead of the library's
crash. **Acceptance:** flow tested with the fake client; no credential left on disk after a login.

### Phase 15 — Clean-up and documentation

**Scope:** the old `.env` logins become an optional one-time import into the database, then are ignored;
backups and `--no-secrets` explained for the encrypted store; the command-line logins read and write the
same store; README, OPERATIONS, DEPLOYMENT, TROUBLESHOOTING and `.env.example` rewritten for the new way;
final report with the limitations.

### Not in these phases (decided: later)

Invitations and more than one user (D-59): the `users` table has a role and sessions belong to a user, so
this can be added. What it will need: an owner column on groups, chains, trades and the stored logins,
and invitation links. Deliberately **not** added now (YAGNI, and it touches every table and every query).

---

## Phases 16-18 — Trading sessions (automatic trading, decisions D-71 to D-73)

**Why (owner's request):** today every trade starts from a Telegram signal. The owner wants trading that starts
from a **schedule set on the dashboard**: in a time window, on one chosen asset, the system opens a **pair**
(CALL and PUT together), the loser recovers through the strategy, the winner ends; it repeats until the window
closes or a profit or loss target is hit. A second mode opens a new pair at every candle and lets the earlier
pairs keep running, with a limit on how many are open. Telegram signals are untouched.

**Words used here:** a *session* is the saved setup; a *run* is one occurrence of it (one window); a *pair* is
the CALL and PUT opened together; a *round* is one pair opening. (Not to be confused with the login sessions of
Phase 10.)

**Fixed by the owner:** one asset per session; one session running at a time; a stop never cuts a running chain,
it only stops new pairs; the first pair goes out at the start time; later pairs at candle boundaries; repeat =
once or chosen weekdays; a window missed while the app was off is skipped; a restart ends the run and does not
resume it. All other design choices are in D-71 to D-73.

**Not in these phases:** Telegram signals during a session, several assets in one session, a hard "end the
chains" loss limit, catching up on missed windows, trend filters (all suggestions for later, not scheduled).

### Phase 16 — Sessions, one pair at a time (backend)

**Goal:** a session can be saved, runs on its schedule, opens one pair at a time with the pause between pairs,
stops by the rules of D-72, and is controlled by the API. Tested on the fake Quotex and a manual clock.

**Scope**
- **Data** (migration `0005`): tables `trading_sessions` (name, enabled, hidden group id, asset, trade length,
  minimum payout, start time, end time, time zone, repeat kind and weekdays, profit target, loss limit, maximum
  pairs, pause between pairs) and `session_runs` (session, start and end, state, end reason, pairs opened,
  profit, account type). `groups.source` (`telegram` or `session`) and a nullable `telegram_chat_id` (a session's
  hidden group has none); `chains` get `session_run_id` and `pair_no`. Every existing row keeps its behaviour.
- **Session service and API:** create, edit, delete, enable or disable, list; *Start now*; *Stop*; list the runs.
  Validation in plain words: asset format, trade length is one Quotex offers, payout 0-100, targets above 0,
  start and end differ, at least one weekday for a repeating session, **no overlap with another enabled
  session** (D-73), a warning (not an error) when the start is not on a candle boundary of the trade length.
  Saving the strategy part writes the hidden group's settings (the existing rules for stakes and multipliers).
- **Scheduler** (`sessions/scheduler.py`): finds the next window of each enabled session from the clock and time
  zone; a minute before it, checks engine, connection, asset and payout; at the start time opens the first pair;
  runs the sequential mode (wait, then the first boundary at or after it); skips and records a round whose
  checks fail; ends the run for every reason in D-72; does not open a pair at or after the window end.
- **Pair:** both legs are checked before either is sent; both are handed to `ChainManager` as signals of the
  hidden group (their inbox rows are published first, marked as from a session); D-9 is not applied to them.
  A leg refused after the first was sent is recorded as a "lopsided pair".
- **Run accounting:** the profit of the run from the settled trades of its chains; target check at every
  settlement and before every pair; the run is `ended` when its last chain ends. Events on the event bus, so the
  database writer stores them like everything else.
- **Restart and engine control:** at start-up a run left in progress becomes `interrupted` and a *once* session
  that was running is finished; no run starts by itself inside an open window. Stopping the engine ends the run
  (`engine_stopped`). The kill switch ends it (`kill_switch`).
- **Telegram optional:** the engine starts with the Quotex login alone; the Settings page says the signal
  source is off. With the login present nothing changes for Telegram.
- **Docs:** API.md and `docs/openapi.json` regenerated, DOMAIN.md (sessions), OPERATIONS.md (how a session runs).

**Acceptance criteria**
- A session with a 23:00 start, on the manual clock, places its CALL and its PUT at 23:00:00, and nothing earlier
  (test).
- Sequential rule: with both chains still running no new pair opens; after both ended and the pause, the next
  pair goes out at the first boundary at or after it (tests with winning, losing and draw outcomes).
- Each stop reason ends the run without opening a pair, **lets the running chains finish**, and records the
  reason (one test per reason: window end, profit target, loss limit, maximum pairs, *Stop*, kill switch).
- A failed check (asset closed, payout below the minimum, not connected) sends **no** order and records why.
- Two enabled sessions with overlapping windows are refused on save, including across midnight and on repeating
  weekdays; *Start now* is refused while a run is active.
- A *once* session runs one window and never again; a weekday session runs on its days only; a window missed while
  the engine was off does not run (tests with the manual clock).
- Restart test: a run in progress becomes `interrupted`, its chains `unknown`, and nothing resumes.
- Engine start with the Quotex login only (fake) and no Telegram login works; a session trades.
- Telegram groups behave exactly as before: the existing D-9, D-70 and pipeline tests pass unchanged.
- The execution path is unchanged (the benchmark test) and the architecture-rule tests pass.
- Migration test: upgrade and downgrade, existing groups keep `source = telegram`.

### Phase 17 — Overlapping pairs: a pair at every candle (backend)

**Goal:** the second mode: a new pair at every candle boundary, whatever is still running, up to a chosen number
of open pairs.

**Scope:** the mode setting (`sequential` or `every_candle`) and `max_open_pairs` (at least 1) in the session, the
API and its validation; the scheduler places a pair at each boundary while fewer than the maximum are open, and
otherwise skips that boundary and records it; the open pairs are counted from the chains in memory (a pair is
open while one of its chains runs); chains of different pairs stay fully independent (stakes, steps, controls);
the stop rules of D-72 apply as before (running chains of all pairs finish); docs and `openapi.json`.

**Acceptance criteria**
- A pair opens at every boundary until the maximum is open (test: boundaries 23:00, 23:05, ... with losers kept
  running); at the maximum, the boundary is skipped and recorded; when a pair's last chain ends, the next boundary
  opens a pair again.
- The chains of different pairs do not influence each other: one chain reaching its last step, being ended by the
  owner or ending on a win leaves every other chain unchanged (tests).
- All stop reasons work with several pairs open; **every** running chain of **every** pair finishes.
- A boundary is never missed or doubled by a slow round (tests with delays on the manual clock).
- `sequential` behaves exactly as in Phase 16 (its tests pass unchanged).
- The execution path is unchanged (benchmark) and the opposite-pair and D-9 tests pass.

### Phase 18 — Sessions on the dashboard, and in the reports

**Goal:** everything is set and watched on the dashboard.

**Scope**
- **Sessions page:** list (state, next window, last result), create and edit form (asset, trade length, minimum
  payout, strategy and stakes with the same form parts as a group, window and time zone, repeat: once / every day
  / Monday to Friday / chosen days, mode and open-pair limit, pause, profit and loss targets, maximum pairs),
  enable or disable, delete, *Start now*, *Stop* (asks first; says that running chains finish).
- **Plain-words checks on the form:** the overlap error, the start-not-on-a-boundary warning, and the **worst
  case in figures**: the most a single pair can stake, times the open-pair limit, and that the loss limit does
  not cap the loss (D-72).
- **Live run panel:** state, time to the next pair or to the window end, profit against both targets, pairs
  opened and open now, skipped rounds with the reason, and the run's chains (the existing chain controls still
  work on each one). Updates arrive over the WebSocket like the rest of the dashboard.
- **History:** past runs with their end reason and profit.
- **Reports:** breakdown by session and a session filter, from the same queries as the other breakdowns.
- Docs: README, OPERATIONS (how to set a session up, step by step), TROUBLESHOOTING (a session did not start:
  the reasons it lists), FAILURE_MODES. The phase report lists the live checks to be done on the demo account
  (gap between the two legs of a pair, expiry of both legs, a full window).

**Acceptance criteria**
- A session can be created, edited, started, stopped and deleted from the dashboard (component and form tests);
  every refusal of the API is shown in words.
- The live panel follows a run on the fake backend: pairs, targets, the stop reason.
- The reports break down by session and agree with the Trades page totals (test on seeded data).
- `eslint`, `tsc --noEmit`, `vitest` and `npm run api:check` pass; no secret appears anywhere.

---

## Phases 19-21 — Deriv as a second broker (decisions D-74 to D-77)

**Why (owner's request):** connecting to Quotex keeps failing (Cloudflare check, unofficial library) and its orders
are confirmed one at a time. Deriv has an official API. The owner wants **both brokers at once**: each group and
each trading session picks Quotex or Deriv; strategies, chains, sessions, limits, dashboard and reports work the
same on both. On Deriv, forex Rise/Fall starts at 15 minutes; the 1- and 5-minute trades are on Deriv's
**synthetic indices** (Volatility 75 and the like), so both kinds of assets are in these phases.

**Fixed by the owner:** both brokers side by side; forex pairs and synthetic indices both supported, and Deriv
trades are started from trading sessions on the dashboard (no Telegram signals name synthetic indices, so the
signal parser is unchanged); Deriv's demo and real accounts each have their own token, the
demo/real switch picks which one is used, and real money still needs the owner's permission (D-15).

**Before Phase 19:** the owner checks on Deriv's website that Rise/Fall forex is offered in their region. Phase 19's
`npm run deriv:check` then shows, with a demo token, the forex pairs and synthetic indices offered, the Rise/Fall
trade lengths each allows, and sample payouts (EURUSD at 15 minutes, Volatility 75 at 1 and 5 minutes).

**Not in these phases:** Higher/Lower or touch contracts, tick-length trades (counted in ticks, not minutes), moving
existing groups to Deriv in bulk, concurrent orders on Quotex (suggestions for later, not scheduled).

### Phase 19 — The Deriv adapter (backend, not yet in the engine)

**Goal:** a Deriv adapter that does everything the Quotex adapter does, tested against a local fake Deriv server,
and a check script the owner runs on the demo account.

**Scope**
- `app/brokers/`: the adapter protocol as `BrokerAdapter` with its value types, and the shared adapter errors
  (`app/quotex/` keeps its names by re-exporting them). `Broker` enum in `app/domain/enums.py`.
- `app/deriv/`: `protocol.py` (messages, error codes to our errors, forex name mapping and synthetic index symbols), `connection.py` (one
  WebSocket, replies matched by `req_id`, subscriptions by id, `ping` every 30 s, reconnect with the backoff of
  `app/core/backoff.py`), `adapter.py` (`DerivAdapter`: connect and the account checks of D-76, balance stream,
  the assets (forex pairs and synthetic indices) with the trade lengths each allows, from `contracts_for`, payout from `proposal` streams, `place_order` with `buy`, `await_result` with
  `proposal_open_contract`), `fake.py` (`FakeDerivAdapter` for engine tests), `factory.py`.
- Settings fields for the app id and the two tokens (filled from the encrypted store).
- `npm run deriv:check` (`backend/scripts/deriv_check.py`): demo token only; account, the forex pairs and
  synthetic indices with their Rise/Fall trade lengths, sample payouts; `-- --order` places one 1.00 demo trade and prints its result.

**Acceptance criteria**
- Adapter tests against a local fake Deriv server: authorize and its refusal, a real token in the demo slot refused,
  a token with too many scopes refused, a buy and its result (won, lost, equal exit = lost), **two orders in flight
  answered in reverse order and matched correctly**, no confirmation = `OrderAckTimeoutError`, a lost connection
  and reconnect, an unknown or `_otc` asset refused before sending, a synthetic index (`R_75`) bought and settled at 1 minute, a
  forex pair at a length below its minimum refused before sending with the reason.
- Architecture test: only `app/deriv/` talks to Deriv.
- `ruff`, `mypy`, the whole test suite pass.
- The owner's `npm run deriv:check` output (and one `--order` result) is in the report; if it was not run, the
  report says so.

### Phase 20 — Two brokers in the engine (backend)

**Goal:** groups and sessions trade on their own broker, both at once, kept apart in limits and figures.

**Scope**
- Migration `0007`: `broker` on groups, trading sessions, chains, trades and balance snapshots (existing rows:
  `quotex`); indexes by broker and account type. Records, repositories, writer and recovery carry it.
- The engine holds one adapter per connected broker; the factory builds those with logins (at least one needed).
  The demo/real switch and the real-money permission apply to all. Stopping disconnects each adapter with a time
  limit (also fixes the shutdown that could hang, seen on 2026-11-13).
- Sessions on Deriv take their trade lengths from the asset (for example 1 and 5 minutes on a synthetic index,
  15 minutes and more on forex), not from the Quotex list; candle boundaries work the same.
- Executor, chain manager and session scheduler use the broker of the group or session; skip reasons for a broker
  that is not connected and an asset it does not offer.
- Risk: daily figures, global limits and exposure per broker and account type.
- Events and health: balance and connection per broker; the banner only for a broker that is in use.
- API: `broker` on groups, sessions, chains and trades; one balance per broker; `openapi.json` regenerated.

**Acceptance criteria**
- Engine tests with both fakes: a Quotex group and a Deriv group trade at once and their results, limits and
  figures stay apart; one broker down does not stop the other; a Deriv session on a synthetic index at M1 sends both legs of a pair together; a Deriv group's 1-minute
  forex signal is skipped with the minimum-length reason.
- Migration up and down; existing data reads as Quotex.
- `ruff`, `mypy`, the whole test suite pass.

### Phase 21 — Deriv on the dashboard, in the reports and in the guides

**Goal:** everything about Deriv is set and watched on the dashboard.

**Scope**
- Settings: a Deriv card (app id, demo token, real token, stored encrypted; "create tokens with Read and Trade
  only"); a *Check* button that shows the account without trading.
- Group and session forms: a Broker picker. For a Deriv session the asset is picked from Deriv's list, grouped as
  forex pairs and synthetic indices with their display names, and only the trade lengths that asset allows are
  offered; warnings for an `_otc` asset or a length Deriv does not offer.
- Live and Account pages: one balance and one connection badge per broker; chains and trades show the broker.
- Reports: a broker filter (each broker separately by default) and a *By broker* breakdown.
- Docs: ARCHITECTURE, DOMAIN, OPERATIONS (getting an app id and a token), TROUBLESHOOTING, FAILURE_MODES, API,
  README; CLAUDE.md rule 6 also covers `app/deriv/`.

**Acceptance criteria**
- Component and form tests for the card, the pickers, the balances and the report filter; every API refusal shown
  in words.
- Reports by broker agree with the Trades page totals (test on seeded data).
- `eslint`, `tsc --noEmit`, `vitest`, `npm run build` and `npm run api:check` pass; no secret appears anywhere.

## Phases 22-24 — Deriv on a shaky network, a switch per broker, faster results (decisions D-78 to D-82)

**Why (owner's request, 2026-11-18/19):**
- **The freeze.** On the Deriv demo the engine froze twice (06:40 and 22:17 local), each time when Deriv's
  connection dropped while trades were open: a Cloudflare restart on Deriv's side the first time, the PC's Wi-Fi
  losing the router the second. It then used a full CPU core, wrote nothing, answered nothing, and Ctrl+C could
  not stop it; the trades in flight were left `unknown` (9 so far, all with their Deriv contract id stored).
  Cause: in `DerivAdapter.await_result`, after the socket closes, the request to follow the contract fails at
  once ("nothing was sent"), the loop retries, and `_up` is still set because the code that clears it never gets
  to run: the loop never yields, so neither the reconnect nor the result time limit can run.
- **Chains should carry on when nothing was missed.** The owner's rule: when the connection (or the program)
  comes back before the chain's next trade was due, the chain continues as if nothing happened; it ends only
  when a trade time was already missed. No lateness margin (owner's choice: strict). A session run resumes after
  a restart while its window is open (owner's choice; amends D-73).
- **Start now** never reads the asset's payout on Deriv, so after a restart a manual run skips every round ("the
  payout of R_75 is not known").
- **A broker that is not used cannot be stopped.** Quotex keeps trying to log in every ~30 s (104 attempts on
  2026-11-18: DNS time-outs, Cloudflare 403, an email PIN), and the only way to stop it is to stop the engine.
- **Each martingale step starts later than the last.** Over 321 demo trades every step cost about 4.1 s (0.5 s
  for Deriv to confirm the order, 3.6 s from expiry until the result is known; the engine's own work is about
  1 ms), so step 7 starts about 28 s into its minute.

**Order:** Phase 22 (never freeze; continue chains), Phase 23 (a switch per broker), Phase 24 (faster results;
starts with a live measurement on the owner's demo, because the faster path must match Deriv's own result rule).

**Not in these phases:** moving to a VPS; changes to the PC's network (written into the guides instead); continuing
Quotex chains after a program restart (Quotex cannot be asked for a past trade's result reliably, so D-35 stays
for Quotex); concurrent Quotex orders.

### Phase 22 — Never freeze on a dropped connection; continue chains when nothing was missed (backend, guides)

**Goal:** a dropped Deriv connection or a program restart, at any moment and with any number of trades open,
costs only the time it lasts: the engine keeps answering, follows its open contracts again, records their real
results, and carries every chain on whose next trade was not missed.

**Scope**
- **The freeze (D-78).** `await_result` waits for the drop to be seen and for the next connection, never retrying
  in a loop that does not yield; the adapter marks itself down the moment the socket closes. Every other retry
  loop in `app/deriv/` and `app/quotex/` is checked for the same pattern and fixed where found.
- **The "missed" rule (D-79), for a reconnect inside a running engine (both brokers) and, on Deriv, for a
  restart.** A chain's next trade is due when its open trade expires (a martingale or flip step goes out as soon
  as the result is known); a session's next pair is due at its candle.
  - Back before the open trade expires: its contract is followed again, its result comes in as usual, and the
    chain continues.
  - Back after it expired: the trade still gets its real result from Deriv, but the step that was due during
    the outage is missed, so the chain ends with the reason "a step was due while the connection was down" (a
    loss on that last trade stays a loss: the strategy's recovery did not happen, and the report says so).
  - A step due while the broker is down is not sent late: it is a missed step (strict, no margin).
- **After a restart (amends D-35 for Deriv).** On start, every Deriv trade left `open` or `unknown` is looked up by
  its contract id and settled with Deriv's result. If the program came back before that trade's expiry, its
  chain is rebuilt from the database and continues; otherwise the chain ends as missed (above). Quotex trades
  keep D-35 (`unknown`, chain ends). The 9 Deriv trades left `unknown` on 2026-11-18 are settled this way at the
  first start (their chains stay ended).
- **Session runs resume (amends D-73).** After a restart, a run whose window is still open carries on until the
  window ends, with its counters (pairs opened, profit, limits) read back from the database; the rounds missed
  while the program was down count as skipped ("the program was not running"). A window that ended meanwhile
  ends the run as today.
- **A stall watchdog (D-80).** A thread outside the event loop checks every second that the loop still turns.
  After 10 s without a turn it logs `engine_stalled` with the loop's stack trace (then every 60 s while stalled).
  Ctrl+C asks for a normal stop; if the loop has not stopped within 15 s, the process ends anyway (the next start
  settles what was in flight, as above). It never restarts anything by itself.
- **Start now on Deriv.** Start now reads the payout before the first round, like a scheduled start does one
  minute ahead; a round that still finds no payout asks Deriv for it, so the next round can trade.
- **Guides:** TROUBLESHOOTING and FAILURE_MODES (the freeze, the missed rule, restarts, `engine_stalled`);
  OPERATIONS gets "a steadier connection on a home PC" (network cable instead of Wi-Fi, Wi-Fi power saving off
  on battery, a public DNS instead of the router's, a small UPS for the router).

**Acceptance criteria**
- Fake Deriv server closes with 1001 while 1, then 5, contracts are open, and the engine reconnects before they
  expire: the engine answers a health request within 1 s throughout, every trade is settled with the server's
  result, and every martingale chain sends its next step and continues. The same with a socket that dies
  without a close frame.
- The same drop, reconnecting after the expiry: the trades get their real results and their chains end as
  missed, with that reason.
- Restart tests (Deriv): a program stopped and started before an open trade's expiry continues its chain; one
  started after it ends the chain as missed with the trade's real result; a session run in its window resumes
  and counts the missed rounds as skipped; Quotex trades still end `unknown`.
- The watchdog: a deliberately blocked loop produces `engine_stalled` with a stack trace; Ctrl+C on a stalled
  loop ends the process within the time limit.
- Start now on a fresh Deriv connection trades from its first round.
- `ruff`, `mypy`, the whole test suite pass; migrations (if any) up and down; the guides are updated.
- Live (owner): a session on the demo, the Wi-Fi turned off and on once for a few seconds while trades are open
  (chains continue) and once for longer than a trade (chains end as missed); every trade has its real result.
  If not run, the report says so.

### Phase 23 — Turn a broker on or off without stopping the engine (backend and dashboard)

**Goal:** the owner switches Quotex or Deriv off while the engine runs (no more endless login attempts for a
broker not in use) and back on, from the dashboard.

**Scope (D-81)**
- **A switch per broker**, stored in the settings so it survives a restart. *Off*: that broker's connection is
  closed and its reconnect attempts stop at once; its badge says "Off". *On*: it connects (and logs in) at once.
  The other broker, Telegram and the dashboard are untouched. A broker can be on only if its login is stored.
- **Refused while in use:** switching a broker off is refused, with the reason in words, while it has open
  trades, active chains or a running session; the owner waits for them to finish (or stops the session first).
- **What uses an off broker:** a signal for a group on that broker is skipped ("Quotex is switched off"); a
  session on it cannot start (and a scheduled one is skipped with that reason); the forms still let it be picked,
  with a note.
- **Stop retrying what cannot fix itself.** When a login fails in a way more attempts cannot fix (Quotex asks for
  an email PIN; a refused password or token), the broker stops retrying and shows "needs you" with the reason,
  until the owner acts (enters the PIN, fixes the login, or switches it off and on). Network and Cloudflare errors
  keep retrying with the backoff, as now.
- **API and dashboard:** `PUT /brokers/{broker}` with `enabled`; the state in `/status` and the live events; a
  switch on each broker's card in Settings and on its badge's menu in the top bar; `openapi.json` regenerated.
- **Guides:** OPERATIONS, TROUBLESHOOTING, API.

**Acceptance criteria**
- Engine tests with both fakes: switching Quotex off while Deriv trades leaves Deriv trading; Quotex's connect
  loop stops (no more attempts) and starts again when switched on; switching off a broker with an open trade is
  refused with the reason; a Quotex signal while Quotex is off is skipped with the reason; the switch survives a
  restart; a PIN request stops the retries and shows "needs you".
- Component tests for the switches, the refusal and the "Off" / "needs you" badges.
- Backend and frontend checks pass (`ruff`, `mypy`, tests; `eslint`, `tsc`, `vitest`, build, `api:check`).
- Live (owner): Quotex switched off on the dashboard; the log shows no more Quotex attempts.

### Phase 24 — Settle faster, so martingale steps stop drifting (backend)

**Goal:** the time from a trade's expiry to its known result falls from about 3.6 s to about 1 s on `1HZ75V`,
so each step of a chain starts about 1.5 s after the previous one ends instead of 4.1 s.

**Scope**
- **Measure first.** `npm run deriv:check -- --order --timeline` (demo only) places a few 1.00 trades and prints
  the time of each contract update after expiry with its fields (`is_expired`, `exit_tick`, `exit_tick_time`,
  `status`, `is_sold`), and the asset's own price ticks around the expiry. The owner runs it; the output decides
  which of the two ways below is used, and is in the report.
- **The early result (D-82).** The engine acts on the result as soon as it is certain, instead of waiting for
  Deriv to mark the contract sold: either from the first contract update that carries the exit price, or from
  the asset's price stream (it compares the exit price with the entry price by Deriv's rule: equal is a loss).
  The profit is the contract's payout or minus the stake. Deriv's own result, when it comes, is still the one
  stored; if it ever differs from the early one, the trade is marked, logged (`deriv_early_result_mismatch`) and
  shown in the phase report, and the early path can be turned off in the settings.
- **The latency report** (`npm run latency`) gains "expiry → result" and "previous expiry → next step sent".

**Acceptance criteria**
- Tests against the fake server: the early result for won, lost and equal exit; Deriv's later result agrees and
  is stored; a disagreement is marked and logged; with the early path off, the engine waits as today.
- `ruff`, `mypy`, the whole test suite pass.
- Live (owner): a 30-minute session on `1HZ75V` on the demo; `npm run latency` shows the median "expiry →
  result" and "previous expiry → next step sent", against 3.6 s and 4.1 s before; no mismatch, or every one
  explained.

---

## Phase 25 — The growing flip strategy (decision D-83)

**Why (owner's request, 2026-11-19):** a fifth strategy whose steps change direction in growing blocks:
Buy, Sell, Buy, Buy, Sell, Sell, Buy, Buy, Buy, or the mirror starting with Sell. It is used mainly in
trading sessions: the pair's two legs go out on the same candle in opposite directions, as with the flip
strategies today.

**Fixed by the owner:**
- **The name** is "Growing flip".
- **The direction is relative to the chain's first trade.** A leg that starts with Buy follows the first
  line; one that starts with Sell follows the mirror. In a session the CALL leg follows the first line and
  the PUT leg the second, automatically.
- **When the steps are used up and the last trade loses,** the chain is lost (`exhausted`), like the other
  strategies.

**The rule.** Step k (0 = the first trade) goes in the first trade's direction ("same") or the opposite
("flipped"):

| step | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| direction | same | flipped | same | same | flipped | flipped | same | same | same |
| starting with Buy | Buy | Sell | Buy | Buy | Sell | Sell | Buy | Buy | Buy |
| starting with Sell | Sell | Buy | Sell | Sell | Buy | Buy | Sell | Sell | Sell |

- **Blocks of 1, 1, 2, 2, 3 trades.** A win ends the chain; a loss moves to the next step at
  base × that step's multiplier.
- **At most 9 trades:** the first trade plus up to **8** follow-ups, so 8 multipliers. Fewer steps simply
  stop earlier.

**Scope**
- **Backend:**
  - `Strategy.GROWING_FLIP` (`growing_flip`) and its step directions in `app/engine/strategies.py`.
  - It joins `FLIP_STRATEGIES`, so a Telegram group using it keeps D-9 and D-70 (one chain at a time, or the
    opposite pair if allowed).
  - The API refuses more than 8 steps for it (422, with the reason).
  - A migration only if the stored column checks the list of strategies (it is a plain text column today).
  - `openapi.json` regenerated.
- **Dashboard:**
  - "Growing flip" in the strategy picker of the group and session forms, with a one-line description of the
    pattern.
  - The forms allow at most 8 steps for it.
  - Reports and history show the strategy's name like the others.
- **Guides:** DOMAIN §2 (the strategies), OPERATIONS (sessions), DECISIONS (D-83).

**Acceptance criteria**
- Unit tests: the directions for steps 0-8, from Buy and from Sell. The stakes follow the multipliers. A win
  at any step ends the chain. A ninth loss ends it `exhausted`. More than 8 steps is refused.
- Engine test: a session pair on growing flip, with both legs losing step after step. The CALL leg sends
  Buy, Sell, Buy, Buy, Sell…; the PUT leg sends the mirror, each leg's step going out the moment its loss is
  known.
- Form tests: the choice, the 8-step limit and the description.
- `ruff`, `mypy`, the whole test suite, `eslint`, `tsc`, `vitest`, build and `api:check` pass.
- Self-test on `npm run demo`: a growing-flip session sends the pattern.

**Not in this phase:** continuing the pattern beyond 9 trades; other patterns or a pattern editor.

---

## Phases 26-28 — Backtesting the strategies on Deriv's price history (decision D-84)

**Why (owner's request, 2026-11-19):** to see how each strategy (no martingale, martingale, flip every loss,
two-step flip, growing flip) and each choice of steps and multipliers would have done on Deriv's real past
prices before using it on the demo or on real money. The dashboard gets a Backtest page, and fresh price
history can be downloaded from it.

**What a backtest is here.** A trading session replayed on stored price ticks instead of a live broker:
- the same window, trade length, mode (one pair at a time, or a pair at every candle), base stake, steps and
  multipliers as a session form;
- each pair opens a CALL and a PUT on the same candle, and each leg runs its chain with **the engine's own
  strategy code** (`app/engine/strategies.py`, `Chain`), so the backtest follows exactly the live rules;
- each trade is decided by **Deriv's rule** (D-82): the entry is the first tick after the purchase, the exit
  is the latest tick at or before the end time; Rise wins strictly above the entry, Fall strictly below,
  equal loses;
- a follow-up step goes out a set delay after the previous trade ended (default 1.0 s, as measured live
  with the early result), so steps drift like they do live.

**What it cannot know, said on every result:**
- Deriv does not keep past payouts: the payout % is an assumption the owner sets (default 88%, measured on
  `1HZ75V` on 2026-11-17/19).
- Order confirmation time, network drops and missed trades are not simulated.
- A strategy changes how wins and losses bunch together, not the odds; on a random index with a payout
  under 100% the expected result is slightly negative. The useful output is the risk: how often chains run
  out of steps, the largest stake, the worst drawdown.

---

## Phase 26 — Price history: download and store (backend)

**Scope**
- **`app/deriv/history.py`:** downloads ticks with Deriv's public `ticks_history` call (`style: ticks`, at
  most 5,000 per request, paging by time). It uses only the app id (no token, no login, no account) and its
  **own WebSocket connection**, never the engine's, so a download cannot slow the order path (hard rule 5).
  Only `app/deriv/` talks to Deriv (D-74).
- **Storage in a separate SQLite file,** `data/history.db` (git-ignored like the rest of `data/`):
  - a day of `1HZ75V` is about 86,400 ticks, so a month is millions of rows; keeping them out of
    `quotex.db` keeps the trading database small and its writer free;
  - tables: `ticks (symbol, epoch, quote)` with the key `(symbol, epoch)`, and `downloads` (each request:
    symbol, from, to, state, ticks stored, error, times);
  - rows are written in batches in a worker thread, so the event loop is never blocked (the stall
    watchdog of D-80 would report it).
- **A download job:** one at a time, in the background.
  - It skips the parts of the range already held, so it can be resumed or repeated.
  - It can be cancelled.
  - It reports progress (ticks stored, up to which time) as a bus event, so the dashboard updates live.
  - It stops at the oldest tick Deriv offers and says so ("Deriv's history for R_75 starts at …").
  - A dropped connection fails the job with the reason; what was stored stays.
- **API:**
  - `GET /history`: the assets held, with the ranges covered and the number of ticks.
  - `POST /history/downloads` (asset, from, to; at most 31 days per request): starts a download; 409 if
    one is running.
  - `GET /history/downloads`, `POST /history/downloads/{id}/cancel`.
  - `DELETE /history/{asset}`: forgets an asset's stored ticks.
  - Admin only, like the rest of the dashboard.
- **`npm run history:download -- --asset 1HZ75V --days 7`** does the same from the terminal.

**Acceptance criteria**
- Against the fake Deriv server (it gains `ticks_history`): paging over more than 5,000 ticks; a range
  partly held downloads only the gap; cancel stops it and keeps what was stored; a dropped connection fails
  the job with the reason; the start of Deriv's history is reported.
- The download never uses the engine's adapter; an architecture test keeps `ticks_history` inside
  `app/deriv/`.
- API tests: start, 409 while running, list, cancel, delete; progress events published.
- Writing 100,000 ticks does not block the event loop for more than 100 ms at a time (test).
- `ruff`, `mypy`, the whole test suite pass.
- **Owner's check (or mine, with permission; no token needed):** `npm run history:download -- --asset 1HZ75V
  --days 1` and the same for `R_75`; the report says how far back Deriv's history goes for each.

---

## Phase 27 — The backtest engine and its API (backend)

**Scope**
- **`app/backtest/`:**
  - `replay.py`: given the stored ticks and a session-shaped setup, walks the candles of each day's
    window, opens the pairs (both modes, D-72's soft stop at the window's end: running chains finish),
    and runs each leg's chain through `plan_step` / `Chain.apply_result`. Pure and synchronous, run in a
    worker thread.
  - Trades are decided by Deriv's rule (above). A trade whose ticks are missing from the stored history
    is not guessed: the candle is skipped and counted ("no price data").
  - Optional limits, as in a session: stop the day after a loss of X or a profit of Y.
- **One run can compare several strategies** on the same prices: the owner picks any of the five (and,
  for each, its steps and multipliers), and each becomes a column of the result.
- **Results, per strategy:** trades, chains, chains won at step k (a histogram), chains lost (exhausted),
  win rate, total profit, the largest stake sent, the most money in play at once, the worst drawdown and
  when, the longest run of lost chains, and the profit per day. Plus the list of chains (each trade:
  times, direction, stake, entry, exit, result), to look at one in detail.
- **Storage:** runs and their results in `data/history.db` (`backtests`), so they survive a restart and
  can be compared later. A run stores its setup, the assumptions (payout, step delay) and the history it
  used.
- **API:**
  - `POST /backtests` (setup; checked like a session form, including the 8-step limit of growing flip):
    starts a run in the background, one at a time, with progress events.
  - `GET /backtests`, `GET /backtests/{id}` (summary per strategy), `GET /backtests/{id}/chains`
    (paged, filtered by strategy and result), `DELETE /backtests/{id}`, `POST /backtests/{id}/cancel`.
  - "Start from a saved session": the setup can be copied from an existing session.
- **`npm run backtest -- --asset 1HZ75V --from … --to … --strategy growing_flip …`** prints the same
  summary in the terminal.

**Acceptance criteria**
- Hand-made tick series with known outcomes: a won CALL and a lost PUT on the same candle; an equal exit
  loses; the entry is the first tick after the purchase, the exit the latest at or before the end; a
  follow-up's entry is shifted by the step delay.
- For each of the five strategies, a losing series gives exactly the live step directions and stakes
  (the same expectations as the engine tests, growing flip included) and ends `exhausted`.
- Both session modes, the soft stop at the window's end, the daily limits, and "no price data" skips.
- The same ticks and setup always give the same result (deterministic).
- A month of 1-second ticks with five strategies runs in under a minute on this PC (measured, reported).
- API tests for every route; `ruff`, `mypy`, the whole test suite pass.

---

## Phase 28 — The Backtest page (dashboard)

**Scope**
- **A Backtest page** in the menu, with three parts:
  - **Price history:** the assets held, the ranges covered and their size; a form to download more
    (asset, from, to) with a live progress bar and Cancel; Delete per asset. Assets come from the Deriv
    asset list (`/deriv/assets`).
  - **New backtest:** a form shaped like the session form (asset, days and window, trade length, mode,
    base stake, limits), "copy from a session", one or more strategies each with its steps and
    multipliers, and the assumptions (payout %, step delay) shown and editable. It warns when the range is
    not fully downloaded.
  - **Results:** a table comparing the strategies (the figures of Phase 27), a cumulative profit chart
    per strategy, a "chains won at step k / lost" bar chart, and the list of chains with a detail view of
    each trade. Past runs are listed and can be reopened or deleted. Every result shows the assumptions
    and "a backtest is not a prediction".
- Progress of downloads and runs over the existing WebSocket events.
- **Guides:** OPERATIONS (how to download and run a backtest, how to read it), DOMAIN (the replay rules),
  API, ARCHITECTURE (the history file and the worker thread), DECISIONS (D-84 settled).

**Acceptance criteria**
- Component tests: the download form and its progress and cancel; the backtest form (validation like the
  session form, the 8-step limit, several strategies); the results table and charts from a fixture; the
  run list.
- `eslint`, `tsc`, `vitest`, build and `api:check` pass, and the backend suite.
- Self-test on `npm run demo` (the fake Deriv serves generated ticks): download a day, run all five
  strategies, see the comparison.
- **Owner's check:** download a week of `1HZ75V` from the page, run your session's setup with all five
  strategies, and look at the results.

**Not in Phases 26-28:** replaying stored Telegram signals (the "backtester over stored messages" in the
backlog); Quotex price history (pyquotex has no reliable history); optimising multipliers automatically;
historical payouts.

---

## Phases 29-32 — Trading the trends between consolidations (decision D-85)

**Why (owner's idea, 2026-11-19/20):** chains that run through all their steps mostly happen in
consolidations: sideways stretches where buy and sell candles alternate (the owner's chart showed one that
took a flip chain to about step 7). The owner's view: once a consolidation ends, the market trends for a
while before the next one. So a session should start just after a consolidation ends, run for about as long
as a trend usually lasts (or until the next consolidation shows up), then stop and wait for the next one.

**The owner's starting definition** (2026-11-20: *not to be taken as final*: Phase 29 tries other patterns
and suggests the one that best describes the stretches that hurt chains):
- **Consolidation:** at least **5 alternating candles** in a row (buy, sell, buy, sell, buy, or the
  mirror).
- **Its range:** from the lowest low to the highest high of those candles.
- **Breakout:** **consecutive candles** breaking outside the range, above its high or below its low.
- **Trend:** the time from a breakout until the next consolidation is found.
- **Timeframes:** M1 and M5 first, but any candle length can be chosen, to try other timeframes later.
- **Trading the trend:** a pair at every candle with the flip strategy.
- **A Market page** on the dashboard where the owner can check, by eye, that the engine finds the same
  consolidations and trends as they would.

**Settings with a default the owner can change** (on the Market page, in backtests, and later in a
session):

| setting | default | meaning |
|---|---|---|
| candle length | M1 (60 s) | any length: 15 s, 1 min, 5 min, 15 min, 1 h … |
| alternating candles | 5 | the least candles in a row that alternate colour |
| breakout candles | 2 | consecutive candles needed outside the range |
| breakout by | close | `close`: the candles close beyond the high or low; `touch`: any part of them does |
| equal candle | ends the run | a candle that closes where it opened is neither buy nor sell, so it ends an alternating run |

**One definition everywhere.** The same detector (`app/market/`, pure code, tested on hand-made candles)
builds the candles from stored or live prices, finds the consolidations and trends, and serves:
- the Market page;
- the statistics;
- the backtests;
- later, the live sessions.

So what the owner checks on the chart is exactly what trades.

**The honest test.** A week of Volatility 75 (1s) showed that alternating candles do not predict the next
candle (about 50%, 2026-11-19). The idea stands only if the stretch after a breakout trends more than the
market does at a random moment. Phase 29 measures exactly that, on prices not used to choose the settings,
before any money is at stake. Phase 32 (live) is built only if Phase 31 shows the trend sessions beat
always-on sessions on such prices. (Phase 31 did not show it; on 2026-12-07 the owner decided to build
Phase 32 all the same: D-90.)

---

## Phase 29 — Candles, the consolidation detector and its statistics (backend)

**Scope**
- **`app/market/candles.py`:** candles of any length from stored prices (open, high, low, close, number of
  prices). They are aligned on the epoch like session candles (M1 at :00, M5 at :00, :05 …), and a candle
  with no price is a gap, never invented.
- **`app/market/detector.py`:** with the settings above, finds every consolidation, breakout and trend:
  - **consolidation:** where its alternating run starts and ends, the number of candles, the range high and
    low; it lasts until the breakout, so candles that stop alternating but stay inside the range still
    belong to it;
  - **breakout:** when, in which direction, and how far the price went;
  - **trend:** from the breakout to the next consolidation: its length in candles and minutes, and how far
    the price moved.
  The detector reads candles one at a time and never looks ahead, so the live engine can run the same code
  later.
- **Statistics** (`app/market/stats.py`):
  - how long trends last (average, median, quartiles, longest), per asset and timeframe;
  - **the comparison that decides:** the same figures for stretches started at random moments;
  - does the breakout direction continue? The share of next candles going the breakout's way, against the
    53.2% needed to break even at 88%;
  - **the same on two separate periods**, so a setting chosen on one is checked on the other.
- **Patterns compared (the owner's request, 2026-11-20).** The owner's alternation rule is one pattern
  among several; each is a setting of the same detector (range, breakout and trend work the same way):
  - `alternating`: N candles in a row alternating colour (the owner's);
  - `mixed`: in the last N candles, most of them change colour (tolerates one candle that does not);
  - `tight`: the last N candles fit in a range no wider than a set multiple of the average candle;
  - `overlap`: N candles in a row, each opening and closing inside the previous candle's high and low;
  - `choppy`: over the last N candles, the net move is a small share of all the up and down moves.
  **How they are judged:** a flip chain loses step after step exactly while candles alternate, so a
  stretch that hurts is a run of alternating candles long enough to take a chain deep. A pattern is better
  when (1) more of those stretches fall inside the consolidations it finds (it describes them), and (2)
  chains started in the trends it allows go deep less often than chains started at any moment (it is
  useful to trade by), while still leaving enough time to trade. The report suggests one pattern and its
  settings, and the Market page lets the owner compare them by eye.
- **API:**
  - `GET /market/candles?asset&length&from&to`: at most 5,000 candles a request, for the chart;
  - `POST /market/scan`: an asset, a period, a timeframe and the settings give the consolidations,
    breakouts and trends, plus the statistics. It runs in a worker thread and can scan weeks.
- **`npm run market:scan`** prints the statistics in the terminal.

**Acceptance criteria**
- Hand-made candles:
  - 5 alternating candles make a consolidation, 4 do not;
  - an equal candle ends the run;
  - the range is the lowest low and the highest high;
  - 2 consecutive closes above the high make an up breakout, and one does not;
  - `touch` against `close`;
  - candles inside the range after the alternation stay in the consolidation;
  - a trend ends where the next consolidation starts;
  - a gap in the prices ends any run.
- Candles from prices: M1 and M5 boundaries, open is the first price and close the last, gaps stay gaps.
- The detector never looks ahead: feeding the candles one by one gives the same result as all at once.
- The statistics on made-up candles with a known answer; the random-moment comparison.
- API tests; `ruff`, `mypy`, the whole test suite.
- **Run on the stored week of Volatility 75 (1s)** (and a week of Volatility 75), M1 and M5. The report
  shows the trend lengths and the comparison with random moments: the first real answer to the owner's
  question.

---

## Phase 30 — The Market page (dashboard)

**Scope**
- **A candlestick chart** of any stored asset:
  - choose the timeframe (M1, M5, M15, H1 or any number of seconds);
  - scroll and zoom with the mouse;
  - jump to a date and time.
  It loads more candles as you scroll.
- **The definition** in a small form (alternating candles, breakout candles, close or touch). *Scan*
  marks the chart:
  - each consolidation as a box over its candles, from the range low to the range high;
  - each breakout with an arrow (up or down);
  - each trend as a shaded stretch until the next consolidation.
- **The list of what was found:** time, number of candles, range, breakout direction, how long the trend
  after it lasted. **Clicking a row moves the chart to it and highlights it.**
- **The statistics** of the scan, with the random-moment comparison in words ("trends after a breakout
  lasted a median 6 min; stretches started at random: 6 min").
- **Assets by name:** *Volatility 75 (1s) Index (1HZ75V)*.

**The chart library (decision D-85, approved by the owner 2026-11-20):** a candlestick chart with scrolling,
zooming and boxes is a large piece of work by hand, so the page uses **TradingView Lightweight Charts** (`lightweight-charts`,
Apache 2.0, about 45 kB, no other dependencies). It is made for exactly this and runs inside the page, with
no TradingView account and nothing sent anywhere. It would be the first new dashboard dependency since
Phase 7, pinned to an exact version. The pattern can be chosen on the page.

**Acceptance criteria**
- Component tests: the timeframe switch, the date jump, the settings form and its checks, the list, and
  clicking a row asks the chart to show and mark that consolidation.
- The marks are drawn from the API's answer (a fixture), not computed again on the page.
- `eslint`, `tsc`, `vitest`, build, `api:check`.
- Self-test on `npm run demo`.
- **The owner's check:** open Volatility 75 (1s) on M1 and M5, look at a dozen consolidations the engine
  marked, and confirm "yes, that is what I mean", or say what differs. The definition is adjusted before
  Phase 31 if needed.

---

## Phase 31 — Backtesting the trend sessions

**Scope**
- **A new way for a backtest to open pairs:** "after a breakout" instead of "all through the window".
  - **Start:** on the candle after a breakout (the detector's own breakout, at the moment it would be known
    live, never earlier).
  - **Stop:** after a set time (default: the median trend length from Phase 29), or as soon as a new
    consolidation is found, whichever comes first. The running chains finish, as in any session. Then it
    waits for the next breakout.
  - **Pairs:** a pair at every candle, with the open-pair limit as today.
  - **Strategy:** flip every loss by default, any of the five allowed.
  - Optionally within a daily window and on chosen days, like a session.
- **Compared side by side** on the same prices:
  - trend sessions;
  - the same pairs all through the window (what is traded today);
  - trend sessions with the other strategies.
  Judged on profit, worst drawdown, chains lost every step and largest stake.
- **Two periods:** the settings are chosen on one period and judged on another. The result page says
  which is which.
- The Backtest page gains the start rule; the Market page can show where a backtest's pairs were opened.

**Acceptance criteria**
- Hand-made prices: pairs open only after a breakout, never before it is known; they stop on time or at
  the next consolidation, whichever is first; running chains finish; then it waits again.
- The detector in the backtest finds exactly what the Market page shows for the same settings.
- Determinism, API and form tests, the whole suite.
- **A run on at least two separate weeks of Volatility 75 (1s), M1 and M5,** against always-on sessions.
  The report says plainly whether trend sessions did better, and on which figures.

---

## Phase 32 — Trend sessions live (decision D-90)

Phase 31 did not show that trend sessions do better than always-on ones. The owner decided on
2026-12-07 to build them anyway, to use them on live markets.

**Scope**
- **A choice on a session:** open pairs *all through the window* (as before) or *only after a breakout*,
  with the same pattern and breakout settings as the Market and Backtest pages, and a limit on how many
  candles after a breakout pairs still open (default 20, empty for none). A new session starts with *all
  through the window*; existing sessions do not change.
- **Live prices:** the last 100 candles are read from Deriv's price service, then Deriv's price stream is
  followed; the same detector (`app/market/`) reads both. Candles are as long as the trade.
- **When a pair opens:** only while a trend is on, at the moments a backtest "after a breakout" would.
  Everything else of a session is unchanged: window and days, the two modes, strategy and stakes, targets,
  maximum pairs, Stop, the kill switch, limits, demo or REAL.
- **Nothing on guessed data:** no pair while the prices are being read, while the candle that just ended
  is not complete, while no price arrives, or after a reconnect until they are read again.
- **On screen:** the Sessions and Live pages say whether the market is consolidating (with its range),
  trending (which way, since when) or still loading, and whether pairs are opening.
- **Deriv only** (Quotex gives no price history), trade lengths up to 15 minutes.

**Acceptance criteria**
- On random prices, with every pattern, the live code says "a pair may open" at exactly the moments the
  backtest does.
- On the fake Deriv: no pair before the breakout is known, pairs during the trend, none after the next
  consolidation or after the limit; rounds without a trend are not counted as skipped.
- A silent price stream, a reconnect and a failed read open nothing until the prices are read again.
- Prices are followed only while such a run is going; a session that opens all through its window never
  reads them, and the order path is untouched.
- A trend session on Quotex, or with trades longer than 15 minutes, is refused with the reason.
- Existing sessions are unchanged by the database migration.
- `ruff`, `mypy`, the whole test suite; `eslint`, `tsc`, `vitest`, build, `api:check`.
- Self-test on `npm run demo`.
- **The owner's check:** a trend session on the Deriv demo.

**Not in Phases 29-32:** other definitions of a trend (moving averages, ADX), predicting the breakout
direction, Quotex (no price history), Telegram groups.

---

## Phase 33 — A public web address with Caddy (decision D-86)

**Why:** the owner wants the dashboard reachable from any device and, after Phases 34+, by invited
people, without the SSH tunnel. There is no domain yet: a free name made from the server's address
(`<ip-with-dashes>.sslip.io`) is used until there is one, then one setting changes.

**Until Phases 34+ (more users) exist, the public page leads to the one owner account.** The setup code
(D-59), the login throttle and a strong password are what stand between the internet and the trading
accounts. That is why this phase hardens the login side before opening anything.

**Scope**
- **Caddy in front of the application, in Docker.** A second service in an extra compose file,
  `compose.public.yaml`, used on the server with
  `docker compose -f compose.yaml -f compose.public.yaml up -d`. The plain `compose.yaml` stays private
  (127.0.0.1 only) for a PC.
  - Caddy (pinned image) listens on ports 80 and 443 and gets a trusted HTTPS certificate by itself
    (Let's Encrypt, ZeroSSL as its fallback). Port 80 only redirects to HTTPS.
  - It passes everything, the WebSocket `/ws` included, to the application over a private Docker network.
    The application's own port stays published to the server's 127.0.0.1 only, so the SSH tunnel keeps
    working as a back door.
  - Caddy adds the security headers the application does not send: HSTS, `X-Content-Type-Options:
    nosniff`, `Referrer-Policy: same-origin`, `X-Frame-Options: DENY` (no framing), and drops its
    `Server` header. Its certificates are kept in a volume of their own; its access log is rotated.
  - One setting, `PUBLIC_HOST` in the `.env` beside `compose.yaml`, names the address for both Caddy and
    the application. With a domain later: change it and restart.
- **The application learns about the proxy** (new settings, off by default; nothing changes on a PC):
  - `PUBLIC_HOSTS`: host names served *in addition to* localhost. The host check stays on for every other
    name, instead of being switched off with `ALLOW_PUBLIC_BIND` (which is kept, but not used here).
  - `TRUSTED_PROXY`: the one address (Caddy's, fixed on the private network) whose `X-Forwarded-For` and
    `X-Forwarded-Proto` are believed. From any other address they are ignored, so a request through the
    SSH tunnel or a forged header cannot pretend to be someone else.
  - With that, the application sees the visitor's real address and `https`, so:
    - the login cookie is marked `Secure` (HTTPS only) behind Caddy (today it never is, because the
      application sees Caddy's plain-HTTP connection);
    - the login throttle counts failures per real visitor address, not per Caddy (today everyone behind
      the proxy would share one address: one attacker could lock everybody out);
    - the log records the real address of each login attempt.
  - FastAPI's own pages (`/docs`, `/redoc`, `/openapi.json`) are served only to requests addressed to
    localhost (the tunnel), never on the public name.
  - The Origin check is unchanged: the browser's `Origin` must match the public name, so other sites
    still cannot send commands through a logged-in browser.
- **The server:**
  - the firewall (`ufw`) allows only SSH (22), 80 and 443;
  - SSH accepts keys only (password logins off);
  - a check that Docker's own port publishing does not open anything else (Docker bypasses `ufw` for
    published ports: only Caddy's 80/443 may be published to the world).
- **Docs:** [DEPLOY_VPS_DOCKER.md](DEPLOY_VPS_DOCKER.md) gains "Making it public" (DNS-free name, the
  firewall, SSH hardening, starting Caddy, checking it from outside, switching to a domain later, going
  back to private); DEPLOYMENT.md's "If you must put it behind a web address" points to it; ARCHITECTURE,
  FAILURE_MODES (certificate cannot be obtained or renewed, Caddy down), TROUBLESHOOTING and API are
  updated. `.env.example` lists the new settings.

**Acceptance criteria**
- Tests (with the application's own middleware, no live proxy needed):
  - a public host name is served only when listed; any other name is still refused;
  - forwarded headers are believed only from the trusted proxy address; from anywhere else they change
    nothing (the address and scheme stay as connected);
  - behind the trusted proxy with `https`, the login cookie is `Secure`; on plain local HTTP it is not;
  - failed logins from two visitor addresses behind the proxy are throttled separately;
  - `/docs` and `/openapi.json` answer on localhost and are refused on the public name;
  - a WebSocket from the public origin is accepted; one from another site is refused.
- **On this PC with Docker Desktop:** both compose files together start healthy; Caddy serves
  `https://localhost` (its own local certificate) to the dashboard, the login and the live updates; the
  headers above are present; the application's port answers only on 127.0.0.1.
- `ruff`, `mypy`, the whole backend suite, the frontend checks.
- **The owner, on the server** (following the new guide section): the dashboard opens at
  `https://<ip-with-dashes>.sslip.io` on a phone over mobile data with a valid padlock; `http://` redirects
  to `https://`; from outside, port 8000 does not answer; the SSH tunnel still works.
- Not verifiable by me: anything on the real server or the public internet (certificate issuance, the
  firewall, a phone). Said so in the report, with the owner's results once the steps have been run.

**Not in this phase (Phases 34+, planned next):** more than one user, invitation links, an owner column on
groups, chains, trades and stored logins, per-user brokers and Telegram, a bigger server. Also not: a CDN
or Cloudflare, a domain purchase, email.

---

## Phases 34-37 — More people, each trading on their own (decisions D-87 to D-89)

**Why:** the owner wants to invite people who get an account like the owner's: their own broker and Telegram
logins, their own groups, chains and sessions, and their own choice of demo or REAL, without the owner's
consent. The owner is the one admin: invites people, sees each account's status (not their trades), and can
deactivate them. There is no email yet: Phase 36 makes the links and the owner copies and sends them by
hand; Phase 37 adds a Telegram bot that sends them (and, with a domain, email can be added the same way,
without changing the links).

**Today everything exists once.** `main.py` builds one engine, one controller, one live picture and one set
of stored logins; no table says whose a row is. So the work is ordered to keep anyone from seeing anything
that is not theirs at every step:

1. **Phase 34**: every record gets an owner, and every query, report and live update is filtered by it.
   Still only the owner can log in.
2. **Phase 35**: one engine per person, each with its own brokers and Telegram. Still only the owner.
3. **Phase 36**: invitations, password resets, and the Users page. Only now can a second person log in.
4. **Phase 37**: a Telegram bot that sends the links. It is a phase of its own because it needs the real
   Telegram, which cannot be tested here; everything before it is tested on fakes.

**Size:** 2-4 people at first (the owner's estimate). SQLite stays. Each running engine costs memory;
Phase 35 measures how much, and the 1 GB server may need to grow to 2 GB.

**Before inviting anyone (the owner's call):** the backlog has asked for a legal check of a multi-user
version, and of Quotex's and Deriv's terms on letting other people trade through this server. This plan
does not depend on it, but invitations should wait for it.

### Phase 34 — Every record belongs to a person (backend; nothing visible changes)

**Scope**
- **An owner column** (`user_id`, required, indexed) on `groups`, `signals`, `chains`, `trades`,
  `risk_events`, `balance_snapshots`, `trading_sessions`, `session_runs`, the stored logins (`secrets`),
  and the backtests in `history.db`. `group_settings` follows its group.
  - Settings that are a person's (engine on/off, REAL allowed, brokers off, risk limits, account type)
    become per person. Settings that are the server's (log level, Quotex host and time mode, WebSocket
    sizes) stay global and become admin-only.
  - Uniqueness becomes per person: two people may follow the same Telegram chat
    (`(user_id, telegram_chat_id)`).
  - The price history stays shared: it is Deriv's public data, downloaded once for everyone.
- **One migration** gives every existing row to the owner. `npm run backup` comes first in the guide.
- **Stored logins are bound to their person.** The encryption already binds a secret to its name (D-61);
  it then also binds it to the person, so a value copied into someone else's row cannot be decrypted.
  The owner's existing secrets are re-sealed once, at start (the key is needed, so not in the migration).
- **Every way in is filtered:**
  - every database function takes the person explicitly, so forgetting the filter is a type error, not a
    leak;
  - the API answers another person's group, chain, trade, session or backtest with `404`, as if it did
    not exist;
  - reports and CSV exports filter by person;
  - events carry the person; the WebSocket sends each browser only its own person's snapshot and events.
- **`/health`** on the public name answers only `status` and the version. The details (engine, brokers,
  queue) go to the admin, and to the server itself (the Docker health check, the tunnel).
- The command-line tools that touch a person's data (`npm run backtest`, `deriv:check`, `latency`,
  `scripts.owner`) take `--user`, defaulting to the owner.

**Acceptance criteria**
- The migration on a copy of a real-shaped database: every row is the owner's; nothing is lost (row counts
  before and after); downgrade works.
- **Isolation tests with two people** (the second made directly in the test, since there are no invitations
  yet):
  - every API route is listed with its rule (person's own, admin-only, or public), and a test fails if a
    new route has none;
  - for every route that takes an id, person B gets `404` for person A's things, and every list, report
    and CSV is empty for B;
  - B's WebSocket receives none of A's events;
  - a secret copied from A's row into B's cannot be decrypted.
- Everything works as before for the owner: the whole backend suite, the frontend checks, and `npm run demo`.

### Phase 35 — One engine per person (backend, with small dashboard changes)

**Scope**
- **A workspace per person**: their controller, engine (brokers, Telegram listener, chains, risk guard,
  session scheduler), live picture and login services. Built when the person first needs it; at start,
  every person whose engine was left running is recovered and started, as the owner's is today (D-63).
- **Shared by everyone:** the event bus, the database writer, the task supervisor, the stall watchdog and
  the price history.
- **The execution path stays per engine** (Hard rule 5): no lock or wait shared between people between
  "signal received" and "order sent".
- **Each person decides alone**, as the owner does now:
  - their Telegram login (their own `api_id`/`api_hash` and phone);
  - their Quotex and Deriv logins;
  - the REAL switch, with their own password (D-64), and their own kill switch and limits;
  - the default stays demo.
- **One person's trouble stays theirs:** a broker failure or crash in one engine does not stop the others.
- **A limit on running engines**, `MAX_RUNNING_ENGINES` (default 4), so the server cannot run out of
  memory. Starting one more is refused with a sentence that says why.
- **Docs:** ARCHITECTURE (workspaces), FAILURE_MODES, OPERATIONS (memory per engine, when to resize the
  server).

**Acceptance criteria**
- Two people's engines on fake brokers and fake Telegram, side by side:
  - each one's signals become orders on their own fake broker only;
  - stopping, kill-switching or crashing one leaves the other trading;
  - a restart recovers both.
- Signal-to-order time with two engines busy is no worse than with one: the existing benchmark (median
  2.1 ms on loopback) is run both ways and the numbers are in the report.
- Person B switching to REAL needs B's password, not the owner's, and changes nothing for the owner.
- The memory of one, two and four engines is measured (`docker stats` on this PC) and written in the report.
- The whole backend suite and the frontend checks.
- Not verifiable by me: several real Quotex, Deriv or Telegram logins at once from the server (Cloudflare
  has blocked Quotex from that address before).

### Phase 36 — Invitations, password resets and the Users page (backend and dashboard)

**Scope**
- **Invitation links (admin):**
  - on the new **Users** page, "Invite someone": a note (who it is for, for example their Telegram
    @name) and how long the link works (1 hour to 30 days, 3 days by default);
  - the link is shown **once**, with Copy and a ready-made message to paste into Telegram;
  - the link is `https://<public name>/invite#<secret>`;
  - the list shows pending, used, expired and cancelled invitations; a pending one can be cancelled.
- **Accepting:** the page shows that this is an invitation, and the person chooses a username and a
  password. The account is created, the link is used up, and they are logged in. They land on an empty
  dashboard with a short "getting started" note: connect a broker; demo by default.
- **Password resets:**
  - the admin can make a one-time reset link for anyone, from the Users page (1 hour by default);
  - **"Forgot password?"** on the login page: the person types their username, and the admin sees a
    reset request on the Users page and sends a link. The page answers the same whether or not the
    username exists, and requests are throttled per visitor;
  - using a reset link sets the new password and signs out every other browser of that person;
  - the admin's own forgotten password stays with the command on the server (`scripts.owner`).
- **Managing people (admin):**
  - each person's **status**: active or deactivated, created, last seen, engine running or not, demo or
    REAL, brokers connected. Not their trades, balances or logins (owner's choice);
  - **deactivate**: signed out at once (browsers and live updates), their engine stopped like the kill
    switch (no new orders; trades already at the broker settle there), and they cannot log in;
  - **reactivate**: they can log in again; their engine stays off until they start it;
  - **sign out everywhere** for a person.
  - The admin cannot deactivate the admin.
- **Every person, on the Account page:** change their password, and their Telegram @name (so the admin
  knows where to send a link; Phase 37 makes it a verified connection; later, an email address here).
- **Delivery is one seam:** a "channel" that takes a link and a person. This phase has one channel, "the
  admin copies it"; Phase 37 adds the bot, and email can follow, without touching the links.
- **Passwords:** any non-empty password (up to 256 characters), for everyone; the 10-character minimum
  goes (owner's decision). The per-visitor login lock stays.
- **Docs:** a guide "Inviting someone" (for the owner) and "Getting started" (for an invited person), plus
  API, ARCHITECTURE, TROUBLESHOOTING.

**Acceptance criteria**
- Backend tests:
  - invite → accept → logged in with an empty account;
  - the same link a second time, an expired link, a cancelled link and a made-up link are all refused, with
    the same answer;
  - only a hash of each link's secret is stored, and no secret appears in any log;
  - a reset link sets the password and ends the other sessions;
  - "Forgot password?" answers the same for real and unknown usernames, and is throttled;
  - deactivation ends the person's WebSocket and stops their engine;
  - a person cannot reach any admin route (`403`);
  - the admin's status view holds no trade, balance or login.
- Frontend tests for the Users page, the invitation page, the reset page and "Forgot password?".
- On this PC with Docker and Caddy (as in Phase 33): the admin invites a second person in one browser, the
  person accepts in another, both trade on fake brokers, neither sees the other's data, and deactivation
  signs the person out.
- The whole backend suite and the frontend checks.
- The owner, on the server: invite one test account, accept it on a phone, deactivate it.

### Phase 37 — A Telegram bot that sends the links (backend and dashboard)

*Built 2026-12-03; see `reports/phase-37.md` for what was done and how it differs from this plan (an
invitation's own secret is the bot's code; the Connect code is a link kind of its own).*

**Why the first contact is still by hand:** Telegram lets a bot write to a person only after that person
has pressed **Start** in it. A bot cannot message a stranger by @name or phone number. So the owner sends
one short link by hand, once; from then on the bot can reach that person by itself.

**Scope**
- **The bot:** the owner creates it with @BotFather and types its token on the Settings page (admin
  only, encrypted like the other secrets, masked in logs). The application talks to Telegram's Bot API
  over HTTPS, outbound only: no webhook, no new open port. It lives in `app/telegram/`. With no token
  the bot is off and nothing else is affected.
- **Invitation through the bot:** "Invite someone" also gives a link `https://t.me/<bot>?start=<code>`.
  The owner sends that link by hand (anywhere); the person opens it and presses Start; the bot replies with
  their sign-up link and remembers their Telegram (chat and @name). The plain web link from Phase 36 still
  works for anyone who is not on Telegram. The code is single-use and expires with the invitation.
- **Connect Telegram** on the Account page (for someone who signed up by the plain link, or the owner):
  a button opens the bot with a one-time code; the bot answers "Connected as ...". A person can disconnect.
- **Password resets by the bot:**
  - "Forgot password?" for an account with a connected Telegram sends the reset link to that chat at
    once, with no admin in between;
  - the page answers the same for every username (real, unknown, with or without Telegram);
  - an account without Telegram still becomes a request for the admin, as in Phase 36;
  - on the Users page the admin gets "Send by Telegram" next to "Make reset link" for a connected person.
- **What the bot sends:** account messages only: a sign-up link, a reset link, and "your account was
  deactivated / reactivated". No trade or balance information. Anything else said to it gets one line back,
  and it ignores groups.
- **Safety:**
  - codes are random, stored hashed, single-use;
  - a limit of resets per account per hour;
  - a person who blocked the bot, or a failed send, is shown to the admin, who falls back to copying the
    link;
  - the update loop backs off on Telegram errors and never stops the application.

**Acceptance criteria**
- Tests against a fake Bot API (no real Telegram):
  - Start with a valid code replies with the sign-up link and stores the chat;
  - an invalid, expired, used or cancelled code stores nothing and gets the same reply;
  - a reset for a connected account is sent; for an unknown username or one without Telegram the page's
    answer is identical;
  - the per-account limit holds;
  - the token and the codes appear in no log;
  - the bot off (no token) changes nothing; Telegram errors do not stop the application.
- Frontend tests for the connect button, the new invitation options and the admin's send button.
- The whole backend suite and the frontend checks.
- Not verifiable by me: the real bot. The owner, with a bot from @BotFather: type the token, invite a test
  account with the `t.me` link on a phone, press Start and receive the sign-up link; then use
  "Forgot password?" and receive the reset link.

### Phase 38 — The dashboard on a phone (frontend only)

*Asked for by the owner on 2026-12-04: the interface was not friendly on a phone. Choices made with the
owner: a **hamburger menu** (not a bottom bar), with a modern look. The chart cannot be as good on a small
screen and is not expected to be.*

**Goal:** every page can be read and used on a phone. Nothing changes on a computer.

**Scope**
- The menu becomes a drawer on a screen narrower than 60 rem (960 px): a button opens a panel from the left
  with the pages grouped (Trading, Results, Manage), an icon per page, the current page marked, the
  connection badges, the person's name and Log out. It closes on Escape, on a tap outside and when a page
  is chosen; focus goes into it and returns to the button. The account (DEMO or REAL) and the kill switch
  stay in the bar, always in reach, and the bar stays at the top while scrolling.
- On a screen narrower than 40 rem (640 px): tables with four or more columns become one card per row,
  each value with its column's name; dialogs rise from the bottom as sheets; fields and buttons are
  large enough to tap (44 px) and 16 px so a phone does not zoom; statistics in two columns; tabs scroll
  sideways.
- The Market page's chart is shorter on a phone and says it is better on a wider screen.

**Acceptance criteria**
- Frontend tests: the menu opens and closes (button, Escape, tap outside, choosing a page), is labelled for
  screen readers, keeps Tab inside while open and returns focus; the account and kill switch are outside
  the drawer; the table labelling (wide tables labelled, narrow and merged-cell rows left alone).
- The existing frontend tests, `eslint`, `tsc`, `prettier` and the build pass.
- Not verifiable by me: the real dashboard on a real phone. I check the stylesheet in a headless browser at
  390 px wide; the owner opens the dashboard on their phone.

### Phase 39 — Forms that say what is missing (frontend only)

*Asked for by the owner on 2026-12-06: a form with a missing required field just did not submit, with
no word on what or where.*

**Cause:** about fourteen forms greyed out their button while a required field was empty, so nothing
could be clicked and nothing was said.

**Scope:** every form that has fields to fill in.
- The button is never greyed out for a missing field. Pressing it checks the form, writes the problem
  under each field that needs something (in words: "Type your username."), marks the field, puts the cursor
  in the first one and scrolls it into view. A message goes away when its field is edited.
- Required fields carry a red star after the label.
- A password that is empty is shown on the password field, two that differ on the repeat field.
- The password dialog that guards real-money switches says "Type your password to confirm." instead of
  doing nothing.
- The group, session and market scan forms are checked too: their messages were already under the fields;
  the scan form now also focuses the field.

**Acceptance criteria**
- A test per form kind that submits it empty, sees each message, sees the first field focused, and sees
  that nothing is sent; typing in a field removes its message.
- The existing tests (those that expected a greyed-out button are changed to the new behaviour), `eslint`,
  `tsc`, `prettier`, the build.
- Not verifiable by me: the forms in the running dashboard on a real screen or phone.

### Phase 40 — Watch a backtest replay, inside the Backtest page (backend + frontend)

*Asked for by the owner on 2026-12-06: "I would want to backtest this by myself and the process should
also be visual so that I can confirm if it's doing as I expected."* The owner chose a replay with Play and
Step, using the five patterns that exist.

**Scope**
- **One endpoint** `GET /api/v1/backtests/{id}/replay?run=&start=&end=`: for a finished backtest's run and
  a stretch of at most 24 hours (and at most 1,500 candles) it returns the candles, the consolidations,
  breakouts and trends found by the backtest's own rules, **when the run was allowed to open pairs** ("trading
  ON": after a breakout until the next consolidation or the candle limit, or the session window for an
  always-on run) and every chain that started in it with all its trades (stake, entry, exit, result).
- **A replay panel inside the Backtest result** (no menu item of its own; the owner asked for this on
  2026-12-06: it is part of backtesting, and optional). A finished backtest offers "Watch a run, candle by
  candle", and a "Watch" button under each run in the comparison; nothing is loaded until asked:
  - **it opens by itself when a backtest you start finishes** ("Show the replay when it finishes", ticked by
    default next to Run; the owner asked for this on 2026-12-07), scrolled into view, on the after-a-breakout
    run when there is one; the first stretch always opens at the run's first pair;
  - choose the run, the start and how long to show (1, 3, 6, 12 or 24 hours; 1 by default); it opens at the
    run's first pair; "Go to the first trade" fills the start;
  - the chart shows only what was **known at that moment**: candles up to the playhead, a consolidation
    box once it is found, the breakout arrow when it is known, the "trading ON" band, a marker for each pair
    opened (grey while it runs, green or red when its chain ends);
  - **Play / Pause, Step one candle, Back one candle, Next event, Next pair, speed, a slider, Start over**,
    and "Pause when a pair opens" (off by default);
  - **a status line in words** ("Waiting for a breakout" / "A consolidation is forming" / "Trading ON since
    12:08 (up), until 12:28 or the next consolidation");
  - **rounds in which no pair opened are said, with the reason** (the open-pairs limit, a stop rule of the
    window, no stored prices), in the log and in the status; an always-on run says when its session window
    is, in UTC;
  - **an event log in words** with the time: "Consolidation found: 5 alternating candles, range 123.40 to
    125.00", "Breakout up: 2 closes above 125.00, trading ON", "Pair 3 opened: up 1.00 and down 1.00",
    "Up lost, step 2 at 2.20", "Chain won +0.88", "Trading OFF: a new consolidation was found";
  - **the running profit** of the stretch (number and a small line), and the chain list of the stretch
    (click a row to jump there).
- Nothing is traded; no change to how a backtest is run or stored.

**Acceptance criteria**
- Backend: the stretch's chains are exactly those whose first trade started in it (no others); the ON
  spans of a breakout run are the ones `trend_spans` gives and never start before the breakout is known;
  an always-on run shows the session windows; a backtest of another person, an unfinished one, a stretch
  over 24 hours or 1,500 candles are refused.
- Frontend: the events are in time order and never show something before it was known; Play, Step, Next
  event and Next trade move the playhead as described; the chart gets only the candles up to the playhead.
- Whole suites, `ruff`, `mypy`, `eslint`, `tsc`, `prettier`, the build.
- Checked on the owner's real downloaded prices: the replay's spans equal the backtest's for a day, and I
  look at the page in a headless browser.
- Not verifiable by me: the owner's look at the running page on their screen and phone.

### Phase 41 — The trade history, one row per chain (backend + frontend)

*Asked for by the owner on 2026-12-07: group the trades of a chain, "the first trades is buy and sell, the
recovery strategies after this till maybe stage 4", show it with its total profit or loss, open it to see
the individual trades, sorted by the time the chain started.*

**Scope**
- **A row** is the opening and everything that followed: a session's pair (both sides), a flip group's
  opposite pair (D-70), or a signal's single chain. Newest start first.
- **One endpoint** `GET /api/v1/history` (filters group, account, broker, and how the row ended: profit,
  loss, break even, running, result unknown, not placed; pages), each row with its sides and their trades.
- **The History page**: start time, account, group and pair number, broker, asset, how each side ended
  ("won at step 3"), number of trades, result and total. A row opens into every trade, side by side.
- Read only: nothing changes in how trades are placed or stored. No migration.

**Acceptance criteria**
- Every chain is in exactly one row; a row's total is the sum of its trades' profit; newest start first.
- The result filter agrees with what each row says.
- Another person's rows are never shown.
- Building a page does not hold the engine's thread for long, also with a large history.
- Works on a phone. Whole suites, `ruff`, `mypy`, `eslint`, `tsc`, `prettier`, the build.
- Checked on a copy of the owner's real history, and looked at in a headless browser.

### Not in Phases 34-37

- Sending links by email (with a domain; the channel seam makes it an addition).
- Trade or balance messages from the bot (a later step if wanted).
- Deleting a person and all their data (deactivation is the tool for now).
- More than one admin, or handing the admin role over.
- The admin seeing other people's trades.
- PostgreSQL (fine to add later; 2-4 people fit SQLite).
- Payment or billing.

---

## Phases 42-44 — Comparing strategies in the live market (decisions D-91 onwards)

The owner wants to compare strategies on the market as it is, because a backtest of the same minutes does
not give the live result (a few seconds' difference in when a trade starts can change a whole chain).
Planned on 2026-12-08 from the owner's description.

## Phase 42 — Several sessions at once (decision D-91)

**Scope**
- Windows of enabled sessions may overlap; *Start now* works while other sessions run. One run per session.
- Each run keeps its own targets, counters, result, chains and market watch; stopping one leaves the others.
- The account is shared: the kill switch and the account's limits are over all runs; the account cannot be
  switched, nor a broker switched off, while any run uses it.
- One session's slow broker answer must not make another miss its start.
- Runs found going after a restart each carry on.
- The Sessions page shows every running session, and a side-by-side table when there are two or more.

**Acceptance criteria**
- Two sessions with the same window both open their pairs at its start, also on the same asset, and their
  results stay apart.
- Stopping one, or its target, leaves the other trading; the kill switch and an engine stop end all.
- A broker that does not answer for one session's asset does not delay the other's first pair.
- The order path is unchanged. No migration.
- Whole suites, `ruff`, `mypy`, `eslint`, `tsc`, `prettier`, the build; checked on the demo's fake brokers.

## Phase 43 — Simulated strategies beside a real session, on Deriv (decision D-92)

**Scope**
- A Deriv session may carry up to five simulations, each with its own strategy, base stake and multipliers,
  opening all through the window or only after a breakout. Everything else is the session's.
- A simulation places no order and touches no money, risk limit or report.
- It watches the same live prices, takes the same start second and payout as the real trade of the same
  moment, stops at its own targets, and its result is shown beside the real one, with its trades.
- Each result is shown with how often the price rule agreed with the run's own real trades.

**Acceptance criteria**
- A simulation decides its trades from the prices and sends nothing: the broker receives only the real
  run's orders, and the run's result, chains and reports are unchanged by simulations.
- Where there is a real trade of the same candle, leg and step, the simulated one starts at its second.
- Each simulation has its own targets, pair limit and breakout watch; *Stop* and the kill switch stop them;
  a real run ending by its own target leaves them running.
- Missing prices are read from Deriv's history or the chain is marked, never guessed.
- A simulation that fails costs the real run nothing.
- Results and trades are stored (migration 0012), belong to their owner, and are shown on the Sessions page,
  also on a phone.
- Whole suites, `ruff`, `mypy`, `eslint`, `tsc`, `prettier`, the build; checked on the demo's fake brokers.

## Phase 44 — The same on Quotex (decision D-93)

Quotex does not publish how it decides a trade, so a simulation's agreement with the owner's real Quotex
trades is measured and shown, not assumed. The owner: "even if it won't be perfect in Quotex we can do our
level best to simulate it".

**Scope**
- A Quotex session may carry the same simulations as a Deriv one (up to five; other strategies, all through
  the window or only after a breakout, no order, no money).
- Quotex's live prices come through the Quotex adapter (`watch_prices`), in the price stream's own clock;
  the adapter says where a trade's prices are read and when it ends (`TradePricing`): a Quotex trade ends on
  the next whole candle, not a length after its start.
- The simulator asks the broker for that, and uses Quotex's measured delays until the run has taught it its
  own (1.8 s from deciding a pair to the broker's acknowledgement, 0.95 s from a trade's end to the next step).
- A breakout simulation on Quotex learns the market from the live prices alone (Quotex has no tick history).
- The agreement with the run's real trades is shown, as on Deriv.

**Acceptance criteria**
- A Quotex session saves simulations, also ones that open after a breakout; a *real* session that opens only
  after a breakout stays Deriv-only (it must not trade on a market it has not seen).
- A simulation sends nothing: the broker receives only the real run's orders.
- A Quotex simulated trade starts when the real one was acknowledged and ends on the whole minute; entry and
  exit come from the live stream; a gap in the stream ends the chain "without a price", never a guess.
- The pricing rule is the library's own expiry formula and is tested against it (the replay of the library's
  protocol on a local server), including `TIMER` mode and a clock that differs from the PC's.
- Whole suites, `ruff`, `mypy`, `eslint`, `tsc`, `prettier`, the build; checked on the demo's fake Quotex.
- Not verifiable offline, said so in the report: the live tick format, Quotex's clock against the PC's, and
  the entry-price convention; the comparison's *agreed* figure is how the owner finds out.

---

## Phase 45 — The Owner's Custom Strategy with Saved Patterns (decision D-94)

**Why (owner's request):** the owner wants to write their own direction pattern for every trade in a chain (e.g. `Buy, Sell, Buy, Buy` or its mirror `Sell, Buy, Sell, Sell`), **give it a name, save it**, and pick it later for a session.

**Scope**
- **Backend:**
  - `Strategy.CUSTOM` (`custom`) with a per-step pattern expressed **relative to the chain's first trade** (`false` = same direction, `true` = opposite); `pattern[0]` must be `false`. Pattern length = `max_steps + 1`.
  - It is a **flip strategy** (joins `FLIP_STRATEGIES` for D-9/D-70: one chain at a time, opposite pair allowed).
  - **For sessions and their simulations only** (a Telegram group may not choose it; if a group has it, the group form shows it as `flip_every_loss`).
  - The pattern is **snapshotted** on `group_settings`, `chains`, `simulations`, `backtests` and `StrategySetup` (like the multipliers).
  - **Saved pattern library:** new table `strategy_patterns` + CRUD API `/api/v1/patterns`; owner-scoped, unique name per owner.
  - Backtest CLI accepts `custom:BUY-SELL-BUY-BUY:2,2,2` (directions as B/S, then multipliers).
  - Migration 0013 adds `custom_pattern` columns on `group_settings`, `chains`, `simulations` and the `strategy_patterns` table.
- **Frontend:**
  - Reusable `PatternField` component: text directions + 4 presets + saved-pattern select/save/delete.
  - Session form and Simulation fields use it when the strategy is `custom`.
  - For `custom`, the Steps input is hidden and auto-derived from the pattern length.
  - Backtest strategy rows use the same patterns list.
- **Docs:** DOMAIN §2 (strategy table + worked example), DECISIONS (D-94), API.md, openapi.json.

**Acceptance criteria**
- Unit tests: the owner's pattern (`Buy, Sell, Buy, Buy`) from CALL and from PUT (mirror); validation errors for wrong length, first entry true, missing pattern for other strategies.
- Integration test: a session created with `custom` saves the pattern; a simulation beside it with `custom` works; the pattern API CRUD (create, list, rename, delete); migration 0013 upgrade/downgrade.
- Frontend tests: the PatternField, the session form hides Steps for custom, the simulation fields, the saved-pattern select/save.
- `ruff`, `mypy`, `pytest`, `eslint`, `tsc --noEmit`, `vitest`, `npm run build`, `npm run api:generate` all pass.
- **Not verifiable offline, said so in the report:** live trading on a real demo account with the custom pattern; backtest replay on the owner's real downloaded prices.

---

## Later backlog (not scheduled)

Telegram alerts to the owner; backtester over stored messages; more parsers + "test this message" tool;
early close of an individual open trade (`sell_option`,
only if Quotex allows it); strategy lab; PostgreSQL migration; hosted multi-user version (legal review
first); official API if Quotex ever offers one.
