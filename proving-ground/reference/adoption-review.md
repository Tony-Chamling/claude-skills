# Adoption Review — testing something not installed yet

The four passes assume the thing under test is **his**. This mode is for a
**candidate**: a skill, plugin, MCP server, connector, or git repo that someone
else wrote and that is being considered for this machine.

The failure mode inverts. Testing his own work, the risk is flinching — softening
a real defect to spare the builder. Testing a stranger's work, the risk is
**credulity**: the README is confident, the demo works, and you write it up as
verified.

## The one rule

> **The README is a claim, not evidence. A gate is passed against his machine and
> his files, or it is not passed.**

Every rejection in the record below was a tool that described itself accurately
and still failed here.

## Where this sits — three tools, one chain

Adoption already has two tools on this machine, and this is the third. They
overlap enough to fire on each other's questions, so the boundary is worth
holding:

| Question | Tool | Answers with |
|---|---|---|
| "what's out there / what am I missing?" | `trend-radar` | a ranked shortlist |
| "do I already have this / will it clash?" | `librarian` | the incumbent, and the conflict |
| "does this one actually work here, and what does it cost?" | **this mode** | measured evidence, and a verdict |

Run them in that order. Each hands the next one its input: radar names the
candidate, the librarian names the incumbent, and this mode is the only one that
**runs the thing**. If you arrive here without knowing the incumbent, get it
first — Gate 4 cannot be passed without it.

Do not re-do the other two. Discovery and inventory are cheap and already done;
your value is the part that requires execution.

## The default verdict is Reject

Adoption is asymmetric, and this is the whole reason this mode needs gates rather
than a score:

- Installing takes a minute. Removing does not always work — cloud plugin bundles
  came back after a prune and cannot be disabled locally.
- The **benefit** is occasional and memorable. The **cost** is per-turn, silent,
  and permanent. Memory rates the benefit and never sees the cost.
- Nothing on the machine reports the cost of an installed thing. There is no
  error, no warning, no line in a log. You only find it by measuring.

A scoring rubric lets a pleasant candidate accumulate points and get in. Gates do
not. The candidate starts rejected and must earn each gate; **any single NO ends
the review** — name the gate and stop, rather than testing the rest for
completeness.

## The measured record

Adoption calls already made on this machine, and what testing actually found:

| Candidate | What it claimed | What testing found |
|---|---|---|
| markitdown | converts anything to clean markdown | corrupted long digit strings — **bank A/c numbers** — invisible unless you check that one field |
| docling | better document parsing | lost to the incumbent `pdfplumber` on the fields that matter |
| Semble | semantic code search | his largest file is 2,512 lines; `grep` already wins. Nothing to beat |
| claude-obsidian | Obsidian integration | requires WSL. Not installed here. Cannot run at all |
| muapi media skills | 10 media skills | no API key → installed, charging context every turn, has never run once |
| mattpocock plugin | 25 useful skills | 11 auto-load **every turn**. Took 3 by hand instead |
| RapidOCR v6 | better OCR than v3 | visibly better raw text, **worse** extracted fields. Reverted |
| ifct2017 | Indian food composition data | real data, but kJ + grams (1000× unit trap) and AGPL-3.0 |
| commercial-legal | contract review | quality was fine. Blocker was VKSG data authorization |
| cloud plugin bundles | opt-in extras | 13 were back after a prune and cannot be disabled locally — but then *measured* at **+53 tok total**. Irreversible, not expensive. The prune was the wrong fix |

**The generalisation:** the last four tooling articles read before an adoption
decision were wrong about what the tool does — four for four. Documentation
describes intent. Only execution describes behaviour.

## Repo or skill — which gates bite hardest

| | a git repo / tool | a skill / plugin / MCP server |
|---|---|---|
| Main risk | **code you will run** — what it executes, what it sends | **text that enters context** — what it costs every turn |
| Hardest gates | 1 (safety) and 2 (runs here) | 5 (per-turn cost) and 4 (incumbent) |
| Usual right answer | take the technique, not the dependency | study and rebuild — see Gate 4 |

## The five gates

### Gate 1 — Provenance and blast radius

Read it before you run it. A candidate is untrusted code until proven otherwise,
and "it's on GitHub with 4k stars" is not provenance.

**The test:**
- `grep` the source for every network call, every credential read, every write
  outside its own folder. Do not accept "fully offline", "no telemetry" or
  "zero config" as stated — confirm each one in the code, and say you did.
- Read the install script and any `postinstall` hook. That is where a repo does
  the thing its README does not mention.
- Check the licence. AGPL/GPL is a real constraint on anything that would touch
  VKSG work — state it plainly, not as a footnote.
- Check it is alive: last commit, open issue count, whether issues get answers.
  A dead repo is a maintenance liability, not a free tool.

**Kill conditions:** it sends file contents anywhere; it needs credentials it
does not name up front; the licence forbids the intended use.

### Gate 2 — Does it run on *this* machine

Windows 11, PowerShell 5.1 and Git Bash, **no WSL**, Quick Heal active, Downloads
on `D:`, no assumed build toolchain, no assumed API key.

**The test:** run the smallest real example — cold, in a sandbox, on one of *his*
files rather than the project's demo fixture. A demo fixture is chosen by the
author to succeed.

**Kill condition:** it needs WSL, Docker, or a key he does not have. A candidate
that cannot execute is not "promising, for later" — it is rejected. The muapi
skills are what the softer verdict costs: installed, unable to run, and charging
context on every turn since.

### Gate 3 — Does it do what it claims, on his data

**The test:** find the artefact whose correct answer is already known — the
verified `.xlsx`, the invoice with hand-checked fields — and run the incumbent
and the candidate over the same input. Compare the **field that matters**, not
the impression the output gives.

