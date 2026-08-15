---
name: google-sheets-ops-tracker
description: >-
  Build professional, automation-ready operational trackers in Google Sheets
  for non-coders on Google Workspace: recurring-task checklists, registers,
  logs, dashboards, and FMS/IMS-style systems. Use this whenever someone wants
  a Google Sheet that tracks daily, monthly, quarterly, or annual tasks; needs
  tabs that auto-reset on a schedule; wants status-change timestamps,
  deadlines, cut-off dates, due dates, penalty tracking, an audit log, or a KPI
  dashboard; or asks for Apps Script automation to drive a sheet (scheduled
  auto-reset triggers, edit timestamps, overdue marking, email digests, custom
  menus). Also use for migrating manual spreadsheets or paper registers into a
  structured, self-maintaining Google Sheets system. Produces a verified .xlsx
  that converts cleanly to native Google Sheets, plus a companion Apps Script
  file. Indian-business aware (rupee formatting, GST/TDS/PF/ESI, local
  holidays) but fully adaptable.
---

# Google Sheets operations tracker

Build a professional, self-maintaining operations tracker in Google Sheets for
someone who is **not a coder** and lives in **Google Workspace**. The output is
a multi-sheet workbook (Dashboard, cadence tabs, Activity Log, Settings, Setup
Guide) whose recurring tasks auto-reset on schedule, stamp timestamps on every
status change, track deadlines and penalties, and roll up into a live KPI
dashboard.

The canonical worked example is an **Operations Checklist** with Daily /
Monthly / Quarterly / Annual tabs, but the same machinery builds any recurring
operational tracker: security-gate logs, dispatch registers, petty-cash sheets,
compliance calendars, FMS / IMS layers, and so on.

## Not this skill

Scope is the **Sheet and its automation**. The presentation layer on top, and
the data flowing in, are other skills.

| The job | Use instead |
|---|---|
| An interactive web-app dashboard rendered over the Sheet | `gas-dashboard-builder` |
| Clicking through the BMP Formulas FMS template | `fms-walkthrough` |
| Pulling invoice/bill data into a sheet | `invoice-pdf-to-sheet` (local) or `xtract` (Google Form) |
| A Word explainer describing the tracker | `process-doc` |

## When to use this

Trigger this skill when the user wants any of:

- A Google Sheets checklist / tracker / register / log for recurring tasks.
- Tabs that **auto-refresh / reset** daily, monthly, quarterly, or annually.
- **Status-change timestamps**, deadlines, cut-off days, due dates, or
  **penalty (₹)** columns.
- A **KPI dashboard**, audit/activity log, or office-hours-aware tracking.
- **Apps Script automation** to drive a sheet (the user is non-technical and
  wants it to "just run").
- To migrate a **manual spreadsheet or paper register** into a structured,
  self-maintaining Google Sheets system.

If the user instead wants a **web-app front end / custom HTML UI** on top of a
sheet, that is a different job — point them at the `gas-dashboard-builder`
skill. This skill builds the **in-sheet data + automation layer**.

## The one constraint that governs everything

There is **no downloadable "Google Sheets" file format**. The deliverable is an
**.xlsx** that the user uploads to Drive and converts to a native Google Sheet
(or that you push via a Drive connector). Conversion is high-fidelity for
formulas, formatting, dropdowns, conditional formatting, frozen panes, and tab
colors — **but Apps Script cannot live inside an .xlsx**, so it ships as a
separate `.gs` the user pastes in once.

Because the .xlsx must survive a round-trip through Excel/LibreOffice **and**
Google Sheets, every formula in the workbook must be **cross-compatible**.
Google-only functions (QUERY, ARRAYFORMULA, FILTER, SPARKLINE, GOOGLEFINANCE,
IMPORTRANGE, etc.) **break the recalc step and the conversion** — keep them out
of the sheet and put that logic in Apps Script or apply it after import. The
full blocklist and the safe-formula patterns are in
`references/sheets_design.md`. **Read it before writing formulas.**

## Workflow

Work in this order. Do not skip the verification step.

### 1. Read the relevant reference(s)

- `references/sheets_design.md` — the cross-compatibility constraint, safe
  formula patterns, number/date formatting (incl. Indian lakh grouping),
  dropdowns, conditional formatting, dashboard/KPI patterns. **Always read
  this** before touching formulas.
- `references/apps_script_patterns.md` — the five automation capabilities, the
  CONFIG-must-match-the-sheet golden rule, office-hours logic, the three
  triggers, and adaptation recipes. Read before editing the `.gs`.
- `references/delivery_and_setup.md` — why .xlsx not "a Sheets file", the
  5-step setup, the permission prompt, the Drive-connector path, and
  troubleshooting. Read before writing the hand-off message.

### 2. Build the workbook with the script

