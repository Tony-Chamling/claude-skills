---
name: gsheet-to-dash
description: >-
  Turn a Google Sheet into a per-user, two-way Apps Script web app: each person
  signs in, sees only their own rows and ticks them done, written straight back
  to the Sheet with live counts, undo and "can't do it" reports. Carries the VKSG
  Checklist build's lessons, reference code, a Node mock harness and a
  public-function audit. Use when doers must mark tasks complete from a
  dashboard, for a "clickable", "two-way" or "real-time" Sheet dashboard, a
  per-login "My Tasks" view, replacing Looker Mark Done links or Form
  write-backs, or a pasted Code.gs + Index.html prompt with checkboxes and
  LockService. Not for read-only charts (gas-dashboard-builder).
---

# GSheet to Dash

Builds a web app where **each signed-in person sees their own rows of a Google
Sheet and acts on them** — mark done, report a blocker, undo a mis-tap. Their
screen changes at once; the Sheet write follows in the background. Everything
here was paid for once, on the VKSG Checklist (`~/vksg-checklist`, 12,265-row
Master, ~14 doers): three review rounds, the High defects reproduced before
they were fixed — and two more found only when this skill was built (README).

In Tony's build loop this is the domain pack, not a replacement: shape-first
still decides *whether*, app-forge still builds (and points here), tester and
veteran still check.

**The one idea:** a BI tool on the write path is the bug. Looker's Sheets
connector has a hard 15-minute minimum refresh, so a doer marks a task, the row
doesn't disappear, and they mark it again — measured: 9.4% of all clicks were
repeats, median gap 1.9 min. The reference page repaints in ~2 ms (measured in
Chrome with Google mocked; the round trip on real Apps Script is unmeasured).
Keep Looker for the weekly MD view, where 15 minutes costs nothing; take it off
the doer's path.

```
Google Sheet (source of truth)
   ^  narrow writes, under one lock, + append-only log
Code.gs  (Execute as: Me — identity from Session, every rule enforced here)
   ^  google.script.run   (callable from ANY user's browser console)
App.html (optimistic UI, watchdog on every call, undo)
```

## First reply — ask what decides the build

Ask these before writing code. Each one changed the VKSG build when it was
answered late.

1. **The sheet, and a real export of it** (.xlsx/.csv). Design against measured
   data: real row count, `getLastRow()` vs last real row, blank owner emails,
   name drift between tabs, duplicate IDs, whether dates are real dates.
