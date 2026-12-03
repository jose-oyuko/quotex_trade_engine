# Phase 37 — A Telegram bot that sends the links — Report

**Date:** 2026-12-03
**Status:** Done with open items (the real bot could not be tried by me: section 7)

## 1. Summary
The admin can now make a bot with @BotFather, paste its token on the **Settings** page, and from then on
invitations and password links can reach people through Telegram instead of being copied by hand. An
invitation also has a `t.me/<bot>?start=…` address: the person opens it, presses **Start**, and the bot
replies with their sign-up link and remembers their Telegram. After that, **Forgot the password?** sends the
reset link to their Telegram at once (the page answers everybody the same), the admin gets **Send by
Telegram** on the Users page, and the bot tells a person when their account is deactivated or reactivated.
People who signed up by the plain link use **Account → Connect Telegram**. The bot sends account messages
only. With no token nothing changes. Everything was tested against a fake Bot API and a pretend Telegram on a
real local socket; the owner's real bot is the one thing not verified (section 7).

## 2. What was done
**Telegram side (`app/telegram/`)**
- `bot_api.py`: the Bot API client (`HttpBotApi`, httpx, long polling, outbound only). It is the only module
  that knows Telegram's address, which contains the token, so it never logs an address, never uses
  `raise_for_status`, and turns every failure into a `BotApiError` with a kind (`unauthorized`, `blocked`,
  `rate_limited`, `conflict`, `network`, `other`) and no token in its text.
- `fake_bot.py`: `FakeBotApi`, an in-memory Telegram for tests.

**Services and accounts**
- `app/services/bot.py` (`BotService`): keeps the token (admin's encrypted store, kind `telegram_bot_token`,
  not listed or writable through the generic secrets API), checks a new token with Telegram before storing
  it, runs the update loop as a supervised task (backoff 2 s → 2 min, Telegram's own wait honoured, a rejected
  token turns the bot off with a message, never stops the application), and answers: `/start <code>`,
  `/start`, anything else (one line), groups and non-text ignored.
- `app/auth/delivery.py`: the "channel" seam (`Channel.send(chat, text)`); the bot is one, email can be another.
- `app/auth/accounts.py`: invitations remember the address they were made for; `start_with_code` (the bot's
  Start), connect codes (new link kind `connect`, 15 minutes, one pending per person), `disconnect_telegram`,
  `send_reset` (admin's Send by Telegram), `request_reset` now sends by the bot for a connected account (in
  the background, 3 an hour per account, race-free), `notify` (deactivated / reactivated), `chat_seen`
  (clears "blocked").
- `app/core/logging.py`: `register_secret` / `forget_secret` so a secret learned while running (the bot
  token) is hidden in every log line; httpx/httpcore request logging switched off.
- Migration `0010`: `users.telegram_chat_id` (unique), `users.telegram_blocked_at`,
  `account_links.origin / telegram_chat_id / telegram_name`.

**API (`docs/openapi.json` regenerated)**: `GET /bot`, `PUT|DELETE /bot/token` (admin);
`POST /users/{id}/reset-link/send` (admin); `GET /account/telegram`, `POST /account/telegram/connect`,
`DELETE /account/telegram` (own); `telegram_url` on a new invitation; `telegram_connected / telegram_blocked`
on people. `app/api/linkurls.py`: `trusted_base` (see section 5).

**Dashboard**: Settings → "Telegram bot" card (admin); Account → "Password links by Telegram" (connect with a
one-time link, polling until connected, disconnect, blocked warning); Users → both invitation addresses and
a message to paste, a "Bot connected / Blocked the bot" badge, **Send by Telegram** on rows and on waiting
requests.

