# Orchestration — size gate & the Superpowers toolkit

App Forge is the **conductor**. The owner talks to one skill; the right Superpowers
skills fire underneath at the right phase. The art is scaling the process to the app —
never drown a small tool in ceremony, never wing a real app.

## Size gate (decide in UNDERSTAND, say the verdict in one line)

**SMALL** if ALL true: one screen or one file · no accounts/login · no database or
uploads · only the owner uses it · you could describe it in one sentence.
→ Lightweight lane. Oracle checks in the delivery record; no plan docs, no test file,
no subagents.

**BIG** if ANY true: several distinct features · accounts, database, uploads, or
payments · other people will use it · a build step or deployment is involved · you are
unsure. → Full pipeline below, and oracle checks become a shipped `test_<app>` file.

## Full pipeline — which skill fires at which phase

| Phase | Calls | Purpose |
|---|---|---|
| UNDERSTAND | `superpowers:brainstorming` → `superpowers:writing-plans` | Shape it, then write the plan the owner approves |
| BUILD | `superpowers:test-driven-development`; independent parts → `superpowers:subagent-driven-development` / `dispatching-parallel-agents` (**ask before spawning agents**) | Tests first; parallelise only real seams |
| SELF-CORRECT | `superpowers:systematic-debugging` | Root cause, not symptom |
| SELF-SCORE | `superpowers:requesting-code-review` → `receiving-code-review` | Outside eyes on the score |
| DELIVER | `superpowers:verification-before-completion`; if a git repo → `finishing-a-development-branch` | Final gate |

Announce each call in one plain line ("this is a real app, so I'll brainstorm the shape
first"), follow that skill, then resume the phase.

## Missing-skill fallback (never block, never pretend)

If a named skill is not installed or not available in this environment:
1. Say so in ONE plain line: "The brainstorming skill isn't available here, so I'll do
   a compact version inline."
2. Perform its essential function inline — a mini-brainstorm (3 options, 1
   recommendation), a mini-plan (goals, steps, done-criteria), an inline self-review
   against the score rubric.
3. Never claim the skill ran. Never skip the function silently. Never halt the build
   because tooling is missing.

## One voice

The owner talks to ONE skill: App Forge. Whatever fires underneath, the seams stay
invisible — same tone, same plain language, phase announcements only.
