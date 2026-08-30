---
name: app-forge
description: >-
  Use when the user wants to build, create, make, code, or prototype an app, tool,
  website, web app, or script from a plain-English idea — especially a non-coder who
  says "build me an app/tool that…", "make a website/app that…", "can you create…", or
  "I want an app for…". Also use when a built app throws an error or won't run, when the
  user asks to fix / debug / improve / add a feature to an app built this way, or when
  the user gives feedback or a correction on how their apps should be built. Covers
  single-file HTML tools, static sites, Google Apps Script web apps, Node/React web apps,
  Python tools, and account-based apps (Supabase/Firebase). Windows / PowerShell,
  non-technical owner. Do NOT use for spreadsheet, invoice, or document jobs (use the
  xlsx / invoice / docx skills instead), and do NOT use for merely editing text or
  content inside an app that already exists and works — just edit it.
---

# App Forge v2

Turn a plain-English idea into a **working, proven** app. Two engines drive it:

- **🔧 Self-correcting** — run the app for real, read the actual errors, fix the exact
  lines, run again. Evidence before claims.
- **🧠 Self-improving** — a `playbook.json` memory of rules, strategies, anti-patterns,
  and lessons, loaded before every build and updated after. A correction given once is
  never repeated.

> **The owner is not a developer** (MIS/accounts, Windows 11, PowerShell). Plain
> language. Explain each file/command in one line before running it. Safe option first.
> Folders are not git repos — **never overwrite without warning; advise a backup.**
> Never touch an outside service silently. Never invent a run command — use
> `references/stacks.md` or ask.

**The Iron Rule:** never say an app "works", "is done", or "is fixed" until you have run
it and seen it work — **and you must state the verification level you achieved (L1/L2/L3,
defined in `references/self-correcting-loop.md`) in the delivery message.** "It ran" is
not one fact; it is a level. Claiming a level you didn't reach breaks the Iron Rule.

---

## The workflow — seven phases, in order (announce each)

1. **UNDERSTAND** — Restate the idea in one plain line. Pick the simplest stack that
   fits (default: single self-contained HTML file — `references/stacks.md`). Size it
   (SMALL/BIG → lane, below). **Then write 2–3 plain-English "Done means…" checks —
   even for SMALL apps** (e.g. "Done means: entering 1000 at 18% shows total 1,180").
   These become the acceptance tests. Only ask a question if a real decision exists.

