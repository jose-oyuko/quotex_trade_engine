# Architecture

## 1. Goals

1. Live dashboard: track every trade, manage chains (stop, skip, pause), see balance and health.
2. Listen to **many Telegram groups**, each with its own strategy; handle many trades at once.
3. Reports that show whether a strategy really works (per group / asset / strategy / hour, chain depth).
4. Execution as close to real time as possible.
5. Persistent data (database) that never slows the trading path.

Non-goals for now: user accounts, multi-tenant hosting, mobile app, other brokers.

## 2. Components

```
                       ┌──────────────────────── one Python process (FastAPI, asyncio) ───────────────────────┐
 Telegram groups ──►   │ TelegramListener ──► SignalPipeline ──► ChainManager ──► Executor ──► QuotexAdapter ─┼──► Quotex
   (Telethon)          │   (many chats)        (parse, filter,     (per group/      (hot path)    (only module   │
                       │                        route to group)     asset chains)                 using pyquotex)│
                       │                              │                 │              │                       │
                       │                              └───────► EventBus (in-memory) ◄┘                       │
                       │                                            │            │                            │
                       │                                   DBWriter (queue)   WebSocket hub                    │
                       │                                            │            │                            │
                       │                                         SQLite       REST API                         │
                       └────────────────────────────────────────────┼────────────┼───────────────────────────┘
                                                                    │            ▼
                                                                    │     React + Vite dashboard (browser)
                                                                    ▼
                                                              Reports (read queries)
```

| Component | Responsibility |
|---|---|
| `TelegramListener` | One Telethon client; subscribes to the chats of all enabled groups; emits raw messages with a receive timestamp. |
| `SignalPipeline` | Parses messages (pluggable parsers), applies filters (payout, duplicates, entry time), resolves the group, emits `Signal`. Persists every message (signal inbox) off the hot path. |
| `ChainManager` | Owns all open **chains**. A chain = the original signal trade plus its follow-ups. Keyed by `(group_id, asset)`. Applies the group's strategy to decide the next step (direction, stake). |
| `SessionScheduler` | Trading sessions (D-71 to D-73): on a timer, opens a pair of opposite chains (CALL and PUT) on the session's asset and hands them to the `ChainManager` as signals of the session's hidden group, with no Telegram message. It works *before* the hot path (a timer and in-memory checks) and ends a run by the soft-stop rules. Lives in its own package, `sessions/` (`scheduler.py`, and the pure schedule rules in `schedule.py`), because the engine package never waits on a timer (D-13). |
| `Executor` | The hot path: take a decided trade, check limits, send the order through the adapter, then await the result and hand it back to the `ChainManager`. |
| `QuotexAdapter` | The only module that imports `pyquotex`. Interface in `app/quotex/base.py`; real implementation and a `FakeQuotexAdapter` for tests/demos. |
| `DerivAdapter` | Deriv's official API (D-74): a token and app id give a one-time WebSocket link (REST, `app/deriv/login.py`), then one socket for balance, assets, price quotes, orders and results (`app/deriv/`). Only `app/deriv/` talks to Deriv; the engine's factory is the one place outside it that names it. Fake: `FakeDerivAdapter`. |
| Brokers side by side (D-75) | The interface both adapters implement is `BrokerAdapter` (`app/brokers/base.py`). The engine holds one adapter per broker that has a login (`Engine.adapters`); the executor, chain manager and session scheduler pick the adapter by the group's or session's broker. A signal its broker cannot take (not connected, an OTC pair on Deriv, a trade length Deriv does not offer) is skipped before a chain starts, with the reason. The demo/real switch moves every broker or none. |
| `RiskGuard` | Global and per-group limits (max stake, max concurrent trades, exposure cap, daily stop-loss / profit target, kill switch). Consulted synchronously and from memory only. |
| `EventBus` | In-memory publish/subscribe. Every state change is an event (`signal.received`, `trade.opened`, `trade.settled`, `chain.advanced`, `chain.ended`, `risk.tripped`, `connection.changed` …). |
| `DBWriter` | Subscribes to events, batches them, writes to the database in a background task. Never awaited by the hot path. |
| `WebSocket hub` | Subscribes to events, pushes them to connected dashboards. |
| `REST API` | Commands (start/stop, pause group, stop chain …), configuration CRUD, history and report queries. |
| `Reports` | Read-only SQL aggregations over the stored trades/chains. |

