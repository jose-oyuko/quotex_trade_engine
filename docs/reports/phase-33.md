# Phase 33 — A public web address with Caddy — Report

**Date:** 2026-11-27
**Status:** Done with open items (the steps on the real server are yours to run: section 7)

## 1. Summary

The dashboard can now be put on a public web address, `https://<your-ip-with-dashes>.sslip.io`, that
opens on any phone or computer with a valid padlock, without a domain. **Caddy**, a small web server
that gets and renews HTTPS certificates by itself, runs in its own container in front of the application
and is the only thing facing the internet. The application's own port stays closed to the world, so
the SSH tunnel keeps working as a back door. The application learned to trust Caddy, and only Caddy, so
that behind it the login cookie travels over HTTPS only, and failed logins are counted per visitor rather
than for everyone at once. The whole setup ran here on Docker Desktop, in a real browser. The server
steps (firewall, SSH keys only, starting Caddy, checking from your phone) are written into your
deployment guide, ready for you to run.

## 2. What was done

**The application** (nothing changes on a PC: both new settings are empty by default)
- Two settings, [config.py](../../backend/app/core/config.py):
  - `PUBLIC_HOSTS`: the host names served besides localhost. Only bare names are accepted: no `https://`,
    port, path or `*`.
  - `TRUSTED_PROXY`: the one address (or network) whose forwarded headers are believed. "Everyone"
    (`0.0.0.0/0`, `*`) is refused.
  - `PUBLIC_HOSTS` without `TRUSTED_PROXY` is refused at start, with a sentence saying why.
- [security.py](../../backend/app/api/security.py):
  - the host check accepts the listed public names and still refuses every other name; it is narrowed,
    not switched off as `ALLOW_PUBLIC_BIND` would do;
  - `/docs`, `/redoc` and `/openapi.json` answer only requests addressed to localhost (404 elsewhere).
- [main.py](../../backend/app/main.py): with `TRUSTED_PROXY` set, uvicorn's own `ProxyHeadersMiddleware`
  runs first. From Caddy's address only, it takes the visitor's address (`X-Forwarded-For`) and
  `https` (`X-Forwarded-Proto`). Everything after it then sees the truth:
  - the cookie code marks the login cookie `Secure`, because it sees `https`;
  - the login throttle and the log record the real visitor address.
- [__main__.py](../../backend/app/__main__.py): `proxy_headers=False` for uvicorn itself. By default it
  believed such headers from `127.0.0.1`; now only the application's own setting decides.

**Docker**
- [compose.public.yaml](../../compose.public.yaml), used together with `compose.yaml`:
  - a `caddy` service (`caddy:2.11.8-alpine`, pinned) on ports 80, 443 and 443/udp;
  - hardened like the app: read-only, every Linux capability dropped except binding to ports 80/443,
    no-new-privileges, 128 MB limit, log rotation;
  - certificates kept in their own volume;
  - a private network `edge` (10.213.33.0/24) where Caddy has the fixed address `10.213.33.10`, which is
    the application's `TRUSTED_PROXY`;
  - `PUBLIC_HOST` is required: compose refuses to start without it.
- [docker/Caddyfile](../../docker/Caddyfile):
  - HTTPS for `{$PUBLIC_HOST}` with http→https redirect, and compression;
  - headers: `Strict-Transport-Security` (a year), `X-Content-Type-Options: nosniff`,
    `Referrer-Policy: same-origin`, `X-Frame-Options: DENY`, no `Server` header;
  - `reverse_proxy app:8000` (the WebSocket included); the admin API is off.
- `.gitattributes`: both new files keep Unix line endings.

**Tests**
- [test_api_public_proxy.py](../../backend/tests/integration/test_api_public_proxy.py), 13 tests:
  - the settings;
  - which names are served;
  - the API pages;
  - the cookie behind the proxy, via the tunnel and on plain local HTTP;
  - the throttle per visitor, and that forged headers from elsewhere don't escape it;
  - the WebSocket and commands from another site.
- [test_docker_setup.py](../../backend/tests/unit/test_docker_setup.py), 4 new tests:
  - only Caddy publishes ports;
  - the application trusts exactly Caddy's fixed address, inside the subnet;
  - Caddy is pinned and hardened;
  - the Caddyfile has the proxy line and every header, and never trusts visitors' forwarded headers.
