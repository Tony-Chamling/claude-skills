# Live check — reading a site's real state from Google

Everything here is a **read**. Nothing on this page changes a Sheet, a form or a script.
Each item says: where to look, how, what you should find, and what a surprise usually means.
"Seen live" = it worked on the first site (10 Nov 2026). "Not yet tried" = reasoned, unproven:
treat the first use as a test and correct this file.

Contents: 1 Tools and sign-in · 2 The script · 3 Set up finished · 4 The two forms ·
5 Hand-only settings · 6 After the tests · 7 What surprises usually mean · 8 Report format

## 1. Tools and sign-in

Three ways in, in order of preference:

| Tool | Good for | Notes |
|---|---|---|
| Sheets / Drive connectors | Settings values, tab headers, finding forms by title, file owner and folder | Tool names change between sessions: search for them (e.g. "sheets get values", "drive search files") before saying they are missing. A Drive content snippet can lag by minutes; a values read does not. |
| In-app browser (the Browser pane) | Apps Script pages, form pages | Not signed in to Google by default and separate from Tony's Chrome. |
| Tony pastes what he sees | Anything the two above cannot reach | Ask for the text or a screenshot, never "is it OK?" |

**Sign-in.** Open `https://accounts.google.com/ServiceLogin?continue=https://script.google.com/home/my`
in the Browser pane, **show the pane** (it is often hidden and he cannot see it), and ask Tony to
type his password there. Never type credentials. Confirm by reading the page: it should become
"My Projects - Apps Script". If it still shows a password box, he signed in somewhere else.

The Browser pane is narrow. If a page's controls are off-screen, widen the page (resize to about
1280 x 900) and set it back to the default size when done.

## 2. The script (roll-out step 3)

**Find the Script id.** Open `https://script.google.com/home/my`. Each project row carries its id
and, for a script inside a Sheet, an "Open sheet" link. Run in the page:

```js
Array.from(document.querySelectorAll('a[href*="/d/"], [data-id]')).slice(0, 40).map(a => ({
  text: (a.innerText || '').trim().slice(0, 50),
  href: a.getAttribute('href'), id: a.getAttribute('data-id') }))
```

Rows come as: a project (`id` = Script id), then its "Open sheet" link (`href` holds the Sheet
id). The project is almost always named "Untitled project", so match on the **Sheet id** (from
the Sheet's URL, or the Drive connector), never on the name. Several untitled projects are
normal; the newest is not automatically the right one (on 10 Nov the newest belonged to an
unrelated backup sheet).

**Prove the paste.** Open `https://script.google.com/home/projects/<SCRIPT_ID>/edit` and run:

```js
(async () => {
  const models = window.monaco.editor.getModels();
  const text = models[0].getValue(1);              // 1 = LF line endings
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return { files: models.length, lines: text.split('\n').length, chars: text.length,
    sha256: Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('') };
})()
```

Expected: `files: 1` and `sha256` equal to the output of `python -P tools/sites.py hash`.
- Different hash → the paste is incomplete, or the sample code was not deleted first, or the
  repo's `Code.gs` changed after he copied it. Have him paste again (select all, delete, paste,
  save) and re-read. Do not go on to Set up with a script you cannot identify.
- `files: 2` or more → a leftover `Code.gs` sample plus the pasted file. Have him delete the extra.
- The editor shows the **saved** text only after Ctrl+S; an unsaved paste reads as the old text.

## 3. Set up finished (roll-out step 4)

**Runs.** `https://script.google.com/home/projects/<SCRIPT_ID>/executions`, read the page text.
Expected, newest first: `continueSetup | Time-driven | Completed`, then `setup | Menu | Completed`.
On the first site: `setup` ran 194 s and paused after the Kitting form; `continueSetup` started
about 4½ minutes after Set up was clicked (its one-minute trigger fired late) and took 109 s.
A small site file does not make this faster: the form has the same 31 steps everywhere.
- Only `setup | Completed` and no `continueSetup` yet → paused; wait a few minutes and re-read.
- `Running` → wait. `Failed` → open that row for the error text; quote it to Tony.
- More than one `continueSetup` is fine (a slow day needs more pauses).

**Triggers.** `.../projects/<SCRIPT_ID>/triggers`, read the page text. Expected when finished,
exactly these four and nothing else:

| Function | Event |
|---|---|
| `onKittingSubmit` | From form – On form submit |
| `onDailySubmit` | From form – On form submit |
| `onTrackerEdit` | From spreadsheet – On edit |
| `sendDailyReport` | time-based |

- One trigger named `continueSetup` → still building (it removes itself at the end).
- Zero triggers → Set up has not run, or it refused (no Site name; no active person in Team).
- Duplicates of a handler → report it; do not delete anything yourself.

**Settings.** Read the Settings tab's first two columns with the Sheets connector and look up
by label: `Kitting form link` and `Daily form link` must both be `https://docs.google.com/forms/…/viewform`.
`Site name`, `Site code`, `MD name` equal the site file; `MD email` blank; `Report hour` 19.
A Kitting link that reads "Still building – …" means a run is still pending.
Two new tabs must exist: `RAW Kitting Responses` and `RAW Daily Responses`.

## 4. The two forms (roll-out step 4)

**They exist.** Drive connector search, forms only, title contains the site name. Expected two
files owned by Tony, in the same folder as the Sheet: `Kitting Check (3M) – <Site name>` and
`Daily Site Progress – <Site name>` (an en dash). Note both form ids.

