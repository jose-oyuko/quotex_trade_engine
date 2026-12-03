# Failure modes

What the application does when something goes wrong, what you will see, what is lost (if anything)
and what you should do. Every row marked **tested** has an automated test that makes the failure
happen on fakes and checks the result; test names are in the right-hand column. Nothing here has been
exercised against the real Quotex or Telegram (see "What is not verified" at the end).

The rule behind all of it: **a failure may stop trading, but it never leaves a trade half-done, never
places a trade twice, and never hides itself.** When something is wrong, `/health` says `degraded` with
a sentence for each problem, and the dashboard shows the same sentence in a banner above the header.

## At a glance

| Failure | Trading | History | You see | Tested |
|---|---|---|---|---|
| Telegram connection drops | Pauses (nothing to read); open trades carry on | Messages sent while away are **not** seen | Banner "Telegram is not connected" | `test_connection_loss` |
| Quotex connection drops | New signals for it are skipped with the reason; open trades carry on | Nothing lost | Banner "Quotex is not connected" | `test_connection_loss`, `test_health_degraded` |
| Deriv connection drops | The same for Deriv's groups and sessions; Quotex trades on. Open trades are followed again; a chain carries on if the connection is back before its open trade expires, else it ends as *missed* | Nothing lost | Banner "Deriv is not connected" (when a group or session uses it) | `test_one_broker_down_does_not_stop_the_other`, `test_deriv_adapter`, `test_engine_continuity` |
| A broker needs the owner (an e-mailed PIN, a refused login) | That broker stops trying; the other trades on | Nothing lost | "Quotex: needs you" in the top bar, the reason on Settings → Brokers and in `/health` | `test_a_pin_request_stops_the_retries_and_waits_for_the_owner`, `test_a_pin_request_shows_as_needs_you` |
| An early Deriv result differs from Deriv's own (early result ON) | Trading continues; the chain already acted on the early one | The trade and the day's figures are corrected to Deriv's result | Risk log `early_result_corrected`; the trade's note says both results | `test_when_deriv_disagrees_the_trade_is_corrected`, `test_a_corrected_result_replaces_the_early_one_loudly` |
| Database locked / down | Trading continues (never waits for the database) | Held in memory, written when it returns | Banner "database is not accepting writes" | `test_writer_outage` |
| Database down longer than 10 minutes | Continues | That batch is **dropped**, loudly | Banner "events were dropped" | `test_writer_outage` |
| Event queue full | Continues | Newest events dropped, counted | Banner "events were dropped" | `test_writer_outage` |
| A record the database refuses | Continues | Only that record is lost | Banner "records could not be stored" | `test_writer_outage` |
| One person's engine breaks or is stopped (a broker library error, their kill switch) | **Theirs** stops or refuses; everybody else's trades on | Each person's own | Their dashboard says why; the others see nothing | `test_two_engines` |
| More engines than `MAX_RUNNING_ENGINES` (default 4) | The extra engine is not started; the others run | Nothing lost | The person's engine page: "This server runs at most N engines ... ask the admin" (409 `engine_limit_reached`) | `test_two_engines` |
| An invitation or reset link is lost, or sent to the wrong person | Nothing else is affected | Nothing | The link works once, so cancel it (Users page) and make another; the list shows whether it was used and by whom | `test_people` |
| Somebody guesses links, or asks "Forgot password?" over and over | Unaffected | Nothing | After five tries from one address: 429 for 15 minutes; every unusable link answers the same | `test_people` |
| Telegram is unreachable, or rate-limits the bot | Unaffected: only the links that need the bot wait | Nothing | The loop waits (2 s growing to 2 min; Telegram's own wait when it gives one) and goes on; the Settings page shows the last problem; links can still be copied by hand | `test_bot` |
| Telegram stops accepting the bot token (revoked in @BotFather) | Unaffected | Nothing | The bot turns itself off with "Telegram no longer accepts the bot token"; type a new one on the Settings page | `test_bot` |
| A person blocked the bot, or a send fails | Unaffected | Nothing | A reset the person asked for becomes a request for the admin and the link is cancelled; the Users page shows "Blocked the bot"; copy a link instead. It clears when they write to the bot again | `test_bot` |
| Somebody types usernames into "Forgot password?" to find out who is connected, or to flood a person's Telegram | Unaffected | Nothing | Every answer is the same; five asks per address in 15 minutes; three links an hour per account, then the admin is asked instead | `test_bot` |
| A "Forgot password?" request arrives with a made-up `Host` header | Unaffected | Nothing | The bot sends nothing (the address would be the attacker's); the admin gets the request | `test_bot` |
| An event to be stored with no person on it (a bug) | Continues | That record is refused and counted, never given to somebody (D-87) | Banner "records could not be stored"; log `db_event_failed` (`UnownedEventError`) | `test_isolation` |
| Dashboard too slow | Unaffected | Unaffected | The dashboard reloads itself | `test_ws_hub`, `test_ws_socket` |
| Application crashes / power cut | Stops | Last moments may be missing | On next start: Quotex trades and chains `unknown`; Deriv trades get their real result and Deriv chains carry on if nothing was missed | `test_restart`, `test_engine_continuity` |
| The engine freezes (stops responding) | Stops | — | Log line `engine_stalled` saying where it is stuck; Ctrl+C ends the program within 15 s | `test_watchdog` |
| Shutdown (Ctrl+C) | Stops | Everything queued is written first | Log line `shutdown` | `test_restart` |
| A trading session's run is in progress at a crash or Ctrl+C | Stops | The run carries on at the next start if its window is still open (rounds missed meanwhile count as skipped); otherwise it ends as `interrupted` | The run's note says which | `test_a_run_found_going_after_a_restart_carries_on_in_its_window`, `test_a_run_whose_window_passed_while_the_app_was_down_ends_as_interrupted` |
| Random mix of all of the above | Rules hold | Books balance | — | `test_chaos` (14 seeds) |

## Telegram drops

- **What happens.** The listener notices, publishes "Telegram not connected", and reconnects by
  itself: it waits 1 s, then 2, 4, 8 ... up to 30 s between attempts (plus or minus 10 %), and keeps
  trying until it works. Once back it re-subscribes to every group; nothing needs restarting.
- **What is lost.** A message posted while the connection was down is not delivered to us, and we do
  not go back and fetch it. If a signal was posted during the gap, trade it by hand or skip it. This
  is deliberate: acting on a signal minutes late is usually worse than not acting.
- **Open trades** are not affected: results come from Quotex, not Telegram.
- **If it says "not logged in"** the saved session is no longer valid. It will not retry: run
  `npm run telegram:login` (see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)).
- Tested: `test_a_telegram_drop_loses_only_what_was_said_meanwhile_and_heals_by_itself`,
  `test_a_trade_open_when_telegram_drops_is_not_disturbed`.

## Quotex drops

- **What happens.** The adapter checks the connection regularly. When it is gone it publishes "Quotex
  not connected", logs in again and keeps trying with the same 1 s to 30 s backoff, for as long as the
  application runs. A stale session is replaced by a fresh login.
- **A signal that arrives while it is down** is skipped before a chain starts, and the Signals page
  says "Quotex is not connected" (since Phase 20). It is not queued and not retried: retrying later would
  enter at a worse price than the signal. An order that fails part-way (the connection drops between the
  check and the order) is recorded as `failed` with the reason, the chain ends as `failed`, and the group
  is released so the next signal works as soon as the connection is back.
- **A trade already open** keeps waiting for its result. If the result never arrives within the
  expiry plus a margin, the trade becomes `unknown`, never a guess: check it on Quotex.
- Tested: `test_a_signal_while_quotex_is_down_is_skipped_and_the_group_works_again_after`,
  `test_a_quotex_drop_while_a_trade_is_open_does_not_disturb_the_waiting_chain`.

## Deriv drops (decisions D-74 to D-77)

- **The same rules as Quotex, for Deriv's groups and sessions only.** The adapter sends a `ping`
  regularly; a lost socket is reconnected with a fresh one-time link and the same 1 s to 30 s backoff.
  A refused token is not retried: it is a login problem, shown in words.
- **The other broker trades on.** One broker down never stops the other (decision D-75).
- **An order with no confirmation in time** *may* have been placed (`OrderAckTimeoutError`): it is never
  sent again, and the trade becomes `unknown` if no result arrives: check it on Deriv.
- **A trade already open** is followed again after a reconnect, so a contract that ended while the socket
  was down is still reported. The adapter knows the moment the socket closes and waits for the next
  connection; it never retries a closed socket (decision D-78: on 2026-11-18 a retry loop that never
  waited froze the whole engine twice, both times when Deriv dropped with trades open).
- **The chain carries on if nothing was missed (decision D-79).** A chain's next step is due when its
  open trade expires. If the connection is back before that, the result comes in as usual and the next
  step goes out on time. If it comes back later, the trade still gets its real result, but the step that
  was due is **missed**: the chain ends (`failed`, reason "missed: step N was due at ... while the
  connection to Deriv was down"). A step is never sent late, and a loss before a missed step stays a loss.
  The same holds on Quotex, except that our Quotex adapter waits for a result on the connection that
  placed the order, so a Quotex trade open across a reconnect usually ends `unknown`.
- Tested: `test_a_deriv_restart_with_five_contracts_open_never_freezes_the_engine`,
  `test_a_network_cut_with_contracts_open_never_freezes_the_engine`,
  `test_back_before_the_trade_expires_the_chain_simply_continues`,
  `test_back_after_the_trade_expired_the_step_is_missed_and_the_chain_ends`.
- **Signals Deriv cannot take** (an OTC pair, a trade length the asset does not offer, a closed asset)
  are skipped before a chain starts, with the reason.

## The database is locked, full or unreachable

The execution path never waits for the database (CLAUDE.md rule 5): events go onto a queue and a
background writer stores them. So a database problem never slows or stops a trade.

- **Short outage.** A failed write is retried with backoff (0.2 s growing to 5 s). Meanwhile new events
  pile up in memory (room for 100,000). When the database returns, everything is written in order.
- **Long outage.** After 10 minutes of failing, that batch is given up and counted as dropped. This is
  the only way history is lost to a database problem, and it is reported (banner, log, `/health`).
- **Queue full** (a very long outage during very heavy trading): the *newest* events are dropped, so
  what is stored stays in order (a trade is never stored without its chain). Counted and reported.
- **A record the database refuses** (a bug or damaged data): the batch is retried one record at a
  time so one bad record cannot take the others with it. Counted and logged.
- **A problem that is not an outage** (for example a constraint violation) is *not* retried for ten
  minutes: only transient errors are waited out.
- **At shutdown** with the database down, the writer gives up after three attempts rather than hold
  the process hostage.
- **What to do.** Free disk space, make sure no other program (a database viewer, a sync tool, an
  antivirus scan of `data/`) holds `quotex.db` open, then watch the banner clear. If events were
  dropped, trades that happened are on Quotex's own history; reconcile from there.
- Tested: `test_writer_outage.py` (seven tests), `test_health_degraded.py`.

## The dashboard cannot keep up

Each browser gets its own bounded queue. A slow one is sent a fresh snapshot ("slow consumer") instead
of the events it missed, and a browser that notices a gap in the message numbers asks for the same.
Nothing here can slow the engine. Closing and reopening the page is always safe.

## Crash, power cut or killed process

Nothing can be flushed, so the last fraction of a second of events may not be in the database. On the
next start the application reads the database and:

- **on Deriv** (decisions D-78, D-79), asks Deriv about every trade that was open: a chain whose trade is
  still running is carried on (if Deriv connects before that trade expires it continues as if nothing
  happened; otherwise it ends as *missed*), and every other open trade gets its real result. Trades an
  earlier restart left `unknown` in the last 7 days are looked up too, and keep the day they were first
  recorded on. A trade Deriv cannot report stays `unknown`.
- **on Quotex**, marks every trade that was open, and its chain, `unknown` (it cannot see Quotex's
  history to find out how they ended) and records a `risk.tripped` event. **Check those trades on Quotex.**
- carries a trading session's run on if its window is still open (see the table above).
- restores the kill switch, group pauses, risk limits and the day's profit and loss, so a crash never
  lifts a stop-loss or re-enables a stopped group.
- does not trade on anything it was in the middle of: it does not resend orders.

Tested: `test_a_hard_crash_leaves_work_in_flight_and_the_restart_flags_it_unknown`,
`test_the_kill_switch_and_the_days_loss_survive_a_crash`.

## Orderly shutdown

Ctrl+C (or a service stop) runs shutdown in reverse order of startup: the engine stops (it publishes
its last events), the dashboard feed stops, the writer drains its queue to the database, background
tasks are cancelled (5 s grace), the database closes. Trades that are open stay open in the database
and are dealt with on the next start, like after a crash (Deriv: carried on or looked up; Quotex:
`unknown`), and a session run is left going for the next start to carry on. The brokers close at the same
time, each with at most 10 seconds, and a login still retrying is cancelled first, so a broker that does
not answer cannot hang Ctrl+C (fixed in Phase 20). If the program has still not ended 15 seconds after
Ctrl+C, the stall watchdog ends it (Phase 22).

**Stop on the dashboard is different:** the owner chose to stop trading, so the session run ends
(`engine_stopped`) and whatever was in flight is marked `unknown` at once; the next start still reads the
Deriv results of those trades. Tested: `test_a_graceful_shutdown_is_quick_and_flushes_everything_it_knew`,
`test_stopping_gives_up_on_a_broker_that_does_not_close`, `test_stopping_ends_a_login_that_is_still_retrying`.

## The engine freezes (decision D-80)

Everything runs on one event loop, so one piece of code that never waits can freeze it all: no log line,
no dashboard, no reconnect, and Ctrl+C did nothing (this happened twice on 2026-11-18, now fixed). A
watchdog thread outside the loop now checks every second that the loop still turns. After 10 seconds
without a turn it writes `engine_stalled` to the log with the place in the code where it is stuck (again
every 60 s while it lasts, then `engine_unstalled`). Ctrl+C asks for a normal stop; if the program has not
ended 15 seconds later, the watchdog ends it (`engine_forced_exit`), and the next start deals with what was
in flight. It never restarts anything by itself. Tested: `test_watchdog.py`.

## Missing logins

Starting the engine without the login of at least one broker (Quotex's email and password, or Deriv's
app id and demo token; decision D-75), or with a stored login that cannot be read, fails with the reason,
in words. Telegram is optional (signals are off without it). Nothing is left half-started and the
application keeps running. The
Settings page shows the reason, `/health` lists it as a problem, and the owner fixes it and presses start
again. With the engine stopped (the default) the application never touches either service. If the
application starts with the engine "left running" and a login is then missing, the same happens: it
stays up, the engine shows as failed. Tested in `test_api_engine.py` and `test_app_lifecycle.py`.

## The public address (Phase 33, decision D-86)

Only on a server made public with Caddy (`compose.public.yaml`). None of this touches trading: the engine
does not depend on Caddy, and the SSH tunnel reaches the application without it.

- **Caddy cannot get or renew the certificate** (ports 80/443 closed, the name does not point at the
  server, Let's Encrypt's limits on the shared `sslip.io`): browsers warn or refuse the page. Caddy keeps
  trying, with Let's Encrypt and ZeroSSL; its log says why (`docker compose logs caddy`). A certificate
  lasts 90 days and is renewed about 30 days before it ends, so a short outage of renewal is not felt.
- **Caddy stops:** the public address does not answer; trading goes on; `restart: unless-stopped`
  brings it back. The tunnel still works.
- **The application stops:** Caddy answers `502 Bad Gateway` until the application is back.
- **A forged `X-Forwarded-For` / `X-Forwarded-Proto`:** believed only from Caddy's own address; Caddy
  itself replaces what a visitor sends. Tested in `test_api_public_proxy.py`.

## Missing or wrong SECRET_KEY

The key that decrypts the logins stored in the dashboard is only needed when one is stored or read.
Without it (or with a malformed one) the application still starts and trades as before; the Settings
page says what is wrong and storing a login is refused (503). With a *different* key, each stored value
reads as "cannot be read" instead of giving a wrong answer (the encryption is authenticated), and typing
it again replaces it. Nothing else is touched. Tested in `test_api_secrets.py`.

## What the chaos test checks

`test_chaos.py` plays 14 seeded random storms: good, duplicate, unreadable and unknown-asset signals,
refused orders, lost confirmations, Quotex drops, closed assets, delayed results, kill switch and
pause toggles, group edits in the middle of a chain, and a database that goes away and comes back.
After each storm everything is restored and settled, and these must hold:

1. nothing is left half-done: every chain and trade reached an end, and the live picture agrees;
2. the orders the broker saw and the orders stored are the same, none twice;
3. the risk guard has nothing reserved, and today's result equals the sum of the stored profits;
4. every chain is a clean sequence of steps (0, 1, 2 ... no gaps) with the stakes its settings dictate,
   never past its limit;
5. every chain came from exactly one parsed message, and no message started two chains;
6. the safety switches were obeyed (no order while the kill switch or a pause was on) and nothing
   crashed inside the engine;
7. the database outages cost nothing: no record failed or was dropped.

It found one real bug, now fixed: ending a chain in the very moment it started could publish the "ended"
event before the "started" one. The regression test fails without the fix.

## What is not verified

All of the above runs on fakes: a fake Quotex, a fake Telegram and a real SQLite file. The real services
fail in more ways than a fake can imitate (half-open sockets, rate limits, changed website, account
bans). Run on the demo account for a while and read the log (`backend/data/logs/engine.log`) before
trusting it with real money. Specific unknowns:

- how long the real pyquotex takes to notice a dead connection (the check interval is ours; the
  library's own timeouts are not);
- whether Quotex delivers a result for an order that was open across a reconnect (the fake does);
- Telegram's behaviour after a long outage (Telethon may or may not replay what it missed; the
  application does not ask for it, and this has not been observed).
