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
| 32 | Trend sessions live (only if Phase 31 shows they do better) | Not started — Phase 31 did not support it; the owner decides |
| 33 | A public web address with Caddy (D-86) | Done — committed; on the server 2026-11-30: certificate obtained, outside checks pass; the owner's phone and login-address checks pending |
| 34 | Every record belongs to a person (D-87) | Done — committed (`5cb9edf`) and pushed; the update on the server and the speed-test limit are the owner's (report sections 7 and 10) |
| 35 | One engine per person (D-87) | Done — committed (`a088443`) and pushed |
| 36 | Invitations, password resets and the Users page (D-88, D-89) | Done — committed (`68fddd4`) and pushed |
| 37 | A Telegram bot that sends the links (D-88) | Done — committed and pushed (report: `reports/phase-37.md`); the real bot is the owner's check |
| 38 | The dashboard on a phone: hamburger menu, cards, sheets | Done, committed and pushed (report: `reports/phase-38.md`); the real phone is the owner's check |

States: `Not started` → `In progress` → `Done — awaiting owner approval` → `Approved`.

**Current phase:** none in progress. Phase 38 ([report](reports/phase-38.md)) is done, committed and pushed: the dashboard works on a phone. Under 960 px the menu is a drawer opened by a hamburger button (pages in groups with icons, the connection badges and Log out inside; the account and the kill switch stay in the bar); under 640 px wide tables become cards, dialogs become bottom sheets and buttons and fields are large enough to tap. Tested in jsdom and the stylesheet looked at in a headless browser at 390 px; the real phone is the owner's check. Before that: Phase 37 ([report](reports/phase-37.md)) is done, committed and pushed: an optional **Telegram bot** (token typed on Settings, stored encrypted) sends invitation and password links: an invitation also has a `t.me/<bot>?start=…` address, pressing Start gives the sign-up link and remembers the person's Telegram, **Forgot the password?** then sends the reset link at once (same page answer for everybody, 3 an hour per account), the Users page has **Send by Telegram**, Account has **Connect Telegram**, and the bot says only account things (links, deactivated, reactivated). Tested on a fake Bot API and a pretend Telegram on a real socket; the real bot is the owner's check (report section 7). Phases 34 to 37 are committed and pushed. Before that, Phase 36 ([report](reports/phase-36.md)): Phase 36: the admin's **Users** page (invite someone: a one-time link shown once, copied and sent by hand; people with their status, never their trading; deactivate, reactivate, sign out), the open **Invitation** and **Reset** pages, a **Forgot the password?** form that the admin answers with a reset link, the Telegram name on the Account page, and any non-empty password for everybody (D-89); links are stored only as a hash, work once, expire, and every unusable link answers the same. Checked on a real server process with a real WebSocket (23 checks) and in a real browser; the backend suite has one timing test over its limit on this PC (the CSV export of 100,000 trades), unrelated to this phase. Next, when the owner says "go on": Phase 37 (a Telegram bot that sends the links). Phases 34-37 (more people, each trading alone; D-87 to D-89) are planned in `PHASES.md` from the owner's design of 2026-12-01. Phase 33 went live on the server on 2026-11-30 (`https://139-162-165-238.sslip.io`: the certificate was obtained once the Linode Cloud Firewall rule for 80/443 was saved; from outside, the redirect, the headers, `/docs` 404 and the login 401 were checked). Phase 33 ([report](reports/phase-33.md)) is done and committed (the owner said "you can now commit the last phase and push it" on 2026-11-30, after the full suite passed on a quiet PC: 1676 backend tests, all frontend checks; the plan is `2d16d85`): `compose.public.yaml` puts Caddy (HTTPS, `sslip.io` name until there is a domain) in front of the application on the server; the application serves the listed public name, believes forwarded headers only from Caddy's fixed address (HTTPS-only cookie, login throttle per visitor) and answers `/docs` only on localhost; the owner runs the server steps in DEPLOY_VPS_DOCKER.md "Making it public". Next, at the owner's request: plan Phases 34+ (more users, invitation only). On 2026-11-24 the application was deployed with Docker on the Linode VPS (docs/DEPLOY_VPS_DOCKER.md), and a missing runtime dependency (`httpx`) was fixed (`8f05efd`). Phase 31 ([report](reports/phase-31.md)) is done and committed (the owner said "build the next phase" and then "you can commit it" on 2026-11-24): a backtest can open pairs only after a breakout until the next consolidation, beside always-on, on a second period that judges the first; the Market page marks where a run's pairs opened. On two weeks of Volatility 75 (1s), M1 and M5, trend sessions did not do better (per pair worse in 5 of 8 comparisons, nothing held on both weeks): the agent recommends not building Phase 32; the owner decides. The Phase 30 rectangle follow-up is committed (`a3dac1b`). Phase 30 ([report](reports/phase-30.md)) is done: the dashboard's Market page draws the stored prices as candles (TradingView Lightweight Charts 5.2.1; any timeframe, scroll, zoom, go to a date), scans for consolidations with any pattern, marks them (boxes, breakout arrows, shaded trends), lists them (Show moves the chart there) and states the statistics in words; the owner's check by eye is pending. On 2026-11-20 the owner approved Phases 29-32 (D-85: trading the trends between consolidations) and the chart library, and asked for other consolidation patterns to be tried. Phase 29 ([report](reports/phase-29.md)) is done: `app/market/` finds consolidations (five patterns; the owner's alternating 5 describes the stretches that hurt flip chains best), breakouts and trends; `npm run market:scan` and `/api/v1/market`. On two weeks of Volatility 75 (1s), M1 and M5, the stretch after a breakout was no calmer than any moment (direction goes on about 50%; deep flip pairs as often): Phase 31 waits for the owner's word after Phase 30. Phases 26-28 (backtesting on Deriv's price history, D-84) were built in order at the owner's request (2026-11-19), testing and committing each. Phase 28 ([report](reports/phase-28.md)) is done: the dashboard's Backtest page downloads prices (live progress, cancel), runs backtests (several strategies side by side, copy a session's setup) and shows the comparison, charts and every chain. Phase 26 ([report](reports/phase-26.md)) is done: Deriv's past prices are downloaded from its public price service (no login) into `backend/data/history.db`, with `npm run history:download` and `/api/v1/prices`; Deriv keeps about 364 days of history. Phase 27 ([report](reports/phase-27.md)) is done: a backtest replays a session-shaped setup on the stored prices with the engine's own chain and strategy code and Deriv's result rule, compares up to six strategies, and is kept with every chain (`/api/v1/backtests`, `npm run backtest`); a month of 1-second prices with five strategies replays in 23 s. Phase 25 (the growing flip strategy, D-83, [report](reports/phase-25.md)) is done and committed; nothing is in progress. Phases 22-24 are done and committed. Phase 24 ([report](reports/phase-24.md)) added the Deriv early result (D-82), switched OFF until the owner runs `npm run deriv:check -- --asset 1HZ75V --order --timeline` on the demo and the early and Deriv results agree; `npm run latency` now shows expiry -> result and expiry -> next. Phase 23 ([report](reports/phase-23.md)) is done and committed: a switch per broker on the Settings page (an off broker is not connected and stops logging in; remembered), and a login only the owner can fix (Quotex's e-mailed PIN) stops the retries and shows "needs you". Phase 22 ([report](reports/phase-22.md)) is done and committed: the Deriv freeze on a dropped connection is fixed, chains carry on unless a trade time was missed (D-79), Deriv trades left open or `unknown` get their real result after a restart, session runs carry on after a crash or Ctrl+C, Start now reads the payout first, and a stall watchdog reports a frozen engine and makes Ctrl+C always work; its live check on the owner's Deriv demo is in section 7 of its report. The owner asked for Phases 22-24 to be built in order, testing and committing each. Before that: Phase 21 (Deriv on the dashboard, in the reports and in the guides) is done and committed ([report](reports/phase-21.md)); its live check on the owner's Deriv demo is pending. Phase 20 (two brokers in the engine, [report](reports/phase-20.md)) is committed (`69d0ded`), Phase 19 (the Deriv adapter, [report](reports/phase-19.md)) is committed (`fbdbeb1`). Phases 19-21 make Deriv a second broker next to Quotex (decisions D-74 to D-77). The owner ran `npm run deriv:check -- --order` on the Deriv demo on 2026-11-17: a 1-minute R_75 trade was confirmed in 510 ms and won 0.88. The live check of Phases 20-21 is in section 7B of the Phase 21 report. Before that: Phases 16-18 (trading sessions: automatic pairs from a schedule set on the dashboard; decisions
D-71 to D-73; planned in `PHASES.md`). The owner asked for all three to be built in order, testing and committing after
each. Phases 16, 17 and 18 are done ([16](reports/phase-16.md), [17](reports/phase-17.md), [18](reports/phase-18.md)); the live checks of each are still to be run on the demo account. The opposite pair for the flip strategies ([report](reports/opposite-pair.md), D-70) is built and
committed (`d6ddc24`). All fifteen numbered phases before them are built and committed. Phases 10-15 (everything the owner types moves into the dashboard: reports [phase-10](reports/phase-10.md), [phase-11](reports/phase-11.md), [phase-12](reports/phase-12.md), [phase-13](reports/phase-13.md), [phase-14](reports/phase-14.md), [phase-15](reports/phase-15.md)) were done on the owner's instruction to carry on to the end, testing and committing after each. The owner asked the agent to carry on through Phase 15, testing and committing after each phase. Phases 10-15 (everything the owner types moves into the dashboard, D-58) are planned in `PHASES.md`; The final report ([phase-15](reports/phase-15.md)) lists the known limitations and every live check still to be run. Before that: all nine original phases were built. Phase 9 is committed. The owner asked the agent to
carry on through the remaining phases in order, committing after each finished and tested phase; that is
complete. Phases 2-9 are only verified on fakes; their live checks are in each report's "could not be
verified" section (for Phase 9: the real signal-to-order latency with `npm run latency`, real reconnects,
a real VPS). Report: [reports/phase-9.md](reports/phase-9.md), which also lists the known limitations and
the "Later" backlog. To run it: `npm run setup`, then `npm start` (guides: README, `OPERATIONS.md`,
`TROUBLESHOOTING.md`, `FAILURE_MODES.md`, `DEPLOYMENT.md`).

**Commits:** the owner's up to `607c145`; Phases 4-9 committed by the agent. The owner gave explicit
permission (this session) to commit after every finished phase; it is not a standing permission for later
sessions. Nothing has been pushed by the agent in this session.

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