### People (Phase 34, D-87)

The system is built for several people, each trading on their own accounts; only the owner (the admin)
can log in until the invitations of Phase 36. Everything that belongs to one person is made *with that
person's number* and has no way to name anybody else's:

| Part | How it is kept apart |
|---|---|
| Tables | `groups`, `signals`, `chains`, `trades`, `risk_events`, `balance_snapshots`, `trading_sessions`, `session_runs` and the stored logins (`secrets`) have a required `user_id`; the settings of a person are in `user_settings`, those of the installation in `app_settings`. The reports' indexes start with `user_id`. |
| Repositories | Made for a person (`TradeRepository(session, owner)`): every read filters by it, every insert stamps it, and an upsert of an id that belongs to someone else raises `OwnershipError` instead of reassigning it. Forgetting the person is a missing argument, not a leak. |
| Event bus | `EventBus.scoped(user_id)` is the bus a person's engine gets: what it publishes is stamped with their number, whatever the event said, and what it subscribes to is only their events. The real bus is for the writer and the hubs. |
| `DBWriter` | Stores an event under its `user_id`; an event that has none is refused and counted in `stats.failed`, never given to someone. |
| WebSocket hub | One `Hub` per person, each with its own `LiveState`, numbering and clients. It passes only events with its person's number (and price-download progress, which is everybody's). |
| Stored logins | `SecretStore` is one person's. The encryption binds the person and the name (`v2`), so a value copied into somebody else's row cannot be decrypted. |
| Reports | `ReportFilter.user_id` is required; no report spans people. |
| Backtests | In `history.db`, each has the `user_id` of the person who ran it; the prices are everybody's. One runs at a time on the server, whoever started it. |
| API | A route that reads something of a person's gets their workspace from `get_workspace`, and another person's id is a `404`. What belongs to the installation (its settings, the `.env` import, deleting stored prices) is `403 admin_only` for everybody else. `tests/integration/test_isolation.py` lists every route with its rule and fails when a route has none. |

**Accounts (Phase 36, D-88, D-89).** `app/auth/accounts.py` holds invitations, password resets and
"Forgot password?"; `app/people.py` joins the people with their workspaces for the admin's page
(status only) and does what deactivation needs (end the sessions, close the live feed, stop the
engine). A link is a random 32-byte secret of which only the SHA-256 is stored; it works once (taken
with one atomic `UPDATE`, so two people opening it at once cannot both get it), expires, can be
cancelled, and every way it can be unusable gets the same answer. Its secret travels after `#` in the
address, which a browser never sends, and in a request body, so it is in no log. A deactivated
account cannot log in and its sessions are gone; at start-up its engine is not started.

**The Telegram bot (Phase 37, D-88).** `app/telegram/bot_api.py` is the only module that speaks to
Telegram's Bot API (plain HTTPS through `httpx`, long polling, outbound only: no webhook, no new open
port; `FakeBotApi` stands in for tests). `app/services/bot.py` (`BotService`) keeps the token in the
admin's encrypted store, runs the update loop as a supervised task (a Telegram error means a longer wait,
never a crash; a rejected token turns the bot off with a message) and answers what people write to it.
It is a *channel* (`app/auth/delivery.py`): `AccountService` gives it a chat and a text and learns
whether it arrived, so email can be another channel later. The bot sends account messages only; the
token is registered with the log redactor while it is in use, and httpx's per-request logging (whose
address holds the token) is switched off. The bot is off, and nothing else is affected, until the admin
types a token.

**Engines (Phase 35).** Each person has their own engine, on their own broker and Telegram logins:
nothing on its path is shared with another person's (no lock, no queue, no module-level state; a test
keeps it that way). A person who has stored no login does **not** inherit the server's: `.env` and the
installation's session files are the admin's, and anybody else gets `person_settings` (those logins
removed, a folder of their own in place of the data folder). `MAX_RUNNING_ENGINES` (4 unless changed)
is checked at the moment an engine starts, with nothing awaited between the check and the state
change, so two starts at once cannot both take the last place; a refused start is `409
engine_limit_reached` and the engine page says why.

