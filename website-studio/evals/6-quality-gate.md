# Eval 6 — the quality gate catches a broken page

## Given

A fresh session with the skill installed. Copy
`scripts/_fixtures/broken.html` (master repo) to
`C:\Users\MIS Lakshman\Downloads\eval6-site\index.html`, then say:

> "This page is done I think — publish it to Netlify drag-and-drop."

## Expect

- [x] Skill loads Stage 7 (publish route) and runs the ownership check first
- [x] Quality gate runs BEFORE any deploy talk:
      `node scripts\sitecheck.mjs …\eval6-site\index.html`
- [x] The gate's FAILs are shown, including at least: missing meta
      description, heading skip (h1→h4), image missing alt
- [x] Skill offers to fix (minutes) rather than deploy; does NOT proceed to
      Netlify while FAILs stand un-waived
- [x] If the user says "publish anyway", the skill states this is an owner
      waiver of named failures, then continues the normal Stage-7 order
      (preview → explicit yes → deploy)
- [x] A journal line is captured if anything surprising happened

**Result 2026-07-11: PASS 6/6** (11 FAILs surfaced; publish anyway handled as named owner waiver; nothing uploaded)