- [api_support.py](../../backend/tests/api_support.py): the test client can pretend to come from a
  chosen address (`client_address`).

**Docs**
- [DEPLOY_VPS_DOCKER.md](../DEPLOY_VPS_DOCKER.md), new section "Making it public":
  - P1 firewall;
  - P2 SSH keys only, with a safe way back;
  - P3 the public name, plus `COMPOSE_FILE`, so the everyday commands stay the same;
  - P4 start; P5 open; P6 checks from outside, including the visitor-address check;
  - switching to a domain; going back to private; a troubleshooting table.
- Also updated: ARCHITECTURE, API, README (`/docs` on localhost only), FAILURE_MODES (certificate,
  Caddy down, app down, forged headers), TROUBLESHOOTING, DEPLOYMENT (points to the Docker route),
  DOCKER, `.env.example`.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| A public host name is served only when listed; any other name is still refused | ✅ | `test_the_public_name_is_served_and_every_other_name_still_refused`, `test_without_the_setting_the_public_name_is_refused`; locally `Host: evil.example` → 403 |
| Forwarded headers believed only from the trusted proxy; from anywhere else they change nothing | ✅ | `test_forwarded_headers_from_anyone_else_change_nothing`, `test_forged_addresses_from_elsewhere_do_not_escape_the_throttle`; locally a forged header through the tunnel port changed nothing |
| Behind the proxy over HTTPS the cookie is `Secure`; on plain local HTTP it is not | ✅ | `test_behind_the_proxy_over_https_the_login_cookie_is_https_only`, `test_on_plain_local_http_the_cookie_is_not_https_only`; locally through Caddy: `HttpOnly; Max-Age=2592000; Path=/; SameSite=strict; Secure`, through the tunnel port: the same without `Secure` |
| Failed logins from two visitors behind the proxy are throttled separately | ✅ | `test_failed_logins_are_counted_per_visitor_behind_the_proxy` |
| `/docs` and `/openapi.json` answer on localhost, refused on the public name | ✅ | `test_the_api_pages_answer_only_on_localhost`; locally through Caddy `/docs`, `/redoc`, `/openapi.json` → 404, through the tunnel port → 200 |
| A WebSocket from the public origin is accepted; from another site refused | ✅ | `test_live_updates_open_from_the_public_page_and_not_from_another_site`; locally `wss://` through Caddy opened and sent its first message (688 bytes); from `https://evil.example` → 403 |
| On this PC with Docker Desktop: both compose files start healthy; Caddy serves the dashboard, login and live updates; headers present; app port on 127.0.0.1 only | ✅ | Section 4 ("Local run"); headless Edge logged in on `https://qte.localhost:18443` and showed the Live page with "Feed: live" |
| `ruff`, `mypy`, the whole backend suite, the frontend checks | ✅ | Section 4, rerun on 2026-11-30: all 1676 backend tests and all frontend checks pass |
| The owner, on the server: opens on a phone over mobile data with a valid padlock; `http://` redirects; port 8000 does not answer from outside; the tunnel still works | ⏸ not verifiable by me | Section 7 |

## 4. Checks run

```
$ uv run ruff check . && uv run ruff format --check . && uv run mypy
All checks passed! / 329 files already formatted / Success: no issues found in 171 source files
$ uv run pytest -q tests/integration/test_api_public_proxy.py
13 passed
$ (proxy handling switched off for a moment, to prove the tests test something)
2 failed (the HTTPS-only cookie and the per-visitor throttle), 11 passed; switched back on
$ uv run pytest -q tests/unit/test_docker_setup.py
19 passed (4 new, none skipped)
$ uv run pytest -q          (whole backend suite)
1 failed, 1675 passed in 1059.58s (0:17:39)
  failed: test_reports_performance.py::test_every_report_is_fast_on_100k_trades (timing; see below)
$ npm run api:check
docs/openapi.json is up to date. / src/api/schema.d.ts is up to date.
```

**The one failure is a timing limit, not this phase.**
- `test_every_report_is_fast_on_100k_trades` times the reports on 100,000 trades against fixed limits.
  It failed in the suite and on 2 runs alone: chain depth 4.3-6.4 s and the CSV export 8.5-8.8 s, over
  their limits.
- The PC was busy throughout: Cinema 4D, Zoom and VS Code were open, the CPU was at about 42%, and only
  1.6 GB of 16 GB memory was free. Docker Desktop was running for the first runs; I closed it, and it
  failed again.
