---
name: baton
description: Use when the user types /baton to end a long session and continue its in-flight work in a fresh chat.
disable-model-invocation: true
argument-hint: "[optional focus, e.g. only the tester fixes]"
allowed-tools: Bash(python:*)
---

# Baton

!`python "${CLAUDE_SKILL_DIR}/facts.py" "${CLAUDE_SESSION_ID}" || echo "FACTS UNAVAILABLE: facts.py did not run"`

Focus from the user (blank means the whole active thread): $ARGUMENTS

## Your whole reply is one block

Reply with exactly one block fenced by four backticks, with nothing before or after it and no tool calls. This session is the expensive one: every extra turn re-reads its whole context. Chores are written into the block for the new session to do.

A new session reads the block cold. It already loads CLAUDE.md, MEMORY.md and the repo's HANDOFF.md, so the block carries what exists only in this conversation.

**Sources, in order:** the facts above (read from the transcript on disk, complete even after compaction; USER PROMPTS and ANSWERS are the record of what the user asked and decided), then the conversation. If the facts say FACTS UNAVAILABLE, write from the conversation and put `facts: unavailable` in the header.

## The block — these slots, in this order

````
# BATON · <topic> · <YYYY-MM-DD HH:MM> · from <session id, first 8> · ~<context>k ctx · cwd <cwd> · facts: <ok|unavailable>
NEXT: <the one step to take first: a command, a file, or a question for the user>
GOAL: <one line, in the user's own words where they exist>
DONE:
- <result> | proof: <the output line, number or command result that showed it>
CLAIMED:
- <result not yet shown to work> | check: <how to show it>
IN PROGRESS:
- <what, and exactly where it stopped>
CORRECTIONS:
- <earlier claim> -> <what is true now>
DECIDED:
- <decision> | why: <reason> | by: <user|Claude>
DEAD ENDS:
- <approach> | failed because: <symptom seen>
OPEN (user decides):
- <question in the user's words> | recommendation: <yours, labelled>
SPOTTED AT HANDOFF:
- <a problem noticed while writing this block, one line>
PARKED:
- <another unfinished thread, one line>
READ FIRST:
- <exact path> | <why> (at most 5)
CHORES FOR THE NEW SESSION:
- <save a lesson to memory / update HANDOFF.md / commit X>
PROCESS: <workflow position, e.g. build loop stage 4 of 5, tester round 2 pending>
````

NEXT, GOAL, DEAD ENDS and OPEN always appear (write `none` when empty). Every other slot appears only when it has a line.

## How each line earns its place

- **One-call test.** A fact the new session can get with one cheap read or search becomes a READ FIRST pointer. A fact this session learned through a failure or several calls is written out.
- **NEXT is the step this session was about to take**, as it stood. A problem with that plan that you notice now gets one line in SPOTTED AT HANDOFF.
- **DONE carries its proof.** A result without proof goes in CLAIMED with how to check it.
- **A question the user raised and did not answer goes in OPEN**, in their words, even when you know a good answer. Your answer rides along as the recommendation.
- **A claim this session made and later found wrong goes in CORRECTIONS**, so the new session does not repeat it.
- **Paths, ids, numbers and commands are copied exactly** from the facts or the conversation.
- **Standing rules are cited by file**, e.g. `commit per CLAUDE.md git rules`, because CLAUDE.md, MEMORY.md and HANDOFF.md already reach the new session.
- **File contents, logs, diffs and the story of how you got here stay in the transcript;** READ FIRST points at the files that matter.
- **With a focus given**, carry that thread in full and list other live threads under PARKED.
- **Size:** the smallest block from which a cold reader can say what is next, what failed and why, what was decided and why, where the files are, and what is open. Most batons fit in 300–600 words.
