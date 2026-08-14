# Agent Architecture — system design at the agent layer

An agent system is a distributed system whose workers are non-deterministic. It
has the same design questions as any other — where does state live, what happens
when a worker dies mid-task, who enforces the budget, how do two workers avoid
clobbering each other — so it belongs in this skill rather than off to one side.

Surveyed from `github.com/topics/self-improving` on 2026-08-14: **306 public
repos** (Python 166, TypeScript 48, JavaScript 19). The three worth studying are
below, each read from its own README rather than from search results.

The bias throughout: **study the architecture, adopt the pattern, install almost
nothing.** Every harness here is a second agent runtime alongside Claude Code,
with its own API keys billed separately and its own context cost per turn. The
ideas are portable; the installations mostly aren't worth it.

---

## The three systems

### hive — `aden-hive/hive` (10.9k stars, Apache-2.0)

Python 3.11+. **Runs natively on Windows** via `quickstart.ps1` / `hive.ps1`, or
WSL. Needs API keys for OpenAI / Anthropic / Gemini.

A "Queen" agent leads a colony; workers are spawned clones running in parallel.
Crash-safe state and recovery, real-time cost enforcement, and human escalation
through Slack or Telegram.

**The architectural idea worth taking — the pilot/systematize/delegate loop.**
The Queen does the work herself once, then converts what she learned into a
*skill plus playbook* — a written, repeatable process — and only then spawns
workers to run it at scale. The insight is that **delegation before
systematization multiplies error instead of throughput.** You cannot hand out
work you haven't yet described precisely, because each worker will invent its own
interpretation and you'll get N different outputs.

This is worth naming because it generalises well past agents: it is the same
reason the VKSG systems that work are the ones where somebody did the job by hand
first and wrote down what they did.

**The mechanism that's genuinely missing here — budget ceilings with automatic
model degradation.** Hive enforces cost in real time and downgrades to a cheaper
model rather than stopping. Nothing in the current Claude Code setup does this:
a runaway task burns tokens until it finishes or the limit hits. Given that
tokens are the main running cost, a hard ceiling that degrades instead of dying
is the single most valuable idea in the whole survey.

### Raven — `EverMind-AI/Raven` (3.5k stars, Apache-2.0)

"The self-improving agent harness." CLI/TUI. **Native PowerShell installer for
Windows**; also Linux, macOS, WSL2. Provider-agnostic (OpenAI, Anthropic, Groq,
local Ollama). Durable memory via EverOS; Deep Research via MiroThinker;
connectors for 12+ messaging platforms.

**The idea worth taking — Agent Templates.** A workflow that worked once gets
frozen into a reusable template rather than being rediscovered next time. The
architectural claim underneath: *the unit of learning is the workflow, not the
fact.* Remembering "the client prefers X" is weak; remembering "here is the
seven-step process that produced a good result, in order" is strong.

Compare against what's already here: `MEMORY.md` stores facts well and skills
store processes well, so this is largely already solved — with one gap. There's
no lightweight path between them. A workflow that works once but doesn't yet
justify a whole skill has nowhere to live, so it evaporates. That gap is worth
closing with a note in the relevant skill rather than by installing Raven.

### prime-agent — `PrimeIntellect-ai/prime-agent` (15.7k stars, MIT)

**macOS and Linux only.** No Windows or WSL support in the installer, so it
cannot run on this machine — study it, don't plan around it. Two further
cautions: installation is `curl … | sh` from a remote URL, and the README states
plainly that it executes model-generated Python with your user permissions and is
**"not a security sandbox."**

Two real architectural ideas:

**RLM (Recursive Language Model)** — context is held as *variables* in a
persistent Python REPL, and subagents are called like *functions* (`rlm(...)`).
Instead of a conversation that grows until it's compacted, you get named handles
to large objects that stay out of context until needed. This is the correct
answer to context bloat in principle: **stop passing data around, pass references
to it.** It's also, in miniature, why "write the intermediate result to a file and
read the part you need" beats "keep it all in the conversation."

**Continual Harness with `/refine`** — supplemental prompts, memories, skill
descriptions and subagent specs are durable state, edited through a `/refine`
command that **records the history of the change**. Not just what the instruction
says now, but what it used to say and why it moved.

That last part is the gap. The `HANDOFF.md` rule already says *correct what's now
wrong, don't just append* — which is right, and which destroys the record of why
it changed. Someone reading a corrected handoff sees the current state and cannot
tell which parts were hard-won corrections and which were obvious from day one.
Those are very different kinds of instruction and the second kind is much safer
to overrule. **Keeping a short "what changed and why" log beside a corrected
document recovers that signal at almost no cost** — which is exactly what
`issues-log.md` is for in this skill.

---

## What this means for the setup here

Mapping the patterns against what already exists:

| Pattern | Status |
|---|---|
| Durable memory across sessions | Solved — `MEMORY.md` + per-repo `HANDOFF.md` |
| Systematize before delegating | Solved — skills, and app-forge v3 in particular |
| Workflow-as-template | Solved for big workflows; **gap** for one-off workflows too small to justify a skill |
| Refine with recorded history | **Gap** — corrections overwrite the reasoning that produced them |
| Budget ceiling with graceful degradation | **Gap** — nothing enforces a per-task token cap |
| Crash-safe resumable long tasks | Partial — chunk-with-cursor works, but is rebuilt per app |

Two of those gaps are worth acting on and neither requires installing anything:

1. **A per-task token ceiling** that degrades rather than stops. This is the
   highest-value item in the survey because it maps directly onto the main
   running cost.
2. **A change log beside corrected instructions** — one line per correction:
   date, what changed, what went wrong that caused it. Cheap, and it prevents the
   slow loss of hard-won knowledge that overwriting causes.

## The general lesson

Every harness here converges on the same three-part answer: **durable state,
explicit budgets, and systematize-before-delegate.** That convergence is the
finding — when three independent teams solving the same problem land on the same
structure, the structure is probably right, and it's worth more than any one of
their implementations.

None of it requires their code. It requires deciding where state lives, who
enforces the budget, and what gets written down before work is handed off — which
are the ordinary system design questions in this skill, applied to agents.