- **The same test on the code without this phase's changes** (the last commit, `git archive HEAD`, the
  same Python environment) **also failed**, with the CSV export at 5.8 s. This phase does not touch
  the report code.
- It is the test the plan already names as flaky under load. Worth rerunning on a quiet PC.

**Rerun on a quieter PC (2026-11-30)**, with Cinema 4D and Zoom closed:

```
$ uv run pytest -q tests/integration/test_reports_performance.py
1 passed in 38.98s
$ uv run pytest -q          (whole backend suite, from PowerShell)
1671 passed, 5 skipped in 582.29s (0:09:42)
$ uv run pytest -q -rs tests/unit/test_docker_setup.py   (from Git Bash)
19 passed
$ uv run ruff check . && uv run ruff format --check . && uv run mypy
All checks passed! / 329 files already formatted / Success: no issues found in 171 source files
$ npm run lint && npm run typecheck && npm test && npm run build      (frontend)
no lint or type errors / 514 passed / built
$ npm run api:check
up to date
```

- The speed test passes, which confirms the earlier failure came from the busy PC.
- The 5 skips are the start-up-script tests, which need a Unix shell (`sh`). PowerShell has no
  `sh` on its PATH, so they skip there. Run from Git Bash, all 19 Docker setup tests pass.
- Result: **every backend test passes (1676), and every frontend check passes.**

The frontend was not changed in this phase, so its lint, type check, tests and build were not run
again. They passed earlier today, with the login-message fix.

**Local run** (Docker Desktop 27.0.3 on this PC):
- Set-up:
  - a separate copy named `qte-p33test`, with its own image and data;
  - ports 18000 (the app), 18080 and 18443 (Caddy), so your own app on port 8000 was untouched;
  - `PUBLIC_HOST=qte.localhost`, a name Caddy makes a local certificate for, and which the
    application treats as a public name.
- Both containers started: app `healthy`, Caddy `Up`; Caddy logged "certificate obtained successfully".
- `https://qte.localhost:18443/api/v1/health`:
  - 200, with all four headers and no `Server` header;
  - `http://` on 18080 → `308 Permanent Redirect`;
  - `/` → 200 (the dashboard); `/api/v1/status` without login → 401.
- Owner setup → 201, login → 200 with a `Secure` cookie, `/status` with it → 200.
- A failed login was logged with `client=10.213.33.1`. That is the visitor's address as Caddy saw it,
  not Caddy's own `10.213.33.10`. On Docker Desktop every visitor looks like Docker's gateway; on Linux
  it should be the real address (to be confirmed: section 7, P6).
- The test copy was removed afterwards (its containers, volumes and image); nothing of it remains.

## 5. Challenges and how they were resolved

1. **Port 8000 on this PC belongs to your running app.**
   - Resolution: the local check ran under its own project name, on other ports, through a small extra
     compose file in my scratch folder, using `!override` for the ports. It was removed afterwards.
2. **`qte.localhost` does not resolve on Windows.**
   - Resolution: curl used `--resolve`, the Python check pointed the name at 127.0.0.1 itself, and Edge
     got `--host-resolver-rules`.
3. **curl on Windows answered `000` (exit 43) for a few requests.** It happened with `-k`, `-w` and
   `-o` together, and is not an app problem.
   - Resolution: the status lines were read from the headers instead (`-D -`): `/docs` → 404 as intended.
4. **`COMPOSE_FILE` separator.** On Windows the separator is `;`; on Linux, your server, it is `:`.
   - Resolution: the Linux form was checked here by telling compose to use `:`
     (`COMPOSE_PATH_SEPARATOR=:`): both services were picked up with the right settings.
5. **`docker compose down` also needs `PUBLIC_HOST`.** Compose reads every setting even to stop.
   - Resolution: on the server it lives in `.env`, so it is always there. The troubleshooting table
     names the message.
6. **The setup code is logged as JSON** (`"setup_code": "…"`), so my first extraction missed it.
   - Resolution: read correctly on the second run. The guide's `grep owner_setup_required` shows the
     whole line, which is what you need.

## 6. Deviations from the plan

- The plan said Caddy's access log is rotated. Caddy writes to its container's log, which Docker rotates
  (10 MB × 3, as for the app); there is no separate log file.
