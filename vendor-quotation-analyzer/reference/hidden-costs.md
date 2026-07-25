# Hidden-cost hunt (Step 4 reference)

Scan **every** quote for these, even the clean-looking ones. The biggest hidden cost is usually
what a vendor stays *silent* on, not what's in their fine print.

Before scanning, run `python scripts/playbook.py show` and treat the listed hidden-cost patterns
as extra items to check — those are the ones we've actually been burned by before.

## Written-in-the-quote patterns
- "Prices exclusive of GST" buried in fine print
- "Transportation extra at actuals"
- "Installation and commissioning charged separately"
- "Training charged per session beyond the first"
- "Spares and consumables not covered under warranty"
- "Travel and lodging for service engineer extra"
- "Software / firmware upgrades chargeable after year 1"
- "Calibration / certification not included"
- "No standby unit during repair" -> downtime cost
- "AMC starts after warranty" with a gap year unprotected
- Liability cap (vendor's max exposure capped at order value or less)
- "Force majeure" defined unusually broadly
- Currency clause (price linked to USD/INR -> risk shifted to buyer)
- Price escalation clause if delivery delayed by buyer
- Auto-renewal of AMC unless cancelled X days before expiry

## Output per vendor
1. **Hidden costs explicitly written** in their quote (quote the exact line + page).
2. **Silence gaps** — things other vendors included/mentioned that this one didn't.
   Silence is the biggest hidden cost: an un-quoted item becomes an invoice later.

When you finish the whole analysis, feed the confirmed patterns into the playbook via the
decision record (Step 9) so the list above effectively grows over time.
