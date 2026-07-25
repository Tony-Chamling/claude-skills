---
name: office-organiser
description: Organise, de-duplicate and standardise a messy folder tree — on Google Drive or a local Windows drive — without losing anything. Use whenever the user wants to sort files into folders, tidy a Drive or Downloads folder, find duplicate files, standardise inconsistent folder or file names, split a dumping-ground folder by year / company / document type, or audit what is actually inside a shared Drive folder. Trigger on "organise my files", "clean this up", "sort these by year", "find the duplicates", "this folder is a mess", "what's in this Drive link", and on any pasted drive.google.com folder URL where the intent is tidying rather than reading one file. Also use when a previous organise attempt went wrong and needs auditing or undoing. Always runs read-only first, proposes a plan a human approves, and never deletes. Do NOT use for pulling invoice data into a spreadsheet (use invoice-pdf-to-sheet) or for building an app (use app-forge).
---

# Office Organiser

Turning a messy folder into an organised one is not a sorting problem. It is a
**discovery problem wearing a sorting problem's clothes.** The reason automated
tidying goes wrong is almost never a bug in the moving code — it is that the script
assumed a structure that wasn't there, or destroyed one that was.

So this skill front-loads discovery and makes execution boring.

## The pipeline

Six phases, in order. Each produces an artefact the next one consumes. **Never skip
ahead to moving files** — not because moving is hard, but because a move you can't
justify from an inventory is a guess, and guesses on someone's document archive are
expensive.

```
1. INVENTORY   read-only scan → every file, path, size, hash, owner
2. UNDERSTAND  what structure ALREADY exists? whose files are these?
3. PROPOSE     a plan: one row per proposed move, each with a reason
4. APPROVE     human marks rows YES/NO. Nothing has moved yet.
5. APPLY       execute approved rows only, writing an undo log as you go
6. LEARN       fold corrections into reference/playbook.json
```

Phases 1–3 touch nothing. That property is the whole product. Say so out loud when
you present the plan — it is what lets someone approve it without fear.

## Before anything: read the playbook

```bash
python scripts/playbook.py show
```

This prints what past runs taught us about this owner's files. Apply every lesson that
matches. If the current request contradicts a lesson with confidence ≥ 0.8, surface it
in one line and follow the user's answer — never silently obey the old lesson, never
silently drop it. Details of the schema and the decay rules: `reference/playbook.md`.

## Phase 1 — Inventory

Pick the engine by where the files live:

| Files live on | Engine | Notes |
|---|---|---|
| Google Drive | `engines/drive-inventory.gs` | Set `ROOT_FOLDER_ID`, needs the Drive API advanced service for MD5 |
| Local Windows | `engines/local-organise.ps1 -Mode Inventory` | Runs offline, no install |

Both write a report the user can actually read — a Sheet on Drive, a CSV locally —
with one row per file: full path, size, created, modified, owner, content hash.

Never inventory by reading files into the conversation. A 4,000-file archive is a
report, not context. Read the *summary* of the report; open individual rows only when
you need to resolve a specific question.

## Phase 2 — Understand before you impose

Read the report's summary tabs, then answer these four questions **explicitly, in your
message to the user**, before proposing anything:

**1. What structure already exists?**
Look at the folder names at each depth. If depth 1 is already `FY 2019-20, FY 2020-21,
…` then "sort by year" is already done and the real request is something else. Imposing
a new taxonomy over a working one is the single most destructive thing this skill can
do. Detect, then ask — don't assume the mess is where the user pointed.

**2. Who owns these files?**
On Drive, the `Owner` column. If the files belong to someone else, you likely cannot
move them at all (Drive blocks it), and copying them silently transfers *ownership of
a private duplicate* to whoever runs the script. For a company archive that is a
governance incident, not a convenience. Flag it and stop.

**3. Are the file dates trustworthy?**
Check whether `created` dates cluster on one or two days. That signature means a bulk
upload or a drive migration, and it means **every date on every file is the date of
the upload, not the date of the document.** Sorting by date then collapses years of
history into one folder. When dates are untrustworthy, derive the year from the folder
the file already sits in, or from a date in the filename — and say which you used.