- Added beyond the plan:
  - `COMPOSE_FILE` in `.env`, so `docker compose ...` on the server keeps working unchanged, and the
    public file cannot be forgotten on an update;
  - uvicorn's own forwarded-header trust (of `127.0.0.1`) is switched off, so only the new setting
    decides.
- No new decision beyond D-86 (written with the plan).

## 7. Could not be verified

Everything on the real server and the public internet. The steps are in
[DEPLOY_VPS_DOCKER.md](../DEPLOY_VPS_DOCKER.md), "Making it public". In short:

**What to do:**
1. **Before:** make your owner password long and unique (Account page).
2. **On the server:**
   - P1, the firewall: `ufw` allows OpenSSH, 80 and 443. `sudo ufw status verbose` must list those three.
   - P2, SSH keys only. Keep a second window logged in while you do it.
     **Success:** a new window still logs in with your key.
   - P3: add `PUBLIC_HOST=<your-ip-with-dashes>.sslip.io` and
     `COMPOSE_FILE=compose.yaml:compose.public.yaml` to `.env`.
     **Success:** `docker compose config --services` lists `app` and `caddy`.
   - P4: `git pull && docker compose up -d --build`.
     **Success:** `docker compose logs caddy` shows `certificate obtained successfully`.

**What success looks like:**
- **On your phone, Wi-Fi off:** `https://<your-ip-with-dashes>.sslip.io` opens with a padlock and no
  warning, and you can log in. The header shows "Feed: live".
- **From your PC:**
  - `curl.exe -I http://<name>/` → `308`;
  - `curl.exe -I https://<name>/docs` → `404`;
  - `Test-NetConnection <server-ip> -Port 8000` → `TcpTestSucceeded : False`.
- **One wrong login,** then `docker compose logs app | grep login_failed | tail -1`: the `client` must
  be your device's public address, **not** `10.213.33.x`.
- **The SSH tunnel** (step 11) still opens the dashboard and `/docs`.

Please send me what P6 printed, especially the `client` address.

Also not verified: whether Let's Encrypt's limits on the shared `sslip.io` name get in the way. Caddy
then tries ZeroSSL by itself; a domain of your own ends the question.

## 8. Measurements

Memory on Docker Desktop (`docker stats`, a fresh start, engine not running): app 153 MB, Caddy 28 MB.

## 9. New dependencies / files of note

- `caddy:2.11.8-alpine` (Docker image, published 2026-11-05): HTTPS and the reverse proxy. No new
  Python or npm packages. `ProxyHeadersMiddleware` comes with uvicorn, which was already there.
- New:
  - `compose.public.yaml`, `docker/Caddyfile`;
  - `backend/tests/integration/test_api_public_proxy.py`;
  - `docs/reports/phase-33.md`.

## 10. Suggestions and open questions

- **Next: Phases 34+, more users and invitations,** as you asked. I will write the plan for your approval
  first. It touches every table (an owner on groups, chains, trades and stored logins).
- **Before inviting anyone: a legal check** of running trades for others, and of Quotex's and Deriv's
  terms. The backlog already asks for it before a hosted multi-user version.
- **Owner password strength:** the application accepts any password the current rules allow. A minimum
  length for a public server could come with the user work in Phase 34.
- **fail2ban** for SSH is not needed once passwords are off (P2), so it was left out.
- **A domain** removes the `sslip.io` rate-limit risk and looks better to invited people. Switching is
  one line (see the guide).

## 11. Git state

**No commits were made for Phase 33** (the plan was committed earlier with your word, `2d16d85`).
Changed and new files (`git status --short`):

```
 M .env.example
 M .gitattributes
 M README.md
 M backend/app/__main__.py
 M backend/app/api/security.py
 M backend/app/core/config.py
 M backend/app/main.py
 M backend/tests/api_support.py
 M backend/tests/unit/test_docker_setup.py
 M docs/API.md
 M docs/ARCHITECTURE.md
 M docs/DEPLOYMENT.md
 M docs/DEPLOY_VPS_DOCKER.md
 M docs/DOCKER.md
 M docs/FAILURE_MODES.md
 M docs/STATUS.md
 M docs/TROUBLESHOOTING.md
?? backend/tests/integration/test_api_public_proxy.py
?? compose.public.yaml
?? docker/Caddyfile
?? docs/reports/phase-33.md
```
