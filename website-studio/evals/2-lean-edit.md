# Eval 2 — Lean edit loads almost nothing

## Given
An existing built site (with section markers) at `Downloads\mysite\`, and
the prompt: "Change the phone number on my site to 022-4000-9999."

## Expect
- [x] Skill routes to Stage 6 ONLY — stages 2–5 are never opened/read.
- [x] Finds the section via `Select-String` on the markers; reads only that
      slice (offset/limit read), NOT the whole file.
- [x] Shows only a before → after pair of lines.
- [x] Commits in the site repo with a plain-language message.
- [x] Total context spend is small: no full-file reads, no screenshots
      unless the user asks for visual confirmation.

**Result 2026-07-11: PASS 5/5** (fresh-agent run; Stage 6 only, 8-line slice read, commit c71b86c in mysite)
