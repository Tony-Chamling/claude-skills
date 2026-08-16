# Librarian — HANDOFF

**Assume no memory file and no prior chat. Everything needed is here.**

Last updated 2026-08-16. Built in one session, all 10 planned tasks complete; the
NODESC seed was externalised in a follow-up session after it went stale within a
day — see "The seed rots faster than expected" below.

> ## 🔒 HARD RULE — all work happens in `_sandbox\` (Tony, 2026-08-16)
>
> *"From now everything we do with office boy will be inside sandbox."*
>
> **Never edit `~\.claude\settings.json`. Never re-wire a live hook to test
> something.** Run every script with `-IndexDir` pointed at
> `tools\librarian\_sandbox` — all three already accept it, so it costs nothing.
> The live `~\.claude\index` is READ-ONLY to experiments: its `router_log.tsv` is
> the evidence any change gets judged against, and a test that writes there has
> destroyed its own baseline. This already happened once (`acceptance.ps1`).
> Promotion to live is a separate step Tony authorises explicitly.
>
> Full rule, the exact commands, and the **promotion gate** — the seven numbered
> parameters that must be proven before anything goes back to production, starting
> with proving the oracle itself: `_sandbox\README.md`.
>
> **The router is currently OFF** — it did not pass UAT. See "Router DISABLED
> 2026-08-16" at the foot of this file.

---

## What it is

A read-only subagent that answers questions about Tony's own library — skills,
memories, HANDOFF files, CLAUDE.md files, Knowledge-Vault notes and git repos.
"Where does X live", "do I already have this", "will this conflict", "is this
HANDOFF stale", "which skills can't auto-trigger".

**Why it exists:** the library is 1,322 KB across seven locations ≈ 331,000
tokens ≈ **1.65× a full context window**. It cannot be read in a session at any
price. The librarian compresses it to an 80 KB catalogue and reads that instead,
**inside its own isolated context** — so the main session pays ~50 tokens per
turn when idle and only the answer when used.

## Where things are

