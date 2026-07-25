# Edge cases & guardrails (reference)

## Edge cases
- **Only one quotation** — Run vetting + hidden-cost + GSTIN check. Skip comparison and mix-and-match.
  Say plainly that negotiation leverage is weak without alternatives, and offer 3–5 specific questions
  the user can send to other vendors to get comparable quotes.
- **Quotes are for different things** (product A vs product B) — Stop and ask the user to clarify.
  Don't fake a comparison.
- **Different currencies** — Convert to INR (or the user's local currency) using a search-fetched
  recent rate. Show the rate and the date used.
- **Vendor has no online presence** — Don't auto-fail; small B2B vendors often have none. Note the
  absence, ask if the user has offline references or prior dealings, weight more on the quote terms.
  Also check `scripts/playbook.py show` — we may already have history on this vendor.
- **Quotation missing key info** (no validity / payment terms / warranty) — Flag what's missing per
  vendor. Missing info is itself a signal — vague vendors often deliver vaguely.
- **All vendors have major red flags** — Say so plainly. Recommend soliciting fresh quotes rather than
  picking the least-bad option.
- **GSTIN suspicious or checksum fails** — Flag prominently; this is one of the few hard-fail signals.
  Run `python scripts/gstin_check.py <GSTIN>` — don't eyeball it.

## What NOT to do
- Don't recommend the cheapest by default — cheapest often hides the worst red flags or post-sale disasters.
- Don't fabricate reviews, ratings, or registration data. Can't find it online? Say so.
- Don't write generic negotiation asks. Each must tie to something concrete in this vendor's quote or a
  competitor's terms.
- Don't be wishy-washy. The user wants a decision they can act on.
- Don't name competing vendors in the negotiation email. "Other proposals we're evaluating" is enough.
- Don't skip the hidden-cost step even if quotes look clean. The biggest costs are what's *not* mentioned.
