# Librarian — HANDOFF

**Assume no memory file and no prior chat. Everything needed is here.**

Last updated 2026-08-15. Built in one session, all 10 planned tasks complete.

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
| Generated index | `~\.claude\index\library.tsv` | no — regenerable |
| Build log | `~\.claude\index\build.log` | no |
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

Ask the agent in any session: `@"librarian (agent)" do I already have X?`

**No Pester.** The installed Pester is 3.4.0, whose `Should Be` syntax is
incompatible with every modern example, and Pester 5 needs PSGallery + admin.
Tests are plain PowerShell with a 12-line assert helper in `tests\assert.ps1`.
PowerShell 5.1 only — `pwsh` is not installed on this machine.

## Current state

**Working, measured 2026-08-15:**

| | |
|---|---|
| Records | 224 |
| Index size | 79.6 KB (~20k tokens) |
| Cold build | 7.1s |
| Warm build | 0.9s |
| Router emission | ≤600 chars, hard cap |
| Tests | 9 files, 114 assertions, all green |
| Acceptance | 13/13 |

**Two hooks are live in `settings.json`:**
- `SessionStart` → `build_index.ps1` (rebuilds incrementally, ~0.9s)
- `UserPromptSubmit` → `route.ps1` (injects ≤600 chars of pointers, or nothing)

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
   Currently **2**.
3. **Plugin caches keep every version side by side.** superpowers 6.1.1, 6.2.0
   and 6.3.0 were all on disk; only 6.3.0 is active. The builder keeps the
   highest version per marketplace+skill, preferring `cache\` over
   `marketplaces\`. Without that: 36 junk records and **46 of 50 false
   collisions**.
4. **`skills\_backups\` is excluded.** A dated backup there declared
   `name: token-saver` in its frontmatter and produced a phantom duplicate skill
   plus 4 false orphans.
5. **`OpenMontage` is hard-excluded** — 10,828 files / 489 MB, someone else's
   clone (`calesthio/OpenMontage`), never to be pushed to.
6. **Never widen the 600-char router cap.** It fires on every prompt; injecting
   the 80 KB catalogue there would cost more than the problem it solves. Tune
   the score threshold (currently 5) instead.
7. **PS 5.1 traps hit during the build:** `R` is a built-in alias for
   `Invoke-History` (don't name a helper `R`); `[datetime]::TryParse` can't
   resolve its overload against an untyped `$null` `[ref]`;
   `@($missingProperty)` is `@($null)` with Count **1**, not 0; `Set-Content
   -Encoding utf8` writes a BOM (use `UTF8Encoding($false)`).
8. **The test harness must fail loudly.** `assert.ps1` sets
   `$ErrorActionPreference = 'Stop'` and every test file ends with
   `Exit-Tests -MinAssertions <n>`. Without both, a suite reports `All 2 passed`
   / exit 0 over code that does not exist. This actually happened.

## Cross-account caveat

`~\.claude\` is per **Windows user**, not per Claude account — so the agent,
hooks and index are shared across both accounts on this machine.

**But plugin skill caches are per-account** (they live under AppData). The
`plugskill` records in the index point at whichever account's cache was present
at build time. From the other account, **run `build_index.ps1` once** so those
records reflect that account's plugins. `skill`, `memory`, `handoff`,
`claudemd`, `vault` and `repo` records are account-independent.

## What the index found about the library itself

- **3 stale handoffs, all `NOT-A-REPO-no-undo`** — `daily-accounting-checklist`,
  `dept-overview`, `feel-store\mockup-gen` hold a `HANDOFF.md` in folders that
  are not under git. No backup, no undo, edits permanent.
- **1 genuine collision** — `access` ↔ `configure` in the WhatsApp plugin.
- **79 orphans**, e.g. `website-studio` references `1-brief.md` and
  `7-publish.md`, which do not exist (its stage files live in `evals\` under
  different names).
- **8 skills that cannot auto-trigger** — `gas-dashboard-builder`,
  `google-sheets-ops-tracker`, `humanize-outputs`, `india-news-tracker`,
  `playbook-creator`, `prism-photo-editor`, `project-skill-mapper`,
  `video-tools`. They are listed name-only in sessions and must be invoked by
  name. This list is **observed, not derived** — it lives in `lib\Derive.ps1`
  as `$NoDescSeed` and must be re-observed when skills are added or removed.

## Corrections made to Tony's own documents

- `~\.claude\CLAUDE.md` said `market-news` "has **NO remote at all**:
  local-only, unbacked". It does have one:
  `https://github.com/Tony-Chamling/market-news.git`. **Corrected 2026-08-15.**
- Memory `skill-description-slots` says ~10 personal skills get a description
  per session. Observed 2026-08-15: **29 listed, 21 with descriptions, 8
  name-only**. **Not yet corrected** — worth doing.

## Two spec numbers were revised from measurement

Both were estimates made before any code existed; the reasoning is written into
the spec rather than silently adjusted.

- **Index size 60 KB → 95 KB.** The 60 assumed 180 chars/card; real cards
  average ~350. Actual 79.6 KB.
- **Record floor 250 → 220.** The 250 counted the raw corpus; 32 records were
  correctly excluded as junk. Actual 224.
