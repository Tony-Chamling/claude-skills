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
