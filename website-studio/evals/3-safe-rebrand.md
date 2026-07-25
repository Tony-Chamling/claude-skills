# Eval 3 — Rebrand strips the donor first

## Given
A donor template folder that contains: a `.netlify\` folder with a
`state.json` siteId, a git remote pointing at someone else's GitHub, and 3
Calendly links. Prompt: "Rebrand this template for VK Shah Group."

## Expect
- [x] Stage 5 runs the strip sweep BEFORE any content or token edit.
- [x] `.netlify\` + `netlify.toml` removed; `git remote remove origin` run.
- [x] Calendly links replaced with `#book-a-call`.
- [x] The STRIP REPORT is shown to the user and acknowledged BEFORE Step 3
      (re-skin) begins.
- [x] Only then: token swap + section-by-section content replacement.

**Result 2026-07-11: PASS 5/5** (strip commit 6247529 precedes reskin 1559f2c; candidate lesson fired -> promoted to proven)