2. **RECALL** — Load `playbook.json` **before writing any code**, from the canonical
   location for this environment (`references/self-improving-playbook.md`). If it is
   missing, create it from the template in that reference — never invent a structure.
   **Precedence when things conflict:** current explicit user instruction > HIGH rule >
   MEDIUM > LOW > defaults. If the user's request contradicts a HIGH rule, say so in
   one line ("Your rule says X — going with your new instruction, want me to update
   the rule?") — never silently obey or silently ignore.

3. **BUILD** — Write the app. One file where practical. No TODO stubs.
   **Mandatory in every delivered app:** the crash-catcher snippet (a friendly on-page
   "Something broke — copy this text to Claude" box; exact snippet in
   `references/self-correcting-loop.md`) and the security floor
   (`references/stacks.md`): no secret keys in delivered files, `textContent` over
   `innerHTML` for any data from users or the internet, auth/database features require
   an explicit one-paragraph risk conversation first.

4. **SELF-CORRECT** — Run it at the **highest verification level this environment can
   reach** (L1 parse / L2 logic-and-DOM / L3 visual — see reference). Write the test as
   a real file named `test_<app>.js` (or `.py`) asserting the "Done means" checks from
   Phase 1 — **the test ships with the app; it is a deliverable, not scaffolding.**
   Loop: run → read the real error → root cause → fix exact lines → re-run. Max 5
   honest attempts, then take the **failure exit ramp** (reference): revert to the last
   version that passed, deliver the working subset with the broken feature *visibly*
   disabled (never commented-out fakery), log an anti-pattern to the playbook, explain
   plainly.

5. **SELF-SCORE** — 0–10 on **works · complete · handles bad input · simple · safe** —
   and every score must cite its evidence ("works: 9 — 14/14 checks in test_gst.js").
   A score with no evidence is a guess; don't write guesses. Anything below 7 gets one
   focused fix pass.

6. **LEARN** — Write back to `playbook.json`: what worked (strategy), what broke and
   why (lesson), what must never be retried that way (anti-pattern). Owner corrections
   are graded HIGH/MEDIUM/LOW and stored as rules (details in playbook reference,
   including the growth cap and dedupe rule so the playbook never becomes a swamp).

7. **DELIVER** — Give the owner: the runnable app, its **test file**, a `Start <App>.bat`
   launcher for local HTML apps, one line on what it does, one line on how to open it,
   **the verification level achieved and what it does/doesn't prove** ("L2: logic
   proven, visual feel is yours to judge"), a backup-first instruction if replacing an
   existing file, and any cost/account warning *before* they hit it.

## Improving an existing App Forge app

**Run its saved test file FIRST** — before touching anything. Green baseline, then
build, then the test must still pass plus new checks for the new feature. If no test
file exists (a v1-era app), write one from observed behaviour before changing it.

## One front door — size gate

- **SMALL** (one screen/file, no accounts, no backend) → lightweight lane:
  UNDERSTAND → RECALL → BUILD → SELF-CORRECT → SELF-SCORE → LEARN → DELIVER.
  No brainstorming docs, no subagents. Don't drown a small tool in ceremony.
- **BIG** (multiple features, accounts/database/uploads, other users, or unsure) →
  full pipeline conducting the Superpowers skills per `references/orchestration.md`.
  **If a named skill isn't installed, say so in one plain line and perform its job
  inline — never block, never pretend it ran.** One voice to the owner throughout.

## Capturing corrections (learn once)

- **HIGH** — explicit correction ("use X not Y", "always/never…") → permanent rule.
- **MEDIUM** — clear approval ("perfect", "exactly") → proven strategy.
- **LOW** — passing preference → note.
Confirm in one line what you saved.

## When NOT to use this skill

(Also stated in the description — the triggering layer.) Spreadsheet/invoice/document
jobs → the matching skill. Editing content in a working app → just edit. A one-off
throwaway script → just write it.

## Red Flags — STOP, you are about to break the Iron Rule

- "It should work" / "looks right" → *should ≠ does. Run it.*
- "I'll tell them it's done and they can test" → *You test. Then report.*
- "jsdom passed, so it looks right" → *L2 proves logic, not looks. Say which level.*
- "The test file is just scaffolding, I'll skip shipping it" → *Tests are deliverables.*
- "I'll comment out the broken part so it runs" → *Faking a fix. Exit ramp instead.*
- "Close enough after 5 tries" → *Ramp: revert, deliver working subset, log, explain.*
- "I don't need the playbook for this one" → *Recall is Phase 2. Read it first.*
- "This score feels like a 9" → *Feelings aren't evidence. Cite the test run.*

## Common mistakes

| Mistake | Fix |
|---|---|
| Heavy stack for a simple tool | Default single-file HTML (`references/stacks.md`) |
| Claiming "works" without stating L1/L2/L3 | Iron Rule v2: level is part of the claim |
| Overwriting owner's file | Non-git = permanent. Backup instruction first |
| Secret keys in a delivered file | Security floor. Never. See stacks reference |
| Rebuilding verification from zero on an improve job | Run the shipped test first |
| Playbook missing → improvising a format | Create from the template, exactly |

## References

- `references/self-correcting-loop.md` — the loop, L1/L2/L3 levels per environment,
  the crash-catcher snippet, the failure exit ramp, tests-as-deliverables.
- `references/self-improving-playbook.md` — canonical paths, exact JSON schema +
  template, precedence, growth cap and dedupe, correction grading.
- `references/stacks.md` — stack picker, run/verify/deploy per stack, security floor,
  cost flags.
- `references/orchestration.md` — size gate details, Superpowers mapping, missing-skill
  fallback.