| What | Path | In git? |
|---|---|---|
| Code | `~\.claude\skills\tools\librarian\` | **yes** (`claude-skills` repo) |
| NODESC observation | `tools\librarian\data\nodesc.txt` | **yes** — hand-maintained, dated |
| Generated index | `~\.claude\index\library.tsv` | no — regenerable |
| Build log | `~\.claude\index\build.log` | no |
| Router log | `~\.claude\index\router_log.tsv` | no — append-only, rotates at 2 MB |
| Learned threshold | `~\.claude\index\router_threshold.txt` | no — absent = built-in 5 |
| Agent definition | `~\.claude\agents\librarian.md` | no — **copy kept** at `tools\librarian\agent-librarian.md` |
| Hooks | `~\.claude\settings.json` | no — backup at `settings.json.bak-before-librarian` |
| Spec | `~\.claude\skills\docs\specs\2026-08-15-librarian-agent-design.md` | yes |
| Plan | `~\.claude\skills\docs\plans\2026-08-15-librarian-agent.md` | yes |
| Acceptance record | `tools\librarian\ACCEPTANCE.md` | yes |

`tools\` deliberately contains **no `SKILL.md`**, so Claude Code does not
register it as a skill and it costs zero description slots.

## How to run it

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\build_index.ps1"
```

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\run_all.ps1"
```

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\tests\acceptance.ps1"
```

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\score.ps1"
```

Ask the agent in any session: `@"librarian (agent)" do I already have X?`

**No Pester.** The installed Pester is 3.4.0, whose `Should Be` syntax is
incompatible with every modern example, and Pester 5 needs PSGallery + admin.
Tests are plain PowerShell with a 12-line assert helper in `tests\assert.ps1`.
PowerShell 5.1 only — `pwsh` is not installed on this machine.

## Current state

**Working, measured 2026-08-16:**

| | |
|---|---|
| Agent model | **`sonnet`, `effort: medium`** (was `haiku`/`low` until 2026-08-16) |
| Records | 201 — Tony's own work only (drifts as he writes; 199 on 2026-08-15) |
| Index size | 69 KB |
| Cold build | ~7.4s |
| Warm build | **1363ms** (2026-08-16 SessionStart) |
| Router emission | ≤600 chars, hard cap |
| Router | **DISABLED 2026-08-16** — see the section at the foot of this file |
| Router precision | **4%** measured by `score.ps1` over 39 real turns. The old "9/10 hand-scored" claim was wrong: hand-scoring asked *"is this record plausibly related?"*, the oracle asks *"did Tony open it?"* |
| Tests | 11 files, 163 assertions, all green |
| Acceptance | 15/15 |
| Schema version | **10** |
| Derived facts | 32 |

Live facts 2026-08-16: STALE **3** · COLLIDE 0 · ORPHAN 4 · NODESC 19 · SEEDAGE 1 · TODOLINK 5.
Written up at https://claude.ai/code/artifact/cefd589b-5ad6-4fda-86bf-1d4595507c2f

Composition: 73 memory · 62 vault · 31 skill · 15 repo · 9 handoff · 8 claudemd.

### What a spawn actually costs — measured 2026-08-16, do not re-tune blind

One invocation = **22,829 tokens**. Breakdown from the subagent transcript:

| slice | tokens | share |
|---|---|---|
| fixed startup context | 15,945 | 68% |
| grep results | 6,214 | 26% |
| output (what `effort` controls) | 1,288 | 5.5% |

**~16k is the floor for ANY subagent spawn**, paid before the agent reads a
byte. Consequences:

1. **`effort` is a ~5% lever.** Tuning it up or down does not move the bill.
   That experiment is done — don't repeat it.
2. **Trimming the prompt is a ~2% lever.** `agent-librarian.md` went 6,929 →
   5,395 b on 2026-08-16 (~370 tok/spawn). Everything cut was haiku-era
   persuasion; the `##` definitions, `kind` table and scope rule are
   load-bearing and stayed.
3. **The only real lever is not spawning it.** `route.ps1` is PowerShell and
   costs ~0 tokens — it answered "which skills can't auto-trigger" for free in
   the same session the agent was paid 22.8k to answer it. **Spawn the agent
   only for questions the router cannot answer.**

This sharpens gotcha 6. **Revised 2026-08-16** — the original line here read *"the
router's cheapness is not a nice property, it is the whole economic case for the
project."* Half of that survived measurement:

- **Cheap: confirmed.** ~65 tok/prompt, ~2,500 across the entire 39-turn trial,
  against 29.5k for one agent spawn. The comparison above still holds.
- **"Whole economic case": wrong.** Cheapness is necessary, not sufficient. At 4%
  precision the router was buying noise at a good price, and its real cost was
  never tokens — it was pointing at the wrong shelf. Cost and value are separate
  arguments; the original sentence collapsed them.

**One hook is live in `settings.json`** (was two until 2026-08-16):
- `SessionStart` → `build_index.ps1` (rebuilds incrementally, ~0.9s)
- ~~`UserPromptSubmit` → `route.ps1`~~ — **REMOVED**, failed UAT. It injected ≤600
  chars of pointers and appended a line to `router_log.tsv` either way. See "Router
  DISABLED 2026-08-16" at the foot of this file for the exact JSON to restore it.

The token-saver `SessionStart` hook was preserved alongside, not replaced.

## Phase 2 — NOT built, deliberately

The agent is read-only: `tools: Read, Glob, Grep` plus an explicit
`disallowedTools: Write, Edit, NotebookEdit, Bash, Agent`.

HANDOFF-write unlocks **only** by passing the test in spec §8: the librarian
proposes a replacement for `market-tracker\HANDOFF.md` **to a scratch file**,
Tony reads the diff, and it passes only if it (a) corrects something genuinely
wrong and (b) **deletes nothing still true**. Criterion (b) is the one that
matters. On failure it stays read-only — no partial unlock.

