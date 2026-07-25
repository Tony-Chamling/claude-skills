# The Learning Engine — how this skill improves itself

Five moves, three guards. Inspired by Reflexion (persisted self-critique),
Voyager (a growing library of proven wins), and ACE-style curation (small
delta updates, never rewrites). `CORE.md` always wins.

## The five moves

**1. CAPTURE** — the moment a correction, failure, or notable win happens,
append ONE line to `JOURNAL.md`:
`date | stage | correction/failure/win/harmful/rejected | one-liner | evidence`
Owner corrections are gold — capture them verbatim-ish, immediately.
**harmful** = following an existing rule made the job worse — name the rule.

**2. VERIFY** — a journal line may become a rule ONLY with proof attached:
a passed Stage-4 screenshot diff, a passed eval, or an explicit owner
correction. No vibes-based lessons.

**3. CURATE** — at job end (or when JOURNAL nears 100 lines): merge journal
lines into the right `learnings/<stage>.md` using ONLY these operations:
- **add** a new rule (starts `status: candidate`)
- **merge** near-duplicates into one sharper rule
- **prune** rules unused ~90 days, or candidates unused through 3 jobs
- **promote** candidate → proven (see Quarantine)
- **demote** a rule whose harm count reaches 2: proven → candidate;
  a candidate at harm ≥2 is deleted. (ACE: track what misleads, not
  just what helps.)
Caps: 40 lines per stage file. Never wholesale-rewrite a learnings file —
that's how learning systems destroy their own knowledge.

**4. HARVEST** — when a section passes Stage 4 AND was praised or hard-won
(≥2 fix rounds), save its HTML to `assets/patterns/<name>.html` + a row in
`assets/patterns/INDEX.md`. Reuse bumps `hits`.

**5. REFRESH** — only when the owner asks ("refresh your design knowledge"):
web-check current best practice, update `references/design-excellence.md`,
append a dated `## Changelog` line. Never automatic.

## The three guards

**Constitution** — `CORE.md` is read-only to this engine. A candidate that
contradicts it is rejected and logged in `JOURNAL.md` as `rejected`.

**Quarantine** — every new rule carries `status: candidate | proven`,
`hits: N`, `harm: N`, `last-used: date`. Promote to proven only after the
rule actually helps in a LATER job or passes an eval. Rules carry `harm:N`;
a harmful journal line increments it — 2 strikes demotes (see CURATE).
Candidates that fail or sit unused through 3 jobs get deleted.

**Audit ledger** — every self-edit is its own git commit in the master repo
(`C:\Users\MIS Lakshman\Downloads\website-studio`), message format:
`learn(stage-4): crop screenshots at 1280px — 3-round fix on twingate job`
Rollback = `git revert <commit>`. The owner can read the diary anytime.

## Rule line format (inside learnings/<stage>.md)

`- [proven|candidate, hits:2, harm:0, last:2026-07-10] Always X because Y (evidence: job/eval).`
