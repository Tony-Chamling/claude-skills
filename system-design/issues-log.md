# Issues Log

Where this skill's advice turned out wrong, or a verified number moved.

**Why this file exists.** Corrections normally overwrite the reasoning that
produced them — you end up with a document that's right but gives no clue which
parts were hard-won and which were obvious. That distinction matters, because the
hard-won ones are the ones you shouldn't casually overrule. This log keeps the
reasoning alongside the correction, at the cost of one line. The pattern is
borrowed from prime-agent's `/refine`; see `reference/agent-architecture.md`.

**How to use it.** When a recommendation from this skill fails in the field, or a
quota changes: append an entry here **and** fix the relevant reference file in the
same pass. A stale ceiling is worse than no ceiling, because it gets trusted.

## Format

```
## YYYY-MM-DD — one-line summary
**What the skill said:** …
**What actually happened:** …
**Root cause:** …
**Fixed in:** file(s) changed
```

---

## 2026-08-14 — First real use (STOCK Mining): 2 of 3 findings were already solved

**What the skill said:** assessing `market-tracker`, it produced three findings —
(1) `fundamentals.json` is empty, a silent pipeline failure; (2) data freshness is
fragmented across seven days with nothing on screen showing it; (3) 1.59 MB
re-downloaded uncached on every page load.

**What actually happened:**
- (1) **Wrong.** `HANDOFF.md:70` and `:421` — the deep fundamentals tier is
  **empty by design**, listed under "settled decisions — do not re-litigate."
  `build_fundamentals.py` already guards against an empty scan overwriting a good
  file (incident 2026-07-23).
- (2) **Mostly wrong.** The app already renders "as of" stamps
  (`js/picks.js:72`, `js/views.js:168,255`) and computes day-age
  (`js/views.js:260`). And `health_check.py` already flags `analysis.json` past a
  2-day threshold — the fix proposed was one the app had, in a better form that
  also separates "staged on this PC" from "what the phone actually received."
- (3) **Correct and unaddressed.** Data fetches use `?t=Date.now()` **and**
  `{cache:"no-store"}` together, so nothing is ever cached. No `_headers` file
  exists. Directly relevant because `HANDOFF.md:19,467` records Netlify free-tier
  credits exhausted **twice in one week**.

**Root cause:** the skill went straight to Step 1 (establish the tier) and
produced the textbook findings for that tier without first reading what the app
already did about them. SKILL.md's own closing warning — "recommending an upgrade
nobody needs is the most expensive failure mode of this entire subject" — names
exactly this, but nothing in the workflow forced the check.

**Fixed in:** SKILL.md — added **Step 0: for an existing app, read its own guards
first** (HANDOFF settled decisions → health-check script → what the UI already
shows), before any finding is produced.

**Second-order lesson worth keeping:** the app's own health check was the single
most informative file in the repo. A mature project's health check is a written
list of every failure its owner has already taken seriously — read it early, and
the remaining gap is the finding.

---

## 2026-08-14 — Skill created

Built from a deep dive of five sources: `system-design-primer`,
`build-your-own-x`, `project-based-learning`, `github.com/topics/self-improving`,
and `PrimeIntellect-ai/prime-agent`.

**Known-unverified at creation — check before relying on:**

- **Netlify limits.** Netlify moved to a credit-based model; the pricing page no
  longer publishes bandwidth, build-minute, site-count or function-invocation
  figures, and doesn't show how credits convert to them. The old "100 GB
  bandwidth / 300 build minutes" numbers are gone — don't quote them. Read
  current docs at the moment the question arises.
- **Google Sheets maximum tab count.** Not published on the limits page. No
  number is quoted anywhere in this skill; don't invent one.

**Verified live on 2026-08-14** (re-check if a figure looks surprising): Apps
Script quotas, Sheets cell/column limits, SQLite limits, MDN browser storage
quotas, Supabase Free/Pro limits, GitHub Pages limits, and all 19 tutorial links
in `reference/under-the-hood.md` (all returned HTTP 200).

**Correction made during the build:** an early draft said `localStorage` is
"~5 MB per origin." MDN is more precise — 5 MiB `localStorage` *within* a 10 MiB
Web Storage budget shared with `sessionStorage`. Corrected in SKILL.md and
`reference/stack-ceilings.md`. Lesson: the number was roughly right, which is
exactly the kind of claim that survives unchecked.