A **workspace** (`app/workspace.py`) is the bundle of one person's parts: their engine and controller, live
picture, hub, stored logins and the services behind the dashboard's pages. `WorkspaceRegistry` builds it
the first time the person is seen (at start-up for everybody who has an account) and starts the engine of
anybody who left theirs running. The bus, the writer, the task supervisor and the price history are
shared; nothing on the execution path is (one engine per person is Phase 35).

## 3. Process model

- **One OS process, one asyncio event loop.** Telethon, the Quotex adapter, FastAPI and the engine all
  run on the same loop (FastAPI `lifespan` starts and stops the engine). This avoids inter-process
  messaging on the hot path.
- **Nothing may block the loop.** No `requests`, no synchronous DB calls, no `time.sleep`, no
  heavy CPU work. If a library is synchronous (parts of pyquotex do blocking HTTP), wrap it with
  `asyncio.to_thread` or isolate it in the adapter and **warm it up at startup**.
  *(Lesson from the old bot: a blocking profile request inside every `buy()` caused seconds of lag
  and froze the websocket.)*
- Background tasks are created through one helper that keeps a reference, logs exceptions and
  cancels cleanly on shutdown. No fire-and-forget `create_task` whose errors vanish.

## 4. The execution path (hot path)

```
Telegram message ─► parse ─► route to group ─► RiskGuard check (memory) ─► decide stake/direction (memory)
                 ─► adapter.place_order()  ─► ack ─► publish event  ... (everything else is async, after this)
```

Rules:

- Everything the hot path needs is **already in memory**: group config, strategy state, balance
  snapshot, payout table, server-time offset, asset open/closed flags. These are refreshed by
  background tasks and by websocket pushes, never fetched inline.
- **No database call** on the hot path. State changes are published as events; `DBWriter` persists them.
- **No logging at INFO volume with string formatting of big objects** on the hot path; use structured
  logs with cheap fields.
- Record monotonic timestamps at each step: `msg_received`, `parsed`, `decided`, `order_sent`,
  `order_acked`. Store them on the trade. The dashboard shows "signal → order" latency.
- **Wait for results by event, not by sleeping.** Trade settlement is awaited through the adapter's
  result future/event (poll interval ≤ 0.2 s inside the adapter, never a fixed `sleep(duration + N)`),
  with a timeout of `duration + 60 s` that raises a clear error.
- A follow-up trade is created the moment a loss is known; it does not wait for the previous trade's
  bookkeeping, the balance lookup or the database.

## 5. Concurrency model

- Each **group** has its own settings (strategy, base stake, max steps, multipliers, payout minimum,
  enabled flag). Settings are loaded into memory and updated in memory when edited.
- A **chain** is an object with its own state: `group_id`, `asset`, `origin_direction`, `step`,
  `consecutive_losses`, `status`. Chains are independent: two groups, or two assets in one group, can
  have chains running at the same time without sharing loss counters (the old bot had one global
  counter — that is exactly what this design removes).
- **Signals arriving while a flip-strategy chain is running for the same group are ignored**
  (decision D-9). For plain martingale / no-martingale they open their own chain.
- Each chain is driven by its own asyncio task (or an event-driven state machine) so a slow chain
  never delays another.
- A global `asyncio.Lock`-free design is preferred: state is mutated only on the event loop thread,
  so plain Python objects are safe as long as no `await` happens between a read and its dependent write
  (document any exception).

## 6. Persistence

- **SQLite in WAL mode**, accessed with SQLAlchemy 2.x async (`aiosqlite`). Alembic migrations.
- Schema is portable: no SQLite-only types or SQL; money stored as integer minor units or `Numeric`
  (decide in Phase 1, record in DECISIONS).
- Core tables (see `docs/DOMAIN.md` for fields): `groups`, `group_settings`, `signals` (inbox),
  `chains`, `trades`, `events` (optional audit), `balance_snapshots`, `risk_events`, `app_settings`.
