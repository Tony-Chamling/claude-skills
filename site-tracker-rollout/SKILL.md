---
name: site-tracker-rollout
description: Roll the VKSG Site Tracker (kitting-check and daily-progress Google Forms + Sheet + Apps Script) out to a new construction site, check a site's live set-up, or bring every live site onto the latest script. Use when Tony says new site, next site, "roll out / set up the tracker (or kitting forms) for a site", "Set up is done, check it", "which sites are behind", or "update the script on all sites". Not for changing what the tracker does (that is work in ~/vksg-site-tracker), and not for other checklists.
---

# Site Tracker roll-out

The first site took two days to go live, almost all of it rediscovery: a Set up that pauses and
resumes by itself, a login that had expired, a script id nobody could find, form settings that
only a human hand can change. This skill is that route written down, so the next site goes live
in one sitting and every claim of "done" is backed by something read from Google itself.

Each site is its **own independent tracker**: its own Sheet, its own two forms, its own copy of
the script. There is no shared sheet and no shared script. That is deliberate (it keeps one
site's trouble out of another's), and it is why the register in step 8 matters: it is the only
thing that knows which sites exist and which script version each one runs.

## Rules that must survive (read these even if you read nothing else)

1. **The app lives in `C:\Users\MIS Lakshman\vksg-site-tracker`.** Read its `HANDOFF.md` before
   doing anything; it outranks this skill wherever the two disagree, because it is updated with
   the code. This skill carries no copy of the script or the tools.
2. **No site data in this skill folder.** Names, emails, Sheet / script / form ids go in the
   repo's `sites/<slug>.json`, which is local-only. This folder is pushed to GitHub.
3. **"Done" means read back live.** Not an exit code, not "Tony said so". After Tony reports a
   step, read the result yourself (`references/live-check.md`). If you cannot read it, ask him
   to paste what he sees. Never a yes/no question: a wrong "yes" costs a day.
4. **Stop for Tony's OK before anything leaves the machine**: writing to a live Sheet, pushing
   or pasting a script, `git push`. Reading is fine.
5. **Never write to another site's Sheet, forms or script** while rolling out a new one.
6. **Do not try to click Google's form-settings screens.** Their dropdowns ignore automated
   clicks and keys, and a stray click once landed on "Copy responder link" and overwrote Tony's
   clipboard. Give him the clicks (`references/hand-steps.md`), then read the setting back.
7. **MD email stays blank.** The MD part is parked ("don't spam the MD"). Do not re-pitch it.
8. **A roll-out never changes `gas/Code.gs`.** If the script needs a change, that is a separate
   job in the repo with its own tests; afterwards use `references/update-all-sites.md`.
9. **One hash rule.** The script's fingerprint is `python -P tools/sites.py hash` (SHA-256 of
   the text as UTF-8 with CRLF turned into LF). Hash the live editor text the same way or every
   site will look out of date.
10. **Read Settings by label, never by cell address.** Rows differ between sites (the first site
    deleted its CC row).
11. **Never run a bare `build_xlsx.py` during a roll-out.** With no `--site` and no output path
    it rebuilds the first site's delivered workbook in `dist/`.
12. Windows: `python -P` (not `-I`), one command per call, absolute paths, `git -C`, commit with
    `-F <file>`.

## Which job is this?

| Tony says | Do |
|---|---|
| A new / next site needs the tracker | **Roll-out**, below |
| "Set up is done" / "check site X" / "is it working?" | `references/live-check.md` |
| "I changed the script" / "which sites are behind?" | `references/update-all-sites.md` |
| The site needs a **different checklist** or new behaviour | Stop. Out of scope: say so; it is a new bet (shape-first), not a roll-out |

## Roll-out — eight steps

All commands run from anywhere; `REPO` is `C:/Users/MIS Lakshman/vksg-site-tracker`.

### 0. Orient
Read `REPO/HANDOFF.md`. Run `python -P "REPO/tools/sites.py" list` to see the sites that already
exist and whether any is behind on the script. If one is BEHIND, tell Tony before starting:
a new site should not go live on a script the others have not caught up with.

### 1. Collect the site's details (one block of questions)
Ask together, and offer the obvious default where there is one:
- Site name (appears in both form titles and the file name) and site code
- The MD's name (for a later greeting; his email is not collected)
- Each Site In-charge: full name **exactly as it should appear in the forms**, and company email
- Floors / areas already known (optional; "Whole site" is always there, more can be added later)
- Do the in-charges sign in on their phones with `@vkshahgroup.com` accounts?
- Confirm it is the same 31-step checklist (if not, stop: see the table above)

Then: `python -P "REPO/tools/sites.py" slug "<site name>"` gives the file name. Write
`REPO/sites/<slug>.json` in the shape the existing files in `REPO/sites/` have, with every
`live` value `null`.
Run `python -P "REPO/tools/sites.py" validate "REPO/sites/<slug>.json"`. It must say OK.
Show Tony the validated details as a small table and get his yes. Names typed wrong here end up
on the forms and in every report, so this thirty-second check is worth it.

