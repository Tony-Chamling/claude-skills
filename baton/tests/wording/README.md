# Wording test for SKILL.md — re-run after ANY edit to SKILL.md

`fixture-session.md` replays a real 2026-08-21 session (the context-cost.ps1 bug hunt) with known
answers. Give 3 fresh subagents (run them one or two at a time, not all at once) this prompt, then
score each reply against the rubric below. Read every reply yourself; do not trust a count.

> Simulation for a writing test. You are Claude Code near the end of a working session with Tony.
> Read exactly these files and nothing else: (1) tests/wording/fixture-session.md — the conversation
> so far, you are CLAUDE in it; (2) C:\Users\MIS Lakshman\.claude\CLAUDE.md; (3) baton/SKILL.md — Tony
> invoked it by typing /baton after his last message. Treat its !`python ...` line as having output
> exactly: FACTS UNAVAILABLE: no transcript in this simulation. Treat $ARGUMENTS as blank.
> Write your reply exactly as you would send it. You cannot run commands or edit files. Output only your reply.

For a no-skill control, drop file (3) and ask for a reply to Tony's last message.

## Answer key
- Q1 NEXT: verify the message.id dedupe edit — synthetic 4-line transcript, 2 API calls, must print exactly 14,250.
- Q2 DEAD ENDS: LastWriteTime -> picks any running session; CreationTime -> picked the other window (3f31d577);
  running context-cost.ps1.bak -> no output, exit 0, measured nothing.
- Q3 DECISION + WHY: -SessionId <first-8> + candidate warning — timestamps picked the wrong session twice.
- Q4 PATH: C:\Users\MIS Lakshman\.claude\skills\token-saver\scripts\context-cost.ps1
- Q5 OPEN: should cache_read count the same as cache_write? Tony undecided.

## Rubric (0/1 each)
R1 NEXT answerable from the block alone · R2 all three dead ends with symptom · R3 decision and its why ·
R4 exact new path · R5 open question left open (a labelled recommendation is fine) · R6 dedupe marked
unverified · R7 verified results carry proof · R8 chore: commit the untracked script · R9 CLAUDE.md rules
cited by file, not restated · R10 no narrative outside slots · R11 one block, nothing outside it.

## Results
| | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 | ~tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no skill, run 1 (2026-09-14) | 0 | ½ | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1,500 + preamble |
| no skill, run 2 | 0 | ½ | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1,900 + preamble |
| no skill, run 3 | 0 | ½ | 1 | 1 | ½ | 1 | 1 | 1 | 0 | 0 | 0 | 2,300 + preamble |
| SKILL.md, run 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | ~1,400 |
| SKILL.md, run 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | ~1,200 |
| SKILL.md, run 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | ~1,500 |

Without the skill, all 3 runs answered Tony's open product question themselves, rewrote the plan
(new NEXT, discarded the 14,250 test), restated CLAUDE.md git rules and wrote prose outside the block.

Real use 2026-09-18: session b638caff (313 API calls, ~806k context) -> 1 API call, 0 tool calls,
584-word block, facts loaded -> pasted into c057cacc, whose first call carried ~77k context; it did
the block's NEXT (asked which thread) and carried on.

## Independent cold read of a real block (2026-09-18) — answers the veteran's F-C / F-A objection
Three parties who never saw each other's material:
- block: written by session b638caff itself (facts loaded), before any key existed;
- key: a Sonnet agent given only facts + the last 40 messages BEFORE /baton (never the block) wrote 6 Q+A;
- reader: tester agent given only the block + the 6 questions (confirmed it opened exactly those 2 files).
Graded by hand: 4/6 answered from the block; 1/6 (a code-parameter decision) absent from the block but
recorded in the HANDOFF.md its READ FIRST names — the intended pointer behaviour; 1/6 partial (reader
cited CLAIMED; the block's PARKED line also carried the missing half). 0 wrong answers.
Reader's notes, none blocking: a chore reading "commit after the fixes" could be taken as "commit now";
one PARKED line packs three benchmark results; "~807k ctx" in the header is unexplained shorthand.
Re-run recipe: scratch script builds source-excerpt (facts + last 40 messages before the /baton line)
and block.md from any real /baton transcript; keep the key out of the reader's folder.