## Gotchas that cost real time — do not rediscover these

1. **`tools:` alone did not hold.** With only `tools: Read, Glob, Grep` the
   agent was still offered to the session as `Tools: Read, Glob, Grep, Write,
   Edit`. `disallowedTools` is the documented deny-list and is applied first.
   **If you edit the agent frontmatter, keep `disallowedTools`.**
2. **Changing the tokenizer needs a full rebuild, and reuse won't notice** —
   reuse is keyed on source mtime, and no source file changes when the tokenizer
   does. `build_index.ps1` carries `$SchemaVersion`; **bump it** on any card
   format or tokenizer change and the next build discards the old index.
   Currently **10**. Walked into again on 2026-08-15 despite being written down
   here — see gotcha 15. Reading this list is not the same as obeying it; when a
   fix to `Cards.ps1` or `Sanitize.ps1` produces no visible change, the schema
   is the first thing to check, not the last.
3. **~~Plugin caches keep every version side by side.~~ MOOT since schema 5** —
   plugins are no longer indexed. Kept because it is the trap to re-solve if
   they ever are: superpowers 6.1.1, 6.2.0 and 6.3.0 were all on disk with only
   6.3.0 active, and indexing all three added 36 junk records and manufactured
   **46 of 50 false collisions** — a skill "conflicting" with its own older
   copy. The dedup logic is in git history, removed from `build_index.ps1`.