`scripts/build_tracker.py` generates the full 8-sheet workbook with openpyxl.
Run it as-is for the canonical checklist, or adapt the tunable constants at the
top (STATUS_OPTIONS, CURRENCY_FMT, the per-tab COLUMN specs, and the SAMPLE
task lists) to fit the user's actual workflow.

```bash
cd scripts && python3 build_tracker.py /home/claude/Operations_Checklist.xlsx
```

The script prints a **SHEET_LAYOUT** table on every run (status / started /
completed / updated column letters per tab). That table is the source of truth
the Apps Script CONFIG must match — copy the values you see.

### 3. Verify zero formula errors (mandatory)

Recalculate with the xlsx skill's tool and confirm `total_errors: 0` before
delivering. A workbook that recalcs clean in LibreOffice will convert clean in
Google Sheets.

```bash
python3 /mnt/skills/public/xlsx/scripts/recalc.py /home/claude/Operations_Checklist.xlsx 60
```

If any errors appear, fix the offending formula (usually a Google-only function
that slipped in, or a column-reference drift) and re-run until clean.

### 4. Adapt the Apps Script — keep CONFIG in sync

`assets/apps_script_template.gs` is the companion automation. Its `CONFIG`
column numbers are pre-matched to the builder's default layout. **If you
changed any column positions in step 2, update CONFIG to match the printed
SHEET_LAYOUT.** A mismatch here is the #1 cause of "the timestamps land in the
wrong column" bugs — see the golden rule in
`references/apps_script_patterns.md`.

The script provides: scheduled auto-reset (`dailyRollover` cascades into
monthly/quarterly/annual resets on the right calendar days), edit-driven
timestamps + audit log (`onEditInstalled`), `markOverdue`, an optional
`sendDigest` email, and an `onOpen` custom menu. `setupAllTriggers` installs
the three triggers in one click.

### 5. Deliver via the conversion path

Hand off the **.xlsx** (primary) and the **.gs** together, with the short setup
recipe from `references/delivery_and_setup.md`: upload → Open with Google Sheets
→ Save as Google Sheets → paste the `.gs` into Extensions ▸ Apps Script → set
the time zone to Asia/Kolkata → run `setupAllTriggers`. Note that the "Google
hasn't verified this app" prompt is normal and expected.

## Files in this skill

| Path | What it is |
|------|------------|
| `scripts/build_tracker.py` | openpyxl generator for the 8-sheet workbook. Adapt the top-of-file constants per user. Prints SHEET_LAYOUT. |
| `assets/apps_script_template.gs` | Companion automation. CONFIG matched to the builder. Paste into Extensions ▸ Apps Script. |
| `references/sheets_design.md` | Cross-compat constraint, safe formulas, formatting, validation, conditional formatting, dashboards. |
| `references/apps_script_patterns.md` | The five capabilities, CONFIG-sync golden rule, triggers, office-hours, adaptation recipes, pitfalls. |
| `references/delivery_and_setup.md` | Delivery rationale, 5-step setup, connector path, troubleshooting. |

## Non-negotiable rules

1. **Never ship a workbook with formula errors.** Always run `recalc.py` and
   confirm zero errors first.
2. **Never put Google-only functions in the sheet.** They break recalc and
   conversion. Use the safe patterns in `references/sheets_design.md`; push
   dynamic logic into Apps Script.
3. **CONFIG must match SHEET_LAYOUT.** Any column change in the builder
   requires the matching change in the `.gs` CONFIG.
4. **Deliver .xlsx + .gs, and explain the conversion.** Do not promise a
   downloadable "Google Sheets file" — it does not exist.
5. **The user is not a coder.** Setup instructions must be click-by-click; the
   automation should run with one `setupAllTriggers` call.

## Adapting to the user's real workflow

- **Different cadences / tabs** (e.g. Weekly, or a Gate-Log register): add a
  COLUMN spec + SAMPLE list in the builder, a `build_cadence` call, a
  SHEET_LAYOUT entry, and a matching CONFIG block + reset rule in the `.gs`.
- **No penalties** (operational, non-financial trackers): drop the penalty
  columns from the relevant COLUMN specs and remove the penalty rollup from the
  dashboard; the recipe is in `references/apps_script_patterns.md`.
- **Non-Indian context**: change `CURRENCY_FMT`, the holiday list in Settings,
  and the office-day/hours constants in both the builder and the `.gs`.
- **Slack/WhatsApp notifications instead of email**: swap `sendDigest`'s
  `MailApp` call for a `UrlFetchApp` webhook — see the adaptation recipe.

## Related skills

- `gas-dashboard-builder` — when the user wants an interactive **web-app UI**
  (Bootstrap + Google Charts) reading from the sheet, not the in-sheet layer.
- `xlsx` (public) — the recalc tool used in step 3 lives there.