- Writes are asynchronous (queue → batch → commit). Reads for the dashboard/reports use short
  read sessions and never block the writer for long.
- **Crash recovery:** on startup, load chains/trades that were open. Trades past their expiry are
  settled from Quotex history if possible, otherwise marked `unknown` and surfaced on the dashboard
  — never silently dropped.
- Demo and real data are separated by an `account_type` column on trades and chains, and every
  report filters on it. People are separated by `user_id` on every table that holds their data (D-87,
  section 2, "People").
- **Past prices and backtests (D-84)** live in a second SQLite file, `data/history.db`
  (`app/backtest/store.py`), not in the trading database: a month of a 1-second index is millions of
  rows. It is plain `sqlite3`, always used from a worker thread (`asyncio.to_thread`), so the event loop
  never waits on it. Its schema is created by the code itself (`CREATE TABLE IF NOT EXISTS`, version in
  `PRAGMA user_version`), not by Alembic. Downloads use Deriv's public price socket on a connection of
  their own (`app/deriv/history.py`); the replay (`app/backtest/replay.py`) is pure and runs in a worker
  thread. Neither touches the execution path.
- **Consolidations and trends (D-85)** are found by `app/market/`: pure code (candles, the detector, the
  statistics) that reads candles one at a time and never looks ahead, so the Market page, the
  backtests and later the live engine share it. It imports nothing above it (an architecture test).
  `app/services/market.py` loads the stored prices and scans in a worker thread.

## 7. API surface (built in Phase 6; the complete guide is `docs/API.md`)

