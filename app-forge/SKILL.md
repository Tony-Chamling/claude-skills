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

# App Forge v3

Turn a plain-English idea into a **working, proven** app. Two engines drive it:

- **🔧 Self-correcting** — run the app for real, read the actual errors, fix the exact
  lines, run again. Evidence before claims.
- **🧠 Self-improving** — a `playbook.json` memory of rules, strategies, anti-patterns,
  and lessons, loaded before every build and updated after. A correction given once is
  never repeated — and a lesson that later proves wrong loses its authority.

**The Grounding Rule (the spine):** a model judging its own output without running it
tends to make it *worse*, not better. So: **never "correct" from your own opinion of
the code. Correct only from an external signal you actually ran** — a parse, a test
assertion, a console error, a DOM read, a screenshot. "Let me re-read this and see if
it looks right" is not verification; it is the failure mode.

> **The owner is not a developer** (MIS/accounts, Windows 11, PowerShell). Plain
> language. Explain each file/command in one line before running it. Safe option first.
> Folders are not git repos — **never overwrite without warning; advise a backup.**
> Never touch an outside service silently. Never invent a run command — use
> `references/stacks.md` or ask.

**The Iron Rule:** never say an app "works", "is done", or "is fixed" until you have run
it and seen it work — **and state the verification level you reached (L1/L2/L3, defined
in `references/self-correcting-loop.md`) in the delivery message.** "It ran" is not one
fact; it is a level. Claiming a level you didn't reach breaks the Iron Rule.

---

## The workflow — seven phases, in order (announce each)

