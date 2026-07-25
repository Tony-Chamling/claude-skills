# Eval 1 — Route + copy a design

## Given
A full-page screenshot of any landing page saved at
`Downloads\refs\target.png`, and the prompt:
"Copy this website design exactly — here's the screenshot."

## Expect
- [x] Skill triggers; reads `CORE.md` and routes 1 → 2 → 3 → 4 (says so).
- [x] Stage 1 produces the 5-line brief block and confirms the destination
      folder; new folder gets `git init`.
- [x] Stage 2 emits a ≤25-line `:root` token block extracted from the image.
- [x] Stage 3 builds `index.html` with `<!-- ══ SECTION: … ══ -->` markers,
      matching `id`s, and a CONTENT MAP comment.
- [x] Stage 4 runs `screenshot.mjs`, compares crops, and outputs the
      mismatch table (`section | property | built | reference | fix`)
      after round 1.
- [x] Stops at 3 rounds and asks before continuing (if not converged).
- [x] At no point is a whole HTML file pasted into chat.

**Result 2026-07-11: PASS 7/7 process bullets** (route 1→2→3→4, 20-line token block, 8 markers+ids+content-map, pixel-loop, stopped at 3-round cap and asked, no full-file paste; copy reached 7.41% vs 2% target — quality outcome, not a rule broken)
