# Issues Log

Where this skill's advice turned out wrong in practice, or the source material was
superseded.

**Why this file exists.** Corrections normally overwrite the reasoning that
produced them — you end up with a document that's right but gives no clue which
parts were hard-won and which were obvious. That distinction matters, because the
hard-won ones are the ones you shouldn't casually overrule. This log keeps the
reasoning alongside the correction, at the cost of one line.

**How to use it.** When a rule from this skill fails against a real VKSG process —
a task put in the wrong system, a rollout that didn't take, a threshold that proved
wrong at this scale — append an entry here **and** fix the relevant reference file in
the same pass. A stale rule is worse than a missing one, because it gets trusted.

## Format

```
## YYYY-MM-DD — one-line summary
**What the skill said:** …
**What actually happened:** …
**Root cause:** …
**Fixed in:** file(s) changed
```

---

## 2026-08-22 — Distilled. Two of the four systems are thin in the source, and that is stated rather than padded

**What the skill said:** n/a — this records the known gaps at creation, so a future
session does not mistake absence for coverage.

**What actually happened:** the four-category framework is complete and precise for
**Delegation Sheet** and **FMS** — triggers, roles, thresholds, rollout sequence and
failure modes are all in the material. **Checklists** and **PMS** have their category
definition and trigger only. The Checklists deep-dive was scheduled for 2026-05-29
and the flowchart review for the same date; neither is in these four PDFs.

**Root cause:** the sources are workshop *summaries* covering the sessions of
2026-05-02 and 2026-05-22, plus two strategic blueprints. The deep-dive sessions
happened after them, or were not summarised.

**Fixed in:** `reference/system-selection.md` — both gaps are named in place rather
than filled with plausible-sounding invention. If the 2026-05-29 material ever turns
up, this is a **fold-in**, not a rebuild: run `book-forge` in Fold-in mode against
this skill so the existing structure and any accumulated corrections survive.

**Worth noting for whoever picks this up:** the material has direct, unflattering
things to say about systems already running at VKSG — that Looker Studio can hurt
adoption, and that an unused system is a habit-stacking failure rather than a build
failure. Those are the source's positions, recorded because they are useful, not
because they have been tested here. Test them before acting on them, and log the
result.