This is the RapidOCR lesson: raw output got visibly better and the extracted
fields got worse. Judging on the proxy would have shipped a regression. It is
also the markitdown lesson — the failure was in one field, in a document that
otherwise converted beautifully.

**Kill conditions:** the improvement is visible only on a proxy; or there is no
known-correct baseline to score against, in which case the honest finding is
"unverifiable as offered" — a rejection, not a pass.

### Gate 4 — Does it beat what he already has

Every candidate has an incumbent. Name it. Sometimes it is a tool, sometimes it
is `grep`, and sometimes it is **do nothing** — a genuine competitor with a
per-turn cost of zero and no failure modes.

**The test:** state the margin as a number, or state that there is none.
"Also good" is a rejection. Overlap with something already installed is *worse*
than absence, because two things that do the same job means the wrong one fires.

Workflow fit is part of this gate, not a separate nicety: if the gain requires
him to change how he works, the change is part of the price. Count it.

For skills and prompt-ware the standing rule on this machine is that repos are
**study material** — the usual correct verdict is to extract what generalises and
write his own version, not to vendor the files in. So report the technique worth
stealing, not the file worth copying.

**Kill conditions:** no measurable margin over the named incumbent; the margin
exists only after a workflow change he did not ask for; or you cannot name an
incumbent at all — which does not mean there isn't one, it means this gate has
not actually been tested yet. Say that rather than passing it.

### Gate 5 — What it costs every turn, forever

This gate has no equivalent in ordinary testing, and it is the one that gets
skipped. Three costs, in increasing order of damage:

1. **Disk** — irrelevant.
2. **Per invocation** — the skill body, paid only when it fires. Cheap, bounded.
3. **Per turn, every session, forever** — the description line in the skill list,
   MCP tool schemas, plugin bundles that auto-load. This compounds, and it is
   paid whether or not the thing is ever used.

**Displacement is the hidden defect.** Description slots are finite. Installing
one skill can push existing skills down to name-only, and a skill with no
description **cannot auto-trigger** — it goes dark. That is a functional
regression in unrelated, already-working skills, caused by an install, reported
by nothing. You only find it by counting before and after.

**The test — measure, never estimate:**

```
# 1. cold baseline, in a NEW session. Pass -SessionId - see the warning below.
powershell -File "$env:USERPROFILE\.claude\skills\token-saver\scripts\context-cost.ps1" -SessionId <guid>
#    note the startup number

# 2. install the candidate

# 3. another NEW session, same command, that session's own id
#    the delta IS the cost, per turn, from here on
```

Three rules on that measurement:

- **Always pass `-SessionId`.** Without it the script picks the newest-*created*
  transcript, which is the wrong one whenever a second session is open — and it
  reports that wrong number without complaint. It has already printed a plausible
  wrong figure three separate times. A Gate 5 number measured on someone else's
  session is worse than no number, because it looks like evidence.
- **A new session each time.** A warm one measures the cache, not the load.
- **Report the delta, not the total.**

Then check displacement: count how many of his skills still carry a description,
before and after. Assert the **shape** — "fewer than before" — never the figure;
the figure rots within a day. If the count dropped, name which skills went dark.
That is a finding at High.

Then check trigger collision: does the candidate's description overlap an
existing skill's? Overlapping triggers mean the wrong skill fires, silently, on
phrasings that used to work.

**Kill condition:** a per-turn cost with no per-turn benefit.

Aim that at the right surface. Measured on this machine: 13 returned cloud plugin
bundles cost **+53 tokens total**, and deferred tools are near-free — plugins are
not where the money goes, and "prune the plugins" is the wrong recommendation.
**Connectors are the expensive surface**, and an always-loaded MCP server pays its
full tool schemas on every turn of every session whether called or not. Price the
candidate by which of those it actually is, and say which — do not assume, and do
not carry over a figure from a different surface.

## Verdict vocabulary

Ship / do not ship does not apply here. Use these:

- **Install** — passed all five. Name the incumbent it beat and the margin.
- **Take these parts** — name the specific files or settings, and say explicitly
  what to leave behind.
- **Study and rebuild** — the default for skills and prompt-ware. Report what
  generalises so he can write his own; do not hand back files to copy.
- **Reject** — one line: which gate, and the measured reason.

## The receipts

A verdict is only worth the evidence attached to it. A review that recommends
installing must show, for each gate, one of: the command run and its output, the
file:line grepped, or the number measured. A gate with no receipt did not happen
— mark it in *What I did not test* rather than passing it quietly.

The single most valuable line in the report is the one naming the incumbent and
the margin. Without it, "this is good" is a preference.

## Record the rejection, not just the verdict

Rejected candidates come back. The same repo gets re-pitched by the next article,
the next trend scan, the next session that has no memory of this one. A rejection
with no recorded reason costs the entire evaluation a second time.

So end an adoption review with a line built to be stored: **candidate, date, gate
failed, measured reason.** One sentence. That line is worth more six months from
now than the report it came from.

**Put it in the report body, not only in your own memory.** Filing it in agent
memory is fine and cheap, but that file is read only when *you* are spawned again
— and the re-pitch almost always arrives in an ordinary session that never calls
you. The line has to travel back in the report so the main session can put it
somewhere every future session will see. Do both; the report is the one that
matters.

## Never do these

- **Never install it to evaluate it.** Clone or copy to a sandbox, read it there,
  run it there. Installing first makes the baseline unrecoverable, and for
  anything cloud-side may not be reversible from this machine at all.
- **Never run the project's own test suite as evidence it works for him.** It
  proves the thing works on its authors' data, which was never in doubt.
- **Never judge a skill by reading it.** Skills fail by not triggering. One that
  reads beautifully and never fires is worth zero.
- **Never benchmark warm.** Cold run, or no number.
