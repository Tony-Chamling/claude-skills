# Artifact layout (Step 8 reference)

Deliver one **self-contained HTML artifact** (published via the Artifact tool). It has wide tables,
a copyable email, and the user is often on mobile — an artifact handles all three.

## Hard constraints (Artifact CSP)
- **Everything inline.** No external CSS, JS, fonts, images, or fetch/XHR — a strict CSP blocks them.
  Inline all styles/scripts; embed any image as a `data:` URI. System font stack only.
- **No horizontal page scroll.** Wide tables go inside their own `overflow-x:auto` container.
- **Theme-aware.** Style for both light and dark (`@media (prefers-color-scheme: dark)` +
  `:root[data-theme="dark"]`/`[data-theme="light"]` overrides).
- Copy button uses `navigator.clipboard.writeText`.

## Section order (top to bottom)
1. **Recommendation card** — winner name, 5-yr TCO, one-line "why." Sticky/highlighted at the very top.
2. **Vendor trust assessment** — one card per vendor, color-coded green/yellow/red, red flags as chips.
   Show the GSTIN check result (valid ✓ / FAILED ✗) as a chip here.
3. **Scoring matrix** — the weighted table from `scoring-rubric.md`: dimensions × vendors, weighted total row.
4. **Comparison table** — normalized line-by-line; **sticky header row + sticky first column**,
   horizontal scroll; last two rows are **TCO (3-yr)** and **TCO (5-yr)**.
5. **Hidden costs** — a row per vendor: what's buried in fine print AND what they're silent on.
6. **Mix-and-match opportunities** — bulleted, action-oriented.
7. **Negotiation email(s)** — monospace box with a Copy button; one section per email if multiple.
8. **Final recommendation paragraph** — the closing call, with conditions if it's close.

## Color code
green = strong · yellow = caution · red = red flag. Use the same three consistently across cards, chips, table cells.

## The closer
The artifact's **last visible element** must be the final recommendation sentence: which vendor to
finalize and the one-line why. That's the deliverable the user actually asked for.