4. **`skills\_backups\` is excluded.** A dated backup there declared
   `name: token-saver` in its frontmatter and produced a phantom duplicate skill
   plus 4 false orphans.
5. **`OpenMontage` is hard-excluded** — 10,828 files / 489 MB, someone else's
   clone (`calesthio/OpenMontage`), never to be pushed to.
6. **Never widen the 600-char router cap.** When live it fired on *every* prompt;
   injecting the 80 KB catalogue there would cost more than the problem it solves.
   **The advice to "tune the score threshold instead" is dead** — measured
   2026-08-16, thresholds 3 through 8 all return ~4% precision and 9 returns 0%,
   because a single query word scores 7–8 and false fires sit in the same band as
   true ones. The lever is distinct-token coverage, not magnitude. (Router is
   currently OFF — see the foot of this file.)
7. **PS 5.1 traps hit during the build:** `R` is a built-in alias for
   `Invoke-History` (don't name a helper `R`); `[datetime]::TryParse` can't
   resolve its overload against an untyped `$null` `[ref]`;
   `@($missingProperty)` is `@($null)` with Count **1**, not 0; `Set-Content
   -Encoding utf8` writes a BOM (use `UTF8Encoding($false)`).
8. **The test harness must fail loudly.** `assert.ps1` sets
   `$ErrorActionPreference = 'Stop'` and every test file ends with
   `Exit-Tests -MinAssertions <n>`. Without both, a suite reports `All 2 passed`
   / exit 0 over code that does not exist. This actually happened — and it paid
   off again on 2026-08-15, when `test_derive` exited 1 having printed **zero**
   assertions. Only `-MinAssertions` made that read as failure instead of noise.

9. **Never `Split-Path -Parent` a record path without guarding the result.**
   A path that does not exist returns its container, and for
   `C:\Users\<user>\demo` that container is the **profile root**. Walking it
   descends into AppData and never returns. `Get-LibraryFilenames` now skips
   drive roots, the profile root, `AppData`, and anything non-existent.
   Production never hit this — only synthetic test data did — but one
   `CLAUDE.md` dropped at the profile root would freeze every SessionStart.

10. **Benchmark on a cold cache or don't benchmark.** "Depth 2 into OpenMontage
    costs 26ms" was measured immediately after a full recursive walk of the same
    tree. Cold it pushed the warm build 1.5s -> 3.6s and broke the under-3s
    test. The OpenMontage walk is now **depth 0** and `D:\Claude-Migration` is
    **depth 3**; deepening either requires a fresh cold measurement.

## Scope: Tony's own work only (schema 5, 2026-08-15)

11. **One path has four spellings; compare normalized or not at all.**
    PowerShell writes `C:\lib\a\SKILL.md`, Git Bash writes `/c/lib/a/SKILL.md`,
    and the transcript stores either one JSON-escaped, so every separator
    arrives **doubled**. `score.ps1` lowercases and collapses `\\+` to `/` on
    both sides before comparing. The first version compared raw strings, matched
    no full path at all, and only appeared to work because it fell back to the
    filename — see 12.

12. **A filename is not an identifier in this library.** Every skill on disk is
    `SKILL.md` and every app has a `HANDOFF.md`, so basename matching scored two
    unrelated skills as "used" off a single `Read`. `score.ps1` keeps a
    `$GenericLeaves` list and falls back to `parent/leaf` for those. The unit
    test caught this only because its fixture used two different skills — a
    one-record fixture would have passed and shipped the bug.

13. **Never probe a scorer using the transcript it is currently writing.** The
    first real-data check reported 100% because the very command that created
    the fixture was itself a tool call in the live transcript, so the needles
    matched their own creation. Probe against an *older* session's `.jsonl`,
    and pick the controls out of that file first.

14. **`Sort-Object When` and `Group-Object Transcript` CANNOT read a hashtable
    key in PS 5.1.** Grouping collapses every item into one nameless group; the
    sort silently **reverses** the list. Neither raises an error. This handed
    every scored turn its neighbour's time window, including windows that closed
    before the turn began. Always `Sort-Object { $_.When }` with a script block.
    Verified: `@(@{W=1},@{W=2},@{W=3}) | Sort-Object W` returns 3,2,1.

15. **Editing `Cards.ps1` without bumping `$SchemaVersion` changes nothing.**
    Cards are reused on unchanged source mtime, so a rebuild reports success and
    identical output. Cost 20 minutes here believing a fix had failed. This is
    gotcha 2 restated because it was walked into anyway.

16. **A record's purpose is only as good as the first paragraph of its source,
    and Tony's convention makes that paragraph navigational.** Five of nine
    handoffs shared the byte-identical purpose "Pick-up file for a fresh Claude
    session **or a different account**". `Get-FirstProse` now skips boilerplate
    and `**Label:**` metadata blocks — and works on **paragraphs**, because
    these files hard-wrap and rejecting line 1 returned line 2 mid-sentence.

**Third-party skills are not indexed at all** — everything under
`.claude\plugins` (superpowers, anthropic-skills, whatsapp, figma, twilio,
brightdata, slack, zapier, searchfit-seo) and `.agents\skills` (the paid muapi
set). Only `~\.claude\skills`, his `claude-skills` repo, is walked.

Why: the librarian answers "do I already have this", "will this conflict", "is
this stale". None are actionable against a vendor's files. Dropping them cost
27 records and removed only noise — **both** surviving `##COLLIDE` facts were
plugin-internal (`access`↔`configure` in whatsapp, `using-git-worktrees`↔
`subagent-driven-development` in superpowers), so collisions went 2 → 0.

⚠️ **This changes what a "no" means, and `agent-librarian.md` now says so
explicitly.** If the index has no record, the answer is *"nothing in your own
library covers this — a plugin skill might"*, never *"you don't have that"*.
The session's own skill list is the authority on plugin skills.