**Docs**: DECISIONS (D-88 settled in Phase 37), ARCHITECTURE, API, FAILURE_MODES, OPERATIONS ("The Telegram
bot"), TROUBLESHOOTING, INVITING (bot section, invitee text), PHASES note.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Start with a valid code replies with the sign-up link and stores the chat | ✅ | `test_start_with_a_valid_code_replies_with_the_sign_up_link_and_remembers_the_chat`; over real HTTP: `test_a_real_http_conversation_from_token_to_sign_up_link` |
| An invalid, expired, used or cancelled code stores nothing and gets the same reply | ✅ | `test_no_code_that_is_not_valid_stores_anything_and_all_get_the_same_reply` (also a reset's secret, and a 500-character code); `test_somebody_else_pressing_start_on_an_opened_invitation_learns_nothing` |
| A reset for a connected account is sent; for an unknown username or one without Telegram the page's answer is identical | ✅ | `test_forgot_password_sends_the_link_to_a_connected_account_and_answers_everyone_alike` |
| The per-account limit holds | ✅ | `test_the_hourly_limit_per_account_holds` (four asks at once: three links, the fourth goes to the admin) |
| The token and the codes appear in no log | ✅ | `test_the_token_and_the_codes_appear_in_no_log`; `test_a_secret_learned_while_running_is_hidden_in_every_line_until_forgotten`; `test_httpx_does_not_log_the_address_of_every_call`; the real-socket test checks the log too |
| Bot off (no token) changes nothing | ✅ | `test_with_no_token_the_bot_is_off_and_nothing_else_changes`, `test_forgot_password_still_goes_to_the_admin_when_the_bot_is_off` |
| Telegram errors do not stop the application | ✅ | `test_telegram_errors_make_the_loop_wait_and_try_again_and_never_end_it`, `test_a_token_telegram_stops_accepting_turns_the_bot_off_with_a_message`, `test_a_bad_message_handler_does_not_end_the_loop` |
| Frontend tests: connect button, invitation options, admin's send button | ✅ | `TelegramConnect.test.tsx` (6), `BotPanel.test.tsx` (7), `UsersPage.test.tsx` (+7) |
| Whole backend suite and frontend checks | see section 4 | |
| The real bot (token, phone, Start, links) | ⏸ not verifiable by me | section 7 |

## 4. Checks run
```
$ uv run ruff check . ; uv run ruff format --check . ; uv run mypy      -> clean (184 source files)
$ npx eslint . ; npx tsc -b --noEmit ; npx prettier --check src        -> clean
$ npx vitest run                                                       -> 48 files, 567 tests passed (547 before)
$ npm run build                                                        -> built
$ uv run pytest (whole backend suite)                                  -> 1828 passed, 2 failed in the first full run (20 min). One failure was a list of expected API operations that lacked the new routes: fixed, the unit tests now pass (867). The other was the known timing test `test_every_report_is_fast_on_100k_trades` (limit 4 s), which failed while other test runs shared the PC and passed alone (1 passed in 42 s); it is not related to this phase
```
New tests: `test_bot.py` (34), `test_bot_http.py` (2, real socket), `test_bot_api.py` (19), logging (2),
migration (1), architecture (1), isolation rules for the new routes.

One check against the real Telegram: a made-up token sent to `api.telegram.org/bot…/getMe` through the real
client came back as `unauthorized` (Telegram's 401), so the address format and the error shape are right.

## 5. Challenges and how they were resolved
1. **The token is in every address.** httpx logs each request's address at INFO. Fixed three ways: that
   logging is off; the redactor learns the token when it is set (`register_secret`, which a start-up-only
   list could not do); the client never puts an address in an error.
2. **Host-header injection.** "Forgot password?" is anonymous, so its `Host` header is whatever the sender
   says; building the link from it would let anybody have a reset link pointing at their own server sent to
   the real person. The link's address for such a request is now only `PUBLIC_HOSTS`' first name or this
   machine (`trusted_base`); otherwise the bot sends nothing and the admin gets the request. Test:
   `test_a_host_header_nobody_vouches_for_never_decides_where_the_link_points`.
3. **The hourly limit raced.** Counting links in the database lets several asks at once all pass before
   the first link exists. A small in-memory count of links asked for and not yet made closes it.
4. **No second secret for invitations.** The bot's code needed the sign-up secret, which is stored only
   hashed. Instead of storing it readable, the invitation's own secret *is* the code (web link and `t.me`
   link are two doors to one invitation).
5. Test-side: a test of my own checked pytest's raw log capture, which comes before redaction; the check now
   reads the real log output (unit tests with a log file).

## 6. Deviations from the plan
- The plan said "codes are stored hashed, single-use": an invitation's code is the invitation's own hashed
  secret (so the web link and the bot link use it up together, as the admin is told); Connect codes are a
  new link kind. Recorded in DECISIONS (D-88 settled in Phase 37).
- A bot that is off turns **Send by Telegram** and Connect Telegram off rather than hiding the whole
  feature, so the pages explain themselves.
- No new dependency (`httpx` was already one).

## 7. Could not be verified
I did not run a real bot. For the owner, with a bot from @BotFather:
1. Telegram → @BotFather → `/newbot` → copy the token. On **Settings → Telegram bot**, paste it and save.
   Success: *Running* and the bot's @name.
2. **Users → Invite someone → Make an invitation link.** Two addresses appear. Open the `t.me` one on a phone
   (with a Telegram account that is not yours), press **Start**. Success: the bot replies with a sign-up
   link; open it, choose a username and password.
3. Log out on the phone, use **Forgot the password?** with that username. Success: a Telegram message with a
   reset link within a few seconds, and the page's answer is the same as for a made-up username.
4. **Users** → that person shows "Bot connected"; **Send by Telegram** sends a link; **Deactivate** sends them
   "deactivated", **Reactivate** "active again".
5. Block the bot on the phone, press **Send by Telegram**: it says they blocked it and you copy a link.
Also not verified: the pages in a real browser with the bot on (the component tests and the production
build pass; I did not look at them in Edge), and a server update (back up, `git pull`,
`docker compose up -d --build`; migration `0010` is automatic and only adds empty columns).

## 8. Measurements
None. The bot never touches the trading engine; its work (database writes, one HTTPS call per message)
runs beside it on the same loop like any API request.

## 9. New dependencies / files of note
No new dependency. New: `app/telegram/bot_api.py`, `fake_bot.py`, `app/services/bot.py`,
`app/auth/delivery.py`, `app/api/linkurls.py`, `app/api/routers/{bot,account}.py`,
`alembic/versions/0010_telegram_bot.py`, frontend `BotPanel.tsx`, `TelegramConnect.tsx`.

## 10. Suggestions and open questions
- The update offset is not stored, so after a restart Telegram can repeat the last batch (harmless: used
  codes answer "not valid"). Storing it is a small addition if wanted.
- A bot message when a password is *changed* ("was this you?") would be a good security signal; not built
  (the plan listed three messages only).
- The speed test of the report CSV export (limit 4 s) is still a decision for the owner (Phase 34 report).
- Before inviting real people: the legal check noted in INVITING.md.

## 11. Git state
**No commits were made.** Changes are in the working tree (`git status --short`):
```
 M backend/app/api/deps.py
 M backend/app/api/errors.py
 M backend/app/api/routers/auth.py
 M backend/app/api/routers/users.py
 M backend/app/api/schemas/users.py
 M backend/app/auth/accounts.py
 M backend/app/auth/service.py
 M backend/app/core/logging.py
 M backend/app/db/models.py
 M backend/app/domain/enums.py
 M backend/app/main.py
 M backend/app/people.py
 M backend/app/telegram/__init__.py
 M backend/app/vault/store.py
 M backend/tests/api_support.py
 M backend/tests/integration/test_isolation.py
 M backend/tests/integration/test_migrations.py
 M backend/tests/integration/test_people.py
 M backend/tests/unit/test_architecture_rules.py
 M backend/tests/unit/test_logging.py
 M backend/tests/unit/test_openapi.py
 M docs/API.md
 M docs/ARCHITECTURE.md
 M docs/DECISIONS.md
 M docs/FAILURE_MODES.md
 M docs/INVITING.md
 M docs/OPERATIONS.md
 M docs/PHASES.md
 M docs/STATUS.md
 M docs/TROUBLESHOOTING.md
 M docs/openapi.json
 M frontend/src/api/client.ts
 M frontend/src/api/queries.ts
 M frontend/src/api/schema.d.ts
 M frontend/src/api/types.ts
 M frontend/src/features/auth/AccountPage.test.tsx
 M frontend/src/features/auth/AccountPage.tsx
 M frontend/src/features/settings/SettingsPage.test.tsx
 M frontend/src/features/settings/SettingsPage.tsx
 M frontend/src/features/users/LinkModal.tsx
 M frontend/src/features/users/UsersPage.test.tsx
 M frontend/src/features/users/UsersPage.tsx
 M frontend/src/features/users/messages.ts
?? backend/alembic/versions/0010_telegram_bot.py
?? backend/app/api/linkurls.py
?? backend/app/api/routers/account.py
?? backend/app/api/routers/bot.py
?? backend/app/api/schemas/bot.py
?? backend/app/auth/delivery.py
?? backend/app/services/bot.py
?? backend/app/telegram/bot_api.py
?? backend/app/telegram/fake_bot.py
?? backend/tests/integration/test_bot.py
?? backend/tests/integration/test_bot_http.py
?? backend/tests/unit/test_bot_api.py
?? docs/reports/phase-37.md
?? frontend/src/features/auth/TelegramConnect.test.tsx
?? frontend/src/features/auth/TelegramConnect.tsx
?? frontend/src/features/settings/BotPanel.test.tsx
?? frontend/src/features/settings/BotPanel.tsx
```
