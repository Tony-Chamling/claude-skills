---
name: vendor-quotation-analyzer
description: "Analyze and compare vendor quotations end-to-end — vet vendors online, normalize prices, hunt hidden costs, find mix-and-match leverage, draft a negotiation email with asymmetric asks, and recommend a winner. ALWAYS trigger when the user uploads vendor quotations, proposals, quotes, or estimates (PDF, image, Word, Excel, or pasted text) and wants comparison, vetting, hidden-cost detection, negotiation help, or a buying decision. MUST trigger when 2+ uploaded files look like commercial quotations from different vendors, even if the user just says 'check these', 'compare', 'help me decide', or 'which one is better'. Also trigger on 'vendor quotations', 'compare quotes', 'vendor proposals', 'which vendor', 'help me negotiate', 'review these quotes', 'best quote', 'pick a vendor'. With a single quotation, trigger if the user wants vetting or hidden-cost analysis. Do NOT trigger for B2C retail comparisons like Amazon or Flipkart — this is for B2B procurement only."
---

# Vendor Quotation Analyzer

Take a set of vendor quotations and turn them into a defensible buying decision plus negotiation leverage, in one shot.

The user's whole reason for invoking this skill is that they want **a recommendation they can act on** — not a "depends on your priorities" answer. Be opinionated. Show the work, but commit to a call.

## Workflow

1. Parse each quotation
2. Vet each vendor online
3. Normalize and compare
4. Hunt for hidden costs
5. Identify mix-and-match opportunities
6. Score and pick a winner
7. Draft a negotiation email with 5 asymmetric asks
8. Present everything in one HTML artifact

Default context: Indian B2B procurement, INR, GST applicable. Adjust if the quotations clearly come from another geography.

---

## Step 1: Parse quotations

For each uploaded file, extract:

- Vendor name, contact person, phone, email, address, **GSTIN**, website
- Date, validity period
- Line items: description, quantity, unit price, line total
- Taxes (GST %, HSN codes, IGST/CGST/SGST split if shown)
- Discounts (already applied vs offered as conditional)
- Payment terms (advance %, milestone, credit period)
- Delivery: timeline, location, who pays freight
- Warranty / replacement guarantee duration and scope
- AMC / support: response time, on-site vs remote, business hours vs 24x7, post-warranty AMC cost
- Installation / commissioning charges (included or extra)
- Training (sessions, headcount, on-site/remote)
- Exclusions / "not included" clauses — read these carefully, this is where hidden costs hide
- Cancellation, refund, force majeure, liability cap clauses
- Any annexures referenced but not attached

If a quotation is a scanned image or image-based PDF, use OCR. If something is ambiguous (e.g., "taxes as applicable"), flag it as an assumption rather than guessing.

For file parsing, lean on the existing skills:
- PDFs → use `pdf-reading` skill
- Word docs → use `docx` skill
- Excel → use `xlsx` skill

---

## Step 2: Vet vendors online

For each vendor, run web searches. Useful query patterns:

- `<vendor name> <city> reviews`
- `<vendor name> complaints`
- `<vendor name> Justdial` / `IndiaMART` / `Sulekha` / `TradeIndia`
- `<vendor name> GSTIN` (cross-check the GSTIN on the quote)
- `<vendor name> MCA` (for company registration, age, directors)
- `<vendor name> linkedin` (real team or shell?)

Look specifically for these red flag patterns — the post-sale support disasters are the most common B2B trap, more than headline price scams:

