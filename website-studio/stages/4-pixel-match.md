# Stage 4 — Pixel-Match QA

Prove the build matches the reference — with a measured score, not a
squint. This loop is the skill's objective verifier: its pass/fail numbers
are what let lessons become rules (see `learnings/README.md`).

## Copy this checklist

```
Pixel-Match Progress:
- [ ] Shoot the build (screenshot.mjs)
- [ ] Score vs reference (compare.mjs) — every pair ≤2%
- [ ] Fix failures (tokens first); re-shoot + re-score changed sections only
- [ ] Structural check: all sections present, in reference order
- [ ] Mobile pass (mobile.png, 390px)
- [ ] Quality gate green (sitecheck.mjs)
```

## The loop

1. **Shoot** — render the built page:

```powershell
# Full-page + per-section + mobile screenshots of the built page
node "C:\Users\MIS Lakshman\Downloads\website-studio\scripts\screenshot.mjs" "<site>\index.html" "<site>\_shots"
```

2. **Score** — measure before looking:

```powershell
# Scores every same-named pair; writes a red-hotspot -diff.png per pair
node "C:\Users\MIS Lakshman\Downloads\website-studio\scripts\compare.mjs" --dir "<site>\_shots" "<refs-folder>"
```

- Per-section reference crops exist → folder mode (above) pairs by name.
- Only one full-page reference → single pair:
  `node …\compare.mjs "<site>\_shots\full.png" "<reference>.png"`
- To localize a failure, read its `-diff.png` (red = mismatch) — never
  re-stare at both full images side by side.

3. **Fix** — smallest edits, tokens first, layout second. Re-shoot and
   re-score **only the failing sections**.

4. **Round cap: 3 rounds**, then STOP and ask the user whether to continue.
   Report the remaining scores (`Pricing 4.1%, Footer 2.6%`).

## Done =

- Every compared pair **≤2%**, AND
- structural check the differ can't do: all sections present, in the
  reference's order (one look at `full.png`), AND
- **mobile pass**: `mobile.png` (390px) — no overflow, cramped padding, or
  unreadable sizes, AND
- **quality gate**: `node …\sitecheck.mjs "<site>\index.html"` exits green
  (FAILs fixed; WARNs reported to the user).

## Evidence rule

A passed score line (`hero.png  diff 1.40%  PASS`) is exactly the proof the
learning engine's VERIFY step wants — quote it in the journal when a lesson
rides on this job.

## Token discipline

- Score first; open only failing crops' diff images.
- Never paste HTML into chat; name lines and show diffs.
- Screenshot crops at 1280px; one 390px mobile pass (CORE caps).

## Lessons

Check `learnings/4-pixel-match.md` before starting.
