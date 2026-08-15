# Librarian Agent — Design Spec

**Date:** 2026-08-15
**Owner:** Tony Chamling
**Status:** Approved for implementation (design), pending implementation plan
**Repo:** `claude-skills` (`~/.claude/skills`)

---

## 1. Problem

Tony's working knowledge is spread across 256 files in seven different places. To answer
a question like *"will this new skill conflict with what I already have?"* a session must
today read every `SKILL.md` — 296 KB, ~74k tokens, 37% of a context window — and it still
misses memory, HANDOFF and vault content.

Measured 2026-08-15 on the live machine:

| Source | Files | Size |
|---|---:|---:|
| Personal skills (`SKILL.md` only) | 32 | 296.0 KB |
| Plugin skills (`SKILL.md` only) | 48 | 413.9 KB |
| `.agents\skills` (muapi) | 10 | 71.7 KB |
| Memory files | 72 | 226.1 KB |
| `HANDOFF.md` | 9 | 118.3 KB |
| `CLAUDE.md` | 9 | 13.9 KB |
| Knowledge-Vault `.md` | 62 | 182.7 KB |
| **Total corpus** | **242** | **1,322 KB** |

**1,322 KB ≈ 331,000 tokens = 1.65× a 200k context window.** The corpus cannot be held
in a session at any price. Full skill trees (including `reference/`) are 77 MB ≈ 19M
tokens and are permanently out of reach.

The consequence is not slowness, it is *blindness*: decisions get made without checking
what already exists, so skills duplicate each other and HANDOFF files drift.

### 1.1 The auto-trigger gap

Observed in the session of 2026-08-15: of 29 personal skills listed, **21 carried a
description and 8 did not** — `gas-dashboard-builder`, `google-sheets-ops-tracker`,
`humanize-outputs`, `india-news-tracker`, `playbook-creator`, `prism-photo-editor`,
`project-skill-mapper`, `video-tools`.

This is a cap, not a YAML fault: `india-news-tracker` and `playbook-creator` have clean
single-line descriptions on disk and were still dropped, while `app-forge`'s block scalar
survived. **A name-only skill cannot auto-trigger.** Nothing in the current system can
reach those 8 except a component that has read all 32 descriptions itself.

This supersedes the earlier memory note claiming ~10 skills get descriptions.

---

## 2. Non-goals

Explicitly refused, with reasons:

| Rejected | Why |
|---|---|
| Vector DB (Qdrant / Milvus) | 256 units. Grep wins outright below ~10k documents. Consistent with the `semble-evaluated-not-installed` finding. |
| GraphRAG / Neo4j | Relationship count is ~300. A `links` column plus a derived-facts section covers it at 0 infrastructure. |
| LangGraph / CrewAI / AutoGen | Claude Code already ships isolated subagents, routing by description, tool allowlists and 30 hook events. Adding an orchestrator would rebuild what exists. |
| Indexing `OpenMontage` | 10,828 files / 489 MB — 95% of all repo files, and it is a clone of `calesthio/OpenMontage` that must never be pushed to. Hard-excluded. |
| Indexing full skill `reference/` trees | 77 MB. The index points at them; the librarian reads a specific one on demand. |
| Per-file cards for repos | 539 files across 14 repos. Grep finds files; the index only needs to answer *which repo*. |
| `schtasks`-driven rebuilds | Scheduled tasks silently no-op on this machine (battery policy; bare `python` hits a Store stub). Rebuild rides on `SessionStart`, which is proven working here. |

---

## 3. Architecture

Four components. No service, no daemon, no network.

```
~/.claude/agents/librarian.md      the agent      — read-only, haiku, persistent memory
~/.claude/index/library.tsv        the catalogue  — ~49 KB, one line per unit
~/.claude/index/build_index.ps1    the indexer    — SessionStart, incremental by mtime
~/.claude/index/route.ps1          the reflex     — UserPromptSubmit, ≤600 chars or silence
```

### 3.1 Why a subagent and not a skill

