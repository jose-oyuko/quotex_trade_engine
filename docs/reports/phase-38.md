# Phase 38 — The dashboard on a phone — Report

**Date:** 2026-12-06
**Status:** Done with open items (the real phone is the owner's check)

## 1. Summary
The dashboard now has a phone layout. On a screen narrower than 960 px the top menu is replaced by a
hamburger button that opens a drawer from the left: the pages in three groups with an icon each, the
current page marked, the connection badges, your name and Log out. The DEMO/REAL badge and the kill switch
stay in the top bar, which now stays at the top while you scroll. On a screen narrower than 640 px wide
tables turn into one card per row, dialogs rise from the bottom as sheets, and buttons and fields are large
enough to tap. A computer sees what it saw before. Frontend only: no backend, API or database change.

## 2. What was done
- **Menu** (`frontend/src/app/Layout.tsx`): one `<nav aria-label="Main">`, the same element on a computer
  (a row of links) and on a phone (the drawer), so there is no second copy of the links. A button
  (`aria-expanded`, `aria-controls`) opens it. It closes on Escape, on a tap outside, and when a page is
  chosen; focus moves to the first page when it opens, Tab and Shift+Tab stay inside, focus returns to the
  button; the page behind does not scroll while it is open.
- **Icons** (`frontend/src/components/NavIcon.tsx`): ten small line icons, no new library.
- **The bar:** the DEMO/REAL badge and the kill switch moved into their own group, `topbar-quick`, that is
  always in the bar. On a computer it sits at the right end (before, the badge was first among the status
  badges and the kill switch before your name). The REAL banner is no longer sticky on a phone, so it does
  not hide the sticky bar.
- **Tables** (`frontend/src/app/useStackedTables.ts`): a table with four or more columns is marked
  `data-cards` and each cell gets its column's name as `data-label`, read from the table's own header.
  The stylesheet shows these tables as cards under 640 px. This covers all eleven tables without editing
  them one by one; a table with a merged cell (a "nothing yet" row) or a row that does not match its header
  is left alone.
- **Styles** (`frontend/src/index.css`): drawer, backdrop with blur, sheets for dialogs, 44 px tap targets,
  16 px fields (so a phone does not zoom in), two-column statistics, scrolling tabs, shorter chart,
  `prefers-reduced-motion` respected. Colours follow the existing light and dark tokens.
- **Market page:** a hint, shown only on a phone, that the chart is easier to read on a wider screen.
- **Docs:** `docs/PHASES.md` (Phase 38), `docs/STATUS.md`.

## 3. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| Menu opens and closes (button, Escape, tap outside, choosing a page), labelled for screen readers | ✅ | `App.test.tsx`, "the phone menu (Phase 38)": 5 tests |
| Tab stays inside while open; focus goes in and returns to the button | ✅ | same file |
| Account and kill switch are outside the drawer | ✅ | same file |
| Table labelling: wide tables labelled, narrow and merged-cell rows left alone | ✅ | `useStackedTables.test.tsx`, 4 tests |
| Existing tests, `eslint`, `tsc`, `prettier`, build pass | ✅ | section 4 |
| Looks right on a real phone | ⏸ not verifiable by me | section 7 |

## 4. Checks run

```
$ npx prettier --check src      All matched files use Prettier code style
$ npx tsc -b --noEmit           (no output)
$ npx eslint .                  (no output)
$ npm run build                 built
$ npx vitest run                Test Files 49 passed; Tests 576 passed (576)
```

The first full test run had one failure in `App.test.tsx` that I did not identify (the output I kept did
not name it); that file passed alone three times in a row and the whole suite passed in a second full run.
I believe it was a timeout under load, as the file's lazy-loaded pages are slow when the PC is busy, but I
did not prove it.

## 5. Challenges and how they were resolved
1. **A lint rule refused the menu's refs** (`react-hooks/refs`) when a hook returned them in an object.
   Resolved by creating the refs in the component and passing them to the hook.
2. **A text-encoding slip of mine:** a PowerShell command I used to rename a test title re-saved
   `App.test.tsx` with a byte-order mark and turned "…" into garbage, which failed four tests. Found by
   the test output, repaired (the diff against the committed file shows additions only).
3. **The first screenshot looked broken** (content cut off at the right). Headless Edge will not make a
   window narrower than about 500 px, so the page was laid out wider than the picture. Resolved by showing
   the page inside a 390 px frame, so the phone rules apply.

## 6. Deviations from the plan
- The plan listed "the Live page first" as its own item. I did not redesign it: it gets the general rules
  (statistics in two columns, tables as cards, large buttons). Whether it needs more is for the owner to say
  after seeing it on a phone.
- The drawer opens under 960 px, not only on phones, because ten links and the status badges do not fit in
  one row on a tablet either.
- No new decision (D-number) was needed.

## 7. Could not be verified
- **The real dashboard on a real phone.** I tested the menu in jsdom (a simulated browser) and looked at
  the compiled stylesheet in headless Edge at 390 px wide, on a stand-in page with the same markup and a
  sample table: not on the running application, whose pages need the backend and a login.
  Steps for you: open `https://139-162-165-238.sslip.io` (after the server update) on your phone and
  - tap the three-line button: the menu slides in, the page you are on is marked, the other pages open;
    tap outside or on the X to close; check that DEMO or REAL and the kill switch stay at the top;
  - open History, Signals and Reports: each row should be a card with its values;
  - open a dialog (the kill switch): it rises from the bottom, buttons are easy to tap;
  - open Market: the hint is shown and the chart is usable sideways.
  Tell me what looks wrong and on which page.
- The icons for a few pages are drawn with simple shapes; whether you like them is a matter of taste.

## 8. Measurements
None.

## 9. Suggestions
- If the Live page needs a phone-first arrangement (engine state and Stop first), say so after trying it.
- A real-browser test run (Playwright) against the running application would catch layout slips that the
  simulated browser cannot. It is a new tool and not in this phase.

## 10. Files changed
New: `frontend/src/components/NavIcon.tsx`, `frontend/src/app/useStackedTables.ts`,
`frontend/src/app/useStackedTables.test.tsx`, this report. Changed: `frontend/src/app/Layout.tsx`,
`frontend/src/app/App.test.tsx`, `frontend/src/index.css`, `frontend/src/features/market/MarketPage.tsx`,
`docs/PHASES.md`, `docs/STATUS.md`.

## 11. Update steps for the server
Back up, `git pull`, `docker compose up -d --build` (see `docs/DEPLOY_VPS_DOCKER.md`, "Updating to new
code").
