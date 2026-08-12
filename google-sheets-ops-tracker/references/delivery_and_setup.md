# Delivery & setup

How the finished tool gets into the user's hands and switched on. The transcript
this skill is built from shows the user asking three times "I need it in Google
Sheets format" — so be clear and proactive about this from the first message.

## Why we deliver an .xlsx, not a "Google Sheets file"

**Google Sheets is not a downloadable file format.** A native Google Sheet lives
in Google Drive; the `.gsheet` you see in Drive is just a pointer to the cloud
document — it can't be emailed or handed over as a file. So a chat assistant
cannot produce a "Google Sheets file" as a download.

The reliable hand-off is an **`.xlsx` plus a `.gs`**:
- Uploading the `.xlsx` to Drive and opening it with Google Sheets converts it to
  a **native** Google Sheet with full fidelity — formulas, dropdowns, conditional
  formatting, frozen panes, tab colours, and number formats all carry over.
- Apps Script can't live inside an `.xlsx`, so the automation ships separately as
  a `.gs` the user pastes in.

Say this plainly when delivering; don't let the user think the `.xlsx` is a
second-class deliverable. It is the correct path to a native Google Sheet.

## The 5-step setup (also baked into the Setup Guide tab)

1. **Convert** — upload the `.xlsx` to drive.google.com → right-click → *Open with
   Google Sheets* → *File → Save as Google Sheets*. The original `.xlsx` can be
   deleted afterward.
2. **Add automation** — in the new Sheet: *Extensions → Apps Script*. Delete the
   stub `myFunction`, paste the entire `apps_script_template.gs`, click Save.
3. **Set time zone** — Apps Script → *Project Settings* (gear icon) → set to
   **Asia/Kolkata** (or the user's zone). This makes resets and timestamps fire at
   the right local time.
4. **Switch on** — pick `setupAllTriggers` from the function dropdown → Run →
   approve the one-time permission prompt. This installs all triggers.
5. **Configure** — open the Settings tab, set Digest Email / office hours /
   cut-off day. The **🛠 Checklist** menu now appears in the menu bar.

## The permission prompt is normal

On first run Google shows "Google hasn't verified this app." This is expected for
personal Apps Script you wrote yourself: *Advanced → Go to <project> (unsafe) →
Allow*. Reassure the user — it's their own script in their own account, not a
third-party app. (Don't tell them to disable any security setting; this prompt is
the intended flow.)

## Alternative: build natively via a Drive/Sheets connector

If the user has the Google Drive / Sheets connector enabled, you can create the
Sheet directly in their Drive and skip the upload. Two caveats:
- The connector creates the spreadsheet and its data/formatting, but **Apps Script
  still has to be pasted in by hand** — the Drive API doesn't deploy bound script
  code, and a non-coder shouldn't be pushed toward `clasp`/the Apps Script API.
- Building with openpyxl + the conversion path is usually faster and gives a
  verified, zero-error file before it ever reaches Drive.

Default to the `.xlsx` path unless the user explicitly wants it pushed to Drive.

## When the user wants a web-app interface, not a sheet

If the goal is a browser **app** (form-style UI, buttons, a dashboard that staff
open as a web page) rather than an interactive spreadsheet, that's an Apps Script
**HTML-service web app** — a different deliverable. Point them to the
`gas-dashboard-builder` skill for that. This skill's lane is the operational
**sheet** (the structured data layer + in-sheet automation), which is the right
foundation to build a web app on top of later.

## Quick troubleshooting
- *Dropdowns gone after upload* → you opened the `.xlsx` in Excel Online, not
  Google Sheets. Use *Open with → Google Sheets*.
- *Timestamps in the wrong column* → CONFIG column numbers don't match the sheet;
  re-sync from the builder's printed `SHEET_LAYOUT`.
- *Resets at the wrong time* → project time zone not set.
- *No digest email* → address still the placeholder, or empty; set it in Settings.
- *`#NAME?` after recalc but before upload* → a Google-only function slipped into
  a cell; move it to Apps Script or post-import (see sheets_design.md §1).