**Cross-account:** `~\.claude\` is per Windows user, not per Claude account, so
the agent, hooks and index are shared across both accounts on this machine.
Since schema 5 every record kind is account-independent — the old caveat about
rebuilding from the other account applied only to `plugskill` cache paths and
no longer exists.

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

---

## Next session — start here

Everything below is open. Nothing is half-finished; the tool is green and pushed.

**Do this first, before adding anything:**

1. **Run `score.ps1`.** The router half of the measurement now collects itself
   (Phase 3, built 2026-08-15) — but only from turns taken *after* that build,
   so the log starts empty. It needs 30 scored turns before it will say anything.
2. **Measure the agent by hand.** `score.ps1` scores the *router*, not the
   `@librarian` subagent, and there is no automatic oracle for the subagent.
   Still owed: 10 questions Tony actually asked, answered cold and counted, then
   answered via `@"librarian (agent)"` and counted again. Until that exists the
   token saving is argued, not demonstrated — and this machine has a 4-for-4
   record of token tools that did not survive measurement.
3. ~~**Use the agent for a week.**~~ **First real invocation happened
   2026-08-16** — a genuine two-part question ("anything for comparing two
   spreadsheets?" + "which skills can't auto-trigger?"). Result, from
   `subagents\agent-aab725d30c59fea0b.jsonl`:

   | | |
   |---|---|
   | model | `claude-sonnet-5` (frontmatter honored) |
   | tools | **Grep x3, Read x0** — it obeyed the grep rule |
   | cost | 22,829 tok · 3 tool calls · 26.5s |
   | accuracy | NODESC list matched an independent grep exactly; no false negative on the compare question |

   Still owed: the 10-question cold-vs-agent comparison. One good answer is not
   a measurement.

**Then, in rough order of value:**

- `##STALE` fires on automated publish commits — `market-tracker` will look
  permanently out of date because it auto-publishes data. Same noise shape as
  the orphan bug. Fix: ignore commits whose message matches a publish pattern,
  or diff against the last commit touching a non-data path.
- Correct the `skill-description-slots` memory. It says ~10; measured twice on
  2026-08-15 as 21-of-29 then 11-of-31. The correction should say the number is
  **session-dependent**, not pick a new figure. Memory files are **not** under
  git — ask before editing.
- Write `token-saver-state` (wanted by two memories) and `token-saver-skill`
  (wanted by two more).
- Fix the two real orphans: `organiser-HANDOFF.md`, and the vksg-hr-suite
  attendance design spec.
- `wait-what` is a real skill on disk that appeared in **neither** the described
  nor the name-only session listing. Unexplained.

**Highest consequence, unrelated to the librarian:** three HANDOFF files sit in
folders with no git — `daily-accounting-checklist`, `dept-overview`,
`feel-store\mockup-gen`. No backup, no undo, every edit permanent.

**Do not build Phase 2 (HANDOFF-write) until 1–3 above are done.** It is the
most dangerous capability in the design and must not be unlocked by a tool whose
read-side value is still unmeasured. The gate in spec §8 stands.

## Phase 3 — the feedback channel (BUILT 2026-08-15, unproven)

Tony asked for an agent that keeps learning. The blocker was never code, it was
the absence of a signal: the router had no idea whether anything it surfaced was
ever useful. **A learning loop with no oracle does not learn, it drifts.** So the
first build is the oracle, not the learner.

**How it works.** `route.ps1` appends one line per turn to `router_log.tsv` —
what it surfaced, at what score, plus the near misses that scored 3-4 and the
`session_id` / `transcript_path` from the hook payload. `score.ps1` then reads
the session's own transcript and asks whether a later tool call actually touched
each surfaced record. Left-hand side and right-hand side of the same question,
reconciled after the fact, at zero cost per turn.

**Three decisions worth not re-litigating:**

- **Silent turns are logged too.** A turn where the router said nothing and the
  session then opened an indexed file is a *recall* miss. Log only the emissions
  and you build a scoreboard that can only go up.
- **Near misses are logged.** They are the only evidence that could ever justify
  *lowering* the threshold. A tuner that can only see one direction always
  tightens, and eventually says nothing at all.
- **Only the assistant's tool `input` counts, never its prose.** The router's
  own emission gets echoed back in text often enough that including it would let
  the log score itself.

**The one thing it may learn: the score threshold.** `score.ps1 -Apply` writes
`router_threshold.txt`, the single integer `route.ps1` reads. It refuses to
recommend below 30 scored turns, refuses on any threshold with fewer than 10
records behind it, and requires a 5-point precision margin over the incumbent —
churn in that number silently changes what Tony sees on *every* prompt. Delete
the file to return to the built-in 5. Nothing runs `-Apply` automatically.

