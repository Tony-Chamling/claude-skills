# Librarian — HANDOFF ARCHIVE

**Do not read this file whole.** It is evidence, not instructions. Grep it by
heading from the index at the foot of `HANDOFF.md`:

```
grep -n "<heading>" HANDOFF-ARCHIVE.md
```

Everything here was moved out of `HANDOFF.md` on 2026-08-16 because the pick-up
file had reached 638 lines. The reasoning is in that file's rotation note: every
correction grows the handoff, and length is what let four stale claims survive in
it unnoticed. The findings below are still true; they are simply not needed to
pick the tool up.

---

## What the index found about the library itself

- **3 stale handoffs, all `NOT-A-REPO-no-undo`** — `daily-accounting-checklist`,
  `dept-overview`, `feel-store\mockup-gen` hold a `HANDOFF.md` in folders that
  are not under git. No backup, no undo, edits permanent.
- **0 collisions.** Both that ever existed were plugin-internal and vanished
  when third-party skills stopped being indexed. None of Tony's own 31 skills
  collide with each other.
- **4 orphans** (was 80 — see "The orphan detector was 96% noise" below):
  `mattpocock-skills-evaluated -> MISSION.md` (external repo),
  `office-organiser-skill -> organiser-HANDOFF.md` (**Tony's, actionable**),
  `vksg-hr-suite -> 2026-07-22-attendance-qr-punch-design.md` (**Tony's,
  actionable**), `market-news/HANDOFF -> market-news-YYYYMMDD.md` (a filename
  template, not a file). All four independently verified absent on disk.
- **5 TODOLINKs** — forward wikilinks to memories not yet written:
  `token-saver-state` (x2), `token-saver-skill` (x2), `market-news-daily-report`.
  Two memories each want `token-saver-state`; worth writing.

## The orphan detector was 96% noise

80 flagged, 3 actionable. Three independent bugs, all now fixed and regression-
tested in `tests\test_derive.ps1`:

1. **Repo cards store a DIRECTORY in `Path`; every other kind stores a FILE.**
   A blanket `Split-Path -Parent` probed one level above the repo, so all 25
   repo links were flagged — links `Cards.ps1:194` only records *after*
   `Test-Path` has already proved they exist. The index asserted a file existed
   and then reported it missing.
2. **Links are relative to the SUBJECT, not the source file.** A memory about a
   skill writes `reference/foo.md`, meaning the skill's directory. 34 such
   targets existed on disk and were flagged anyway. Fixed with
   `Get-LibraryFilenames` — a memoized library-wide basename set. Note none of
   `build_index.ps1`'s six walks can supply this: they are all `-Filter`'d to
   `SKILL.md` / memory / vault and never see a skill's `reference\*.md`.
3. **Prose was reaching the links field.** `Get-BodyLinks`' `[[...]]` branch had
   **no filter at all**, so vault notes explaining wikilink syntax contributed
   `links`, `wikilinks` and `Note Name`. Worse, `[\w\-\.]+` matched across dots
   and walked backward through prose — one memory produced a 140-character
   "link" of raw body text. Fixed with `Test-LinkCandidate` plus a `{0,6}`
   bound on the path-segment repeat.

**Forward wikilinks are now `##TODOLINK`, not `##ORPHAN`.** A `[[slug]]` naming
no record is a memory not yet written — the memory spec calls that intentional.
Counting it as breakage is a category error.

**`$OrphanSkipKinds` = `plugskill`, `vault`.** Third-party plugin internals are
not Tony's to fix (superpowers' `N-brief.md` is a template placeholder, muapi's
`ICP.md` ships absent), and Obsidian note-to-note links were descoped
2026-08-15 at his request. Together those were 20 of the 25 survivors. Delete a
kind from that list in `lib\Derive.ps1` to switch it back on.
- **19 skills that cannot auto-trigger** (was recorded as 8; see below). They
  are listed name-only in sessions and must be invoked by name. The list is
  **observed, not derived** and now lives in `data\nodesc.txt` with an
  `observed:` date, not hardcoded in `lib\Derive.ps1`.

## The seed rots faster than expected

`$NoDescSeed` was recorded as 8 skills on 2026-08-15 and measured at **19 the
same day**, with no skill added or removed. The cap is decided **per session**
and is shared with every inline plugin skill that loads (searchfit-seo, twilio,
brightdata, figma, operations, data, slack…). As plugin skills load, Tony's own
get pushed to name-only. It is not a daily drift — it moves session to session.

Three consequences, all now handled:

1. **The list is data, not code** — `data\nodesc.txt`, with `observed:`,
   `total:`, `described:`, `name-only:`. `lib\Derive.ps1` only loads it, and
   falls back to the original 8 if the file is missing so a garbled data file
   can never break the `SessionStart` hook.
2. **`##SEEDAGE<TAB><days><TAB><date>` is emitted** so the librarian can hedge
   ("observed N days ago, and the cap moves") instead of asserting. It names no
   skill, so `route.ps1`'s `Contains($r.Name)` filter can never match it — zero
   cost on the per-prompt hot path. `route.ps1` was deliberately **not** edited.
3. **The test no longer hardcodes the count.** `acceptance.ps1` counts the
   entries in `nodesc.txt` and asserts the emitted total matches. The old
   `Assert-Equal ... 8` passed happily while the fact underneath it was wrong —
   a green test asserting a stale number is worse than no test.

**Do not "fix" this by editing skill frontmatter.** All 31 personal skills
already carry a `description:`; verified 2026-08-15 by parsing every `SKILL.md`.
The cap drops them at listing time. Frontmatter is not the lever — invocation
by name is.

**Open:** `wait-what` is a personal skill on disk but appeared in **neither**
the described nor the name-only listing. Not yet explained.

## Corrections made to Tony's own documents

- `~\.claude\CLAUDE.md` said `market-news` "has **NO remote at all**:
  local-only, unbacked". It does have one:
  `https://github.com/Tony-Chamling/market-news.git`. **Corrected 2026-08-15.**
- Memory `skill-description-slots` said ~10 personal skills get a description
  per session. **CORRECTED 2026-08-16** — it now carries the table (29/21/8 on
  08-15, 32/13/19 on 08-16), names the 11 that newly went dark, and states the
  cause: cloud plugins compete for the same budget, so the number is
  session-dependent, not fixed. The MEMORY.md index line was corrected too.

## Two spec numbers were revised from measurement

Both were estimates made before any code existed; the reasoning is written into
the spec rather than silently adjusted.

- **Index size 60 KB → 95 KB.** The 60 assumed 180 chars/card; real cards
  average ~350. Actual 63.7 KB after third-party skills were dropped.
- **Record floor 250 → 220 → 180.** The 250 counted the raw corpus; 32 records
  were correctly excluded as junk. The 220 then went stale the moment plugins
  stopped being indexed and **failed a green test**. It is now 180 and framed as
  a floor — it guards against the indexer walking nothing, not an exact count.
  Three separate times today a hardcoded number in a test went stale while
  passing. Assert the shape, not the figure.