**What an in-charge sees.** Open `https://docs.google.com/forms/d/<FORM_ID>/viewform` and run:

```js
({ page: (document.body.innerText.match(/Page \d+ of \d+/) || [null])[0], title: document.title,
   lists: Array.from(document.querySelectorAll('[role="listbox"]')).map(lb => ({
     label: (lb.closest('[role="listitem"]')?.innerText || '').split('\n')[0],
     options: Array.from(lb.querySelectorAll('[role="option"]'))
       .map(o => (o.getAttribute('data-value') ?? '').trim()).filter(Boolean) })) })
```

| Form | Page count | Lists |
|---|---|---|
| Kitting Check (3M) | `Page 1 of 33` | Team member name = the site's in-charges, in file order · Floor / Area = Whole site + the site's floors · Step about to start = 31 steps |
| Daily Site Progress | `Page 1 of 5` | Team member name · Step worked on = 31 steps · Floor / Area |

Compare the names and floors with the **site file**, character for character.
- Empty name or floor lists on the Kitting form → the last run has not finished (they are
  filled at the very end). Re-check the runs before raising it.
- Names differ from the site file → someone edited the Team tab after upload; the forms follow
  the tab. Ask which is right, then fix the tab (forms update by themselves) and the site file.

## 5. Hand-only settings (roll-out step 5)

Read these **after** Tony sets them. Reading works from the browser; changing does not.

**Who may respond.** Open `https://docs.google.com/forms/d/<FORM_ID>/edit`, find the button named
"Open published form settings" and click it (it only opens a panel). Read the dialog:

```js
Array.from(document.querySelectorAll('[role="dialog"]')).filter(d => d.offsetParent !== null)
  .map(d => d.innerText.replace(/\s+/g, ' ').slice(0, 300))
```

Expected text includes `Accepting responses` and `Responders Anyone in VK Shah Group` (or
`Anyone with the link`, whichever the roll-out chose). Press Escape and confirm no dialog is
left open. Never press Save in that panel.

**Collect email addresses.** Open `.../edit#settings`, find the button "View responses settings"
by its accessible name and click it by reference (clicking by screen position misses), then:

```js
(() => { const lb = document.querySelector('[role="listbox"][aria-label="Select how to collect responder emails"]');
  const sel = lb && Array.from(lb.querySelectorAll('[role="option"]')).find(o => o.getAttribute('aria-selected') === 'true');
  return sel ? sel.innerText.trim() : 'not found'; })()
```

Expected `Verified`. Cross-check on the fill-in page: with collection off, the line under the
title reads `<account> Switch accounts` then `Not shared`. With Verified on it should instead say
the email will be recorded (wording not yet seen live — note what it really says).
- Still `Do not collect` after Tony says he changed it → it did not stick (this happened on the
  first site). Ask him to pick Verified, **reload the page**, and look again; a Forms setting
  saves the moment it is picked, so after a reload the box tells the truth.

**Photo proof** (not yet seen live). Three signs, strongest last: the Daily form's edit page
shows a File upload question inside the "Completion photo" section; Send test report to me no
longer says photo proof is off; a test Daily report marked **Completed** from a phone is taken to
the photo page, and its row in Daily Log has a link in the `Photo` column.

**Shared as Viewer** (not yet tried). Drive connector, the Sheet's permissions: each in-charge's
company email listed as a viewer/reader, not an editor. If the connector cannot show
permissions, ask Tony to paste the Share dialog's list.

## 6. After the tests (roll-out step 6)

Read with the Sheets connector (headers plus the first few rows):
- `Kitting Log`: one row per test check, `Engineer` = the in-charge who sent it, the right step.
- `Daily Log`: one row per test report; **`Work Date` equals the date typed in the form** (the
  form's date format is the one thing Google does not document — if it is a day off or blank,
  stop and report it).
- With Verified on: the RAW tabs gain an `Email Address` column holding the sender's account.
  It should match the name picked. A mismatch is worth telling Tony; it is not an error.
- After Send test report to me: `Report Log` has a row whose note says it was a test sent to
  him, not the MD.
- After Start fresh: Kitting Log, Daily Log, Missing Items are empty below the header; the
  hidden `Processed` tab still has its rows (that is what stops test rows coming back).

## 7. What surprises usually mean

| You see | Usually | Do |
|---|---|---|
| Sheet's Drive snippet shows old Settings | The snippet lags | Read the values directly |
| Form page says "You need permission" | The phone is on a personal account, or responders are limited to the company | Have them switch account (top right of the form), or revisit step 5.1 |
| Menu "Site Tracker" missing in the Sheet | The Sheet was not reloaded after the paste, or the file is still an .xlsx | Reload; check the file type in Drive |
| Set up alert says the site name is missing | Settings was edited after upload | Re-read Settings by label |
| Everything looks right but no report at 7 PM | Expected: MD email is blank, so nothing is sent | Site Tracker → Send test report to me shows the summary |
| File upload question cannot be added | The form is stored in a shared drive | The Sheet must live in My Drive (see the hand steps) |
| `clasp` fails with `invalid_rapt` | Its login expired (lasts about a day) | Use the browser reads above; clasp is not needed to read |

## 8. Report format

Report to Tony as a short table: the check, the result, and nothing about how it was read.
Put anything that is not as expected first. End with what he does next. Then record what you
read in the site file's `live` block (roll-out step 8) — only what was actually read.