**Status: built, tested, and completely unproven on real data.** The log is
empty. It fills as Tony uses Claude Code. Run `score.ps1` after a week — the
first honest number this project has ever produced about itself.

### What the oracle cannot see — audited 2026-08-15, measured not guessed

These are limits of the metric, not bugs to fix. They bound what the loop is
allowed to conclude.

- **The best possible outcome scores zero.** If the router says "you already
  have this" and Tony therefore does *not* build it, nothing is opened and the
  turn counts as a failure. The metric is anti-correlated with the tool's
  headline benefit in exactly the case it was built for. Read "used" as a
  **floor**, never an estimate, and never let `-Apply` run unattended.
- **The oracle is not kind-neutral: a 28:1 spread.** Touches per indexed record,
  over 1,461 real tool calls in 12 transcripts — handoff 16.6, claudemd 4.8,
  skill 4.3, memory 1.2, vault 0.6. A threshold tuned on the blended number
  drifts the router toward surfacing whatever is *openable* rather than whatever
  is *useful*. `score.ps1` prints the per-kind table above the sweep for this
  reason; read it first.
- **Subagent reads were invisible until this build.** They go to
  `<session-id>\subagents\agent-*.jsonl`, a sibling directory — 0 of 90
  transcripts carry an `isSidechain` line. `score.ps1` now scans that directory.
  **Re-confirmed 2026-08-16** on the second real invocation: the main session
  `.jsonl` had 0 sidechain lines and only `claude-opus-5`; the subagent's own
  file carried `claude-sonnet-5` x6 and its 3 Greps. Any tooling that reads the
  main transcript to audit a subagent will silently see nothing.
- **Attribution is windowed at 90 minutes.** Sessions span a **median of 9.8
  hours** and a maximum of 29.5 (last 10 transcripts). "Touched later in the
  same session" is a coincidence detector, not an oracle. Credit now ends at the
  next logged turn or after `-WindowMinutes`, whichever comes first.
- **`/compact` does not break attribution** — verified: the session keeps the
  same id and the same `.jsonl` grows.

**Prior art for the learner itself is his own:** `website-studio` has a guarded
learning engine across 7 stages, `app-forge` v3 is self-correcting. Study both
and extract the framework — do not invent a third pattern. (Standing rule: repos
and skills are STUDY material.)

**Two fixes borrowed from `market-tracker`, which solved this first (2026-08-15).**
Not yet built — Tony has not green-lit them. Both come from reading that repo's
HANDOFF, and both are better than anything designed here:

- **Enforce, do not instruct.** The agent was told in bold "Grep it. Do not Read
  it." and called `Read` anyway, costing 29.5k. market-tracker's own
  `.claude\settings.json` carries **a PreToolUse hook that blocks whole-file
  reads over 500 lines (bounded reads pass)**. A hook scoped to the index path
  makes grep the only door. Scope it to `library.tsv` only; a global
  read-blocker would break other work.

  **The "is Haiku too weak to follow a negative instruction" half is answered:**
  on `sonnet` the 2026-08-16 invocation ran Grep x3 / Read x0 unaided. The hook
  is now belt-and-braces rather than the fix. **Still worth building** — it is
  the only thing that holds if the model is ever downgraded again.
- **Give the index a front page.** `HANDOFF.md` is 300 lines with a grep index
  pointing into a 1,560-line archive nobody opens whole — worth ~19K tokens a
  session by his own note. `library.tsv` has no equivalent, so the cheapest
  possible first read IS the whole 64 KB. A few-hundred-byte front page (kinds,
  counts, derived facts, what to grep for) would give the agent something small
  to read first.

**Also settled by that repo, do not re-litigate here:** deterministic scripts in
any pipeline, model judgment only at the edge. Its stated invariant is *"the
build must prove its own output"*, and an agent cannot prove its output.

