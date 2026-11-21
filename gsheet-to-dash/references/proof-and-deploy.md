# Proof and deploy

## Contents
1. The oracle catalogue — what to test in a new build
2. Mock vs real — where they disagree
3. L4 on a TEST BED
4. Deploy and go-live
5. Process lessons

---

## 1. The oracle catalogue

The VKSG suite: 28 server oracles (`test_checklist.js`) and 15 client oracles
(`test_client.js`), in `assets/reference/`. Use the list as a checklist for a
new build; port the ones that apply. Neither file runs here as-is — the
503-row live fixture is VKSG data and isn't in the skill.

**Server (O)** — O1 Monday counted (with positive control) · O2 on-time ÷
planned · O3 late work lands in its planned week · O4 zero planned → 100, RAG
bands, never NaN · O5 formula guard · O6 grouping (rounds) · O7 done stamps
Actual + Status + log unaided · O8 exception leaves Actual empty · O9 can't
mark another's row; double-submit is a no-op · O10 week start is Monday for
all 7 days · O11 name drift hides nobody · O12 undo same-day only · O13 undo
refuses older · O14 busy writes nothing · O15 lock released · O16 shifted row
refused · O17 future task refused · O18 timezone mismatch detected · O19 row
parser rejects coerced values · O20 18:34 on the due date is on time · O21
scores tab = plain values · O22 empty sheet survives · O23 RAG = worse of two
· O24 scoring another workbook never touches Master · O25 feed grows the grid
· O26 feed modes select exact rows · O27 feed columns/blanks · O28 read
bounded by real rows.

**Client (C)** — C1 boots and renders · C2 hung load → error + Try again ·
C3 undo never reverts a completion whose button vanished · C4 undo reverts a
whole burst · C5 slow success never reported as failure · C6 tap while saving
acknowledged · C7 empty reason refused · C8 reported task stays and counts ·
C9 bulk Done skips blocked · C10 no HTML injection · C11 late write response
can't disarm load's watchdog · C12 J/K move focus · C13 X/U don't eat typing ·
C14 header counts live · C15 spinner exactly-once.

**Add for anything new:** a security oracle per public function (a non-owner /
other-user call is refused) and, for an admin view, "non-admin gets an error".

Client harness shape (from `test_client.js`): jsdom loads the real App.html,
`google.script.run` is replaced by a proxy that calls the real Code.gs in a vm
(the same mocks as `gas_harness.js`), and timers are faked so the 20 s
watchdog runs in microseconds. `npm install jsdom` once, in the project folder.

## 2. Mock vs real — where they disagree

| Thing | Mock | Real Sheets / Apps Script |
|---|---|---|
| Leading `'` on text | kept | stripped on read (it's the plain-text marker) |
| `'yyyy-MM-dd'` string written to a cell | string | auto-parsed into a Date |
| Execution log timestamps | n/a | project timezone (IST), not UTC |
| Scoring 12k rows | ~74 ms | ~33 s (network-bound `getValues`) |
| `getLastRow()` | whatever you pad | inflated by any formatting, any column |
| Concurrency | single-threaded — a lock taken *after* a read can't be caught | real interleaving; prove with two users at L4 |
| `formatDate(d, tz, …)` | ignores `tz`, uses this machine's zone | honours `tz` |
| `google.script.run` payload | only if you pass results through `H.toClient()` | fails on Date / function |
| Range shape, `waitLock()` timeout | enforced (harness throws) | enforced |

Assert what must hold either way, and print the raw value on L4 runs.

## 3. L4 on a TEST BED

- **TEST BED = a full copy of the live sheet, with its real completion data.**
  Never the live sheet; never an older copy without completions (all scores
  read 0).
- Paste `Code.gs` + `App.html` (+ `SelfTest.gs` here only) into the TEST BED's
  Apps Script project. Point `CONFIG.SHEET_ID` at the TEST BED.
- Run `checkSetup()` → `Timezone OK`.
- Self-test pattern (`SelfTest.gs`): `t1_checkEverything` (sheet access,
  timezone, doer lookup, counts) → `t2_giveMeATestTask` → tap it in the
  deployed `/exec` → `t4_whatHappened` (Actual, Status, log row) → undo →
  `t3_removeTestTask`. Each prints what it found — an absence of errors is
  not a result.
- **From a second, non-owner account in the same domain**: open `/exec`, see
  only their rows; try a console call with someone else's email / another
  sheet ID and confirm it is refused. VKSG never ran this — it's on the list.
- Lock contention between two real users: also never proven on VKSG.
- **Time the `getMyTasks` round trip** on the real sheet (`t1` prints step
  timings — record them in HANDOFF). It must sit well under the client's 20 s
  watchdog, or every load ends on the error screen.

## 4. Deploy and go-live

1. Sheet → **Extensions → Apps Script**. Paste `Code.gs`; add an HTML file named
   exactly as `doGet` expects (`App`).
2. Set `CONFIG.SHEET_ID` (TEST BED until go-live; then the one line changes).
3. Run any function in the editor and click **Allow**. *Always authorise
   before deploying* — a new scope makes the deployed app hang on load.
4. **Deploy → New deployment → Web app**: Execute as **Me**; Who has access
   **Anyone within <domain>**. Share the `/exec` URL. `/dev` is owner-only.
5. **Later versions: Deploy → Manage deployments → edit → New version.** A new
   deployment makes a new URL and strands everyone on the old one.
6. **Fingerprint before believing anything.** Apps Script can serve the
   previous version after a redeploy. Open `/exec` and confirm the page shows
   the version string you just bumped.
7. Triggers once, if scoring runs on a timer — pointed at a **no-parameter**
   function (the reference's `installTriggers()` targets `computeScores(weeksBack…)`
   and would empty the Scores tab hourly; fix first).
8. Go-live = change `CONFIG.SHEET_ID`, remove `SelfTest.gs`, redeploy (edit),
   fingerprint, then one real tap + undo by a real user. Archive any test
   deployment that ran as you, or set it to "Only myself".
9. Write/refresh HANDOFF.md: URL, deployment ID, sheet IDs, what's unproven.

## 5. Process lessons

- **Build, then test, then fix, then re-test.** Each VKSG fix round introduced
  a new defect beside the one it fixed (three rounds, three new defects) —
  that's why the tester re-runs after every fix.
- **Don't edit the folder while a tester runs** — round 3 was graded against
  code that changed under it twice.
- **Rebuild the preview last**; check its mtime is newest. A stale
  `preview.html` once "proved" old code.
- **A check that can't fail for the reason it claims is decoration.** C5
  asserted on server truth (already correct) instead of the client's view
  state, so it could not catch the stale-screen bug C11 later pinned.
  Mutation-test each one.