**4. Where is the mess actually?**
Usually it is not "everything is unsorted". It is four or five specific pathologies:
loose files above the level where files belong, an archive sitting next to its own
extracted copy, the same entity spelled three ways across years, junk files, and
genuine duplicates. Name the ones you found. A precise small plan beats a sweeping one.

## Phase 3 — Propose a plan

The plan is a table, one row per proposed action, written into the report itself
(a `Plan` tab on Drive, `plan.csv` locally):

| Action | File ID | Name | Current path | Proposed path | Reason | Approve |
|---|---|---|---|---|---|---|

`Action` is one of `MOVE`, `RENAME`, `REVIEW` (move to a quarantine folder for human
eyes), or `LEAVE`. `Approve` starts blank.

Three rules make plans trustworthy:

- **Every row carries a reason in plain words** — "zip duplicates the extracted folder
  beside it", not "dedupe rule 3". The reason is what the human is actually approving.
- **Uncertain rows default to `REVIEW`, never `MOVE`.** Quarantine is reversible;
  a confident wrong move is what people remember.
- **Never propose delete.** Not as an option, not behind a flag. `REVIEW` is the
  strongest action this skill takes. Deletion is the user's own decision, made in
  their own file manager, after they have looked.

For what belongs where and how to name things: `reference/taxonomies.md`.
For duplicate detection done properly: `reference/dedupe.md`.
For the list of things that must never be auto-moved: `reference/safety.md` — read
this one every run; it is short and it is the accumulated scar tissue.

## Phase 4 — Approve

Hand the plan to the user and ask them to put `YES` in the Approve column on rows they
want. Tell them the count: "142 proposed moves, 8 flagged for review, nothing deleted."

Do not proceed on silence or on a vague "looks good" when the plan is large. For a plan
under ~20 rows, an explicit "go ahead" is enough. Above that, ask for the marked-up
file back — a human who has actually read 200 proposed moves will have found something
you missed, and that finding is worth more than the time it costs.

## Phase 5 — Apply

Run the apply engine. It processes **only** rows marked `YES`, and as it goes it writes
an undo log — file ID, where it came from, where it went, timestamp.

The undo log is not a nicety. It is the reason the user can say yes. Both engines ship
with an `undoLastRun` that reads the log backwards and puts everything back.

Report honestly: how many moved, how many failed and why. Permission failures on files
owned by other people are normal and expected — list them, don't hide them in a log.

## Phase 6 — Learn

After the run, record what was genuinely learned:

```bash
python scripts/playbook.py learn --category pitfall --lesson "..." --evidence "..."
```

Worth recording: a correction the user made to your plan (that's a `rule`), a
pathology you hadn't seen before (`domain`), a technique that worked well (`strategy`),
something that broke (`pitfall`). Not worth recording: that you organised a folder
today. The playbook is a set of transferable lessons, not a diary.

A lesson is a hypothesis with a track record. If you applied one today and reality
disagreed, mark it contradicted — the real outcome always beats the stored memory:

```bash
python scripts/playbook.py contradict <lesson-id> --evidence "what actually happened"
```

## Making it faster

The expensive part is hashing, and the trick — taken from `fclones`, the fastest
open-source duplicate finder — is to **never hash a file you don't have to.** Group by
size first; a size that appears once cannot be a duplicate. Only groups of two or more
proceed to hashing. On a typical document archive this skips 80–95% of files.

On Google Drive you get this almost free: `Drive.Files.list` returns `size` *and*
`md5Checksum` in the same call that lists the folder, so one API call per folder gives
you everything. Never loop `DriveApp.getFileById(...).getSize()` per file — that is one
network round trip each and it is what makes naive scripts hit the 6-minute limit.

Both engines checkpoint and resume: Apps Script saves its place at 5 minutes and
re-triggers itself; PowerShell writes progress to the CSV as it goes. Long jobs finish
unattended rather than dying at 99%.

## Reference files

| File | Read it when |
|---|---|
| `reference/safety.md` | Every run. Short, and it is the hard-won part. |
| `reference/dedupe.md` | Proposing anything duplicate-related |
| `reference/taxonomies.md` | Deciding folder structure or naming |
| `reference/playbook.md` | Working with the learning file |
| `reference/playbook.json` | The lessons themselves (via `playbook.py`) |