**Still open, in order of value:**

1. **Six repos have no description anywhere on disk** — `autopilot-animation`,
   `checklist-gas`, `hr-letters`, `photo-editor`, `weather-app`, `skills`. No
   README, no HANDOFF.md, no CLAUDE.md. The indexer cannot invent a purpose, so
   the router surfaces them as a bare name and `@librarian` cannot say what they
   are. **This is a gap in the repos, not in the tool** — one sentence at the top
   of each fixes it permanently. Tony's call.
2. **The scoring weights are not learnable, only the threshold is.** Name hit
   +4, trigger +3, purpose +1 are hand-picked constants in `route.ps1:52-58`.
   They are a bigger lever than the threshold and nothing measures them.
3. Act on `##SEEDAGE` rather than only reporting it.
4. Derive facts from question shapes that actually recur, not the ones guessed
   at build time.
5. **The router sees one prompt with no conversation history**, so a follow-up
   like "what about the other one?" scores nothing. By design, and cheap — but
   it means emissions cluster on opening prompts.

**What it must not learn without passing the spec §8 gate:** anything that edits
his memories, handoffs or CLAUDE.md files. That is Phase 2 wearing a friendlier
name, and the failure mode — a confident tool rewriting true statements into
false ones — is precisely what this project exists to prevent.

## Router DISABLED 2026-08-16 — UAT hold, not a scrapping

Tony's call: *"it's still on the testing phase, it's just UAT."* The router did not
pass UAT, so it is off while the fix is designed. **Nothing was deleted.**
`route.ps1`, `Log.ps1`, `score.ps1`, the tests and `router_log.tsv` are all intact —
only the wiring in `~/.claude/settings.json` was removed. That file is **not in any
git repo**, so the exact block is reproduced here because this file *is*:

```json
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "powershell.exe",
            "args": [
              "-NoProfile",
              "-ExecutionPolicy",
              "Bypass",
              "-File",
              "C:\\Users\\MIS Lakshman\\.claude\\skills\\tools\\librarian\\route.ps1"
            ],
            "timeout": 5
          }
        ]
      }
    ]
```

Paste it back as a sibling key of `"SessionStart"` inside `"hooks"`, mind the comma,
and validate before trusting it — a malformed `settings.json` silently disables every
setting in the file, not just the hook.

**Still running:** the SessionStart index build (~11 tokens, keeps `library.tsv`
fresh) and the `@librarian` subagent, which only costs anything when called by name.

**Why it failed UAT — and why the threshold is the wrong lever.** Over 39 real turns:
26 fired, 80 records surfaced, **3 opened (4%)**. The sweep from threshold 3 to 8 all
returns ~4%; threshold 9 returns 0%. The reason is in the component counts:

| shape | count | meaning |
|---|---|---|
| `n1t1p0` / `n1t1p1` | **34 of 66** | ONE query word matched a name *and* a trigger |
| `n2t2p0` | 2 | a genuine multi-word match |

A single word scores 7–8 and clears any sane threshold, so false and true fires sit in
the same band. The live example: *"How is office boy?"* surfaced `office-organiser`
three times — "office" did all the work, and the office boy is the librarian.

**The fix, for whoever picks this up:** gate on how many *distinct* query tokens
contributed, not on total score. `n1t1` cannot distinguish one word matching twice
from two words matching once — that bit is simply not recorded. It needs a log schema
v2 → v3 adding a `d<N>` component, then a `d >= 2` gate in `route.ps1`. Old lines stay
parseable; §Gotchas' rule about bumping `$SchemaVersion` applies only to the index, not
the log.

**Do not read the 4% as "the idea failed."** The oracle counts *"did Tony open the
file"*, and the router's entire purpose is that he should not have to — `vault` and
`memory` records score ~0% almost by construction. The single-token fires are real
noise; the headline number is a floor, not a verdict. Cost was never the problem
either: ~65 tokens/prompt, ~2,500 tokens across the whole trial.
