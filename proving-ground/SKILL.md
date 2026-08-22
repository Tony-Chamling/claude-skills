---
name: proving-ground
description: >-
  Test an app, tool, script or skill hard and report honestly what is wrong with
  it — functionality, interface, architecture, limits, and what would break it in
  real use. Use whenever the user says test / check / audit / review / QA / "is
  this ready" / "find the bugs" / "break it" / "what did I miss" / "will this
  hold" about something they built, or hands over an app, HTML file, script,
  Apps Script project or skill and wants an assessment rather than a change. Also
  use before shipping, before showing something to a client or colleague, after a
  build that "works on my machine", and when a previous fix needs proving. This
  skill finds and reports problems with evidence — it does not fix them unless
  asked, and it never edits the thing under test.
---

# Proving Ground

Testing is not "click around and say it looks good". It is the discipline of
**trying to prove the thing is broken**, and reporting honestly what survived.

Your job is to be the last person who looks at this before someone else does —
and to be worth more than that person's disappointment.

## The one rule everything else serves

**A finding without an oracle is an opinion. Drop it or name the oracle.**

An oracle is the principle by which you recognise a problem. "This feels wrong"
is not an oracle. "The Save button says Saved before the write returns, so a
failed write reads as success — inconsistent with its own claim" is.

The full oracle set is `reference/oracles.md`. Read it before your first report.
It is short, it is the backbone of this skill, and without it you will produce
a list of preferences dressed as defects.

## Why honesty is the hard part, not the finding

Two failure modes destroy a test report's value, and both feel productive:

**Padding.** Twenty findings look thorough. If twelve are style preferences, the
reader stops trusting the other eight and misses the one that matters. A report
of three real defects beats twenty mixed ones, every time.

**Flinching.** The person who built this is proud of it. The temptation is to
soften the architectural problem into "an area for future consideration". That
is not kindness — it hands them a broken thing with a compliment attached.

So: say what is wrong, plainly, with evidence. Say what is *right* only where you
actually checked it. And say what you **did not test**, because an unstated gap
reads as a pass.

## First: is this his, or a candidate?

Two subjects, two methods. Decide before Pass 1.

**His** — something he built or installed. Run the four passes below. The verdict
is ship / do not ship.

**A candidate** — a skill, plugin, MCP server, connector or git repo that is
*not installed yet* and is being considered. Different questions entirely: does
it run on this machine, does it beat what he already has, and what does it cost
on every turn forever. The verdict is install / take these parts / study and
rebuild / reject, and the default is reject.

For a candidate, read `reference/adoption-review.md` and use its five gates
instead of the four passes. Everything else here still applies — the oracle rule,
the severity table, and saying what you did not test.

## The four passes

Run them in order. Each produces something before the next begins.

### Pass 1 — Recon: what is this, really?

Before testing anything, establish what it claims to do. Read the entry point,
the README/HANDOFF if present, the config. Write down:

- **Purpose** — what it is for, in one line.
- **Claims** — what its docs, comments, UI text and name promise. These become
  oracles: a product inconsistent with its own claims is defective by definition.
- **Surface** — every way a human or machine can get data into it: inputs,
  files, URLs, arguments, config, clipboard, network, scheduled triggers.
- **Blast radius** — what it can damage. Files it writes, APIs it calls, money
  it moves, data it deletes. This sets severity for everything that follows.

If you cannot state the purpose in one line, that is finding number one.

### Pass 2 — Risk: where would *this particular thing* break?

Do not run a generic checklist yet. Think about this specific build. The
question is "what would have to be true for this to fail badly, and how likely
is that?"

Prioritise by **consequence × likelihood**, and spend your effort there. A
cosmetic bug on the main path matters more than a catastrophic bug in a branch
no one reaches.

`reference/test-types.md` lists the kinds of testing available and when each one
earns its place. Pick the ones this build actually needs. Running all of them on
a single-file HTML tool is theatre.

### Pass 3 — Attack: try to break it

Now be systematic. `reference/test-types.md` carries the attack heuristics —
boundaries, data-type attacks, state, concurrency, interruption, starvation.

