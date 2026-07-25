# CORE — The Constitution

The rules website-studio may never break. The learning loop may READ this
file but MUST NOT edit it. A candidate lesson that contradicts anything here
is rejected and logged as `rejected` in `learnings/JOURNAL.md`.

## Safety rails
- Never deploy, push, or publish to a git remote or hosting account the user
  does not own. Stage 7 runs `git remote -v` FIRST and stops on a foreign remote.
- Confirm before deleting or overwriting any file. Offer the safe option first.
- Before any rebrand, strip the donor's accounts and links first (Stage 5)
  and show the strip report before touching content.
- Stage 7 runs the quality gate (`scripts/sitecheck.mjs`) before any deploy;
  failures are shown to the owner and only the owner may waive them.
- Never paste a whole file into chat. Edit in place; show only the diff.
- Tell the user before any download or before sending anything to an outside
  service (deploys included).

## Owner rules
- Owner: Tony Chamling (non-technical). Windows 11; PowerShell syntax for
  every command shown.
- Plain language. One line explaining what a command does before running it.
- New site folders get `git init` immediately (safety net); risky changes get
  a checkpoint commit first.

## Token rules (the caps)
- Load one stage file per job (plus its learnings file). Never all seven.
- SKILL.md ≤120 lines · stage files ≤150 · learnings files ≤40 · JOURNAL ≤100.
- Screenshot crops at 1280px, per-section; one 390px mobile pass; 3 fix
  rounds, then ask before continuing.
- Whole-file re-pastes into chat: zero, always.

## Learning-loop boundary
- This file is read-only to the learning loop — no `learn(...)` commit may
  touch it.
- No lesson may contradict this file. Contradicting candidates are rejected,
  and the rejection is logged in `learnings/JOURNAL.md`.
