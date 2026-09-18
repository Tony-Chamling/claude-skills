# /baton — design (approved 2026-09-14)

## Bet (shape-first)
```
PROBLEM  : 40 sessions >=100 API calls in 14 days averaged 297,408 tokens of context per call
           (peak 912k). 1 context reset per 1,280 calls; 75.6% of input is re-sent history.
           All 12 resets were Tony's own /compact, run at 295k-913k: he does reset, but late, and
           /compact keeps the session. HANDOFF.md holds project state, not in-flight state.
APPETITE : One evening. Circuit breaker: if facts.py can't be made reliable, ship SKILL.md alone.
SOLUTION : /baton [focus] -> facts.py injected before Claude reads the skill -> Claude writes ONE
           paste-ready block, zero tool calls -> Tony copies it into a new chat.
RABBIT   : session identity (context-cost.ps1 picked the wrong session 3 ways) -> exact
           ${CLAUDE_SESSION_ID}, never timestamps; undocumented transcript format -> narrow
           extraction, always exit 0; "printed a block" != "block works" -> cold-read test.
NO-GOS   : no hooks / auto-trigger / SessionStart injection; no model override; no forked
           subagent; no writes to HANDOFF.md, memory, CLAUDE.md or git; no extra turns in the
           old session; no saved file or clipboard; no archive/search of past batons;
           not a cost-measurement tool; other machines out of scope.
BET      : GO — 2026-09-14
SUCCESS  : 14 days after adoption, avg context per call in sessions >=100 calls < 297,408
           (re-run the baseline script; same window length).
```

## Files
- `~/.claude/skills/baton/SKILL.md` — instructions + block template + carry rules
- `~/.claude/skills/baton/facts.py` — transcript extractor (stdlib only)

Repo `~/.claude/skills` pushes to github.com/Tony-Chamling/claude-skills. Neither file holds
company data; the baton itself is never written to disk. Commit only these files.

## SKILL.md contract
- Frontmatter: `disable-model-invocation: true` (0 tokens/turn, no description slot — proven on
  `wait-what`), `argument-hint`, `allowed-tools` for the python call. No `model`, no `context: fork`.
- Injection: `` !`python "${CLAUDE_SKILL_DIR}/facts.py" "${CLAUDE_SESSION_ID}" || echo "FACTS UNAVAILABLE: facts.py did not run"` ``
  The `||` guard exists because a failing injected command aborts the whole skill (docs).
- `$ARGUMENTS` = optional focus; when given, carry only that thread.
- Output: exactly one block in a 4-backtick fence. No tool calls, no questions, no text after.

## Carry rules
1. Never carry what the new session auto-loads (CLAUDE.md, MEMORY.md, repo HANDOFF.md) — point.
2. One-call test: re-derivable with one cheap Read/grep -> pointer; learned via failure or many
   calls -> carry the fact.
3. Dead ends with the symptom that killed them — highest value per token.
4. DONE needs its proof line; otherwise label it a claim.
5. Exact paths, IDs, numbers, commands. No file contents, diffs, logs, narrative.
6. Chores (save memory, update HANDOFF.md, commit) go to the NEW session as its list.
7. Smallest block that passes the cold-read test; soft ceiling ~1,500 tokens.

## Block template (order is priority)
NEXT · GOAL (Tony's words) · STATE (DONE+proof / CLAIMED / IN PROGRESS / NOT STARTED) ·
DECISIONS (+why) · DEAD ENDS (+symptom) · OPEN QUESTIONS FOR TONY · READ FIRST (<=5, path+why) ·
CHORES · PROCESS (e.g. build-loop stage) — header carries session id8, cwd, date, context size.

## facts.py contract
- argv[1] = full session id. Finds `~/.claude/projects/*/<id>.jsonl`; exactly one match or it
  prints `FACTS UNAVAILABLE: <reason>` (also when the id is empty / unsubstituted). Never guesses.
- Exit code always 0; any exception -> UNAVAILABLE line + reason. stdout UTF-8.
- Main chain only (skip isSidechain). Dedupe usage by message.id.
- Sections, each capped: header (id, cwd, branch, api calls, context now, compactions) ·
  YOUR PROMPTS (typed text + slash commands with args; per-prompt and total caps, keep first 2 +
  newest) · YOUR ANSWERS (AskUserQuestion results) · FILES WRITTEN/EDITED (path, tool counts) ·
  SKILLS & AGENTS (in order) · GIT (commit/push/reset/checkout commands + ok/error) ·
  TOOL ERRORS (last 8, tool + input gist + first line; "is_error" is not a verdict).
- Total output cap ~12,000 chars.

## Tests
- facts.py: this session; 90cdb1ea (8.9 MB, 1 compaction, 33 errors, 3 agents) under a few
  seconds; fake id; unsubstituted id; corrupt/garbage jsonl lines; non-ASCII prompt.
- Cold read (tester): block only, 5 questions with an answer key written BEFORE the block is
  generated — next action, a dead end, a decision + why, an exact path, an open question.
- Acceptance: Tony types `/baton` once (manual-only skills can't be model-invoked).
  Passed 2026-09-18: b638caff (~806k context) -> 584-word block, 1 call, 0 tools -> c057cacc started at ~77k.

## Gotchas (keep)
- **`allowed-tools: Bash(python:*)` must stay.** Per the skills docs, an injected command without an
  allow rule ABORTS the skill outside auto mode, and in auto mode becomes an instruction for Claude to
  run it as a tool call — a full-context extra turn in the fat session. The tester (2026-09-18)
  proposed removing it; rejected on that evidence.
- Test evidence lives in `baton/tests/` (fixture, rubric, results, broken_facts.py). The 2026-09-14
  scratchpad copies were deleted by temp cleanup within 4 days — never keep proof only in scratch.
- A search for the string "FACTS UNAVAILABLE" in the injected skill text always hits, because
  SKILL.md's own instructions contain it. Test for "=== BATON FACTS" instead.