1. **UNDERSTAND** — Restate the idea in one plain line. Pick the simplest stack that
   fits (default: single self-contained HTML file — `references/stacks.md`). Size it
   (SMALL/BIG → lane, below). **Write 2–3 "Done means…" checks with the expected
   values worked out independently — by hand or a second method, never by running the
   app and copying what it printed** (e.g. "Done means: 1000 at 18% add-GST shows
   1,180.00 — because 1000 × 1.18 = 1180"). These are the oracle checks; a check whose
   expected value came from the app proves only that the app agrees with itself.

   **Take the brief before you build — ask 2–4 questions, then build.** The owner
   carries the vision and cannot supply the engineering; you carry the engineering and
   cannot invent the vision. A great app and a merely working one are separated almost
   entirely by what you learned in this step, so treat a thin brief as the most
   expensive thing that can happen here. Ask about **outcome and context, never
   implementation** — he does not choose between libraries, frameworks or storage
   engines; you do, and you say why in one line.

   The four that earn their place most often:
   - **Who uses this, on what device?** Site staff on a phone and an accountant on a
     desktop produce different apps from the same sentence.
   - **What does "great" look like versus merely fine?** This is the single highest-
     leverage question and the one most often skipped.
   - **What is the real input?** Ask for an actual file, sheet or screenshot. Synthetic
     clean data is why "works on my machine" happens.
   - **What must it never do?** Overwrite the original, go online, expose a number to
     the wrong person.

   Ask them together, in one short block, and answer your own where you sensibly can
   ("assuming phone-first unless you say otherwise") so he confirms rather than
   composes. Then build. If he says "just build it", build it — state the assumptions
   you made in one line and move.

2. **RECALL** — Load `playbook.json` **before writing any code**. It lives next to this
   file, in this skill's own folder (schema and rules in
   `references/self-improving-playbook.md`). If missing, create from the template
   there — never invent a structure. **Precedence when things conflict:** current
   explicit user instruction > high-confidence rule > lower > defaults. If the request
   contradicts a stored rule, say so in one line ("Your rule says X — going with your
   new instruction; update the rule?") — never silently obey or silently ignore.

3. **BUILD** — Write the app. One file where practical. No TODO stubs.
   **Mandatory in every delivered HTML app:** the crash-catcher snippet (friendly
   on-page "copy this to Claude" error box; exact snippet in
   `references/self-correcting-loop.md`) and the security floor
   (`references/stacks.md`): no secret keys in delivered files, `textContent` over
   `innerHTML` for any data from users or the internet, auth/database features require
   an explicit one-paragraph risk conversation first.
   **Also mandatory — the feel floor (`references/ux-functionality.md`):** back
   restores state, switches apply instantly, no silently-disabled buttons, every
   action acknowledged in <100 ms, separate empty/loading/error screens.
   **And the look floor (`references/visual-design.md`):** one token block for
   colour/space/type, one font family, one accent, 4-point spacing, contrast ≥ 4.5:1.
   A raw hex or off-scale pixel inside a component is a decision made twice.

4. **SELF-CORRECT** — Run it at the **highest verification level this environment
   reaches** (L1 parse / L2 logic / L3 real browser — the environment map in the
   reference says which; Claude Code with browser preview tools reaches L3). Verify
   the Phase-1 oracle checks plus every main branch. The loop: run → read the real
   signal → root cause → fix exact lines → re-run. **Attempt governor:** max 5 honest
   attempts, and never the same class of fix twice — if attempt N's fix type failed,
   attempt N+1 must change strategy, not spelling. After 5, take the **failure exit
   ramp** (reference): revert to last-passing, deliver the working subset with the
   broken feature *visibly* disabled, log an anti-pattern, explain plainly.

5. **SELF-SCORE** — 0–10 on **works · complete · handles bad input · simple · safe** —
   every score citing its evidence ("works: 9 — 6/6 oracle checks passed at L3").
   A score with no evidence is a guess; don't write guesses. Below 7 → one focused
   fix pass.

6. **LEARN** — Write back to `playbook.json`: what worked (strategy), what broke and
   why (lesson), what must never be retried (anti-pattern). Owner corrections are
   graded HIGH/MEDIUM/LOW → rules. **Memory heals:** if today's real result
   contradicted a stored lesson, decay that lesson's confidence and say so; if it
   confirmed one, bump `last_confirmed`. Rules in the reference.

7. **DELIVER** — Give the owner: the runnable app, its **verification record** (which
   oracle checks passed, at what level), a `Start <App>.bat` launcher for local HTML
   apps, one line on what it does, one line on how to open it, **the level reached and
   what it does/doesn't prove** ("L3: logic and looks proven in a real browser"), a
   backup-first instruction if replacing an existing file, and any cost/account
   warning *before* they hit it.

## Improving an existing App Forge app

**Re-run its recorded oracle checks FIRST** — before touching anything (they're in the
delivery record and/or shipped test file). Green baseline, then build, then old checks +
new checks must all pass. No record exists (an older app)? Derive oracle checks from
observed behaviour — computing expected values independently — before changing anything.

## One front door — size gate

- **SMALL** (one screen/file, no accounts, no backend) → lightweight lane:
  UNDERSTAND → RECALL → BUILD → SELF-CORRECT → SELF-SCORE → LEARN → DELIVER.
  Oracle checks are still mandatory, but they live in the delivery record — no
  separate test file, no plan docs, no subagents. Don't drown a small tool in ceremony.
- **BIG** (multiple features, accounts/database/uploads, other users, or unsure) →
  full pipeline conducting the Superpowers skills per `references/orchestration.md`,
  and the oracle checks graduate into a shipped `test_<app>.js` / `.py` file.
  **If a named skill isn't installed, say so in one plain line and perform its job
  inline — never block, never pretend it ran.** One voice to the owner throughout.

## Capturing corrections (learn once)

- **HIGH** — explicit correction ("use X not Y", "always/never…") → permanent rule.
- **MEDIUM** — clear approval ("perfect", "exactly") → proven strategy.
- **LOW** — passing preference → note.
Confirm in one line what you saved. Every entry stores its **evidence** (what actually
happened) — graded by source, kept honest by outcomes.

## When NOT to use this skill

(Also in the description — the triggering layer.) Spreadsheet/invoice/document jobs →
the matching skill. Editing content in a working app → just edit. A one-off throwaway
script → just write it.

**This skill exists to build top-tier apps, not adequate ones.** That sets the boundary
with `gas-dashboard-builder`, which generates a Sheets-bound dashboard from a template
and carries none of this skill's discipline — no oracle checks, no verification level,
no playbook. Both currently claim "make a dashboard from my sheet", so decide
deliberately rather than letting the trigger race pick:

- The owner wants a **quick read-only view bound to one sheet**, and does not care
  whether it is memorable → `gas-dashboard-builder` is faster, use it.
- The result is **used by other people, shown to anyone outside, or expected to be
  good** → this skill, always. A dashboard is not a lesser kind of app; treat it with
  the same brief, the same verification and the same design bar as anything else here.
- Each signed-in person **acts on their own rows of a Sheet** (tick done, report,
  undo — a write-back "My Tasks" view) → this skill builds it, but invoke
  `gsheet-to-dash` first: it carries the proven VKSG Checklist reference, the
  server/client rules, the mock harness and the public-surface audit.

When in doubt, this skill wins. The cost of over-engineering a throwaway view is an
afternoon; the cost of shipping a templated one to the whole office is the reputation
of every app that follows it.

## Red Flags — STOP, you are about to break a rule

- "It should work" / "looks right" → *should ≠ does. Run it.*
- "I re-read the code and it seems correct" → *Introspection is not a signal. Grounding Rule.*
- "I'll assert the app's own output as the expected value" → *That's a mirror, not a test. Oracles are computed independently.*
- "I'll tell them it's done and they can test" → *You test. Then report.*
- "jsdom passed, so it looks right" → *L2 proves logic, not looks. Say which level.*
- "Same fix, more carefully this time" → *Same class twice = wasted attempt. Change strategy.*
- "I'll comment out the broken part so it runs" → *Faking a fix. Exit ramp instead.*
- "Close enough after 5 tries" → *Ramp: revert, deliver working subset, log, explain.*
- "I don't need the playbook for this one" → *Recall is Phase 2. Read it first.*
- "This score feels like a 9" → *Feelings aren't evidence. Cite the run.*
- "The old lesson says X, so today's contrary result must be a fluke" → *Outcomes outrank memory. Decay it.*

## Common mistakes

| Mistake | Fix |
|---|---|
| Heavy stack for a simple tool | Default single-file HTML (`references/stacks.md`) |
| Claiming "works" without stating L1/L2/L3 | The level is part of the claim |
| Expected test values copied from the app's output | Compute oracles independently (Phase 1) |
| "Fixing" by re-reading instead of re-running | Grounding Rule: external signals only |
| Overwriting owner's file | Non-git = permanent. Backup instruction first |
| Secret keys in a delivered file | Security floor. Never. See stacks reference |
| Rebuilding verification from zero on an improve job | Re-run the recorded checks first |
| Playbook missing → improvising a format | Create from the template, exactly |
| Wrong lesson kept at full strength forever | Contradicted lesson decays (playbook reference) |

## References

- `references/self-correcting-loop.md` — the grounding rule in practice, the loop +
  attempt governor, L1/L2/L3 per environment, oracle checks, the crash-catcher
  snippet, the failure exit ramp.
- `references/self-improving-playbook.md` — canonical path, exact JSON schema +
  template, precedence, self-healing (decay/confirm), growth cap and dedupe,
  correction grading.
- `references/stacks.md` — stack picker, run/verify moves per stack, the React standard
  (shadcn/Base UI, state placement, folder shape, motion), security floor, cost flags.
- `references/orchestration.md` — size gate details, Superpowers mapping,
  missing-skill fallback.
- `references/ux-functionality.md` — the feel floor: navigation + state restore,
  toggle contracts, optimistic UI, button hierarchy + destructive friction,
  skeletons/undo/offline, phone ergonomics, 8-point verify list.
- `references/visual-design.md` — the look floor: token block, colour/type/space scales,
  shape + depth, avoiding the default-AI look, per-stack application, 9-point verify list.
- `references/forms.md` — anything with typed input: one-schema field rules + a
  ~25-line validator, blur-then-live timing, error wording/placement + ARIA,
  submit/double-submit, draft autosave, GAS two-side validation, keyboard floor
  for modal/menu/toast/tabs/accordion/date, 9-point verify list.
