# Rules with their evidence

Read when building the server or client, or when tempted to drop a rule. Every
entry was a real defect or a measured fact on the VKSG Checklist
(2026-09-02 → 09-08). Line refs point at `assets/reference/`.

## Contents
1. Security surface (who can call what)
2. Server rules — evidence
3. Client rules
4. Known limits — where it breaks next

---

## 1. Security surface

**Google:** "Server functions whose names end with an underscore are considered
private. These functions cannot be called by google.script and their names are
never sent to the client." Everything else at top level is callable from the
browser console by any user who can open the page — with string, number,
boolean, array or plain-object arguments — and in an Execute-as-me app it runs
with the **owner's** access to every sheet the owner can open.
(developers.google.com/apps-script/guides/html/communication)

Found by `scripts/audit_public_surface.js` on the reference (2026-11-21). The
app never went live, **but** a sandbox/TEST BED `/exec` deployment of this code
ran as the owner (HANDOFF, 2026-09-04) — and because `computeScores` and
`writeMisFeed` accept any sheet ID, anyone in the domain holding that URL could
have pointed it at the LIVE sheet. Archive old test deployments or set them to
"Only myself".

| Function | What a doer could do from the console |
|---|---|
| `getMyTasks(emailOverride)` | Read anyone's task list |
| `markDone / markException / undoDone(…, emailOverride)` | Complete, block or reopen anyone's tasks |
| `computeScores(weeksBack, sourceSheetId)` | Create/overwrite a "Scores Computed" tab in any sheet the owner can open |
| `writeMisFeed(mode, targetTab, sourceSheetId)` | `writeMisFeed('all','Master')` **clears the Master tab** and writes 3 columns over it |
| `SelfTest.gs` `t2…t10` | Insert/remove test rows, score the live sheet |

The overrides existed for testing. The fix pattern:

```js
// public: no identity parameter, ever
function markDone(targets) { return markDone_(targets, me_()); }
function me_() { return String(Session.getActiveUser().getEmail() || '').trim().toLowerCase(); }
// private: tests and editor helpers call this one
function markDone_(targets, email) { /* ... */ }
```

- Time-driven trigger targets: public, **no parameters**, a fixed job.
  (Google doesn't state whether a trigger can target a `name_` function — don't rely on it.)
- Editor-run and trigger functions are therefore on the public surface. Each
  must be safe if any user calls it: no parameters, read-only or idempotent.
- Object methods (`API.wipe`) and functions not declared at top level are not
  callable — Google: google.script "cannot see ... functions not declared at
  the top level of the script". The audit doesn't list them, by design.
- Admin-only public functions refuse non-owners. Pattern (prove it from a
  non-owner account at L4 before trusting it):
  ```js
  function requireOwner_() {
    var me = Session.getActiveUser().getEmail();
    if (!me || me !== Session.getEffectiveUser().getEmail()) throw new Error('Owner only');
  }
  ```
- Role-gated reads (`getTeamView`) look the caller up in the people tab and
  check a role column on the server. A non-admin call must return an error —
  give it a negative-control check.
- `SelfTest.gs` and any `t*_` helpers live only in the TEST BED project.
- `include(f)` is the standard HtmlService partials helper; it can only return
  project HTML files, but name it `include_` if no template needs it at runtime.

## 2. Server rules — evidence

**Email join, not name.** Doer List: `Legal Executive`. All 945 of that
person's Master rows: `Lega Executive`. The old MIS filtered by name
(`Col3='Suvendu Mukherjee'`), so any spelling fix silently zeroes a score.

**`{row, taskId}` re-checked under the lock** (Code.gs `parseTarget_`, `writeRows_`).
Tester reproduced it: `markDone([2])` returned `stamped:1` with row 2 =
`TASK-URGENT` stamped and the tapped `TASK-A` left open. `parseTarget_` also
rejects `74.9`, `[74]`, `"0x4A"` — `Number()` coerces all three.

**Future-dated work refused server-side.** A task planned 2027-06-01 was
stamped Done today through the console. The UI hid it; the API didn't.

**Lock.** `withLock_` (Code.gs ~line 100). The first version had the lock
stubbed as a no-op in tests, so `{error:'busy'}` had never executed. Busy must
write **nothing** — oracle O14 / smoke S8.

**Write narrowly and completely.** Two cells (`Actual`, `Status`) via one
`setValues`, plus an append-only `App Log` row (`When, Doer, Email, Task ID,
Task, Planned, Outcome, Reason, Source`). Proven live 2026-09-04: Actual,
Status and log all written by the script with no trigger involved.

**Exceptions.** Status `Not done` + reason in the log; Actual untouched. If it
ever stamped Actual, a blocked task would read as finished and the KPI would
count it delivered. Reason required (`reason_required`).

**Formula guard.** `safeCell_`: leading `= + - @` → prefixed `'`. Real Sheets
strips that `'` on read; the mock keeps it — assert "reason survived and is not
`#ERROR!`", not one exact form.

**Bounded read.** `readMaster_` + `lastTaskRow_`: scan the ID column back from
`getLastRow()`, then read only real rows. TEST BED: `getLastRow()` 50,500 vs
12,266 real; 454,500 cells read to use 110,394. One single-column scan saves
~65% of cells. A separate sandbox had exactly 2,000 formatted-empty rows —
the cure there is deleting them in the sheet, not more code.

**Timezone.** `dayStart_`, `sameDay_`, `weekStart_` use native `Date` fields
(project timezone). `checkSetup()` asserts `Session.getScriptTimeZone()` equals
`CONFIG.TZ`. The execution log displays in the project zone too — a 32 s gap
between log time and data time was not a timezone bug.

