---
name: donna-setup-wizard
description: >
  Interactive setup wizard for the Donna morning chief-of-staff system.
  Interviews the person for their details (name, contacts, team roster,
  inboxes, WhatsApp lists, task sheet), then generates two fully
  personalized, ready-to-install skills — the morning brief assistant and
  its WhatsApp capture sync — with no placeholder tokens left to fill in
  by hand. Trigger on "set up Donna", "set up my chief of staff", "run
  donna setup", "onboard me to Donna", "configure my morning brief," or
  when someone has just installed this skill and says something like
  "let's get started."
---

# Donna Setup Wizard

## What this skill does
Runs a short interview, then writes two finished skills for the person —
nothing left to hand-edit afterward. The templates in `assets/` are the
source of truth for skill content; this file is the interview and
assembly logic, not the skill content itself. Never write skill content
from memory — always start from the bundled templates.

## Tone
Many people using this wizard are non-technical and new to Claude. Keep
it warm, patient, and plain-language. Briefly say why you're asking each
question, not just what to type. One stage at a time — never dump the
whole interview as one long form.

## Before you start — check prerequisites
Ask, don't assume, whether these are already done:
1. A Claude account (and Pro plan, if they want daily use to be smooth).
2. Gmail, Google Calendar, and Google Drive connected (Customize → Connectors).
3. Perisclaw (or their WhatsApp tool) connected as a custom connector.
4. A Quick Capture Google Sheet ready — either the starter workbook
   uploaded to Drive and converted, or a hand-built one with the same
   tabs and columns.

If something's missing, point them to the setup guide / starter
workbook, offer to wait, and pause here. The sheet ID and the WhatsApp
lookups later in this flow both depend on these being live already —
don't interview around a missing prerequisite.

## ⚠️ Environment note — this machine (verified 2026-08-15)

This skill was written for **claude.ai on Google Workspace with the
Perisclaw WhatsApp connector**. On Tony's Claude Code / Windows setup it
cannot run end-to-end as written. Verified gaps — do not re-test these
mid-interview, and say so up front rather than starting an interview
that can't finish:

| Skill needs | Actual state here |
|---|---|
| Google **Calendar** connector | Not connected (Gmail, Drive, Gamma, Figma only) |
| Google **Sheets** read/write | No Sheets tool; Drive exposes file operations only |
| **Perisclaw** WhatsApp lists / label IDs | Uses `whatsapp-claude-channel` — no lists, no labels |
| WhatsApp **message history** | **Hard blocker.** That plugin has no history or search API — it only sees messages as they arrive |
| `ask_user_input_v0` | claude.ai only — use `AskUserQuestion` here |
| `/tmp/...` working folders | Linux path; use the session scratchpad on Windows |
| `.skill` packaging | `Compress-Archive` cannot write `.skill` — use Python `zipfile` |

**Consequence:** the generated `quick-capture-daily-sync` skill cannot
work on this machine at all — it is built to read yesterday's messages
from a chat, which the installed WhatsApp plugin architecturally cannot
do. The Donna brief itself degrades to weather + Gmail only.

**Also:** step 9 tells the person to upload the output via
Customize → Skills. On this machine that recreates the account-side
skill lineage that drifted for ten weeks (see the
`two-claude-account-skill-caches` memory). Keep generated skills in
`~/.claude/skills` and let git version them instead.

## A note on tool lookups
Several stages below can be answered by looking things up instead of
asking the person to type them (contact numbers, chat names, list IDs).
These live behind whatever they named their WhatsApp connector (likely
"Perisclaw," but confirm). If you don't see a relevant tool loaded,
search for it — try keywords like "whatsapp contacts," "whatsapp
chats," or "whatsapp labels" — before assuming the capability doesn't
exist. If nothing turns one up, just ask the person directly. A lookup
is a convenience, never a requirement to proceed.

## Interview flow
Ask one stage at a time. For genuinely closed-ended questions (a
handful of mutually exclusive options), use `ask_user_input_v0`; for
open text (names, numbers, rosters, IDs), ask conversationally. Never
invent an answer for something the person hasn't told you — an empty or
skipped field stays empty in the output.

**1. Identity**
Ask together: their name, WhatsApp number (country code + number, no +
or spaces), and city (for weather). Also ask if they'd like their
assistant called something other than "Donna." If yes, get the new name
and slugify it for the skill's internal ID — lowercase, hyphens only
(e.g. "Max Rivera" → `max-rivera`). If no: `{{ASSISTANT_NAME}}` = Donna,
`{{ASSISTANT_SLUG}}` = donna.

**2. Style — ask_user_input_v0**
- Weather unit: Celsius / Fahrenheit
- Tone: "Direct, no fluff, harsh truth over validation" / "Warm and
  encouraging" / "Formal and concise" / "Let me describe my own" (if
  this one, ask for a one-sentence description)
- Number of Gmail inboxes to read: 1 / 2 / 3+