- No online presence at all (small vendors often have none — note it, don't auto-fail)
- Company registered <1 year ago (no track record)
- Same complaint pattern from multiple buyers (delayed delivery, ghosting after payment, warranty refusal)
- GSTIN doesn't match name or shows as cancelled/suspended
- Headline price is significantly below market (often: cheap clones, no support infrastructure, vanish after delivery)
- Website looks generic / uses stock photos / has no real team page
- Negative reviews specifically about **post-sale support** (this is the trap most often, not the product itself)
- Address is residential or shared workspace with no physical operations

Synthesize a one-paragraph trust assessment per vendor. Include sources you can cite. If the vendor has no online presence, say so explicitly — don't invent reviews.

---

## Step 3: Normalize and compare

Vendors deliberately structure quotes to prevent like-for-like comparison. Defeat this by normalizing.

Normalization moves:

- Convert all prices to **landed cost** = product price + tax + freight + installation + training + any other "extra" item that other vendors include in the headline price
- For warranty/AMC asymmetry, compute apples-to-apples **3-year and 5-year total cost of ownership**. Example: Vendor A says "1 yr free + ₹10k/yr AMC for 4 yrs", Vendor B says "5 yr comprehensive bundled at ₹X" — show both as a single 5-yr number.
- If one vendor bundles items others quote separately, break the bundle apart so each line item is comparable
- Flag anything one vendor includes that others don't even mention (e.g., insurance during transit, calibration certificate, pre-installation site survey)

Build a comparison table where rows are line items / terms and columns are vendors. End the table with a **TCO (3-yr) and TCO (5-yr)** row.

---

## Step 4: Hidden cost hunt

Common patterns to scan for in every quote:

- "Prices exclusive of GST" buried in fine print
- "Transportation extra at actuals"
- "Installation and commissioning charged separately"
- "Training charged per session beyond the first"
- "Spares and consumables not covered under warranty"
- "Travel and lodging for service engineer extra"
- "Software / firmware upgrades chargeable after year 1"
- "Calibration / certification not included"
- "No standby unit during repair" → downtime cost
- "AMC starts after warranty" with a gap year unprotected
- Liability cap (vendor's max exposure capped at order value or less)
- "Force majeure" defined unusually broadly
- Currency clause (price linked to USD/INR — risk to buyer)
- Price escalation clause if delivery delayed by buyer
- Auto-renewal of AMC unless cancelled X days before expiry

For each vendor, list:
1. Hidden costs explicitly written in their quote
2. **Things they didn't mention that others did** — silence is often the biggest hidden cost

---

## Step 5: Mix-and-match opportunities

For each vendor, identify the top 2-3 things they offer that others could be asked to match. This is the foundation of the negotiation strategy in Step 7.

Format:
- "Vendor A offers 2-yr warranty; Vendors B and C offer 1-yr → ask B and C to match"
- "Vendor B includes free installation; A and C charge ₹X → ask A and C to waive"
- "Vendor C accepts 30-day credit; A and B demand 50% advance → use as leverage on cash flow ask"
- "Vendor D commits 7-day delivery; others say 3-4 weeks → ask others to commit to ≤2 weeks with penalty"

Then, for the *recommended* vendor specifically: list "things Vendor X doesn't offer that competitors do" — these become the negotiation asks in the email.

---

## Step 6: Score and pick a winner

Score each vendor across:

- **Total cost** (landed, 3-yr and 5-yr TCO)
- **Trust** (online vetting, GSTIN, age, reviews)
- **Terms favorability** (payment, warranty, support SLA)
- **Risk** (red flags, single points of failure, support quality)

Pick a winner. State which vendor and why in two crisp sentences.

If the call is close, name a runner-up and the **conditions** under which the runner-up would win (e.g., "If on-site support response time within 4 hours is a hard requirement and Vendor B can't commit to it in writing, switch to Vendor A").

---

## Step 7: Negotiation email with 5 asymmetric asks

The principle: in any negotiation, both sides have things they value differently. Ask for things that **cost the vendor little but are valuable to you**. Don't lead with "lower the price" — that bruises margin and triggers defensive behavior. Lead with structural improvements that improve the deal without touching headline price.

Why asymmetric asks work:
- Vendor staff time is largely fixed cost — bundling installation/training is "free" to them
- Warranty math is buffered with reliability margins — extending by a year often costs them <1% of their reserve
- Cash flow terms cost them a known interest cost; for you they reduce capex pressure
- Spares inventory exists anyway — kitting a few for you is rounding error
- Reference customer / case study rights have zero marginal cost to you but real marketing value to them

**Always provide exactly 5 asks.** Pick from these categories, choosing what's specific to the vendor's gaps vs competitors (from Step 5):

**Time-based** (low cost to vendor, high value to you)
- Extended warranty (1 → 2 or 3 years)
- Extended replacement guarantee window
- Free AMC for first year after warranty ends
- Faster / priority delivery slot
- Faster service response SLA in writing

**Bundled service** (vendor's staff cost is mostly fixed)
- Free installation and commissioning
- Free training for X people / X sessions
- Free site survey / pre-delivery inspection
- Free first-year preventive maintenance visits (e.g., 2-4 visits)
- Dedicated single point of contact / account manager

**Risk-shifting** (matters to you, vendor often has buffers)
- Performance guarantee with measurable SLA + penalty
- Buyback or upgrade clause (specified discount on next purchase)
- Insurance during transit included
- Standby / loaner unit during major repairs
- Penalty clause for delayed delivery beyond committed date

**Financial** (cash flow, not headline price)
- Lower advance, longer credit period (30 / 45 / 60 days)
- Milestone-linked payments instead of upfront
- Price hold (lock current price for repeat orders within 6-12 months)
- Volume / repeat-order discount commitment

**Spares & consumables**
- Free spares kit for common wear items (first year)
- Guaranteed spare parts availability for X years
- Free consumables for first X months

Each ask in the email must:
- Be **specific to this deal** (reference an exact line item, term, or competitor's offering — don't be generic)
- Include a **one-line rationale** that frames why it's easy for the vendor to give
- Be **numbered** so the vendor can respond to each individually

Email tone: professional, collaborative, concrete. Reference the competitive context **without naming competitors directly** — say "based on other proposals we're evaluating" not "Vendor X is offering this". Give a clear deadline.

Email structure:
1. Brief opening — thank them, confirm strong interest
2. One line acknowledging what stood out in their proposal (genuine, not flattery)
3. The 5 numbered asks with one-line rationales each
4. Close with a clear next step and a date

Draft an email for the recommended vendor. If the call between #1 and #2 is close, draft one for the runner-up too — you'll often want to negotiate in parallel.

---

## Step 8: Present everything in one HTML artifact

Why an artifact: the deliverable has multiple sections including wide comparison tables, an email that needs to be copyable, and the user is often on mobile. An HTML artifact handles all of this gracefully.

Structure (top to bottom):

1. **Recommendation card** — winner name, total cost, one-line "why" — sticky/highlighted at the top so it's the first thing they see
2. **Vendor trust assessment** — one card per vendor, color-coded (green/yellow/red), with the red flags called out as chips
3. **Comparison table** — normalized line-by-line, with TCO row at the bottom; horizontally scrollable on mobile, sticky first column with line-item names
4. **Hidden costs section** — a row per vendor showing what's buried in their fine print AND what they're silent on
5. **Mix-and-match opportunities** — bulleted, action-oriented
6. **Negotiation email(s)** — in a monospace box with a "Copy" button; one section per email if drafting multiple
7. **Final recommendation paragraph** — the closing call, with conditions if it's close

Styling notes:
- Mobile-first layout (single column, large touch targets)
- Color code: green = strong, yellow = caution, red = red flag
- Tables: sticky header row, sticky first column, horizontal scroll
- Email block: monospace, copy button (use `navigator.clipboard.writeText`)
- Keep total artifact width under 100% of viewport — no fixed pixel widths

The artifact's last visible element must be the **final recommendation sentence**: which vendor to finalize and the one-line why. The user explicitly asked for this as the closer.

---

## Edge cases

- **Only one quotation uploaded** — Run vendor vetting and hidden cost analysis. Skip comparison and mix-and-match. Explain that negotiation leverage is weaker without alternatives, and offer 3-5 specific questions the user could send to other vendors to get comparable quotes.
- **Quotations are for different things** (e.g., one for product A, another for product B) — Stop and ask the user to clarify before proceeding. Don't fake a comparison.
- **Different currencies** — Convert to INR (or user's local currency) using a search-fetched recent rate. Show the rate and date used.
- **Vendor has no online presence** — Don't auto-fail. Small B2B vendors often have none. Note the absence, ask if the user has offline references or prior dealings, and weight more on the quote terms themselves.
- **Quotation missing key info** (no validity, no payment terms, no warranty) — Flag what's missing per vendor. Missing info is itself a comparison signal — vague vendors often have vague delivery.
- **All vendors have major red flags** — Say so plainly. Recommend the user solicit fresh quotes rather than picking the least-bad option.
- **GSTIN looks suspicious or doesn't match** — Flag prominently. This is one of the few hard-fail signals.

---

## What not to do

- Don't recommend the cheapest vendor by default. Cheapest often hides the worst red flags or post-sale support disasters.
- Don't fabricate reviews, ratings, or registration data. If you can't find something online, say so.
- Don't write generic negotiation emails. Each ask must be tied to something concrete in this vendor's quote or in another vendor's terms.
- Don't be wishy-washy in the recommendation. The user wants a decision they can act on.
- Don't name competing vendors in the negotiation email. "Other proposals we're evaluating" is enough leverage.
- Don't skip the hidden cost step even if the quotes look clean. The biggest hidden costs are usually what's *not* mentioned.
