# Scoring rubric (Step 6 reference)

The recommendation must be **reproducible** — same quotes in, same winner out. Score with an
explicit weighted matrix, not a gut call. Show the matrix in the artifact so the decision is defensible.

## Dimensions, weights, and 0–5 scale

| Dimension | Weight | 0 | 3 | 5 |
|---|---|---|---|---|
| **Total cost** (5-yr TCO, landed) | 0.35 | most expensive / vague | mid-pack | lowest credible TCO |
| **Trust** (vetting, GSTIN, age, reviews) | 0.25 | red flags / GSTIN fail | mixed / thin presence | clean, established, verified |
| **Terms** (payment, warranty, support SLA) | 0.25 | worst / silent | average | best in the set |
| **Risk** (single points of failure, support quality) | 0.15 | high, unmitigated | some, manageable | low, buffered |

Weighted score = Σ (dimension score × weight). Max 5.0. Rank vendors by it.

**Cost scoring uses 5-yr TCO, not headline price** — that's the whole point of Step 3. A cheaper
headline with a broken GSTIN or ghost-support history should *lose* on Trust/Risk even if it wins Cost.

## Guardrails on the weighted number
- **GSTIN checksum fail** (from `scripts/gstin_check.py`) caps Trust at 0 and forces a prominent flag —
  a fabricated GSTIN is a hard signal, not a deduction to average away.
- Don't let a 0.1 score gap masquerade as a clear win. If the top two are within ~0.3, treat it as
  **close**: name the runner-up and the exact condition under which they'd win
  (e.g. "if on-site response within 4h is a hard requirement and Vendor B won't commit to it in writing,
  switch to Vendor A").
- Never default to cheapest. State the winner and why in two crisp sentences.

## Adjust weights if the user gave priorities
If the user said cash flow is tight, or uptime is critical, or they've been burned on support before,
shift weights accordingly and **say you did** (e.g. "bumped Risk to 0.25 because you flagged past
support failures"). Default weights above otherwise.