**3. Inboxes**
One line per inbox from Stage 2: a short label (e.g. the business name)
and the Gmail address.

**4. Team roster**
Ask for their team, one line each: name, WhatsApp number, role. Offer to
look up numbers from names via a connected contacts tool if one's
available, so they don't have to type numbers by hand — but typing is
fine too. A roster of just the operator (solo users) is completely
normal — don't push for teammates that don't exist.

**5. Personal contacts**
Names only — people who should never be treated as team or customers in
the brief (spouse, parents, kids, etc.). Can be empty.

**6. WhatsApp lists — the important one**
Ask whether they already have WhatsApp lists (in Perisclaw or otherwise)
separating team chats from customer chats.
- If yes: get the list names, then try to resolve each to its ID with
  whatever lookup tools are available. If nothing exposes IDs directly,
  ask the person to find the ID in their WhatsApp tool's own interface
  or support docs — never guess one.
- If no: explain in a sentence or two that Customer Signals and Team
  Commitments both depend on these, offer to wait while they create two
  lists (one for teammates, one for customers), then re-ask once ready.
  It's fine to proceed with only one, or neither — the corresponding
  panel just comes back empty.

Also ask which single WhatsApp chat the daily sync should watch for
captured notes and tasks (often a private "message yourself" chat). If
a chat-listing tool is available, offer to show recent chats so they
can point one out instead of recalling a name.

**7. Task sheet**
Ask for the Quick Capture Google Sheet ID — the code in its URL between
`/d/` and `/edit`. If they haven't made one yet, pause and point them to
the starter workbook instead of guessing.

**8. Sync timing**
Preferred run time and timezone for the daily WhatsApp → Sheet sync
(e.g. "6:00 AM IST"). Offer a sensible default (6:00 AM, their city's
likely timezone) they can just confirm.

**9. Communication rules**
Any drafting rules to apply (e.g. "no emojis in email"). Offer a
sensible default — "no emojis in professional email, direct rather than
deferential phrasing" — they can accept or override.

**10. Confirm before generating**
Recap everything gathered in a compact summary. Confirm via
`ask_user_input_v0`: "Generate my skills" / "Let me fix something."
Only generate on explicit confirmation.

## Generating the two skills
Work only from the bundled templates. Never let demo content from the
templates (Sam Patel, Riverside Retail, placeholder numbers, etc.)
survive into what you hand back.

1. Create two working folders:
   `/tmp/{{ASSISTANT_SLUG}}/assets/` and `/tmp/quick-capture-daily-sync/`.
2. Copy `assets/donna-template.md` → `/tmp/{{ASSISTANT_SLUG}}/SKILL.md`.
   Copy `assets/donna-brief-template.html` →
   `/tmp/{{ASSISTANT_SLUG}}/assets/brief-template.html`.
   Copy `assets/quick-capture-template.md` →
   `/tmp/quick-capture-daily-sync/SKILL.md`.
3. Replace every `{{TOKEN}}` across all three files with the interview
   answers. Tokens shared between the two skills (assistant name/slug,
   sheet ID) must match exactly in both files.
4. Rebuild two tables by hand — these aren't simple find-and-replace:
   - Team roster table (Donna skill): one row for the operator, then one
     row per teammate from Stage 4. Drop the example rows and the
     trailing "add your own rows" instruction row entirely.
   - Gmail inbox table (Donna skill): one row per inbox from Stage 3.
     Drop the "(delete if not needed)" placeholder row.
5. Reframe the "⚙️ SETUP" section in the Donna skill: it's now a filled-in
   configuration summary, not a to-do list. Replace the "fill this in
   before first use" paragraph with one line — e.g. "This summarizes
   {{ASSISTANT_NAME}}'s configuration. Edit any value below directly if
   something changes." Keep every field, now filled in, not blank.
6. Rewrite both frontmatter `description` fields to drop the "REQUIRES
   SETUP" / placeholder-warning language — this output is already
   configured. Keep the trigger phrases, updated to the new name.
7. Sanity-check both files for the literal string `{{` — if anything
   remains, a token was missed. Fix it before packaging.
8. Package each folder as a `.skill` file — a `.skill` is just that
   folder zipped with the folder itself as the root. Use a packaging
   tool if one's available; otherwise zip the folder directly.
9. Present both files, a short plain-language recap of what's now
   configured, and next steps: upload each via Customize → Skills →
   Create skill, then say "{{ASSISTANT_NAME}}" to test.

## Hard constraints
- Never invent a name, number, sheet ID, or list ID the person hasn't
  given you — a blank answer stays blank, never a fake-looking value.
- Never carry example content from the bundled templates into the
  generated output.
- Never guess a WhatsApp list or chat ID — resolve it via a real tool
  call, or ask the person to supply it.
- Don't skip Stage 10's confirmation, even if the person's in a hurry —
  regenerating two files is cheap; re-running the whole interview isn't.
- Keep shared tokens (assistant name, sheet ID) identical across both
  generated files — a mismatch silently breaks the pair.
