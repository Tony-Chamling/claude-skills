# How this playbook learns

*Moved out of SKILL.md on 2026-10-26 so SKILL.md stays short enough to survive compaction. Paths are from the skill folder.*


**Evidence, in order of weight:**
1. **Compound's forward track record:** `python compound_ops.py judges` (run from
   `market-tracker`). Always repeat its caveats. Never quote its numbers from memory —
   re-run it.
2. **The user's own closed trades:** `issues-log.md`.
3. **The books:** `reference/book-playbooks.md`. New books are distilled with `book-forge`,
   never read into a session.

**Where findings live:** `reference/evidence-ledger.md`. Every measurement that bears on a
rule goes there, dated, with its sample size, the command that re-runs it, and a status
(SETTLED / OPEN / REJECTED). Numbers are point-in-time and always dated. A number in a
doc goes stale quietly, so re-run before relying on one.

**The bar — a rule changes only when ALL of these hold:**
- The test and its pass mark were written in the ledger **before** looking at the result.
- It uses forward data, benchmarked to the Nifty over the same holding periods.
- Each side has **n ≥ 30 settled**, and the two sides differ **only** in the rule being
  tested. A comparison confounded with another change is OPEN, not a verdict (see E2).
- It holds in more than one market regime, or the rule is explicitly limited to one.
- It never tunes weights to fit past returns.

A result that fails the bar stays **OPEN**, with what would settle it. A rejected idea
stays in the ledger with its reason, so it isn't re-pitched. **Settled refusals** (for
example tuning weights, E8) stay refused unless the user explicitly overturns one. If
they ask, say what the evidence shows and that the refusal is settled, and let them
decide. Record their call in the ledger as theirs.

**When the loop runs:**
- The user reports a closed trade → log it in `issues-log.md` first.
- "Review the playbook" / "is it working?" / every 5 logged trades / any passed re-check
  date → run `judges`, read the issues log, walk the ledger's OPEN items, and propose
  only the changes that clear the bar.
- When a rule changes → edit SKILL.md (or the reference file that holds the rule), add a row to the ledger's change log, and bump
  the version line at the top.
- **Before and after ANY edit to this skill** → the `tester` agent runs
  `evals/evals.json` and the score goes into the ledger's change log. A change that
  lowers the score is reverted or fixed before it ships. When a real question exposes a
  gap, add it as a new eval first, so the gap can't quietly come back.
