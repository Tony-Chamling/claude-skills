# Issues Log — the playbook's feedback loop

Two kinds of entry live here, and nothing else changes the playbook.

1. **Applied decisions.** Every time a rule from this skill is used on a real decision —
   an audit finding, a vendor negotiation, a hire, a partner deal, a department-head
   review — one row. Worked or failed, both get logged.
2. **Corrections.** Any time a rule is found to misstate the text (wrong citation,
   wrong number, a "→ Today" line presented as Kautilya's own words), one row — and the
   reference file is fixed **in the same pass**. A stale rule is worse than a missing one,
   because it gets trusted.

**Why this file exists.** Corrections normally overwrite the reasoning that produced
them, leaving a document that is right but gives no clue which parts were hard-won.
Kautilya's own method is the same: he states the earlier teachers' view, then his
verdict and the reason. Keep the reason.

**Review ritual:** after every 5 applied decisions (or when asked "review the Kautilya
log"), look for patterns — the same rule failing 3 times is a rule to rewrite, and a
"→ Today" mapping that keeps not fitting is a mapping to drop. Rules enter this skill
only from the text itself or from logged outcomes, never from vibes.

---

## Applied decisions

| # | Date | Situation (one line) | Rule used (file + Book.Ch) | What happened | Lesson |
|---|---|---|---|---|---|
| — | — | — | — | — | *Nothing logged yet — the first real use starts the loop* |

## Corrections

| Date | File | What was wrong | Evidence (source line / Book.Ch) | Fixed how |
|---|---|---|---|---|
| 2026-09-15 | reference/contracts-disputes.md, Decision rule 6 | Said a custodian who pledges, sells or loses a deposit owes "4x" — dropped the separate fine; the file's own body had it right | Source lines 8088-8090 (III.12): restore four times the value AND a fine of five times | Rule rewritten to "restore 4x the value and a fine of 5x"; all numeric Decision-rules lines in every file swept against their bodies and the source for the same omission (found by the Stage 4 tester) |

| 2026-09-16 | reference/deciding-under-doubt.md, Decision rule 5 | Said "withholding dues" where VIII.3's vice is the broader "abuse of money" — a paraphrase narrowed the text without a → Today marker | Source line 14423: "Abuse of money means gifts, exaction, loss or abandonment of money" | Rule reworded to "abuse of money (gifts, exactions, losses)"; found by the Stage 4 round-2 tester |

## Patterns spotted (filled during reviews)

*None yet — needs at least 5 applied decisions.*

## Rule changes made from this log

| Date | File + rule | Kind (→ Today / cited rule) | Why (log rows, source line, or law) |
|---|---|---|---|
| — | — | — | *None yet* |

## Freshness checks (→ Today lines vs current law and practice — quarterly)

Only modern references are checked here; what the text says does not age. Check against primary
sources (the Act, the CBIC/CBDT circular, the regulator's page), not summaries.

| Date | Area checked (GST, TDS, labour codes, Contract/Limitation, BNS/BSA, DPDP, SEBI, Competition) | Files touched | Result |
|---|---|---|---|
| 2026-09-15 | Baseline — references as written at build | all reference files | Not yet independently re-checked; first quarterly check due 2026-12 |

## Verification runs

Every edit to the skill ends with `python scripts/verify_all.py`. Record runs that changed something.

| Date | Result | Notes |
|---|---|---|
| 2026-09-15 | PASS, 10 warnings | Build complete: self-tests pass; 14 .md files, 0 copied runs of 12+ words; all SKILL.md links resolve; coverage 114/114 chapters with A-grade lessons cited. Warnings: SKILL.md 16.3 KB, case-drills 16.5 KB, leadership-judgement 16.6 KB; text-map and leadership name not-in-translation terms on purpose. Stage 4 tester launched. |
