# Apps Script automation patterns

The companion automation lives in `assets/apps_script_template.gs`. This doc
explains how it works and how to adapt it, so you can reshape it for a different
sheet instead of rewriting from scratch. Apps Script is what turns a static
checklist into a self-maintaining system — it's the half that the `.xlsx` cannot
carry (Apps Script does not exist inside an Excel file, which is why it ships as a
separate `.gs` the user pastes in).

## The golden rule: CONFIG must match the sheet

The script keys every action off **1-based column positions** in its `CONFIG`
object. The defaults match what `build_tracker.py` produces:

```
Daily      status=6  started=7  completed=8  updated=9
Monthly    status=8  started=9  completed=10 updated=11  deadline=6  overdue=12  penalty=13
Quarterly  status=9  started=10 completed=11 updated=12  deadline=7  overdue=13  penalty=14
Annual     status=9  started=10 completed=11 updated=12  deadline=7  overdue=13  penalty=14
```

If you move the Status column, add a column, or rename a sheet in the builder,
**update CONFIG in the same edit.** A mismatch is the #1 cause of "the timestamps
landed in the wrong column." The builder prints its `SHEET_LAYOUT` on every run —
copy those numbers into CONFIG.

## The five capabilities

### 1. Recurring auto-reset (the headline feature)
`dailyRollover()` runs once at midnight (one time-based trigger) and cascades:
- always `resetDaily()`
- on the 1st → `resetMonthly()`
- on 1 Jan/Apr/Jul/Oct → `resetQuarterly()`
- on 1 Jan → `resetAnnual()`

A reset sets every task's Status back to `Not Started` and clears its three
timestamp cells, **leaving task definitions and deadlines intact**, then stamps
the reset time into `B2`. Driving the calendar resets from one daily trigger
(rather than separate monthly/quarterly clock triggers) keeps the trigger count
low and predictable — fewer moving parts for a non-coder to debug.

### 2. Status-change timestamps + audit log
`onEditInstalled(e)` is an **installable** on-edit trigger (a simple `onEdit`
can't write to other sheets or read the user's email — you must install it via
`ScriptApp.newTrigger(...).onEdit().create()`). When someone changes a Status
cell in a cadence sheet:
- moving to **In Progress** stamps *Started At* (if not already set)
- moving to **Completed** stamps *Completed At* (and backfills *Started At*)
- any change stamps *Last Updated*
- a row is appended to **Activity Log** with who/when/old/new and a
  *within office hours?* flag

### 3. Overdue marking
`markOverdue()` (also run inside `dailyRollover`, and on the menu) flips any
unfinished task whose deadline is in the past to Status = `Overdue`. It never
touches Completed rows. The penalty-exposure dashboard reads the formula-driven
`Overdue?` column, so exposure is correct even before this runs — `markOverdue`
just makes the Status column agree.

### 4. Daily email digest
`sendDigest()` emails a per-cadence summary (done / open / overdue + ₹ at risk)
to `CONFIG.digestEmail`, or to the **Digest Email** value on the Settings tab if
CONFIG is left blank. It silently does nothing while the address is still the
`you@company.com` placeholder, so it never spams during setup.

### 5. Custom menu
`onOpen()` adds a **🛠 Checklist** menu: reset today, reset all, mark overdue,
send digest now, install/refresh automation, pause automation. This gives the
owner manual control without touching code.

## Office-hours logic (keep it consistent with the sheet)
```js
function isWithinOfficeHours(d) {
  var day = d.getDay() === 0 ? 7 : d.getDay();   // 1=Mon .. 7=Sun
  if (CONFIG.office.days.indexOf(day) < 0) return false;  // default Mon-Sat
  var h = d.getHours();
  return h >= CONFIG.office.openHour && h < CONFIG.office.closeHour;  // 9..19
}
```
This must match the office-hours formula on the Dashboard. If the business runs
different hours, change both `CONFIG.office` here and `OFFICE_*` in the builder.

## Triggers installed by `setupAllTriggers()`
1. installable **onEdit** → `onEditInstalled`
2. time-based **daily @ 00:00** → `dailyRollover`
3. time-based **daily @ 08:00** → `sendDigest`

It calls `pauseAutomation()` first (deletes all project triggers) so re-running
never stacks duplicates. `atHour(n)` fires within that hour, not exactly on the
minute — that's fine for resets and digests and is the documented GAS behaviour.

## Adapting checklist
- **Different cadences** (e.g. Weekly, Fortnightly): add a sheet in the builder,
  add a `CONFIG.sheets` entry, add a `resetWeekly()` wrapper, and add the calendar
  condition to `dailyRollover` (e.g. `if (now.getDay() === 1) resetWeekly();`).
- **No penalties** (a pure task checklist): drop `penalty`/`overdue` from CONFIG;
  `markOverdue` and the digest skip cadences without a `deadline` key.
- **Slack/WhatsApp instead of email:** replace the `MailApp.sendEmail(...)` call
  in `sendDigest` with a `UrlFetchApp.fetch(webhookUrl, {...})` POST. (Note: the
  user's network sandbox may restrict outbound fetches in the build environment;
  this runs on Google's servers once deployed, so it works there.)

## Things that trip people up
- Forgetting to set the **project time zone** → resets/timestamps fire in the
  wrong local time. Always remind: Project Settings → Asia/Kolkata.
- Using a simple `onEdit` instead of the installable one → no cross-sheet logging
  and no user email. `setupAllTriggers` installs the right kind.
- Editing the sheet structure later without updating CONFIG → wrong columns.
