# Phase 39 — Forms that say what is missing — Report

**Date:** 2026-12-06
**Status:** Done with open items (the real screens are the owner's check)

## 1. Summary
A form with a required field left empty used to do nothing: the button was greyed out and nothing said why.
Now the button always works. Pressing it checks the form, writes what is missing under each field ("Type
your username."), marks the field in red, puts the cursor in the first one and scrolls it into view. A
message disappears as soon as that field is edited, and required fields have a red star after the label.
Frontend only: no backend, API or database change.

## 2. What was done
- **Cause found:** about fourteen buttons had `disabled={… === ''}`, so an empty required field greyed the
  button out. One dialog (the password that guards real-money switches) silently did nothing on an empty
  password.
- **Shared parts:**
  - `frontend/src/lib/useFieldErrors.ts`: shows the problems found on submit, focuses and scrolls to the
    first one, clears a message when its field is edited.
  - `frontend/src/components/TextField.tsx` (moved from `features/auth/`): shows the message under the
    field, marks it `aria-invalid`, ties the message to the field for screen readers, and takes a
    `required` mark (the star is drawn by the stylesheet, so the label's text is unchanged).
  - `frontend/src/lib/password.ts`: `passwordErrors` says which field a password problem belongs to (an
    empty password on the password field, two that differ on the repeat field).
- **Forms changed** (button no longer greyed out; each missing field named, marked and focused):
  Log in, first-run setup, forgot password, invitation, reset, Account (change password), Telegram bot
  token, Quotex PIN, stored login values (Settings), Telegram API id and hash, phone number, login code and
  two-step password, and the password dialog. The API id must also be digits.
- **Checked and already right:** group, session and market-scan forms already wrote their messages under
  the fields, and the first two already focus the first error (the form library does it). The scan form
  did not focus, and its date fields were not marked invalid: both fixed.
- **Left as they are on purpose:** buttons that are disabled because an action is impossible or pointless
  (engine already running, nothing changed to save, saving in progress) and the engine's Start button, which
  already says in words what is missing. The settings form's free-text values are checked by the server, whose
  message appears above the Save button.
- **Docs:** `docs/PHASES.md` (Phase 39), `docs/STATUS.md`.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Each form kind submitted empty shows its messages, focuses the first field, sends nothing | ✅ | `AuthGate.test` (login, forgot, first-run), `LinkPages.test` (invitation, reset), `AccountPage.test`, `BotPanel.test`, `QuotexPanel.test`, `TelegramPanel.test` (API id/hash, phone), `EnginePanel.test` (password dialog), `formErrors.test` (group, session, scan) |
| Typing in a field removes its message | ✅ | `AuthGate.test` (login), `EnginePanel.test` (dialog) |
| A password mismatch is shown on the repeat field | ✅ | `LinkPages.test` (invitation) |
| Existing tests, `eslint`, `tsc`, `prettier`, build | ✅ | section 4 |
| The forms in the running dashboard | ⏸ not verifiable by me | section 7 |

## 4. Checks run

```
$ npx prettier --check .       All matched files use Prettier code style
$ npx tsc -b --noEmit          (no output)
$ npx eslint .                 (no output)
$ npm run build                built
$ npx vitest run               Test Files 50 passed; Tests 584 passed (584)
```

Six old tests had asserted "the button is disabled while the field is empty"; they were rewritten to the new
behaviour (message shown, field focused, nothing sent).

## 5. Challenges and how they were resolved
1. **A navigation test failed under load.** `App.test.tsx` "marks the current page, and navigates" (the one
   that failed once in Phase 38's first full run, unidentified until now) waits 1 second, the default, for
   each page's code to load. When the PC is busy that is not enough. The test now waits up to 10 seconds
   for each page. Nothing about the app changed.
2. **Name clashes** with an existing `check` query on the invitation and reset pages: renamed the form
   check there.
3. **The session form needs a query client** in a test (it asks for Deriv's asset list): the test provides
   one and lets the request go unanswered.

## 6. Deviations from the plan
No plan existed for this beyond the owner's request. The Account page's "Your Telegram name" form keeps its
Save button disabled until the name is edited (nothing to save otherwise); the name is optional.

## 7. Could not be verified
- **The forms in the running dashboard.** Checked in jsdom (a simulated browser); one error state (the
  login form with both fields empty) looked at in headless Edge on a stand-in page with the same markup:
  red outline, red message under each field, star after each label. Steps for you, on the dashboard:
  - Log out and press **Log in** with nothing typed: both messages appear and the cursor is in Username.
  - Settings → Telegram bot: press **Save the token** with nothing typed.
  - Groups → Add a group: press **Create group** with nothing typed: the Name field is focused.
  - Account: press **Change the password** with nothing typed.
  Each should say what is missing and put the cursor there. Tell me about any form where it does not.
- Forms I may not have found: I went through every file that contains a form, but a form built later or
  inside a page I did not open would not be covered.

## 8. Measurements
None.

## 9. Suggestions
- The same checks could be shared with the group and session forms' library (they use their own and work);
  only worth it if they ever need to look the same as the others.
- The server's own messages for the free-text settings could be shown under the setting they belong to
  (today they appear above Save).

## 10. Files changed
New: `frontend/src/lib/useFieldErrors.ts`, `frontend/src/features/formErrors.test.tsx`, this report.
Moved: `frontend/src/features/auth/TextField.tsx` to `frontend/src/components/TextField.tsx`.
Changed: `frontend/src/lib/password.ts`, `frontend/src/index.css`, the auth pages (`LoginPage`, `SetupPage`,
`ForgotForm`, `InvitePage`, `ResetPage`, `AccountPage`), the settings panels (`BotPanel`, `QuotexPanel`,
`SecretsPanel`, `TelegramPanel`, `PasswordConfirm`), `features/market/ScanForm.tsx`, their tests
(`AuthGate`, `LinkPages`, `AccountPage`, `BotPanel`, `QuotexPanel`, `TelegramPanel`, `EnginePanel`,
`App`), `docs/PHASES.md`, `docs/STATUS.md`.

## 11. Update steps for the server
Back up, `git pull`, `docker compose up -d --build` (see `docs/DEPLOY_VPS_DOCKER.md`, "Updating to new
code").
