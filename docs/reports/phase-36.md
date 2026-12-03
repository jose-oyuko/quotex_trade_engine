# Phase 36 — Invitations, password resets and the Users page — Report

**Date:** 2026-12-03
**Status:** Done with open items (the steps on your real server, over the public address, are yours:
section 7)

## 1. Summary

You can now invite people. On the new **Users** page you make a link, copy it (with a ready-made message)
and send it yourself; the person opens it, chooses a username and any password they like, and has an account
of their own, empty, on the demo account. A forgotten password works the same way: they use *Forgot the
password?* on the login page, you see the request and send a reset link. You see each person's status
(active, last seen, engine running, demo or REAL, brokers connected) and never their trades, balances or
logins; you can deactivate, reactivate or sign out anybody (the admin excepted). The 10-character password
rule is gone for everybody. The links work once, expire, are stored only as a hash, and every way a link can
be unusable gets the same answer. I ran the whole flow against a real running server with a real WebSocket,
and the pages in a real browser.

## 2. What was done

**Database** ([0009_accounts.py](../../backend/alembic/versions/0009_accounts.py), [models.py](../../backend/app/db/models.py))
- `account_links` (one table for invitations and reset links: kind, hash of the secret, expiry, who made it,
  who used it, cancelled) and `reset_requests`. People gain `active`, `telegram_username` and
  `last_seen_at`; existing accounts stay active. Reversible; tested.

**Accounts** ([accounts.py](../../backend/app/auth/accounts.py), [service.py](../../backend/app/auth/service.py), [passwords.py](../../backend/app/auth/passwords.py))
- **Links:** 32 random bytes; only the SHA-256 is kept. A link works once (taken with one atomic `UPDATE`:
  of two people opening it at once, one gets it), expires (1 hour to 30 days; 3 days by default for an
  invitation, 1 hour for a reset), and can be cancelled. Never-existed, used, expired, cancelled and the
  wrong kind all answer the same `404 link_invalid`. Guessing is throttled: five wrong links from one address
  lock that address for 15 minutes.
- **Accepting an invitation:** the account is made (username 3–64 letters/digits/dots/dashes/underscores,
  not taken in any capitals) and the browser is logged in. A refused username keeps the link usable.
- **Resetting:** sets the password, ends every other session of that person, logs this browser in.
- **"Forgot password?":** answers the same for every username (and for the admin's); at most five requests
  from one address in 15 minutes; one waiting request per person; making them a reset link settles it.
- **Deactivating** a person ends their sessions; their login says "deactivated" only to someone who knows the
  right password. A deactivated account is not started at boot.
- **Passwords (D-89):** any password that is not empty or only spaces, up to 256 characters, for everybody.

**People page backend** ([people.py](../../backend/app/people.py), [routers/users.py](../../backend/app/api/routers/users.py))
- The admin's list: status only (never trades, balances, groups or logins).
- **Deactivate** also closes the person's live feed (every dashboard of theirs) and stops their engine (open
  trades settle at the broker); reactivating leaves the engine off until they start it. The admin cannot be
  deactivated or given a reset link.
- A new link's address is built by the server (the public name, else the one the admin is using) with the
  secret after `#`; it is shown once and never listed.
- All admin-only; `PUT /auth/profile` lets a person set their own Telegram name.

**Dashboard**
- **Users** page (admin only, in the top menu only for them): invite form (who is it for, how long), the link
  shown once in a box with *Copy the link* and *Copy the message*, people table with actions, "waiting for a
  password link" list, invitations with their state and *Cancel*.
- **Invitation** page and **Reset** page, open without a login: they read the secret after `#` once and
  remove it from the address bar, and send it only in a request body.
- **Login page:** *Forgot the password?* is now a form. **Account page:** your Telegram name; the password
  help no longer says 10 characters.
- **Settings page for a person who is not the admin:** the installation's settings and the `.env` notice
  are not shown or asked for (they would be refused).

