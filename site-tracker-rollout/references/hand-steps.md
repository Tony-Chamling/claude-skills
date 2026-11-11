# Hand steps — what Tony does, in words to give him

Give Tony one part at a time, as numbered clicks, with what he should see when it worked and
the one thing to send back. He works in his own Chrome; you check from your side afterwards
(`live-check.md`). Adapt the wording, keep the order.

Menu names below are the script's own (the "Site Tracker" menu in the Sheet). If a label has
changed, `gas/Code.gs` (`onOpen`) is the truth.

## Part 1 — Upload, convert, paste (roll-out step 3)

1. Open Google Drive and go to **My Drive** (not a shared drive).
   *Why it matters:* Set up puts the two forms next to the Sheet, and Google does not allow a
   File upload question on a form kept in a shared drive. Photo proof would be impossible.
2. **New → File upload** → choose `dist\<Site name> Site Tracker.xlsx` from the tracker folder.
3. Open the uploaded file, then **File → Save as Google Sheets**. A second file appears: that
   Google Sheet is the tracker from now on. Rename it if he wishes; the name does not matter to
   the script.
4. In the Google Sheet: **Extensions → Apps Script**. A code window opens with a few sample lines.
5. Click in the code, **Ctrl+A**, **Delete**. Open `gas\Code.gs` from the tracker folder in
   Notepad, **Ctrl+A**, **Ctrl+C**, go back to the code window, **Ctrl+V**, then **Ctrl+S**.
6. Send back: the Sheet's link (from the address bar).

Should see: the code window showing a long file that starts with `/**`, and no red error bar
after saving.

## Part 2 — Set up (roll-out step 4)

1. Go back to the Sheet's tab and **reload** it. After a few seconds a **Site Tracker** menu
   appears next to Help.
2. **Site Tracker → Set up forms & schedule.**
3. The first time, Google asks for permission: **Continue** → pick the company account →
   "Google hasn't verified this app" → **Advanced** → **Go to … (unsafe)** → **Allow**.
   It is his own script; the warning appears for every private script.
4. If nothing seems to happen after allowing, click **Set up forms & schedule** once more.
5. Wait. After about three minutes a box says it is **still building and carries on by itself**.
   Click OK and leave the Sheet alone. Do not run Set up again. The rest finishes within about
   ten minutes; the two form links then appear in the Settings tab.
6. Send back: "Set up clicked" as soon as step 5's box appears (no need to wait).

Should see, at the end: two links in Settings (`Kitting form link`, `Daily form link`) and two
new tabs named `RAW Kitting Responses` and `RAW Daily Responses`.

## Part 3 — Four settings only a person can change (roll-out step 5)

Do each on **both** forms where it says so. Open a form for editing from Drive, or open its
link from Settings and click the pencil.

**3.1 Who may respond** (both forms)
1. Top right: the **Published** button → **Published options** panel.
2. Under **Responders**, click **Manage**.
3. Choose **Anyone in VK Shah Group** when the in-charges use company logins, otherwise
   **Anyone with the link** → **Done** → **Save**.

**3.2 Record who really sent each response** (both forms)
1. **Settings** tab (next to Questions and Responses) → open **Responses**.
2. **Collect email addresses** → choose **Verified**.
3. Leave "Send responders a copy of their response" **Off**.
4. **Reload the page** and look again: the box must still say Verified. (On the first site it
   did not stick the first time.)

**3.3 Photo proof** (Daily form only)
1. In the Daily form's Questions, scroll to the section **Completion photo**.
2. Click inside that section, then **+** (Add question) and set its type to **File upload**.
   Google asks to let people upload to Drive → **Continue**.
3. Title: `Photo of the finished work`. Allow only **Image**, up to **5** files, switch on
   **Required**.
4. Back in the Sheet: **Site Tracker → Update forms (team, floors, photo question)**.
5. Later, when the MD part is switched on: share the Drive folder named after the form with the
   MD as Viewer, so photo links open for him.

**3.4 Share the Sheet as Viewer**
1. In the Sheet: **Share** → add each in-charge's company email → change **Editor** to
   **Viewer** → Share.

Send back: "done" after each, plus anything that looked different from these words.

## Part 4 — Tests, then a clean start (roll-out step 6)

1. Copy the two links from Settings and send them to the in-charges.
2. **Each in-charge, on their own phone, signed in with the company account**, submits:
   - one **Kitting check**: pick a step → the form should jump to that step's list → mark the
     items → Submit;
   - one **Daily report** for that step. To test photo proof, set Task status to **Completed**:
     the form should ask for the photo.
   If a phone says "You need permission", it is on a personal account: tap the account at the
   top right of the form and switch.
3. In the Sheet: **Site Tracker → Send test report to me.** An email with the summary arrives
   in Tony's inbox only.
4. When the tests look right: **Site Tracker → Start fresh (clear test data)** → type `DELETE`.
5. Send back: "tests done" (after step 3) and "start fresh done" (after step 4).

## What stays manual every day (roll-out step 7)

- **Site Checklist** tab: under each step, pick the **Site In-charge** from the dropdown when the
  step is assigned. Whoever is free is not chased; a step that is In Progress with nobody picked
  shows AMBER in the summary.
- **Roadmap** tab: type planned start and finish dates (yellow cells) like `5 Nov 2026`.
- **Team** or **Floors** changed? Edit the tab; both forms update by themselves.
