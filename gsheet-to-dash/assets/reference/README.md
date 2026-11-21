# Reference build — VKSG Checklist (sanitised copy)

Copied 2026-11-21 from `~/vksg-checklist` (last commit 2026-09-08). Sheet IDs
are replaced with `*_SHEET_ID_HERE` placeholders and `vkshahgroup.com` with
`example.com`. Staff display names remain in comments and tests as evidence.
The original folder is the source of truth for the VKSG app itself; this copy is
for **reading and lifting functions** into a new build.

| File | What it is | Lift it? |
|---|---|---|
| `Code.gs` | Server: doer API + KPI engine + MIS feed | Yes — utilities, read path, write path, scoring. **Not** the public signatures or `installTriggers` (below). |
| `App.html` | Doer screen, desktop-first, keyboard driven | Yes — crash banner, guard/settle, toast/undo, render helpers |
| `SelfTest.gs` | L4 editor helpers (`t1`…`t10`) for a TEST BED | Pattern only. Never in a live project. |
| `test_checklist.js` | 28 server oracles, Node `vm` | Pattern. Needs `fixture_master.json` (real data, not included). |
| `test_client.js` | 15 client oracles, jsdom + fake timers | Pattern. Same fixture dependency; `npm install jsdom`. |
| `build_preview.js` | Real Code.gs + App.html in a browser with Google mocked → `preview.html` | Pattern for L3. |

VKSG-specific, drop unless the new sheet has the same thing: rounds
(`ROUND_RE`, `groupTasks_`), `DAILY_FREQ`, `writeMisFeed` (feeds the old MIS),
the "Ask Tony" message.

## Known defects in this copy — fix them when you lift the code

Found 2026-11-21 while building the skill, after the original build's three
review rounds. `node ../../scripts/smoke_reference.js --known` reproduces all three.

| # | Defect | Effect | Fix |
|---|---|---|---|
| K3 | `getMyTasks`, `markDone`, `markException`, `undoDone` take `emailOverride`; `computeScores` / `writeMisFeed` take a sheet ID and tab — all public | Any doer, from the browser console, running as the owner: act as anyone; `writeMisFeed('all','Master')` clears the Master tab | Public wrappers take no identity; private `name_(…, email)` underneath. `references/rules.md` §1 |
| K1 | Hourly trigger targets `computeScores(weeksBack, …)` | Google passes an event object as `weeksBack` → zero weeks scored → Scores tab left with only its header, every hour | Trigger a no-parameter wrapper: `computeScoresHourly() { return computeScores_(8); }` |
| K2 | `getMyTasks` doesn't return Status | A reported task looks ordinary after any reload; its reason and the bulk-Done skip are lost | Return `status` and the last reason with each row |

Also: `App.html` has no version string (HANDOFF recommends one), and the audit
(`node ../../scripts/audit_public_surface.js Code.gs SelfTest.gs`) reports 6
HIGH. The original `~/vksg-checklist` has all of the above — fix it there
before that app goes live, and archive its sandbox/TEST BED `/exec`
deployment or set it to "Only myself" now: it runs as the owner, and K3 lets
anyone holding its URL point it at the live sheet.

## Proven vs not (as of 2026-09-08)

Proven live on Apps Script: sheet access, timezone check, email join, today /
overdue split, `markDone` + `undoDone` through the deployed `/exec` (as the
owner), `computeScores` run from the editor on the real sheet matching a blind
prediction. **Not** proven live: `markException` (`t10` written, not run), the
desktop UI in a real browser on `/exec`, the `getMyTasks` round-trip time, two
real users contending for the lock, any call from a non-owner account, the
hourly trigger.