**Docs:** [INVITING.md](../INVITING.md) (a guide for you, and a text to send to the person you invite), API,
ARCHITECTURE, DECISIONS (D-88, D-89 settled), FAILURE_MODES, TROUBLESHOOTING, OPERATIONS, README.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Invite → accept → logged in with an empty account | ✅ | `test_an_invitation_makes_an_account_the_person_is_logged_in_as` |
| The same link again, an expired, a cancelled and a made-up link are refused, with the same answer | ✅ | `test_a_link_works_once`, `test_every_way_a_link_can_be_unusable_gets_the_same_answer`, `test_an_invitation_is_not_a_reset_link` |
| Only a hash of each secret is stored; no secret in any log | ✅ | `test_only_a_hash_of_the_secret_is_kept_and_it_is_never_logged` |
| A reset link sets the password and ends the other sessions | ✅ | `test_a_reset_link_sets_a_new_password_and_ends_the_other_sessions` |
| "Forgot password?" answers the same for real and unknown usernames, and is throttled | ✅ | `test_forgot_password_tells_the_admin_and_says_the_same_to_everybody`, `test_forgot_password_is_throttled_per_visitor` |
| Deactivation ends the person's WebSocket and stops their engine | ✅ | `test_deactivating_a_person_signs_them_out_closes_their_feed_and_stops_their_engine`; also on the real server (section 4) |
| A person cannot reach any admin route (`403`) | ✅ | `test_a_person_who_is_not_the_admin_reaches_none_of_the_people_pages`; every new route is listed with its rule in `test_every_route_has_a_rule_about_whose_it_is` |
| The admin's status view holds no trade, balance or login | ✅ | `test_the_admin_sees_each_persons_status_and_nothing_of_their_trading` (the exact set of fields) |
| Frontend tests: Users page, invitation page, reset page, "Forgot password?" | ✅ | `UsersPage.test.tsx` (14), `LinkPages.test.tsx` (13), `AuthGate.test.tsx`, `AccountPage.test.tsx`, `SettingsPage.test.tsx` |
| On this PC with Docker and Caddy: invite in one browser, accept in another, both trade on fake brokers, neither sees the other's data, deactivation signs the person out | ⚠️ done on the real demo server, not through Docker and Caddy | Section 4 and 6 |
| The whole backend suite and the frontend checks | see section 4 | |
| The owner, on the server: invite a test account, accept it on a phone, deactivate it | ⏸ not verifiable by me | Section 7 |

## 4. Checks run

```
$ uv run ruff check . && uv run ruff format --check . && uv run mypy
All checks passed! / formatted / Success: no issues found in 176 source files
$ uv run pytest -q          (whole backend suite)
1770 passed, 1 failed in 1427 s (0:23:47)
  failed: test_reports_performance.py::test_every_report_is_fast_on_100k_trades (the CSV export took 5.9 s,
  and 5.4 s and 4.5 s when run alone, against its 4 s limit; see below)
$ npm run lint && npm run typecheck && npm test && npm run build         (frontend)
no lint or type errors / 547 passed (46 files) / built
$ npm run api:check
docs/openapi.json and src/api/schema.d.ts are up to date
```

**The one failing test** is the report speed test that failed in Phases 33 and 34 too: on this PC the CSV
export of 100,000 trades takes 4.5 to 5.9 s and its limit is 4 s, and the code from before Phase 34 does the
same (shown in the Phase 34 report). This phase does not touch reports. I did not change the limit: raising
it (say to 8 s) is your decision.

**On a real server process** (`scripts.demo_server`: real HTTP, a real WebSocket, the built dashboard, fake
brokers; a script of 23 checks, all passed):
- the admin logs in; `/invite` serves the dashboard; the link keeps its secret after `#`;
- the invitee sees who invited them, makes an account with a one-letter password, and the link then
  answers 404; the new person has no groups while the admin has 3, and cannot open `/users` (403);
- they add their own group and start their own engine; the admin still sees only their own groups, and
  sees Bob's status (active, engine running, demo) with no trading data;
- with Bob's live feed open, the admin deactivates him: his connection is closed at once, his session is
  gone, his engine is stopped, and logging in says "deactivated";
- the admin reactivates him; "Forgot password?" reaches the admin; a reset link sets a new password, logs
  him in and settles the request.

**In a real browser** (headless Edge, `--dump-dom`): the invitation page shows "You are invited" and who
invited you, a made-up link shows "This link is not valid (any more)", and the login page has *Forgot the
password?*.

## 5. Challenges and how they were resolved

1. **Not leaking through the preview.** The first version showed the admin's note ("@bob on Telegram") to
   whoever opened the link. *Resolution:* the note is the admin's own and is removed from the public answer.
2. **Two people opening one link at once.** A check-then-use would let both in. *Resolution:* the link is
   taken with one `UPDATE ... WHERE unused AND not cancelled AND not expired`, inside the same transaction
   that makes the account, so a refused username rolls the claim back (the link stays usable); tested with
   two requests at once.
3. **Existing tests that assumed 10 characters, or listed the public routes.** Updated to the new rules
   without weakening anything (`test_api_auth`'s list of open routes now names the five link routes).
4. **A shell test that only fails when many test files run at once** (`App.test.tsx`, "marks the current
   page": the Groups page loads on demand and misses the 1-second wait on a busy PC). It passes alone and
   passed in the final run; I did not change it.

## 6. Deviations from the plan

- **The end-to-end check ran on the demo server, not through Docker and Caddy.** The demo is the only way to
  have two people trading on fake brokers; Docker's image has the real brokers. What Caddy adds (the
  public address, HTTPS-only cookies) was tested in Phase 33 and is the owner's step below.
- **Added beyond the plan:** the Settings page for a person who is not the admin (otherwise their Settings
  page would be an error); `PUT /auth/profile` and the Account page's Telegram name (the plan asked for the
  name); [INVITING.md](../INVITING.md); the "not the same as the username" password rule also goes (the
  plan said "any non-empty password").
- **Not built:** deleting a person and all their data (deactivation is the tool, as planned); a list of
  reset links on the Users page (the admin sees invitations; reset links are shown once and expire in an
  hour).
- **No new decision IDs;** D-88 and D-89 were settled in `docs/DECISIONS.md`.

