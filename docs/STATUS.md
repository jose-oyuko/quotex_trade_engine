# Project Status

Updated by the agent at the end of every phase. The owner moves the project forward by telling the
agent to start the next phase.

| Phase | Name | State |
|---|---|---|
| 0 | Foundation and tooling | Approved |
| 1 | Database and domain models | Approved |
| 2 | Quotex adapter | Done — owner moved on; live demo checks still pending |
| 3 | Telegram listener and parser | Done — committed (`607c145`); live checks pending |
| 4 | Strategy and chain engine | Done — committed and pushed (`b3d9631`); live checks pending |
| 5 | Safety and control | Done — committed; live checks pending |
| 6 | API and realtime events | Done — committed; live checks pending |
| 7 | Dashboard v1 | Done — committed; live checks pending |
| 8 | Reports | Done — committed; live checks pending |
| 9 | Hardening and packaging | Done — committed; live checks pending |
| 10 | Owner account and login | Done — awaiting owner approval (not committed) |
| 11 | Encrypted store and settings in the database | Done — awaiting owner approval (not committed) |
| 12 | Engine control from the dashboard | Done — committed; live checks pending |
| 13 | Telegram login in the dashboard | Done — committed; live checks pending |
| 14 | Quotex login in the dashboard | Done — committed; live checks pending |
| 15 | Clean-up and documentation | Done — committed; live checks pending |
| 16 | Trading sessions: one pair at a time (backend) | Done — committed; live checks pending |
| 17 | Trading sessions: a pair at every candle (backend) | Done — committed; live checks pending |
| 18 | Trading sessions on the dashboard and in the reports | Done — committed; live checks pending |
| 19 | Deriv adapter (backend, not yet in the engine) | Done — committed (`fbdbeb1`); checked live on the Deriv demo |
| 20 | Two brokers in the engine (backend) | Done — committed (`69d0ded`); live check pending |
| 21 | Deriv on the dashboard, in the reports and in the guides | Done — committed; live check pending |
| 22 | Never freeze on a dropped connection; continue chains when nothing was missed | Done — committed (`2a75d06`); live check pending |
| 23 | Turn a broker on or off without stopping the engine | Done — committed (`5febc99`); live check pending |
| 24 | Settle faster, so martingale steps stop drifting | Done — committed; live timeline 3/3 agreed (2.0 s saved); early result OFF until the owner switches it on |
| 25 | The growing flip strategy | Done — committed; live check pending |
| 26 | Price history: download and store (backend) | Done — committed (`0ea8bd2`); checked live on Deriv's public price service |
| 27 | The backtest engine and its API (backend) | Done — committed (`c41cd66`); run on the owner's real downloaded prices |
| 28 | The Backtest page (dashboard) | Done — committed (`7840d3d`); the owner's look in a browser pending |
| 29 | Candles, the consolidation detector and its statistics (backend) | Done — committed (`dc9f00d`); run on two weeks of `1HZ75V` |
| 30 | The Market page: candles, consolidations and trends on a chart | Done — committed (`ffb47c7`); the owner's look in a browser pending |
| 31 | Backtesting the trend sessions | Done — committed; two weeks of `1HZ75V`: trend sessions did not do better; the owner's look in a browser pending |
| 32 | Trend sessions live: pairs only after a breakout (D-90) | Done, committed and pushed (report: `reports/phase-32.md`); the owner's check on the Deriv demo pending |
| 33 | A public web address with Caddy (D-86) | Done — committed; on the server 2026-11-30: certificate obtained, outside checks pass; the owner's phone and login-address checks pending |
| 34 | Every record belongs to a person (D-87) | Done — committed (`5cb9edf`) and pushed; the update on the server and the speed-test limit are the owner's (report sections 7 and 10) |
| 35 | One engine per person (D-87) | Done — committed (`a088443`) and pushed |
| 36 | Invitations, password resets and the Users page (D-88, D-89) | Done — committed (`68fddd4`) and pushed |
| 37 | A Telegram bot that sends the links (D-88) | Done — committed and pushed (report: `reports/phase-37.md`); the real bot is the owner's check |
| 38 | The dashboard on a phone: hamburger menu, cards, sheets | Done, committed and pushed (report: `reports/phase-38.md`); the real phone is the owner's check |
| 39 | Forms that say what is missing and focus it | Done, committed and pushed (report: `reports/phase-39.md`); the real screens are the owner's check |
| 40 | Watch a backtest replay, inside the Backtest page: candle by candle, with Play and Step | Done, committed and pushed (report: `reports/phase-40.md`); checked on the owner's real prices and in a real browser; the owner's own look is the check |
| 41 | The trade history, one row per chain (pair and recoveries together) | Done, committed and pushed (report: `reports/phase-41.md`); checked on a copy of the owner's history and in a headless browser; the owner's own look pending |
| 42 | Several sessions at once (D-91) | Done, committed and pushed (report: `reports/phase-42.md`); the owner's check on their own account pending |
| 43 | Simulated strategies and breakout beside a real session, on Deriv (D-92) | Done, committed and pushed (report: `reports/phase-43.md`); checked on the demo; the owner's check on the Deriv demo pending |
| 44 | The same simulations on Quotex (D-93) | Done, not committed (report: `reports/phase-44.md`); checked on the demo's fake Quotex; the owner's check on the Quotex demo account pending |

| 45 | The owner's custom strategy with saved patterns (D-93) | In progress |

States: `Not started` → `In progress` → `Done — awaiting owner approval` → `Approved`.

**Current phase:** Phase 45 ([report](reports/phase-45.md)) is in progress: the owner's own directions for every trade of a chain (e.g. Buy, Sell, Buy, Buy or its mirror Sell, Buy, Sell, Sell) can be named, saved and reused. Works for sessions and their simulations; not offered for Telegram groups. The pattern is stored relative to the first trade so CALL and PUT legs mirror automatically. A new API (`/api/v1/patterns`) manages the owner's library of named patterns. Migration 0013 adds `custom_pattern` columns on `group_settings`, `chains`, `simulations` and the `strategy_patterns` table.

## Open questions for the owner

- Phase 11: the key in `backend/.env` is created by `npm start`: please keep a copy of that file somewhere safe.

- Phase 10: `test_reports_performance` fails on this PC for speed only (section 5 of the report).

- Phase 3 §10: please send real messages from your groups (signals and non-signals) to add to the parser
  tests; and say whether a message without a stated expiry should be traded (as 60 s, the old behaviour)
  or ignored.
- Phase 3 §12: run the live Telegram steps (create the API id, log in, listen to a group) and send back one
  `[parsed]` line and any `not_parsed` message that should have been a signal.
- Phase 2 §7/§12: run the live demo checks and send back the timing lines and one losing-trade result
  (to confirm a loss shows a negative profit).
- Phase 2 §10: `TIME` (clock-aligned expiry, library default) or `TIMER` (countdown) expiry mode?
- Phase 9: Docker or systemd-and-SSH-tunnel only for a server (D-53)? And should a signal missed during a
  Telegram outage ever be fetched and traded (D-55)?
- Phase 9 §7: do the live checks on demo (latency, reconnect, crash, Ctrl+C) and send back the
  `npm run latency` table.
