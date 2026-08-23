# Issues Log

Where this skill's advice turned out wrong, or a rule failed in the field.

**Why this file exists.** Corrections normally overwrite the reasoning that
produced them — you end up with a document that's right but gives no clue which
parts were hard-won and which were obvious. That distinction matters, because the
hard-won ones are the ones you shouldn't casually overrule. This log keeps the
reasoning alongside the correction, at the cost of one line. Same pattern as
`system-design/issues-log.md`.

**How to use it.** When a rule from this skill fails in the field — an appetite that
was systematically wrong, a gate that passed something it should have killed, a
circuit breaker that should not have fired — append an entry here **and** fix the
relevant reference file in the same pass. A stale rule is worse than a missing one,
because it gets trusted.

**What to watch for first.** Two things in this skill are re-priced guesses, not
measured facts, and are the most likely to need correcting:

1. **The appetite ladder** (`reference/appetite-and-shaping.md` §1). The hour figures
   are derived from the claim that an AI-written build reaches the same deadline
   pressure at a weekend that a hand-written one reaches at six weeks. That has not
   been measured against your actual builds. If one-evening projects keep landing at
   two evenings, the ladder is wrong — fix the numbers here, not your expectations.
2. **Gate 1's baseline test.** It is sourced from Shape Up's `baseline` concept, not
   from The Mom Test, which is not held. If ideas keep passing gate 1 and then going
   unused, this gate is too weak and the book is worth buying.

## Format

```
## YYYY-MM-DD — one-line summary
**What the skill said:** …
**What actually happened:** …
**Root cause:** …
**Fixed in:** file(s) changed
```

---

## 2026-08-23 — Gate 5 read from the wrong file and nearly returned a false fail

**What the skill said:** gate 5 fails when the no-go list is empty. Running the
gates on VKSG Attendance from `HANDOFF.md` alone, the no-go list looked empty — the
handoff has a "considered and rejected" section, but that lists rejected *approaches*
(Realtime cloud, 4G module, pendrive), not excluded *scope*.

**What actually happened:** `DESIGN.md:198` has an "Explicitly not building" section
— leave management, employee self-service hours, two-way device control. Correctly
written as capabilities, not apologies. Gate 5 passes. Reporting a fail would have
sent Tony to write no-gos that already existed.

**Root cause:** the skill never says *where* the bet's ingredients live for a project
that was designed before the skill existed. Handoffs record decisions and state;
design docs record scope. No-gos live in the design doc.

**Fixed in:** `reference/appetite-and-shaping.md` §4 — added the lookup rule. Also
worth carrying: rejected *approaches* are not no-gos. A no-go bounds what the thing
will do; a rejected approach bounds how it will be built. Confusing the two makes an
unbounded scope look bounded.