## 7. Could not be verified

Everything over your real public address and a real phone. **How to try it yourself** (after the usual update
on the server: back up, `git pull`, `docker compose up -d --build`; nothing else changes):
1. Log in on your PC; the top menu has **Users**.
2. **Invite someone**: note `test`, 1 hour. Copy the link (or the message). **Success:** the link starts
   with `https://<your-name>.sslip.io/invite#`.
3. On your **phone**, over mobile data, open it. **Success:** "You are invited", you choose a username and
   a password (even a short one), and you land on an empty dashboard on the demo account. Open the same link
   again: "This link is not valid".
4. Back on the Users page: the invitation says *Used by ...* and the person is listed as active.
5. **Deactivate** the test person: on the phone the dashboard logs out within a moment, and logging in
   says the account is deactivated. **Reactivate** and log in again.
6. On the phone log out, use *Forgot the password?*, type the username; on the Users page it shows under
   *Waiting for a password link*; make a reset link, open it on the phone, choose a new password.
- **Not tested:** the Telegram bot (Phase 37); real brokers for an invited person.

## 8. Measurements

- Backend tests: 1771 (1770 passed, 1 timing test over its limit); frontend tests: 547 (33 new).
- New tests: 28 backend (`test_people.py` 27, migration 1) plus 1 isolation route-list update, 33 frontend.

## 9. New dependencies / files of note

No new packages.
- New: [accounts.py](../../backend/app/auth/accounts.py), [people.py](../../backend/app/people.py),
  [routers/users.py](../../backend/app/api/routers/users.py), [schemas/users.py](../../backend/app/api/schemas/users.py),
  [0009_accounts.py](../../backend/alembic/versions/0009_accounts.py),
  [test_people.py](../../backend/tests/integration/test_people.py), `frontend/src/features/users/`,
  `InvitePage`, `ResetPage`, `ForgotForm`, `LinkPages.test.tsx`, [INVITING.md](../INVITING.md).
- Changed: the account service and login, the models, the API's error codes, the dashboard's gate, login,
  account, settings and menu, the generated API description and types, 7 docs.

## 10. Suggestions and open questions

- **Phase 37** (the Telegram bot) would remove the manual step of sending reset links; the delivery is
  already a single place (the admin copies it).
- **The Users page could show "engines running: N of M"** (the limit from Phase 35), so you see it before
  somebody is refused.
- **Per-person memory** is still unmeasured on the real server (Phase 35, section 7).
- **The legal check** before inviting real people is still yours.

## 11. Git state

**No commits were made for Phase 36** (Phase 35 is committed: `a088443`, not pushed). Changed and new files
(`git status --short`):

```
 M README.md
 M backend/app/api/deps.py
 M backend/app/api/errors.py
 M backend/app/api/hub.py
 M backend/app/api/routers/auth.py
 M backend/app/api/schemas/auth.py
 M backend/app/auth/passwords.py
 M backend/app/auth/service.py
 M backend/app/db/models.py
 M backend/app/domain/enums.py
 M backend/app/main.py
 M backend/tests/integration/test_api_auth.py
 M backend/tests/integration/test_isolation.py
 M backend/tests/integration/test_migrations.py
 M backend/tests/unit/test_auth_passwords.py
 M backend/tests/unit/test_openapi.py
 M backend/tests/unit/test_owner_script.py
 M docs/API.md
 M docs/ARCHITECTURE.md
 M docs/DECISIONS.md
 M docs/FAILURE_MODES.md
 M docs/OPERATIONS.md
 M docs/TROUBLESHOOTING.md
 M docs/openapi.json
 M frontend/src/api/client.ts
 M frontend/src/api/queries.ts
 M frontend/src/api/schema.d.ts
 M frontend/src/api/types.ts
 M frontend/src/app/Layout.tsx
 M frontend/src/app/router.tsx
 M frontend/src/features/auth/AccountPage.test.tsx
 M frontend/src/features/auth/AccountPage.tsx
 M frontend/src/features/auth/AuthGate.test.tsx
 M frontend/src/features/auth/AuthGate.tsx
 M frontend/src/features/auth/LoginPage.tsx
 M frontend/src/features/auth/SetupPage.tsx
 M frontend/src/features/settings/SettingsPage.test.tsx
 M frontend/src/features/settings/SettingsPage.tsx
 M frontend/src/lib/password.ts
?? backend/alembic/versions/0009_accounts.py
?? backend/app/api/routers/users.py
?? backend/app/api/schemas/users.py
?? backend/app/auth/accounts.py
?? backend/app/people.py
?? backend/tests/integration/test_people.py
?? docs/INVITING.md
?? docs/reports/phase-36.md
?? frontend/src/features/auth/ForgotForm.tsx
?? frontend/src/features/auth/InvitePage.tsx
?? frontend/src/features/auth/LinkPages.test.tsx
?? frontend/src/features/auth/ResetPage.tsx
?? frontend/src/features/auth/publicPages.ts
?? frontend/src/features/auth/useAuthUser.ts
?? frontend/src/features/users/
```
