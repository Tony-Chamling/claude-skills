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
| 1 | 2026-09-19 | Compound (the stock app) had per-trade ATR stops but nothing capping how much of the pot could be committed at once | deciding-under-doubt.md rule 9 — IX.1, leave a third or a fourth at base | Took the lighter figure: `RESERVE_PCT = 25.0` in `risk_check.py`, so capacity is computed out of 75%, not 100%. Capacity fell 5 names to 4 and money-at-risk 4.5% to 3.5%, with no change in the market. Shipped 19 Sep, still running 25 Sep at 168 open calls with the same capacity of 4. | **Outcome unknown and not yet knowable** — no drawdown has tested the reserve; only its COST is measured (one fewer position). A rule that pays off only in a crisis has to be logged when adopted, or it never gets logged at all. Resist writing "worked" here until a red week actually arrives. |
| 2 | 2026-09-19 | The app's "Live now" list sorted biggest-winner-first, so the positions needing a decision sat at the bottom of 160 rows where nobody scrolls | deciding-under-doubt.md rule 15 — IX.7, certain harm before doubtful gain | Both the risk script's section 5 and the browser table reordered to trouble-first, then closest-to-stop. 3 of 160 rows moved to the top. | The rule translated cleanly, but only HALF the "trouble" test can ever fire — the nightly job closes a stopped-out position before the file is written, so that clause matches 0 rows and the avoid-counter does all the work. **A text rule can be implemented faithfully and still be half-inert because of the pipeline beneath it.** Count what each clause actually matches on real data before believing the rule is live. |
| 3 | 2026-09-19 | The position sizer offered MTF (4x leverage, 18% p.a.) next to Delivery with nothing on screen marking it as borrowed money | deciding-under-doubt.md rule 11 — IX.4, repayable profit is no profit | Button relabelled "MTF (borrowed)". One word, no logic touched, no test asserts on it. | Cheapest application of the three and the only one seen every single time the panel opens. **A rule about the NATURE of money often lands as wording rather than arithmetic** — easy to skip for being too small to count, and it would have been the one that changed behaviour most often. |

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
| 2026-09-25 | PASS, 10 warnings — same 10 as the baseline | Run after logging the first three applied decisions; nothing in the skill's content changed. Surfaced a pre-existing defect in the tooling, fixed the same day — see the row below. |
| 2026-09-25 | PASS, 10 warnings, **exit 0 (was exit 1)** | **All three `scripts/` files printed to a cp1252 console without setting their own encoding — the only three in the library that didn't; nine other scripts already do.** In `verify_all.py` the WARN loop quotes raw `.md` text containing `→` and accented terms, so it raised `UnicodeEncodeError` AFTER every check had passed — `sys.exit(0)` never ran and **a healthy skill reported exit 1** (measured). The shape: *the path that reports a problem was the path that broke*, so the tooling could only fail when it had something to tell you. `coverage_audit.py:57` has the same bug on its NOT-CITED branch (dormant at 114/114 cited); `term_check.py:32` printed accented terms as mojibake, so it named a word the user never typed. Fixed by `sys.stdout/stderr.reconfigure(encoding="utf-8", errors="replace")` in all three, matching the house pattern; the `PYTHONIOENCODING=utf-8` prefix is gone from SKILL.md step 6 and both script docstrings. **Proven, not assumed:** sandboxed negative control — untouched copy PASS/0; a removed `## Decision rules` heading FAIL/1; a broken link to an accented filename FAIL/1 **with the accented name printed**; an added non-ASCII warning line raised warnings 10→11 at exit 0. No traceback in any case. Scope check: all 7 `open()` calls in these scripts already specified `encoding=` or `rb`, so reads were never at risk — output only. |