**No global-scope enumeration.** `for (var k in this)` exceeded 6 minutes:
Google's services are lazily bound and walking `this` resolves each one.

**Duplicate definitions.** Two failed live runs came from a second script file
holding an older copy of the same functions — Apps Script keeps one, warns
never. The `Scored <sheetId>` line in the result exposed it.

**No Dates in what the page receives.** Google: requests fail if you pass "a
Date, Function, DOM element besides a form, or other prohibited type, including
prohibited types inside objects or arrays". The reference formats every date
with `fmtDate_` before returning; `H.toClient()` in the harness throws on a
Date so a test catches the slip (smoke S18).

**Trigger targets take no parameters.** Installable triggers call the function
with an event object. `installTriggers()` in the reference points the hourly
trigger at `computeScores(weeksBack, sourceSheetId)`: `weeksBack` becomes the
event object, `0 < {}` is false, zero weeks are scored, and the tab is cleared
and left with only its header — every hour. Reproduced in the harness
(`smoke_reference.js --known`, K1). Fix: `function computeScoresHourly() {
return computeScores_(8); }` as the trigger target.

**Return the status with the row.** `getMyTasks` in the reference never reads
the Status column, so after `markException` the next load shows the task as
ordinary (K2). It stays visible and counted — Actual is still empty — but the
"reported" pill, the reason and the bulk-Done skip were client memory only.

## 3. Client rules

All from `assets/reference/App.html`; each has an oracle in `test_client.js`.

1. **Crash banner first.** First `<script>` in `<body>`: `window.onerror` +
   `unhandledrejection` → a fixed box saying "Something broke. Copy this text
   and paste it to Claude" with the message and line. A blank page tells the
   owner nothing.
2. **Optimistic with snapshot.** `snapshot = JSON.parse(JSON.stringify(S.data))`,
   remove the rows, re-render, then call. On `!ok` or failure: restore the
   snapshot, re-render, toast. Measured repaint: 2 ms.
3. **A watchdog on every server call, each with its own token** (`guard()` /
   `settle(mine)`, 20 s). One shared timer variable let a late write response
   clear `load()`'s timer and report "Done" while the read hung — skeleton
   forever under a stale toast (C11).
4. **`load()` has its own watchdog** → error view with **Try again**. Without
   it a hung read left the loading skeleton up forever (C2).
5. **A timeout is not a failure.** Say "Taking longer than usual — refreshing
   your list" and `load()`. Saying "Could not save" left a false claim on
   screen when the write landed at 25 s (C5).
6. **Never drop a tap silently.** While busy: toast "Still saving the last
   one…" (C6). Silent drops recreate the re-tapping the app exists to end.
7. **Partial success is reported**: `stamped !== sent` → "x of y saved" + reload.
8. **Undo batches accumulate** while the UNDO button is visible, and are
   cleared whenever it hides. Proven bug: done A → report B (button gone) →
   done C → one UNDO reverted A **and** C (C3, C4).
9. **Spinner from an in-flight counter** tied to guard/settle, so it shows and
   clears exactly once on success, failure and hang (C15).
10. **Header counts are live**: *Left today* counts **down**, *Overdue*
    separate, *Done today* — one "8 of 11" line hid the overdue pile (C14).
11. **Blocked stays visible and counted**; a bulk "Done" skips blocked rows (C8,
    C9 — proven within one page session only; across a reload the flag needs
    the server to return status, which the reference doesn't).
12. **`textContent` only** for anything from the sheet (C10).
13. **Not on the people list → a sentence, not a blank screen**: "Your account
    is not on the list — ask <admin> to add you."
14. **Desktop-first when asked for it**: panel grid (3 columns at 1440 px),
    hover, visible focus, centred dialog, bottom-right toast, `J`/`K` move
    focus between rows, `Enter`/`Space` done, `X` report, `U` undo — and none
    of them fire while typing in the reason box (C12, C13).
    `@media (pointer: coarse)` restores 52 px touch targets.
15. **Clamp long names to two lines, full text on hover.** 13-task day: rows
    147 px → 65 px, 5 tasks below the fold → all 13 on one screen.
16. **A visible version string**, bumped every deploy. HANDOFF recommends it;
    the reference App.html does **not** have one yet — add it.

## 4. Known limits — where it breaks next

- **Script lock is global**: two users tapping different rows queue for the
  same lock (20 s wait, then `busy`). Fine at ~15 sparse users; a 9:00-sharp
  rush of everyone would bite.
- **Full read per page load**: HANDOFF *estimates* ~1–2 s at 12k rows; the
  `getMyTasks` round trip was never timed on real Apps Script. The same kind
  of read took 33 s inside `computeScores` (before the bounded-read fix, on
  the 50,500-row grid). Time it at L4 — if a load nears the 20 s watchdog,
  every page load fails. Around ~50k rows build a `Today` index tab from a
  trigger rather than reading more.
- **Scoring is slow in real Apps Script**: 33 s vs 74 ms locally. Quote the
  real number.
- **`computeScores` has no lock** and does `clear()` then write — a reader can
  catch it mid-clear. Low risk hourly; the one write path without the discipline.
- **Generated sheets grow forever** (VKSG generator writes out to 2033).
- **Meaning hidden in names breaks silently**: VKSG "rounds" are detected by a
  ` - Office|Home|School` name suffix; a rename drops a task out of its round.
  Put such things in a column.
- **Adoption is unmeasured**: the veteran refused to invent precedent for
  whether doers will open a new URL. Measure usage after launch.
