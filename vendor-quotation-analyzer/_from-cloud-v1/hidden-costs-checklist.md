# Hidden-Cost & Fine-Print Checklist

Run this against every quote during normalization (Phase 1) and the hidden-cost hunt (Phase 2). For each item you find, report three things: **what it is**, **roughly what it could cost** (in money or risk), and **the exact question to put to the vendor**. The goal is to convert a vague "looks cheap" into a defensible landed cost, and to give the buyer specific things to push back on.

## Contents
1. Tax traps (GST / VAT)
2. Logistics & landed-cost traps
3. Quantity & unit traps
4. Time & escalation traps
5. Scope-exclusion traps
6. Ownership-cost traps (warranty, AMC, consumables)
7. Payment & risk traps
8. Presentation

---

## 1. Tax traps (GST / VAT)

The single biggest source of false "cheapness". Normalize every vendor to the same tax basis before comparing.

- **Inclusive vs exclusive.** One vendor quotes ₹100 "inclusive of GST", another quotes ₹100 "+ GST @18%" (= ₹118). Comparing the headline numbers makes the second look identical when it's 18% more. Always restate both on the same basis.
- **Registered vs unregistered (ITC eligibility).** If the vendor is GST-registered and the buyer can claim **Input Tax Credit**, the GST is recoverable, so the *effective* cost is the pre-tax price. If the vendor is unregistered or on the **composition scheme**, the buyer gets no ITC and the tax is a dead cost. Always check: does the quote show a GSTIN? Ask for it if missing. This can reverse the ranking.
- **Wrong rate / HSN.** A vendor quoting GST at 12% on goods that attract 18% has understated the invoice; the buyer pays the difference later or the vendor revises. Sanity-check the rate against the item type.
- **Interstate vs intrastate.** IGST (interstate) vs CGST+SGST (intrastate) net to the same total for an ITC-claiming buyer, but matters for cash flow and place-of-supply correctness.
- **Reverse charge (RCM).** Some services shift the GST liability to the buyer. The vendor's "low" price may exclude a tax the buyer must self-pay.
- **GST on freight/other lines.** Tax is sometimes applied to the goods but quietly added on freight or other charges too. Check the tax base.
- **Outside India:** the same logic applies to VAT/sales tax — recoverable input VAT for registered buyers, dead cost otherwise.

## 2. Logistics & landed-cost traps

- **"Freight extra" / "transport at actuals" / "to-pay basis".** An open-ended line that can be 2–10% of order value and isn't in the headline price. Ask for a capped freight figure or delivered (FOR-destination) pricing.
- **Ex-works vs FOR/delivered.** Ex-works (buyer arranges and pays transport) quotes look cheaper than delivered quotes for the same goods. Convert all to delivered-cost before comparing.
- **Packing & forwarding (P&F).** A separate 1–3% line, easy to miss.
- **Loading / unloading / handling.** "Unloading at buyer's site in buyer's scope" pushes labour cost onto you.
- **Transit insurance.** Either an added charge or, if "buyer's risk in transit", an uninsured exposure.
- **E-way bill / documentation.** Usually the seller's job for movement, but confirm who generates it; gaps cause detention and delay costs.

## 3. Quantity & unit traps

- **Unit-basis mismatch.** Per piece vs per box vs per dozen vs per kg vs per metre. Normalize ruthlessly — this is where order-of-magnitude errors hide.
- **Minimum order quantity (MOQ).** A low unit price tied to an MOQ larger than the buyer needs inflates the *effective* unit cost (you pay for units you won't use) or forces overstock and carrying cost.
- **Pack-size sleight of hand.** Quoting per 1000 when the rival quotes per 100 makes a number look 10× smaller at a glance.
- **Free-quantity dilution.** "100 + 10 free" is an effective unit price of total-cost ÷ 110, not ÷ 100 — but only if the buyer can actually use the extra 10.
- **Slab/tier pricing.** Price drops at higher volumes; check which slab each quote assumes and whether the buyer's real quantity qualifies.

## 4. Time & escalation traps

- **Quote validity.** "Prices valid 7 days" vs "valid 30 days" — a short window is leverage for the vendor and an escalation risk for the buyer. Note each.
- **Price-revision / escalation clause.** "Prices subject to change", "subject to raw-material/forex fluctuation" lets the vendor raise the price after you commit. Push for a firm-price window.
- **Lead-time slippage.** A cheaper quote with a 6-week lead vs a 1-week lead can cost far more in lost sales/downtime. Treat lead time as a scored criterion, not a footnote.
- **Forex clause (imports).** Prices "at prevailing exchange rate on date of dispatch" pass currency risk to the buyer. Ask for the rate to be fixed or capped.

## 5. Scope-exclusion traps

The vendor's price is low because work you assumed was included isn't. Common exclusions:

- **Installation / commissioning** ("supply only", "installation in buyer's scope").
- **Site preparation** — civil work, electrical, plumbing, foundation, cabling.
- **Training / handover.**
- **Accessories, fittings, cables, mounting hardware** listed as "optional" or simply absent.
- **Essential spares / starter consumables** not included.
- **Testing, calibration, certification, statutory approvals.**

For each exclusion, estimate the catch-up cost and fold it into landed cost — otherwise the "cheap" vendor wins on paper and loses in reality.

## 6. Ownership-cost traps (warranty, AMC, consumables)

For machinery, equipment, software, or services with a tail of running cost:

- **Warranty length and exclusions.** 1 year vs 3 years is real money. Read exclusions — "consumables and wear parts not covered" can hollow out a warranty.
- **AMC starting after warranty.** An annual maintenance contract that kicks in post-warranty is a recurring cost; include it in TCO over the horizon. Compare AMC as a % of equipment value.
- **Mandatory OEM consumables.** Cheap machine, expensive proprietary consumables/cartridges/reagents you're locked into — the classic "printer and ink" trap. Model the consumable run-rate.
- **Spare-parts availability and pricing**, response/turnaround SLAs, and whether service is in-house or subcontracted.

Always extend equipment comparisons to **total cost of ownership** over (say) 3 years, not just purchase price.

## 7. Payment & risk traps

- **High advance.** 50–70% advance ties up working capital and exposes the buyer if the vendor under-delivers. It also has a time-value cost vs a credit-period quote — the script converts this to a financing cost so it's comparable.
- **Retention / milestone terms** skewed in the vendor's favour.
- **One-sided penalty / liquidated-damages clauses** — the buyer is penalised for delay but the vendor faces no symmetric penalty for late delivery. Flag the asymmetry.
- **Bank charges, LC charges, statutory fees** — confirm who bears them.
- **Currency of payment** for imports, and who absorbs conversion/remittance costs.

## 8. Presentation

In the report, give each vendor a short "hidden costs & fine print" block. Lead with the items that have the biggest money or risk impact. Where you can, attach a rupee estimate or a range so the buyer sees the true gap between quotes. Turn every flag into a concrete ask the buyer can make ("request capped freight", "ask for GSTIN and confirm ITC", "push warranty to 3 years"). Specific and quantified beats a generic warning every time.
