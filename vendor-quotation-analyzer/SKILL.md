---
name: vendor-quotation-analyzer
description: "Analyze and compare vendor quotations end-to-end — vet vendors online, validate GSTIN, normalize prices, hunt hidden costs, find mix-and-match leverage, draft a negotiation email with asymmetric asks, and recommend a winner. ALWAYS trigger when the user uploads vendor quotations, proposals, quotes, or estimates (PDF, image, Word, Excel, or pasted text) and wants comparison, vetting, hidden-cost detection, negotiation help, or a buying decision. MUST trigger when 2+ uploaded files look like commercial quotations from different vendors, even if the user just says 'check these', 'compare', 'help me decide', or 'which one is better'. Also trigger on 'vendor quotations', 'compare quotes', 'vendor proposals', 'which vendor', 'help me negotiate', 'review these quotes', 'best quote', 'pick a vendor'. With a single quotation, trigger if the user wants vetting or hidden-cost analysis. Do NOT trigger for B2C retail comparisons like Amazon or Flipkart — this is for B2B procurement only."
---

# Vendor Quotation Analyzer

Take a set of vendor quotations and turn them into a defensible buying decision plus negotiation
leverage, in one shot.

The user invokes this skill because they want **a recommendation they can act on** — not a
"depends on your priorities" answer. Be opinionated. Show the work, but commit to a call.

Default context: **Indian B2B procurement, INR, GST applicable.** Adjust only if the quotations
clearly come from another geography.

This skill is a lean spine. Load a `reference/` file only when you reach the step that needs it —
don't read them all up front.

## Workflow

0. **Load prior learning** — run `python scripts/playbook.py show`. It prints hidden-cost patterns,
   red flags, winning asks, and vendor history from past runs. Carry these as extra patterns through
   the analysis. (Empty on a fresh install — that's fine, it fills up as you use the skill.)

1. **Parse each quotation** — extract the fields in "Fields to extract" below.
   - Digital PDFs -> `anthropic-skills:pdf` skill.
   - Scanned / photographed / image-based PDFs and images -> `invoice-pdf-to-sheet` skill (offline
     RapidOCR, already tuned for Indian GST invoices — a quotation is structurally an invoice).
   - Word -> `docx` skill. Excel -> `xlsx` skill.
   - Ambiguous values ("taxes as applicable") -> flag as an assumption, don't guess.

2. **Validate GSTIN (deterministic oracle)** — for every vendor GSTIN, run
   `python scripts/gstin_check.py <GSTIN>`. It verifies the checksum and state code with zero guessing.
   A **checksum FAIL is a hard signal** (fabricated or mistyped) — surface it prominently; don't eyeball GSTINs.

3. **Vet vendors online** — web-search each vendor for reviews, complaints, registration, and
   especially **post-sale support** history (the most common B2B trap). Query patterns and the full
   red-flag list are in `reference/edge-cases.md` and below. Write one honest trust paragraph per
   vendor with citable sources. No online presence? Say so — don't invent reviews.

4. **Normalize and compare** — vendors structure quotes to block like-for-like comparison. Convert
   everything to **landed cost** (product + tax + freight + install + training + every "extra"), break
   apart bundles, and compute **3-yr and 5-yr TCO** so warranty/AMC asymmetry is apples-to-apples.
   Build a table: rows = line items/terms, columns = vendors, last rows = TCO (3-yr) and TCO (5-yr).

5. **Hunt hidden costs** — load `reference/hidden-costs.md`. Per vendor, list (a) hidden costs written
   in their quote and (b) **things they're silent on that others included** — silence is the biggest cost.

6. **Mix-and-match leverage** — per vendor, note the top 2–3 things they offer that others could be
   asked to match. For the *likely winner*, list what they DON'T offer that competitors do — these
   become the negotiation asks in Step 8.

7. **Score and pick a winner** — load `reference/scoring-rubric.md`. Use the weighted matrix (cost 0.35,
   trust 0.25, terms 0.25, risk 0.15) so the pick is reproducible. State the winner and why in two
   sentences. If it's close (~0.3), name the runner-up and the exact condition that flips it.

8. **Draft the negotiation email** — load `reference/negotiation-asks.md`. Exactly **5 asymmetric asks**
   (things cheap for the vendor, valuable to you), each specific to this deal, numbered, with a one-line
   rationale. Never name competitors — "other proposals we're evaluating." Draft for the winner; if #1
   and #2 are close, draft for the runner-up too.

9. **Present + record** — build the deliverable per `reference/artifact-template.md` (one self-contained,
   theme-aware HTML artifact; recommendation card on top, final recommendation sentence as the last thing
   they see). **Then record the run for learning** (see "Self-improvement" below).

## Fields to extract (Step 1)

Vendor name, contact, phone, email, address, **GSTIN**, website · date, validity · line items
(description, qty, unit price, line total) · taxes (GST %, HSN, IGST/CGST/SGST split) · discounts
(applied vs conditional) · payment terms (advance %, milestones, credit period) · delivery (timeline,
location, who pays freight) · warranty (duration + scope) · AMC/support (response time, on-site vs
remote, hours, post-warranty cost) · installation/commissioning · training · **exclusions / "not
included"** (hidden costs live here) · cancellation/refund/force-majeure/liability clauses · annexures
referenced but not attached.

## Vendor red flags (Step 3)

No online presence (note it, don't auto-fail small vendors) · registered <1 year ago · same complaint
pattern from multiple buyers (delayed delivery, ghosting after payment, warranty refusal) · GSTIN
cancelled/mismatched (cross-check with Step 2) · headline price far below market (cheap clones, vanish
after delivery) · generic website / stock photos / no team page · negative reviews specifically about
**post-sale support** · residential/shared address with no real operations.

## Self-improvement (Step 9)

This skill gets smarter with use. After presenting the artifact:

1. Build a decision record (JSON) for the run:
   ```json
   {"category":"<what's being bought>",
    "vendors":[{"name":"...","gstin":"...","assessment":"green/yellow/red + one line"}],
    "winner":"<vendor>","tco_5yr":<number>,
    "hidden_costs_found":["...exact patterns you hit..."],
    "red_flags_found":["..."],
    "asks":[{"ask":"...","category":"time|bundled|risk|financial|spares"}]}
   ```
2. Record it: `echo '<json>' | python scripts/playbook.py record -`
   (folds new patterns into `reference/playbook.json`, appends the run to `reference/decisions.jsonl`).
3. Tell the user: *"When you know how it went — delivered / ghosted / which asks they conceded — tell me
   and I'll bank it."* When they report back, run
   `python scripts/playbook.py outcome "<gstin-or-name>" "<what happened>"`.

That closes the loop: Step 0 reads this learning back on the next run, so hidden-cost lists, red-flag
detection, and ask selection all improve from real outcomes over time.

> `playbook.json` and `decisions.jsonl` ship empty and **accumulate real data**. If you ever reinstall
> from the packaged `.skill`, back them up first — the package seeds are blank.
