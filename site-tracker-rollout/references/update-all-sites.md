# Updating every live site after a script change

Each site's Sheet carries its own copy of `gas/Code.gs`. A fix made in the repo reaches a site
only when someone puts it there. This page is how to do that without leaving one site behind
or breaking a working one.

`REPO` = `C:/Users/MIS Lakshman/vksg-site-tracker`.

## Before touching any site

1. The change is finished in the repo: tests green, committed, `HANDOFF.md` updated. Do not
   update live sites from uncommitted work; "which version is live?" must have an answer.
2. Read the commit's notes for what the change needs on a live site. Three cases:
   - **Script only** (logic, wording of the summary): paste and nothing else.
   - **Forms change** (a question, a title, a list): after pasting, Tony runs
     Site Tracker → Update forms, or Set up again if the notes say so. Renaming a live question
     breaks filing for that question; `HANDOFF.md` "Rules that are easy to break" says which
     titles are load-bearing.
   - **Tabs / columns / settings change**: nothing to do by hand; the script upgrades an older
     Sheet by itself on Set up, the first submission or the evening run.
3. If the change makes the script use a Google service it did not use before, each site will
   ask for permission again, and **timed runs fail silently until someone grants it**. After
   pasting, have Tony run any Site Tracker menu item once on that site and allow the prompt.
4. `python -P "REPO/tools/sites.py" list` → the sites marked `script: BEHIND` are the work list.
   `not known yet` means a site whose live hash was never read: read it first (`live-check.md`
   section 2), record it, and list again.

## One site first

Update a single site, prove it, watch one real submission go through, and only then do the
others. A mistake caught on one site is an inconvenience; on all of them it is a bad day.
Prefer the site Tony can watch most easily.

## Per site

The proven way is a paste by Tony (it is how every site got its script):

1. Give him the link `https://script.google.com/home/projects/<script_id>/edit` (the id is in
   that site's file) and the clicks: click in the code, Ctrl+A, Delete, paste all of
   `REPO\gas\Code.gs` from Notepad, Ctrl+S.
2. Read the live hash (`live-check.md` section 2). It must equal `sites.py hash`. A different
   hash means the paste is incomplete: do it again before anything else.
3. Reload the Sheet. If the change needs it (step 2 above): Update forms / Set up / one menu
   click for permission.
4. Read the Triggers page: still exactly the four handlers. A paste does not remove triggers,
   so anything else here means something was run that should not have been.
5. Write the new hash into the site file's `live.code_sha256`. Run `sites.py list` again: that
   site must now say `up to date`.

**clasp instead of a paste** is possible but **not yet proven for this tracker**. It needs a
fresh `clasp login` approved by Tony (logins last about a day), and pushing replaces every file
in the project. If Tony asks for it: read the memory note `clasp-3-gotchas` first, work in a
scratch folder with its own `.clasp.json` (never the repo's `gas/` folder), pull first so the
project's manifest is kept, replace only the script file, push with Tony's OK, then prove the
result by the same hash read. Record here what happened the first time it is tried.

## Afterwards

- Commit the updated site files locally (they hold staff emails and Sheet ids; the repo is
  local-only, which is why they live there and not in this skill).
- Tell Tony, per site: updated and proven / still behind and why.
- A site that cannot be updated today (nobody to paste, a run in progress) stays `BEHIND` in
  the list. That is the point of the list; do not record a hash you did not read.
