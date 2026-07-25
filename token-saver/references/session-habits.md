# Session habits (how to run sessions cheaply)

## Know the baseline

Type `/context` in a fresh session: typically **~20K+ tokens load before the first word** (system prompt, tool schemas, MCP servers, skills, memory). Every turn re-sends everything so far. Two rules fall out of this:

- **Batch small questions into one session.** Six parallel sessions for six small questions ≈ 120K tokens of pure boilerplate; a 1K-token question in its own session is ~95% overhead.
- **`/clear` between unrelated big tasks.** Task-A baggage gets re-billed on every task-B turn. Never `/clear` mid-task — use `/rewind` to roll back to a checkpoint instead of nuking everything.

The two rules don't conflict: tiny questions share a session; big unrelated tasks get a fresh one.

## Audit `/context` every few sessions

The grid shows what rides along in every session: MCP tool schemas, skills, memory. Each unused MCP server removed (`claude mcp remove <name>`, or edit `.mcp.json`) is thousands of tokens back on **every future session**. This is the single highest-leverage habit for users with many integrations.

## The effort dial

`MAX_THINKING_TOKENS` no longer works on adaptive-thinking models — **effort** is the sanctioned dial. Set per session with `claude --effort low` or switch mid-session via the `/model` picker.

| Work | Effort |
|---|---|
| Routine edits, known fixes, formatting, small scripts | low / medium |
| Planning, architecture, hard debugging | high / xhigh |

Measured on the same bug-hunt: low ≈ 3 turns / ~400 output tokens; xhigh ≈ 9 turns / ~1,500 tokens — same bug found. Direction always holds: high effort explores 2–3× more.

**Plan high, execute medium:** enter plan mode at high effort, approve the plan, drop to medium, say "implement the plan". Cheap first drafts cause expensive retries; an expensive plan makes the cheap draft land in one pass.

## Spec it once (structured specs)

A vague ask triggers clarification loops — and every retry re-reads the whole conversation. Front-load the spec:

```
SITUATION: one line of background
TASK: the deliverable, named concretely
PARAMETERS: inputs, formats, assumptions
OUTPUT: exactly what to produce/print
CONSTRAINTS: size, dependencies, style
FAILURE CONDITIONS: what to do on bad input
VERIFY: how to prove it works
```

Example: "make me an expense splitter" took a full clarification loop; the spec'd version ("Write split.py, zero-dependency CLI; CSV `payer,amount,description` as argv[1]; print per-person net + minimal settle-up transfers; stdlib only, <80 lines; missing file → exit 1 one-line error; VERIFY: create sample.csv, 6 rows, 3 people, run it") built and verified in one shot, zero questions.

## Prompt in English

Same paragraph through the real `count_tokens` API: English 51 tokens (1.00×), Japanese 74 (1.45×), Italian 87 (1.71×), German 118 (2.31×). Reason and instruct in English; ask for the final **output** in the target language — you pay the multiplier only on the deliverable, not the whole conversation.
