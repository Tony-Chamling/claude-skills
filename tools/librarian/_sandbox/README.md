# Sandbox — where all librarian work happens from 2026-08-16

Tony's standing rule: **"from now everything we do with office boy will be inside
sandbox."** It is not a preference. The librarian was wired straight into his live
environment, and that is precisely how a 4%-precision router got to interrupt real
work for 39 turns before anyone could prove it was wrong.

## The rule, in four lines

1. **Never touch `~/.claude/settings.json`.** No live hook, no `UserPromptSubmit`,
   no re-wiring "just to test it". Promotion to live is a separate, explicit step
   Tony authorises — never a side effect of an experiment.
2. **Every script runs with `-IndexDir` pointed here.** All three already take it,
   so this costs nothing:
   ```powershell
   $SB = "C:\Users\MIS Lakshman\.claude\skills\tools\librarian\_sandbox"
   .\build_index.ps1 -IndexDir $SB
   .\route.ps1       -IndexDir $SB -PromptOverride "some test prompt"
   .\score.ps1       -IndexDir $SB
   ```
3. **The live `~\.claude\index` is read-only to experiments.** Its `library.tsv` and
   `router_log.tsv` are evidence. An experiment that writes there has destroyed the
   baseline it was trying to measure against.
4. **Artifacts here are disposable** and gitignored. Delete the whole folder's
   contents any time; only this README and the .gitignore are tracked.

## The promotion gate — what "proven" means

Tony, 2026-08-16: *"will replicate the scenario inside Sandbox. will not go to
production until all the parameters are proven."* So "proven" needs a number, not a
feeling — otherwise a future session will argue itself into promoting something.

**Replay is already possible.** The log is schema v2 specifically so it can be
"replayed against any future weighting without recollecting": every line carries the
query tokens and the per-component hit counts. A candidate router can be re-scored
against all 39 real turns without waiting for new ones.

**Prove the yardstick BEFORE the router.** The current oracle asks *"did Tony open
this file?"* — but the whole point of the router is that he should not have to. It
scored `vault` 0/28 and `memory` 1/30, which is close to unmeasurable by
construction. Tuning the router against that oracle optimises for making Tony open
more files. Either fix the oracle or state its bias and carry a second signal.

| # | Parameter | Bar | Today |
|---|---|---|---|
| 0 | **Oracle validity** | a defensible answer to "was this record *useful*", not just "opened" | ✗ known-biased |
| 1 | Single-token fires (`n1t1`) | **0** — this is the actual defect | 34 of 66 |
| 2 | Precision | ≥25% on a fixed oracle, or the replacement's equivalent | 4% |
| 3 | Recall miss (silent but library used) | no worse than now | 9% |
| 4 | Sample size | ≥30 turns (`score.ps1 -MinTurns`) | 39 ✓ |
| 5 | Cost | ≤100 tokens/prompt, ≤1s latency | ~65 tok, ~707ms ✓ |
| 6 | Isolation | live `library.tsv` hash unchanged across the whole run | ✓ verified |

**Honest limit of replay:** the index drifts (199 records on 08-15, 201 on 08-16), so
a replay is not bit-identical to the original conditions. It is strong enough to
prove a *rule change* (does `d>=2` kill the single-token fires?) and too weak to
certify a precision figure to the percentage point. Say which of the two a given
result is.

**Nothing is promoted because it "looks better".** A candidate that improves
precision by dropping every fire has not improved anything — check row 3 before
celebrating row 2.

## This has already bitten once

`acceptance.ps1` called `route.ps1` against the real index directory, and the test
runs wrote themselves into the live `router_log.tsv` — contaminating the very log
being used to score the router. The fix at the time was to skip logging whenever
`-PromptOverride` is set. That patch is still in place and still correct, but it
treated the symptom: the real defect was that a test could reach live state at all.
This folder is the cure.

## What is still live, and why that is allowed

- **SessionStart → `build_index.ps1`** with no `-IndexDir`, so it writes the live
  `library.tsv`. ~11 tokens, keeps the catalogue fresh for `@librarian`. Benign and
  read-only from the session's point of view.
- **The `@librarian` subagent**, which costs nothing unless called by name.

Neither injects anything into a prompt. The router — the part that did — is off.
See the "Router DISABLED 2026-08-16" section in `..\HANDOFF.md` for the diagnosis,
the exact JSON to restore it, and the distinct-token fix it needs first.