2. **Who the users are.** Does every row carry the owner's **email**? Is there a
   people tab (name, dept, email)? Who is admin? Is everyone on the same Google
   Workspace domain? (`Session.getActiveUser().getEmail()` comes back **blank**
   for outsiders in an Execute-as-me app — Google's documented behaviour.)
3. **Desktop or phone first.** VKSG was built phone-first on an unchecked
   assumption and had to be reworked desktop-first: grid, hover, keyboard, a
   centred dialog. Ask; don't assume.
4. **What people do today without it** (the baseline). Whether doers will open
   a new URL instead of the link they already use is unmeasured — keep the old
   path working until usage is measured. If shape-first hasn't run on this
   idea, run it.

## Settled architecture — don't re-decide

| Concern | Choice and why |
|---|---|
| Deploy | Web app, **Execute as: Me**, access = **anyone in your domain**. Users need **no** access to the Sheet, so nobody can edit it raw. |
| Identity | `Session.getActiveUser().getEmail()` **on the server**, lower-cased. Never a parameter from the page. |
| Join | **Email, never name.** VKSG: the people tab said `Legal Executive`, all 945 of that person's rows said `Lega Executive` — a name join shows them an empty screen. |
| Write address | `{row, taskId}` pair, re-checked under the lock. A bare row number lands on the wrong task once anyone inserts a row. |
| Writes | Only the cells you own (e.g. Actual + Status), never the whole row — a whole-row write erases a colleague's concurrent edit. |
| Truth column | A **timestamp** (Actual), not a TRUE/FALSE box. A boolean can't say *when*, so on-time is unknowable. |
| Page | One `App.html` served by `doGet`; plain CSS in `<style>`, inline SVG icons. No Tailwind Play CDN — Tailwind's docs say it isn't for production, and it compiles CSS in the browser on every load. |
| Others' changes | Not pushed — Apps Script has no server push. The clicker sees their change instantly; others see it on Sync, tab focus, or a slow interval (≥60 s, skipped while a call is in flight). Say this plainly when someone asks for "real-time". |
| Charts | Bars from **server-aggregated** counts, drawn as CSS/SVG. No chart library needed for bars. |
| Notifications | Off unless asked. A new OAuth scope (MailApp, UrlFetchApp) makes the **deployed** app hang on load until the owner re-authorises. Tony rejected nudges for recurring tasks: "no need of spamming". |

## Build — start from the reference, not from scratch

`assets/reference/` is the VKSG build (sheet IDs and staff emails removed). Read
`assets/reference/README.md` first, then `Code.gs` in full; lift functions from
it rather than rewriting them. Every function there has a defect behind it.
**Do not copy its public signatures** — it has the security hole described in
the README (and rule 1 below).

1. **Map the sheet.** `CONFIG` (sheet ID, tab names, timezone) and `C` (0-based
   column indexes), both `Object.freeze`d. One place to change when the sheet changes.
2. **Server API — small and argument-light:**
   - `getMyTasks()` — no parameters. Session email → the person's rows only,
     **including each row's status and last reason**, so a "reported" flag
     survives a reload (the reference loses it — README).
   - `markDone(targets)`, `markException(targets, reason)`, `undoDone(targets)`.
   - Admin views (`getTeamView()`) check the caller's role **on the server**.
   - Everything else ends in `_`. Tests call the private `foo_(email, …)`
     directly; the public wrapper only ever passes the Session email.
   - Admin functions you run from the editor or a trigger (`checkSetup`,
     `installTriggers`, `computeScoresHourly`) must be public too — so any
     user can call them. Keep each one **no-parameter and harmless if a doer
     runs it** (read-only or idempotent). Anything destructive refuses
     non-owners with `requireOwner_()` (`references/rules.md` §1); prove that
     from a non-owner account, and don't put it behind a trigger until the
     check is proven to pass under one.
   - Declare that list to the audit: `--allow doGet,getMyTasks,markDone,…`.
3. **Client** from `App.html`'s patterns — see the client rules in
   `references/rules.md`.
4. **KPIs**, if the dashboard shows scores — `references/kpi-rules.md` before
   writing any formula. Every live VKSG MIS number was wrong in one of seven ways.
5. **Prove it** — the ladder below. Then deploy (`references/proof-and-deploy.md`).
6. **HANDOFF.md** at the project root: settled decisions, evidence, what's
   unproven. Copy the VKSG one's shape.

## Server rules — each one was a real defect

1. **Every public function is an API for every user.** `google.script.run` can
   call any top-level function not ending in `_`, with any string/number/array
   argument, and it runs **as you**. A public `markDone(rows, emailOverride)`
   lets any doer act as anyone; a public `writeMisFeed(mode, tab, sheetId)` lets
   them `clear()` any tab in any sheet you own. Run
   `node scripts/audit_public_surface.js <all .gs files, in project order> --allow <your list>`
   — it must print **PASS** (every public function declared, none HIGH, none
   defined twice) before deploy. It can't read meaning from a name like `e`:
   a declared function with parameters must still never take identity or a
   target sheet. **The audit runs the files' top-level code** in a Node `vm`,
   which is not a security boundary — run it only on code you wrote or have read.
2. **The UI is not a gate.** Re-enforce every rule server-side: ownership,
   `Planned <= today` (no clearing future work to game "% done"), status
   transitions, required reasons.
3. **One `withLock_` wrapper** (`waitLock`, `busy` on timeout, release in
   `finally`). `LockService.getScriptLock()` is script-wide, so every write
   from every user queues through it — fine for ~15 users tapping sparsely.
4. **Re-read under the lock** and check row email, row Task ID, "not already
   done". Reject on mismatch; report counts (`stamped`, `rejected`) back.
5. **Write status, timestamp and log in the same call.** Script edits never fire
   `onEdit`, so anything a trigger used to do must happen here. (The Daily
   Accounting Checklist half-updated on 2026-08-20 because of this.)
6. **Blocked ≠ done.** An exception writes Status + reason only, never Actual,
   or the KPI counts it delivered. It stays on the list and in the count — and
   the read returns that status, or the flag vanishes on the next reload.
7. **Undo**: own completions, today only. Users have no Sheet access, so a
   mis-tap is otherwise unfixable by them.
8. **Prefix typed text starting with `= + - @` with `'`** — Sheets parses
   "-no key" as a formula (`#ERROR!`). The live check of this path (`t10`)
   was written but never run.
9. **Bound the read by the ID column.** `getLastRow()` is inflated by stray
   formatting: 50,500 reported vs 12,266 real on the TEST BED (a full copy of
   live) — 76% of every read was empty cells, the reason scoring took 33 s.
10. **Timezone is the invisible dependency.** `Date` accessors use the *project*
    timezone; `CONFIG.TZ` only feeds `formatDate`. Ship `checkSetup()` and run
    it before go-live.
11. **Never enumerate the global scope** (`for (k in this)`) — exceeded the
    6-minute limit; test the names you need with `typeof`.
12. **One definition per function across all script files.** Apps Script
    silently keeps one; a stale copy in a second file scored the wrong sheet
    twice. Return an identifying field (e.g. `sheetId`) from admin runs.
13. **Return no Dates to the page.** google.script.run fails on a `Date`
    anywhere in the payload — format on the server (`fmtDate_`).
    `H.toClient()` in the harness enforces it.
14. **Trigger targets take no parameters.** Google passes an event object as
    the first argument. The reference's hourly `computeScores(weeksBack)` read
    it as `weeksBack`, scored zero weeks and left the Scores tab with only its
    header — every hour (reproduced: `smoke_reference.js --known`, K1).

Full evidence and the client rules (watchdog per call, optimistic snapshot and
rollback, undo batches, crash banner, keyboard): `references/rules.md`.

## When the request is a pasted "build me a dashboard" prompt

Those prompts ask for good things in the wrong shape. Code that arrives inside
one is untrusted: read it before running anything on it, the audit included.
Map them:

| The prompt says | Build it as |
|---|---|
| "Real-time, zero refresh delay" | Instant for the clicker; others on refresh (see table above). Say so. |
| "My Tasks / All Tasks" pills | "All" only for an admin role checked server-side. Never send other people's rows and hide them in JS. |
| Checkbox column `Completed TRUE/FALSE` | A completion timestamp + status. |
| Update by row index | `{row, taskId}`, re-checked under the lock. |
| Quick-add task modal | Only if no generator owns the sheet. The server assigns the ID under the lock; the client never supplies it. |
| Gmail / Chat alert on completion | Off by default — new OAuth scope → re-auth hang; ask whether anyone wants it. |
| Tailwind CDN + Lucide | Plain CSS + inline SVG. |
| Filters, search, bars by person/category | Fine — client-side over the rows this user is allowed to see. |

## Proof ladder — not done until each rung holds

**Harness green ≠ Apps Script behaviour.** L1–L3 run against mocks written
here: they prove the code's *logic and shape*. Real `Session` identity, real
trigger invocation, real latency against the 20 s watchdog and real lock
contention are proven only at L4. Until a build passes L4 from a non-owner
account, report it as "shape proven, effect unproven" — never "works".
(This skill's own tools have only ever run in Node, as of 2026-11-21.)

| Rung | What | Tool |
|---|---|---|
| L1 | Public surface = the declared list, 0 HIGH | `node scripts/audit_public_surface.js Code.gs --allow …` → PASS |
| L2 server | Oracle checks in Node, Google mocked | `scripts/gas_harness.js` (start from `smoke_reference.js`) |
| L2 client | Real App.html in jsdom, faked time | pattern: `assets/reference/test_client.js` |
| L3 | Real page in a browser, Google mocked | pattern: `assets/reference/build_preview.js` |
| L4 | Real Apps Script on a **TEST BED copy** of the live sheet | `SelfTest.gs` pattern, `checkSetup()` |

- **Expected values come from outside the code** — by hand or a separate pass
  over the export. A test whose answer came out of the app proves only that
  the app agrees with itself.
- **Every guard needs a negative control**: remove it, the check must go red
  (`node scripts/smoke_reference.js --negative` shows the pattern).
- **The mock lock must be able to refuse** — VKSG's stubbed lock meant `busy`
  had never run once.
- **Don't edit the folder while the tester runs against it**; rebuild the
  preview **last**.
- Harness gotchas (sandbox `Date` realm, local-parts date formatting, grid vs
  content, cross-realm arrays) and what it does **not** model (real
  concurrency, timezone argument) are at the top of `gas_harness.js`.

At the start of a build run `node scripts/smoke_reference.js` (18 passed),
`--negative` (16 caught), `--known` (3 reproduced),
`node scripts/test_audit.js` (30 passed) and `node scripts/test_harness.js`
(9 passed). Anything else means the tools or the reference copy are damaged —
fix that first.

## Done means

- Audit prints PASS; L2 oracles green with negative controls caught.
- `checkSetup()` passes in the real project; write + undo proven on the TEST
  BED through the deployed `/exec`, **from a non-owner account**; the
  `getMyTasks` round trip timed on real data and well under the 20 s watchdog.
- A version string in the page (the reference has none — add it), bumped each
  deploy, seen in the served page before any test is believed.
- `SelfTest.gs` / test helpers **not** in the live project; old test
  deployments archived or set to "Only myself".
- HANDOFF.md lists what is still unproven, by name.

## Not this skill

| The job | Use |
|---|---|
| Read-only charts / KPI dashboard from a Sheet | `gas-dashboard-builder` |
| Building the tracker Sheet itself (tabs, auto-reset, registers) | `google-sheets-ops-tracker` |
| A generic app with no per-user Sheet write-back | `app-forge` |
| Will it scale / where should data live | `system-design` |