### 2. Build and check the workbook
```
python -P "REPO/build_xlsx.py" --site "REPO/sites/<slug>.json"
python -P "REPO/tools/check_xlsx.py" "REPO/dist/<Site name> Site Tracker.xlsx" --site "REPO/sites/<slug>.json"
```
The check must end `ALL PASS`. A `PermissionError` means that workbook is open in Excel: ask
Tony to close it. Settings, Team and Floors arrive filled; Tony types nothing into them.
If `build_xlsx.py` has changed since the last site went live (`git -C REPO log -3 -- build_xlsx.py`),
also run `tools/excel_verify.py <workbook> <scratch folder>` (real Excel): it must show 0 error
cells and the Roadmap echoing the first in-charge's name. If its last line says the page-break
check was NOT RUN, that is the default printer's driver not answering, not the workbook; the
checklist tab and its page breaks are identical for every site.

### 3. Tony uploads and pastes — then prove the paste
Give Tony part 1 of `references/hand-steps.md` (upload **into My Drive**, convert, paste, save).
Then, per `references/live-check.md`: find the Script id, confirm the script belongs to this
site's Sheet, and confirm the live text's hash equals `sites.py hash`. A paste that lost its
first or last line still saves and still shows a menu; only the hash catches it.

### 4. Tony runs Set up — then prove it finished
Give Tony part 2 of the hand steps. Tell him what to expect so the pause does not worry him:
the first run builds the 31-step form for about three minutes and stops; a second run starts by
itself a few minutes later and finishes the rest. **Do not ask him to run Set up again while
that is pending.** Then read back, per `live-check.md`: both runs Completed, exactly four
triggers, both forms with the right titles, page counts and lists, both links in Settings.

### 5. Hand-only settings — then read each one back
Part 3 of the hand steps, in this order:
1. Who may respond: keep "Anyone in VK Shah Group" if the in-charges use company logins
   (tighter); otherwise "Anyone with the link".
2. Collect email addresses → **Verified** on both forms, so each response carries the account
   that really sent it (the name dropdown is only self-declared).
3. Photo proof: the File upload question in the Daily form's "Completion photo" section, then
   Site Tracker → Update forms. No script can create that question.
4. Share the Sheet with the in-charges as **Viewer**. They only use the forms; that separation
   is the first control line.

### 6. Tests from the in-charges' own phones
Part 4 of the hand steps: one Kitting check and one Daily report from **each in-charge's own
phone and account** (a test from Tony's account cannot prove they are allowed in), then
Site Tracker → Send test report to me, then Start fresh (type DELETE). Read the logs back before
and after Start fresh.

### 7. Hand over the two things that stay manual
Tell Tony plainly, because the workbook cannot do them for him:
- Pick the **Site In-charge for each step** in the Site Checklist tab as work is assigned. The
  evening summary only chases the in-charge of a step that is In Progress, and a running step
  with nobody picked shows AMBER.
- Type planned dates in Roadmap when they are known.

### 8. Record it
Fill the `live` block of `REPO/sites/<slug>.json` with what you read (not what you expect): ids,
Set up date, the live hash, who may respond, verified email, photo proof, shared as Viewer,
phone tests, Start fresh. Leave `null` for anything not read. Add the site to `HANDOFF.md`.
Tell Tony what goes into git (staff emails and Sheet ids, in a local-only repo), then commit
locally. Close with two short lists: **proven live** and **not yet proven**.

## Talking to Tony during a roll-out

He directs; he does not code. At each stop give him: what to do in numbered clicks, what he
should see when it worked, and one thing to send back. Keep your own checking out of his way:
"I'll check it from here" is enough. When a check fails, lead with what is wrong and what
happens next, not with how you found it.

## Known false alarms (details in `references/live-check.md`)

- A `continueSetup` trigger and nothing else: Set up is paused, not broken. Wait.
- The Kitting form's name and floor lists are empty, or the Kitting link reads
  "Still building – …": the last run has not finished. They fill at the very end.
- The script project is called "Untitled project": normal. Identify it by its "Open sheet" link.
- The browser pane shows Google's sign-in page: it is separate from Tony's Chrome. He signs in
  there himself; the pane may be hidden, so show it first.
- `clasp` says `invalid_rapt`: its login lasts about a day. Reading needs no clasp at all.

## After every real roll-out

This skill was written after one site. Each new site is the live test of it: when a step here
turns out wrong, late or missing, fix this file or its reference the same day, and say so in the
repo's `HANDOFF.md`.

## Reference files

- `references/live-check.md` — every live read: where to look, how, the expected values, and
  what each surprising result usually means. Read at steps 3–6 and for "check site X".
- `references/hand-steps.md` — Tony's click paths, in words to give him, with what he should see.
- `references/update-all-sites.md` — after a script change: who is behind, how to update each
  site safely, how to prove and record it.
