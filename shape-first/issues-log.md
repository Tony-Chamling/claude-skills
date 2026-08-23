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

_No entries yet. First real use will produce the first one._
