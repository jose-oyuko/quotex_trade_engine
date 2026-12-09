# Troubleshooting

Find the message or symptom you see, read the cause, do the fix. Commands run from the repository
root. For what the application does by itself when parts fail, see
[FAILURE_MODES.md](FAILURE_MODES.md); for routine tasks, [OPERATIONS.md](OPERATIONS.md).

First, two places that answer most questions:

- the banner on the dashboard (or <http://127.0.0.1:8000/api/v1/health>), which names each problem;
- the log file `backend/data/logs/engine.log` (the last lines, newest at the bottom).

## Starting

**"Cannot start: Node.js is not installed"** — install Node.js 22 or newer from <https://nodejs.org>,
close the window, open a new one, run again. (`npm` must be found: `npm --version`.)

**"uv is not installed"** (from `start.bat`) — install uv from <https://docs.astral.sh/uv/>, open a new
window, run again.

**The Settings page says "SECRET_KEY is not set" or "is not a valid key"** — run `npm run key:create` (it
only adds a key when there is none, and never replaces one), then restart. If a key was there and stored
logins show "cannot be read", it is not the key they were stored with: see "Settings and stored logins"
in [OPERATIONS.md](OPERATIONS.md).

**Telegram login on the dashboard: "That code is not right" / "has expired"** — type the code again; if it
says it expired, press *Use another number* (or just start again): Telegram sends a new one. If the code
never arrives, look for a message from the chat named "Telegram" inside the Telegram app, then try *Send it
another way*.

**Telegram login: "Telegram asks you to wait"** — Telegram limits login attempts. Wait as long as it says,
then try once; repeating makes the wait longer.

**Telegram login: "Telegram rejected the API id / API hash"** — copy them again from my.telegram.org (the id is
a number; the hash is 32 letters and digits) with *Change them*.

**Telegram login: "Stop the trading engine first"** — logging in or out is refused while the engine is
using the login. Stop it on the Settings page, do the login, start it again.

**"Port 8000 is already in use"** — the app is probably already running (look for another window, or open
<http://127.0.0.1:8000>). If not, another program has the port: stop it, or set `PORT=8001` in
`backend/.env`. On Windows, `netstat -ano | findstr :8000` shows the process id; Task Manager can end it.

**"Building the dashboard failed" / "`npm install` failed"** — read the messages above the error. Usual
causes: no internet on the first run, or a Node.js older than 22. Delete `frontend/node_modules` and run
again.

**"DLL load failed ... The filename or extension is too long"** (on Windows, when starting) — the project folder
is inside a very deep path and one of the libraries cannot load. Move the whole project to a short
folder such as `C:\quotex_trade_engine`, run `npm run setup` there, and start again. (Seen once, with a
folder path of about 190 characters.)

**"The database is missing or out of date"** — run `npm run db:upgrade` (or just `npm start`, which does
it).

**"Refusing to listen on ... the API can place trades and is meant for loopback"** — `HOST` in `backend/.env` is
not a loopback address. Use `HOST=127.0.0.1`. Read [DEPLOYMENT.md](DEPLOYMENT.md) before changing it.

**"Invalid configuration in backend/.env"** — a value has the wrong form (for example text where a number
is expected). The message names the setting. A line like `TELEGRAM_API_ID=` with nothing after it is fine.

**The address shows an error page instead of the dashboard** — the dashboard has not been built (the log says
`frontend_not_built`). Run `npm run build` (`npm start` does it for you), then reload.

**The page shows an error such as `host_not_allowed`** ("This host name is not served") — open it as
`http://127.0.0.1:8000` or `http://localhost:8000`. Other host names are refused on purpose.

**It starts, but nothing happens when signals arrive** — trading is off by default. The start-up summary
says the engine is stopped. Start it on the dashboard's Settings page. Also check the group is
added on the **Groups** page, enabled and not paused, and the kill switch is not on.

**The engine will not start, and the Settings page lists missing logins** — it names each one (the Quotex
email and password, the Telegram API id and hash, the Telegram login). Store them on the Settings page (the
Quotex ones in *Quotex email and password*, the Telegram ones in *Telegram*). The button stays grey until
everything it needs is there.

## Telegram

**The phone number is rejected** — use the international format: `+`, country code, the number without the
leading 0. Kenya: `+254712345678`, not `0712345678` or `254712345678`. No spaces or dashes.

**The code never arrives** — it is sent to the Telegram app on another device where you are logged in,
not by SMS. Check the "Telegram" chat in that app. Asking too often gets you blocked for a while; wait
and ask once.

**"Two-step verification password"** — type the password you set in Telegram (Settings, Privacy, Two-step
verification). It is not stored.

**"Telegram is not logged in" / "not logged in: run `npm run telegram:login`"** — the saved login expired or was ended from Telegram's
"Devices" list. Log in again.

**Reset the Telegram login** — stop the engine, then on the dashboard's Settings page press *Log out of
Telegram* and log in again. (Command line: stop the app, delete `backend/data/telegram.session`, run
`npm run telegram:login`.) (Telegram may list the old session under Devices; you can end it there.)

**`api_id` / `api_hash` invalid** — copy them again from <https://my.telegram.org>, "API development
tools". The hash is 32 characters of 0-9 and a-f.

**"Telegram is not connected" banner** — it is reconnecting by itself (1 to 30 seconds between tries). If
it stays, check the internet and that Telegram is reachable (some networks block it).

**"Choose from my Telegram chats" says the engine is not running** — the list is fetched through the running
engine. Start the engine on the Settings page, or type the chat id by hand
(`npm run telegram:dialogs` prints them).

**"Telegram is not connected yet" in that list** — wait a few seconds and press "Try again"; if it never
connects, see "Telegram is not connected" above.

**A group is not read** — run `npm run telegram:dialogs` to confirm the chat id (supergroups are negative
numbers like `-1001234567890`) and that your account is a member. Try the parser on a message:
`npm run signal:try -- "EURUSD PUT 1m"`.

## Quotex

**`getaddrinfo failed`** — the name does not resolve. Either your internet or DNS is down (open a website to
check) or Quotex changed its domain: follow "When Quotex changes its domain" in
[OPERATIONS.md](OPERATIONS.md). Try `nslookup quotex.com` to tell the cases apart.

**An email with a PIN arrives** — Quotex asks for a PIN when it sees a new login. On the Settings page, in
the Quotex login box, type the digits and press *Send the PIN*. If the *engine* starts a login by itself and
Quotex asks for a PIN, it stops with "log in to Quotex on the Settings page": stop it, log in there, start it
again. A wrong PIN ends that login; start it again and Quotex sends a new PIN. Many logins in a row may get
the account flagged: do not loop.

**A refused Quotex login: "Login failed. Unknown error"** — that is the library's own wording when Quotex's
answer is a page it does not understand. The application now adds what Quotex **really** answered, taken from
the page itself: for example `Quotex's website answered the login form's answer with HTTP 200 from
https://quotex.com/en/sign-in/, titled "..." . The page says: "..."`, and, only when the page's own markers
say so, `That looks like a Cloudflare check (not Quotex's own page)` or `a page that asks for a captcha`. The
page is also saved, with your email and password taken out, as `backend/data/diagnostics/quotex-login-<time>.html`
(the newest five are kept): open it in a browser to see exactly what came back. The same is added when the
engine's own connection fails to log in. Reading it:
- *a Cloudflare check / "Just a moment"*: Quotex sits behind Cloudflare, which often refuses requests from
  servers, VPNs and some home connections. Try again later; try another connection (for example your phone's
  hotspot); if it works from your PC at home but not from a server, run the engine at home. The application
  does not try to get around the check.
- *a page that asks for a captcha, or a verification step*: do it once in your browser at quotex.com first.
- *an error page with Quotex's own words*: the words are shown; follow them (a wrong password says so).
- *HTTP 403 or another error status with no readable text*: the site refused this address.

**Reset the Quotex login** — stop the engine, then on the Settings page press *Remove the stored login* and log
in again. (Command line: stop the app, delete `backend/data/session.json`, run `npm run quotex:diagnose`.)

**"Quotex is not connected" banner** — it is reconnecting by itself. While it is down, its signals are
skipped with that reason (they are not queued); see [FAILURE_MODES.md](FAILURE_MODES.md). If it stays, run
`npm run quotex:diagnose` with the app stopped, to see the reason.

**A trade shows `unknown`** — the application could not learn how it ended (it restarted, or the result
never arrived). Look at it in Quotex's own trade history and treat that as the truth. The chain ended
there for safety.

**Orders are `failed` because the asset is closed or unknown, or the payout is below the minimum** — the
asset is not open now (an OTC suffix may be needed), or its payout is under the group's minimum. The
trade's error text says which. Not a fault.

**Quotex keeps trying to log in although I only trade on Deriv** — switch Quotex off: Settings → *Brokers* →
*Switch Quotex off*. It stops at once and stays off after a restart (decision D-81).

**"Quotex: needs you" in the top bar** — Quotex asked for an e-mailed PIN (or refused the login), so the engine
stopped trying instead of asking again every half minute. Log in on the Settings page (it asks for the PIN), then
switch Quotex off and on in *Brokers* (or restart the engine).

## Deriv

**Check says "Deriv refused the token (401 …)"** — the token or the app id is wrong, or the token has been
deleted on Deriv. Create a new token (Read and Trade only), store it with *Replace*, and check again. The app
id must be the one registered on Deriv's developer site for this application.

**"The token has no active demo account on Deriv"** — the token was made while the real account was
selected. On Deriv, switch to the demo account first, then create the token there.

**"The token reaches several real accounts"** — Deriv lists more than one real account for that token. Make a
token for the one account you want to trade with.

**"The demo login opened account CR…, which is a real account"** — the demo token belongs to a real account.
Nothing was traded on it. Replace the demo token with one made on the demo account.

**"Could not reach Deriv"** — no internet, or Deriv's site is down. It is retried by itself while the engine
runs; *Check* can be pressed again.

**A Deriv signal is skipped: "Deriv does not offer 1 min Rise/Fall on EURUSD: it offers 15 min to 365 days"**
— Deriv's forex Rise/Fall starts at 15 minutes. Use that group on Quotex, or trade 1- and 5-minute lengths
on a synthetic index (R_75) with a trading session. Not a fault.

**"EURUSD_otc is an OTC pair: Deriv has no OTC pairs"** — set the group's *OTC assets* to "Never OTC".

**The session form has no list of Deriv's assets** — the list comes from the running engine while it is
connected to Deriv; the form says why it is not there. Type the name meanwhile (`EURUSD`, `R_75`).

**"Deriv is not connected" banner** — it is reconnecting by itself; Quotex trades on. If it stays, stop the
app and run `npm run deriv:check` to see the reason.

**A chain ended with "missed: step 1 was due at 19:18:00 UTC, while the connection to Deriv was down"** — the
connection (or the program) came back after that trade expired, so its next step could not go out on time and
was not sent late (decision D-79). The trade itself has its real result. Not a fault of the app; if it happens
often, see "A steadier connection on a home PC" in [OPERATIONS.md](OPERATIONS.md).

**A trade says "corrected by Deriv: reported early as won …", and the risk log has `early_result_corrected`**
— with *Deriv early result* ON, the engine used the result from the closing price, and Deriv's own result then
differed (decision D-82). The trade and the day's figures now show Deriv's result; what the chain did on the
early one (a next step, or none) could not be undone. If this happens at all, switch *Deriv early result* OFF
on the Settings page, restart the engine, and keep the log lines `deriv_early_result_mismatch`: they show
both results.

**A trade says "result read from the broker after a restart"** — it was open (or `unknown`) when the program
stopped, and Deriv told us how it ended at the next start (decision D-78).

**The log says `engine_stalled`** — the engine stopped responding; the line says where in the code it is stuck.
Press Ctrl+C: the program ends within 15 seconds even if it is frozen, and the next start deals with the open
trades. Please keep that log line: it shows exactly what to fix.

**"the payout of R_75 is not known" on every round** — fixed in Phase 22: *Start now* now asks Deriv for the
payout before its first pair, and a round that finds none asks for it so the next round can trade. If it stays,
Deriv is not answering price quotes for that asset: check `npm run deriv:check`.

## Trading sessions

**A session did not start at its time** — open **Sessions**: *Next start* shows when it will start by itself, and
*Past runs* lists what happened. The usual reasons: the engine was not running when the window opened (a missed
window is skipped, never made up); the session is disabled; the window was already open when the engine started
(press *Start now*); another session was running (only one runs at a time); the window crosses midnight and you
read its day differently (it belongs to the day it starts); or the time zone is not the one you meant.

**A run says rounds were skipped** — each skipped round names its reason in the panel's note: the asset is closed
(use the `_otc` name at the weekend), the payout is below your minimum, Quotex is not connected, the kill switch is
on, or (every-candle mode) the limit of open pairs was reached. Nothing was sent in a skipped round.

**A run is "stopping" for a long time** — that is by design: no new pair opens, but the chains that are running
finish (a losing chain keeps recovering). It ends when the last chain ends; *Skip to base* on a chain in the panel
ends that one at once.

**A session opens no pair, or only one leg, while others run** — they share the account's limits (concurrent
trades, exposure, daily stop-loss). The run's note and the risk log say which limit refused it.

**A simulation shows fewer pairs than the real session, or "without a price".** Simulations keep the
session's pair limit, so one whose chains are still recovering skips the candle even though the real session
did not (and the other way round). *Without a price* means the prices for that trade could not be had from
the stream or Deriv's history, usually after a connection drop; that chain is left out, not guessed. On
Quotex there is no history to fall back on, so every gap in the stream costs the chain it was in.
**The comparison says the price rule agreed with few of the real Quotex trades.** Quotex's rule is an
estimate (D-93); with a low figure, do not rely on that run's simulations. The disagreeing trades' times
are in the trade history and, with the simulation's *Trades*, show where the rule is off.

## The dashboard

**The header says "reconnecting…" or "stopped" instead of "live"** — the dashboard lost its connection to the
backend. It retries by itself; reload the page if it does not come back. If it persists, the backend may
have stopped: look at its window.

**A red banner at the top** — read it: it is the sentence from `/health`. The common ones are in
[FAILURE_MODES.md](FAILURE_MODES.md).

**On the public address: a certificate warning, `502 Bad Gateway`, `host_not_allowed`, or logging in does
nothing** — see "Troubleshooting the public address" in [DEPLOY_VPS_DOCKER.md](DEPLOY_VPS_DOCKER.md).

**`/docs` answers 404** — on a public name that is on purpose (Phase 33): open it through the SSH tunnel,
at <http://127.0.0.1:8000/docs> (or the port your tunnel uses).

**The numbers on Reports do not match Quotex** — Reports counts only resolved trades, never mixes demo and
real, and shows profit after the payout, not turnover. A trade that is `unknown` is not counted until it
is resolved. Excel shows one column: use the semicolon CSV.

## Data

**"database is locked" in the log** — another program has `backend/data/quotex.db` open (a database viewer,
a sync or backup tool, antivirus scanning). Close it. The application keeps trading and writes the
history when the database is free; the banner clears by itself.

**The disk is full** — free space; same behaviour as above. Old logs are capped (5 files of 10 MB).

**Start again with an empty database** — stop the app, run `npm run backup` first if you may want the old
data, then delete `backend/data/quotex.db*` (the `-wal` and `-shm` files too), then `npm start`. The two
login files stay.

**The upgrade stops with "no account to own them"** — the database holds groups, trades or stored
logins from before there were accounts, and no account to give them to (Phase 34, D-87). Start
the previous version once, finish the first-start setup (the setup code is in its log), stop it, then
update again.

**A backup says "failed its integrity check"** — the database file is damaged (a failing disk or a copy
made while the app was writing). Restore the newest good backup (`npm run backup -- --restore ...`).

## People and passwords

**"This link is not valid (any more)"** — the link was used (it works once), has expired, was
cancelled, or was cut short when it was copied (the long code after the `#` is part of it). Make a new
one on the Users page.

**"This account has been deactivated"** — you (the admin) deactivated it: Users page → Reactivate.

**Somebody forgot their password** — they use *Forgot the password?* on the login page; you make a
reset link on the Users page. **You** forgot yours: on the machine, `npm run owner:reset` (server:
`docker compose exec app python -m scripts.owner`).

**"Too many failed attempts"** — five wrong tries from one address lock it for 15 minutes; a restart
of the application clears the lock.

## The Telegram bot

**"Telegram does not accept this bot token"** — copy the token again from @BotFather (it looks like
`123456789:AAH…`; `/token` in @BotFather shows it, `/revoke` makes a new one, after which the old one
stops working and the Settings page shows "Problem").

**"secret_key_missing" when saving the token** — the token is stored encrypted like the other logins,
which needs `SECRET_KEY` in `backend/.env` (see OPERATIONS).

**Status "Problem", "Another program is reading this bot's messages"** — the same bot token is in use
by a second copy of the application (a test machine, say). A bot can be read by one program only.

**A person pressed Start and got "That code is not valid"** — the code was used (it works once), is
older than the invitation (3 days) or the Connect code (15 minutes), or was cancelled. Make a new one.

**"Send by Telegram" says they blocked the bot** — they have to unblock it in Telegram (or press Start
again); until then copy a link and send it yourself.

## Still stuck

Collect: what you did, the exact message, the last 30 lines of `backend/data/logs/engine.log`, and the
output of `npm start -- --prepare-only`. These contain no passwords (they are masked), but read before
sending. Never send `backend/.env`, `session.json`, `telegram.session` or a backup folder.
