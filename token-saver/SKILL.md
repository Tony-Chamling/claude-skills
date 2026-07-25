---
name: token-saver
description: Cut Claude Code token usage, cost, and context bloat. Use whenever the user hits usage or rate limits ("out of tokens", "5-hour limit", "weekly limit"), says Claude is expensive or burning through their plan, sees "context low" or constant auto-compact, asks to audit or shrink context, wants a project set up so Claude reads less (deny rules, read-guard hooks, lean CLAUDE.md), asks why Claude read node_modules / .env / a huge file or log, or needs to work through big logs, dumps, or noisy test output without blowing up context — even if they never say the word "token". Also for choosing effort levels, when to /clear, and cheaper prompting habits.
---

# Token Saver

## Core principle

Every turn re-sends the entire conversation plus everything riding along (system prompt, tool schemas, MCP servers, CLAUDE.md, skills). Wasted tokens bill **repeatedly**, not once — and output tokens cost ~5× input tokens. The cheapest token is one never read; the second cheapest is one never written.

## Workflow

1. **Pick the mode from what the user said:**

| User says something like | Mode |
|---|---|
| "Set up this project to save tokens" / "why did Claude read node_modules?" | **Project audit** (step 2) |
| "I keep hitting limits" / "it's expensive" / "context fills up" | **Habits** → read [references/session-habits.md](references/session-habits.md) |
| "This log / file / test output is huge" | **Heavy data** → read [references/heavy-data.md](references/heavy-data.md) |
| "My CLAUDE.md is bloated" / deny rules / read-guard hook | **Setup recipes** → read [references/project-setup.md](references/project-setup.md) |

2. **Project audit.** Run the report card against the project folder:
   ```powershell
   powershell -ExecutionPolicy Bypass -File "<this-skill-folder>\scripts\token_audit.ps1" -Path "<project>"
   ```
   It checks: CLAUDE.md size, deny rules, read-guard hook, junk folders, secrets exposure, biggest files, big logs, MCP count. Present findings **ranked by estimated saving**, one plain-language sentence per fix — assume the user is not technical. Apply only approved fixes; [references/project-setup.md](references/project-setup.md) has each recipe.

3. **Measure.** After each fix, show a one-line before/after estimate (tokens ≈ chars ÷ 4, or words × 1.3). Say they are estimates — never present them as billing-exact.

## The 15 techniques

| # | Technique | Typical saving | Where |
|---|---|---|---|
| 1 | Deny-list secrets + junk (`permissions.deny`) | 100K+ per careless read | project-setup.md |
| 2 | Hook that blocks huge reads | up to ~200K per blocked read | project-setup.md + scripts/ |
| 3 | Compress a bloated CLAUDE.md | 60–70% of it, every session | project-setup.md |
| 4 | Frugality rules in CLAUDE.md (grep first, max 3 files) | reads only what matters | project-setup.md |
| 5 | Terseness rule (bullets, no preamble) | ~half of output | project-setup.md |
| 6 | No-restate rule (deltas only) | stops re-billing your own brief | project-setup.md |
| 7 | `/context` audit — prune unused MCP servers/skills | thousands per session, forever | session-habits.md |
| 8 | `/clear` between unrelated tasks | drops carried baggage | session-habits.md |
| 9 | Batch small questions (session baseline ≈ 20K+) | avoids ~20K per extra session | session-habits.md |
| 10 | Effort dial: low/medium routine, high for hard work | ~2–3× on routine tasks | session-habits.md |
| 11 | Plan at high effort, execute at medium | avoids expensive retries | session-habits.md |
| 12 | Structured specs (one-shot, no clarification loop) | whole re-read cycles | session-habits.md |
| 13 | Prompt in English, output in any language | 1.4–2.3× on non-English | session-habits.md |
| 14 | Query logs via SQLite (`logq.py`) | ~200 tokens vs ~60K raw | heavy-data.md + scripts/ |
| 15 | Errors-only filters on noisy commands | ~99% on test output | heavy-data.md |

## The lite loop (automatic, every session)

A global SessionStart hook runs [scripts/lite_check.ps1](scripts/lite_check.ps1) at each session start: **one** rotating check per session in recipe order (deny-rules → read-guard → claudemd-bloat → claudemd-rules → big-logs → global-claudemd → repeat), plus one always-on safety check (hook wired but guard script missing = all reads blocked). Local only, ~1 second, zero API cost; silent when clean. Sessions that start in the home folder run only the global-claudemd check — the home folder is not a project, so project checks (and their file scans) are skipped there.

When a `[token-saver lite check]` or `[token-saver] URGENT` line appears in context at session start: relay it to the user in one plain sentence and **offer** the referenced fix — apply nothing without approval (except: treat the URGENT broken-hook case as the first thing to raise, since the project is unusable until fixed).

To add a new check to the loop: append its name to the `$checks` array in lite_check.ps1 and add a matching `switch` branch, then re-copy the skill to `~\.claude\skills\token-saver`. The rotation includes it automatically — no other wiring.

## Ground rules

- Explain each fix in one plain sentence **before** applying it; get approval before touching CLAUDE.md, settings.json, or anything existing.
- When compressing CLAUDE.md: keep **every** rule and fact — write the compressed version to a new file, show the before/after table, replace only after approval.
- Don't over-tighten: deny rules never cover source files; the read-guard limit of 500 lines is the sweet spot (partial reads with a `limit` still work); never `/clear` mid-task.
- Cross-platform: recipes here are PowerShell/Windows-first; mac/linux variants are noted inline where they differ.