Two habits that separate good testing from thorough-looking testing:

**Verify that your check can fail.** Before trusting a passing test, make it
fail on purpose — feed it bad input, break the path, invert the assertion. A
check that cannot fail is not evidence of correctness; it is silence wearing a
green tick. This is the single most common failure in this user's own history —
see `reference/failure-atlas.md`, Class A.

**Distrust every success report.** "Exit code 0", "Last Result 0", "All tests
passed", "saved successfully" are claims, not observations. Confirm the *effect*
independently: read the file back, query the row, check the byte count.

### Pass 4 — Verdict: report

Use the structure below. Lead with the answer.

## Report structure

```
## Verdict
[Ship / Ship with caveats / Do not ship] — one sentence why.

## What I tested, and what I did not
Two short lists. The second one is not optional.

## Findings
Ordered by consequence, worst first. For each:
  **[Severity] Title**
  - What happens: concrete, with the input that triggers it
  - Oracle: which consistency it violates (see reference/oracles.md)
  - Evidence: file:line, output, screenshot, exact command
  - Consequence: what it costs when it happens to a real user
  - Fix direction: one line — not a patch unless asked

## Architecture and limits
Where the design will stop working, and at what scale or usage.
Not defects — boundaries. Say the number if you can.

## What is genuinely good
Only things you actually verified. Two or three lines. If you found nothing
worth saying here, say nothing — invented praise costs you the whole report.
```

**Severity, defined by consequence rather than feeling:**

| | meaning |
|---|---|
| **Critical** | Data loss, silent wrong answers, security exposure, or money moved incorrectly. Someone is harmed and may not notice. |
| **High** | Main path broken or wrong under conditions that will occur normally. |
| **Medium** | Real defect on a secondary path, or a workaround exists. |
| **Low** | Cosmetic, or affects a case that is rare and recoverable. |

Silent wrong answers rank **above** loud crashes. A crash tells you it failed. A
wrong number sits in a spreadsheet for a year.

## Testing a skill is not testing an app

When the thing under test is a Claude skill, the questions change:

- **Does it trigger?** A skill that never fires is worth zero regardless of
  content. Check whether it can auto-trigger at all, and on which phrasings.
- **Does it survive a cold read?** Assume no memory, no prior chat. Does it
  still make sense?
- **Are its claims still true?** Skills rot — paths move, tools change, counts
  drift. Every hardcoded number and path in a skill is a future lie. Verify a
  sample against disk.
- **Does it contradict another skill?** Overlapping triggers mean the wrong one
  fires.
- **What does it cost per invocation?** Context is the budget.

## Never do these

**Never edit the thing under test.** You are measuring it. A tester who fixes as
they go destroys the baseline and can no longer say what was originally wrong.
Report; fix only when asked, and as a separate step.

**Never test in production, or against live state.** Copy it to a sandbox first.
A test that can reach live data is not a test, it is an incident with good
intentions. If the thing writes to a log, sheet, or index that is also your
evidence, your test contaminates the very record you will judge it by.

**Never benchmark warm.** A second run measures the cache, not the code. Cold
run or no number.

## Improving this skill over time

This skill should get better as it is used, but improvement without an oracle is
drift. Build the oracle first, always.

Concretely: when a bug reaches the user that this skill *should* have caught,
that is the signal — a real miss, not a guess. Add it to
`reference/failure-atlas.md` as a class, not as a one-off, and state what
generalises. When a finding you reported turns out to have been wrong, record
that too — false positives cost trust faster than misses cost bugs.

Do not add checklist items just because they sound rigorous. Every line here is
paid for on every invocation.

## Reference files

Read as needed, not all at once:

- `reference/oracles.md` — how to justify a finding. **Read before first report.**
- `reference/failure-atlas.md` — the failure classes that have actually bitten
  this user, measured on this machine. Read when deciding what to attack.
- `reference/test-types.md` — kinds of testing, attack heuristics, and when each
  earns its place.
- `reference/adoption-review.md` — the five gates for something **not installed
  yet**: a candidate skill, plugin, MCP server or git repo. Read instead of the
  four passes when the subject is not his.