A skill's content loads into the *main* session. A non-fork subagent starts with an
isolated context window — its system prompt, the delegation message, `CLAUDE.md`, and
nothing else from the parent conversation
([sub-agents docs](https://code.claude.com/docs/en/sub-agents)).

So the 49 KB catalogue is paid **inside the librarian's own window**, and the main session
pays only for the answer that comes back. Cost when idle is the agent's `description`
line, ~50 tokens per turn.

| Question | Without librarian | With librarian |
|---|---:|---:|
| "Will this conflict with my skills?" | 74k tokens (37% of window) | ~500 tokens returned |
| Catalogue resident in main session | — | 0 |
| Cost per turn when unused | — | ~50 tokens |

**1,322 KB + 539 repo files → 49 KB. 27× compression.**

### 3.2 Two trigger paths, deliberately different

- **`UserPromptSubmit` hook — deterministic reflex.** Fires on every prompt. Plain-text
  stdout becomes context Claude can see ([hooks docs](https://code.claude.com/docs/en/hooks)).
  Injects *pointers only*, hard-capped.
- **Agent delegation — probabilistic depth.** Fires when Claude judges the question needs
  real reasoning. Reads the catalogue, then opens the 2–3 files that matter.

The hook is the card catalogue at the door. The agent is the librarian who walks you to
the shelf. Neither substitutes for the other.

---

## 4. Index format

`library.tsv` — tab-separated, UTF-8 (no BOM), LF line endings, one record per line.
Chosen over JSON because grep operates on it directly and a human can read it.

### 4.1 Record schema

```
kind <TAB> name <TAB> path <TAB> kb <TAB> mtime <TAB> sha8 <TAB> triggers <TAB> purpose <TAB> links
```

| Field | Rule |
|---|---|
| `kind` | one of `skill`, `plugskill`, `memory`, `handoff`, `claudemd`, `vault`, `repo` |
| `name` | slug from frontmatter `name:`, else directory name, else filename stem |
| `path` | absolute Windows path |
| `kb` | file size, 1 decimal |
| `mtime` | `yyyy-MM-dd` |
| `sha8` | first 8 hex chars of SHA256 of file bytes — a content fingerprint for detecting edits that preserve mtime. Reuse during rebuild is decided by `mtime` (§5); `sha8` is the audit trail. |
| `triggers` | pipe-separated, lowercase, deduped, max 12 |
| `purpose` | single line, ≤140 chars, tabs/newlines stripped |
| `links` | pipe-separated outbound refs, max 10 |

Every field is sanitized: tab → space, CR/LF → space, then collapsed whitespace. A field
that would be empty is written as `-`, never left blank, so column position never shifts.

### 4.2 Extraction rules per kind

| kind | `purpose` from | `triggers` from | `links` from |
|---|---|---|---|
| `skill` / `plugskill` | frontmatter `description:`, first sentence | quoted phrases in `description:`, plus its verbs/nouns after stopword removal | referenced `.md`/script paths in body |
| `memory` | frontmatter `description:` | `name` slug tokens + `metadata.type` | `[[wikilinks]]` in body |
| `handoff` | first non-heading line, or first `##` section title | repo name + first 8 `##` headings | paths mentioned in body |
| `claudemd` | first non-heading line | owning folder name | `HANDOFF.md` pointer if present |
| `vault` | first non-heading line | H1 + tags | `[[wikilinks]]` |
| `repo` | README first paragraph, else `-` | repo name + top-level dir names | `HANDOFF.md`, `CLAUDE.md`, entry file, git remote |

Frontmatter parsing must handle YAML block scalars (`>`, `>-`, `|`) — `app-forge`,
`video-tools` and `gas-dashboard-builder` all use them, and a naive single-line regex
returns 1–2 characters for those files. This was observed during design; it is the single
most likely silent failure in the indexer.

### 4.3 Derived facts

The index is not only a catalogue — it precomputes at build time the three things Tony
actually asks. Each is a line prefixed with `##`, written after the records.

```
##COLLIDE   <name_a>   <name_b>   <shared_triggers>        skills claiming the same triggers
##STALE     <handoff_path>   <handoff_mtime>   <last_commit_date>   handoff older than its repo's last commit
##ORPHAN    <source_name>    <broken_link>                 a [[wikilink]] or path that resolves to nothing
##NODESC    <skill_name>    <desc_len_on_disk>             skill observed listed name-only despite having a description
```

- `##COLLIDE` fires when two skills share ≥3 trigger tokens. This is what answers *"will
  it conflict?"* without reading a single skill body.
- `##STALE` compares `HANDOFF.md` mtime against `git log -1 --format=%cd` for that repo.
  Directly enforces the standing rule that a stale handoff is worse than none. Repos
  without a remote (`market-news`) and non-repo folders holding handoffs
  (`dept-overview`, `daily-accounting-checklist`) are flagged in the same pass.
- `##NODESC` cannot be computed from disk — the listing cap is a session-side decision and
  leaves no trace in any file. It is therefore a **literal seed list** in
  `build_index.ps1`, initialised from the 2026-08-15 observation (the 8 skills in §1.1),
  each paired with its on-disk description length. The librarian's job is to say
  *"`india-news-tracker` exists and will not fire on its own — invoke it by name."*
  Re-observe and update the seed list when skills are added or removed; the indexer must
  never claim to have derived it.

Derived facts are capped at 200 lines total. If exceeded, keep the highest-severity by
kind order `STALE > COLLIDE > ORPHAN > NODESC`.

---

## 5. Build algorithm

`build_index.ps1`, invoked from `SessionStart` (matcher `startup`), timeout 20s.

1. Load previous `library.tsv` into a hashtable keyed by `path`, value `sha8` + record.
2. Walk each source root with its exclusion list.
3. For each file: if `mtime` unchanged **and** `path` present in the previous index, reuse
   the record verbatim — no read, no hash. Otherwise read, hash, re-extract.
4. Drop records whose `path` no longer exists.
5. Recompute derived facts (cheap — operates on records, not files).
6. Write to `library.tsv.tmp`, then `Move-Item -Force` over `library.tsv`. Atomic; a
   crashed build never leaves a half-written catalogue.
7. Append one line to `~/.claude/index/build.log`: timestamp, files scanned, files
   re-read, records, derived facts, elapsed ms.

Cold build reads 242 files + 14 READMEs. Warm build re-reads only what changed —
expected 0–5 files, ~1s.

### 5.1 Source roots and exclusions

| Root | Include | Exclude |
|---|---|---|
| `~/.claude/skills` | `*/SKILL.md` | `docs/`, `.git/` |
| `~/.claude/plugins` | `**/SKILL.md` | `.git/`, `node_modules/` |
| `~/.agents/skills` | `*/SKILL.md` | — |
| `~/.claude/projects/C--Users-MIS-Lakshman/memory` | `*.md`, including `MEMORY.md` | — (`MEMORY.md` gets `kind=memory`, `name=MEMORY-INDEX`; its `links` are the 70+ pointers it holds, which makes it the orphan-detection anchor for that layer) |
| `C:\Users\MIS Lakshman` depth ≤2 | `HANDOFF.md`, `CLAUDE.md` | `node_modules/`, `.git/`, `OpenMontage/` |
| `D:\Knowledge-Vault` | `**/*.md` | `.git/`, `.obsidian/` |
| git repos (folders containing `.git`) | one `repo` record each | **`OpenMontage` — hard-excluded** |

Exclusions are a literal list in the script, not a regex over user input.

---

## 6. Router hook

`route.ps1`, invoked from `UserPromptSubmit`, timeout 5s.

The failure mode this component exists to avoid: injecting 49 KB on every prompt would
cost more per session than the problem it solves. The cap is the design.

1. Read the prompt from hook stdin JSON.
2. Tokenize; drop stopwords; keep tokens ≥4 chars. If fewer than 2 remain, **exit 0 with
   no output.**
3. Grep `library.tsv` for records whose `name`, `triggers` or `purpose` contain a token.
4. Score: `name` hit = 3, `triggers` hit = 2, `purpose` hit = 1. Require score ≥3.
5. Take top 4 records. Emit `kind · name · path` plus purpose truncated to 60 chars.
6. Append any `##STALE` or `##COLLIDE` line naming a matched unit.
7. **Hard cap the entire emission at 600 characters.** Truncate at a record boundary.
8. On any error: exit 0, emit nothing. The hook must never block or noise a prompt.

Silence is the default and the common case. The hook earns its place only when it has
something specific to say.

---

## 7. The agent

`~/.claude/agents/librarian.md`

```yaml
---
name: librarian
description: >-
  Answers questions about Tony's own skills, memories, HANDOFF files, CLAUDE.md
  files, Knowledge-Vault notes and repos — where something lives, what it does,
  whether a new idea duplicates or contradicts what exists, whether a HANDOFF is
  stale, and which skill to invoke by name. Use before building a new skill,
  before adding a tool, and whenever the question is "do I already have this?"
tools: Read, Glob, Grep
model: haiku
memory: user
effort: low
color: cyan
---
```

Phase 1 has **no write tool at all**. It cannot damage a skill, a memory or a HANDOFF
because the capability is absent, not because the prompt asks it to behave.

`memory: user` gives it persistent cross-session memory of its own — corrections Tony
makes ("that skill is retired", "these two are meant to overlap") survive.

`model: haiku` for lookup. If verdict quality on *"will this contradict?"* proves too
shallow in use, the escalation is `model: sonnet` — one field, no redesign.

Body instructs it to: read `library.tsv` first, never read more than 3 source files per
answer, always cite `path`, and answer "not in the index" rather than guess.

---

## 8. Phase 2 gate — HANDOFF write

Phase 2 is not scheduled. It unlocks only by passing one concrete test.

**Test:** the librarian reads `market-tracker/HANDOFF.md` (34.3 KB, the most-evolved
handoff) plus that repo's recent git log, and writes a **proposed replacement to a scratch
file** — never to `HANDOFF.md`. Tony reads the diff.

**Pass criteria, both required:**
1. It corrects at least one thing that is genuinely now wrong.
2. It deletes nothing that is still true.

Criterion 2 is the one that matters — the standing rule is *correct what's now wrong,
don't just append*, and a librarian that summarizes away a hard-won gotcha is worse than
no librarian.

**On pass:** `tools:` gains `Edit`, and the agent body constrains edits to files named
`HANDOFF.md`. It still proposes; Tony still commits.

**On fail:** stays read-only. Fix the prompt, re-run the test. No partial unlock.

---

## 9. Failure modes

| Failure | Symptom | First check |
|---|---|---|
| Block-scalar frontmatter mis-parsed | `purpose` is 1–2 chars for `app-forge`, `video-tools`, `gas-dashboard-builder` | grep those three names in `library.tsv` after first build |
| Index goes stale silently | librarian cites a deleted skill | `mtime` column vs disk; `build.log` tail |
| Hook noise | irrelevant pointers on ordinary prompts | raise score threshold — **never** widen the 600-char cap |
| Haiku too shallow | confident wrong "no conflict" verdicts | switch `model: sonnet`, keep haiku for pure lookup |
| `OpenMontage` leaks in | record count jumps past ~300; index balloons | exclusion list in `build_index.ps1` |
| Vault duplicates HANDOFF facts | two contradictory answers to one question | `##ORPHAN`/`##COLLIDE` across kinds; prefer `handoff` as source of truth |
| SessionStart timeout | no index refresh, no error shown | `build.log` has no entry for the session |

---

## 10. Success criteria

Measurable, checked after first cold build:

1. `library.tsv` ≤ 95 KB with ≥220 records.

   > **Record floor revised 2026-08-15 from measurement.** The original 250
   > counted the raw corpus. The build found 32 records that should never be
   > indexed: 36 stale plugin-cache copies (superpowers **6.1.1 and 6.2.0** sit
   > on disk beside the active **6.3.0**), 3 `marketplaces\` duplicates of
   > already-installed whatsapp skills, and 1 copy in `skills\_backups\` that
   > declares a live skill's `name:` in its frontmatter. Measured actual:
   > **224 records / 80 KB**. Deduplication also cut false `##COLLIDE` facts
   > from 50 to 1 — a skill "conflicting" with its own older copy is noise.

   > **Revised 2026-08-15 from measurement.** The original figure was 60 KB,
   > derived from an estimate of 180 chars per card made before any card
   > existed. At 256 real records a card averages ~350 chars — `path` 76,
   > `purpose` 105, `triggers` 67, `links` 51. The estimate was wrong by 2×.
   > Measured actual: **89.1 KB ≈ 23k tokens**, 11% of the subagent's window
   > and still 15× compression of the 1,322 KB corpus. Reaching 60 KB would
   > require truncating `purpose` to ~90 chars and abbreviating `path`, both of
   > which degrade the product to satisfy a number that was never measured.

2. Cold build < 20s; warm build < 3s.

   > Warm build was 6.3s on first implementation. Root cause measured: two
   > `git` process spawns per repo at ~367ms × 15 repos = 5.5s, against ~350ms
   > for every directory walk combined. Fixed by reading `.git/HEAD` and the
   > ref file directly and reusing the repo card when HEAD has not moved.
   > Warm build now **1.0s**.
3. All 32 personal skills have a `purpose` longer than 20 chars (catches the block-scalar bug).
4. `OpenMontage` appears in zero records.
5. Router emits nothing for a prompt with no library-relevant nouns.
6. Router never exceeds 600 characters.
7. The librarian correctly answers, without reading more than 3 files:
   *"Do I already have a skill that does X?"* for three X's chosen from the 8 name-only skills.

---

## 11. Open items

None. Every field, threshold and exclusion above is specified.