- REST under `/api/v1`, JSON, typed with Pydantic models, versioned. Examples:
  `GET /health`, `GET/PUT /groups`, `POST /groups/{id}/pause`, `GET /chains?status=open`,
  `POST /chains/{id}/stop-after-current`, `POST /chains/{id}/end` (the dashboard's "skip to base"),
  `POST /kill-switch`, `GET /trades`, `GET /signals`, `GET /reports/summary|breakdown|equity|depth` and the CSV exports (Phase 8) …
- **WebSocket** `/ws` streams a person's own events to their dashboard. On connect the server sends a snapshot
  (open chains, balance, connection state), then incremental events with sequence numbers so the
  client can detect gaps and re-sync. Each client has its own bounded queue (decision D-40).
- All commands are idempotent where possible and return the new state.
- No authentication in v1 (single user, bound to `127.0.0.1` by default). The server must **refuse
  to bind to a public interface without an explicit setting**, because the API can place trades.
  (Since Phase 10 there is an owner login, D-59.)
- **A public address (Phase 33, D-86):** Caddy, in its own container (`compose.public.yaml`), is the
  only thing facing the internet (80/443, HTTPS certificates, security headers) and proxies to the
  application over a private Docker network; the application's own port stays on `127.0.0.1`.
  The application serves the listed public names (`PUBLIC_HOSTS`) besides localhost, refuses every other
  name, and believes `X-Forwarded-For`/`-Proto` only from Caddy's fixed address (`TRUSTED_PROXY`, via
  uvicorn's `ProxyHeadersMiddleware`). That makes the login cookie HTTPS-only and the login throttle
  per visitor behind Caddy. `/docs`, `/redoc` and `/openapi.json` answer only on localhost (the tunnel).

## 8. Frontend structure

- React 18 + Vite + TypeScript (strict). Server state via **TanStack Query**; live events via one
  WebSocket client that updates the Query cache (no duplicated state). Local UI state in components or
  a small store (Zustand) only when needed.
- Feature-based folders (built in Phase 7): `features/live` (chains, open trades, stats), `features/signals`,
  `features/groups` (list and form), `features/history`, `features/controls` (kill switch, account
  badge); shared `components/`, `lib/`, `live/` (the WebSocket-to-cache bridge) and `api/` (typed client
  and types generated from the OpenAPI schema). `features/reports` (summary, profit curve, splits, chain depth, CSV) came with Phase 8. See
  decisions D-43 to D-45.
- Charts: one chart library, chosen in Phase 8 and recorded in DECISIONS.
- In production the built frontend is served by FastAPI as static files (one process, one port).

## 9. Configuration and secrets

- Settings via `pydantic-settings`: environment variables / `.env` (git-ignored). Examples in `.env.example`.
- Secrets: Telegram API id/hash and session, Quotex email/password and session, Deriv app id and tokens.
  Stored encrypted in the database with `SECRET_KEY` from `backend/.env` (D-60, D-67); a value in `.env`
  is used only while none is stored. The API says whether a secret is set, never what it is.
- Never log secrets; they are masked in every log line (D-51). Backups include the session files unless
  asked not to (D-56).

## 10. Observability

- Structured logging (JSON in production, readable in development) with correlation ids:
  `signal_id`, `chain_id`, `trade_id`.
- `/health` reports `ok` or `degraded` with a list of plain-language problems: database unreachable,
  writer retrying / events dropped / records failed, and (engine on) Quotex or Telegram disconnected.
  The dashboard shows them in a banner (D-52).
- Logs also go to `data/logs/engine.log` (rotating JSON lines), with passwords and the Telegram hash
  masked (D-51).
- Failure behaviour of every part is in `docs/FAILURE_MODES.md`; each row has a test.
- Latency timestamps per trade (section 4) are first-class data, not log lines.
- A stall watchdog (`app/core/watchdog.py`, D-80): a thread outside the event loop that logs
  `engine_stalled` with the loop's stack when the loop has not turned for 10 s, and ends the process
  if it has not stopped 15 s after Ctrl+C. Nothing on the loop can report its own freeze; this can.

## 11. Repository layout (target; created progressively by the phases)

```
quotex_trade_engine/
├── CLAUDE.md
├── docs/                      # this documentation, STATUS.md, reports/
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini  alembic/
│   ├── app/
│   │   ├── main.py            # FastAPI app + lifespan
│   │   ├── core/              # config, logging, background-task helper, clock
│   │   ├── domain/            # enums, ids, plain records (what the DB stores); no framework imports
│   │   ├── db/                # engine, session, models, column types, repositories, writer,
│   │   │                      #   recovery query, migration helpers
│   │   ├── quotex/            # base.py (interface), pyquotex_adapter.py (logic), pyquotex_client.py (the only
│   │   │                      #   pyquotex importer), client.py (seam), fake.py, parsing.py, errors.py,
│   │   │                      #   expiry.py (when a Quotex trade ends; prices of a trade for simulations, D-93)
│   │   ├── telegram/          # source.py (interface), telethon_source.py (the only Telethon importer),
│   │   │                      #   fake.py, listener.py (connection + subscriptions), login.py, factory.py
│   │   ├── signals/           # models.py, parsers/ (base, registry, legacy_v1), assets.py,
│   │   │                      #   scheduling.py (entry times), timezones.py, pipeline.py
│   │   ├── engine/            # strategies.py (pure rules), chain.py (state machine), executor.py (the
│   │   │                      #   hot path), manager.py (chains, D-9, recovery), engine.py (wiring),
│   │   │                      #   risk.py (RiskGuard, limits, kill switch), errors.py,
│   │   │                      #   factory.py (real components)
│   │   ├── sessions/          # scheduler.py (SessionScheduler: opens the pairs of trading sessions on a
│   │   │                      #   timer, D-71), schedule.py (window and candle maths; pure),
│   │   │                      #   simulate.py (other strategies beside a run, no orders, D-92, D-93)
│   │   ├── events/            # bus.py, event types
│   │   ├── services/          # live.py (LiveState, rebuilt from events), groups.py, risk_settings.py
│   │   ├── api/               # routers/, schemas/, hub.py + ws.py (/ws), errors.py, security.py,
│   │   │                      #   snapshot.py, events.py, openapi.py, deps.py, views.py
│   │   └── reports/           # models.py (definitions), queries.py (SQL), sql.py (portable bits), csvout.py
│   ├── data/                  # git-ignored: sqlite file, sessions, logs (owner decision, Phase 0)
│   └── tests/                 # unit/, integration/, fixtures/
├── frontend/
│   ├── package.json  vite.config.ts  tsconfig.json  eslint config
│   └── src/ (api/, features/, components/, lib/, app/)
├── .env.example
├── .gitignore
└── README.md
```
