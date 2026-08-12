# Self-Improving Playbook — reference

The playbook is a single file — **`playbook.json` in this skill's folder** (the same
folder as SKILL.md). That is the canonical location; never improvise another path, and
never create a second playbook elsewhere. If a different environment can't reach this
folder (e.g. a claude.ai sandbox), work from a session copy and deliver the updated
file back to the owner with a one-line reminder to re-upload it.

If the file is missing: create it **from the template below** — never invent a
structure. If a found file has an older shape: migrate it to this schema, keeping every
entry, and say so in one line.

## Schema (version 3)

One flat `lessons` list; `category` does the sorting. All fields required.

```json
{
  "version": 3,
  "updated": "YYYY-MM-DD",
  "owner_profile": "one line about the owner and environment",
  "lessons": [
    {
      "id": "short-kebab-slug",
      "category": "rule | strategy | recipe | pitfall | anti-pattern | domain | note",
      "stack": "html | static | gas | node | python | baas | *",
      "lesson": "the fact, stated so a stranger could apply it",
      "confidence": 0.9,
      "evidence": "what actually happened that taught this",
      "source": "owner-correction | build-experience | seed",
      "added": "YYYY-MM-DD",
      "last_confirmed": "YYYY-MM-DD",
      "retired": false
    }
  ]
}
```

Grading → starting confidence: **HIGH** (explicit correction: "use X not Y",
"always/never…") → rule at 0.9. **MEDIUM** (clear approval: "perfect", "exactly") →
strategy at 0.7. **LOW** (passing preference) → note at 0.5.

## Phase 2 — RECALL (before writing any code)

1. Read the whole file. Apply every non-retired entry matching the chosen stack, plus
   all `stack: "*"` entries.
2. **Precedence:** current explicit user instruction > higher confidence > lower >
   defaults. If the request contradicts a rule at ≥0.8, surface it in ONE line —
   "Your standing rule says single-file HTML; you asked for React this time, so React
   it is. Update the rule or one-off?" — then follow the answer. Never silently obey
   the old rule, never silently drop it.

## Phase 6 — LEARN (after the build)

Append what was genuinely learned (not a diary): what worked → strategy, what broke and
why → pitfall, what must never be retried that way → anti-pattern, owner corrections →
rule. Every new entry carries `evidence`. Confirm what was saved in one line.

### How to write the file — append, never re-emit

**Edit `playbook.json` in place with targeted edits. Never rewrite the whole file.**
Adding one lesson must change ~15 lines, not ~860.

- Insert the new lesson object at the **end of the `lessons` array**; touch nothing else
  except the top-level `updated` date.
- **Preserve existing key order, indentation and spacing exactly** as found. Do not
  reorder keys, do not re-pretty-print, do not normalise the file "while you're in there".
- Editing an existing lesson (`confidence`, `last_confirmed`, `retired`, `evidence`)
  means changing those specific lines only.
- Reserialising the file — reading it into an object and writing the object back out —
  reorders keys and produces a diff that hides the real change. This repo is version
  controlled: a whole-file diff makes `git log -p` useless for auditing what the skill
  has actually learned, which is the entire point of keeping the playbook in git.

## Self-healing — memory that can be wrong

A lesson is a hypothesis with a track record, not scripture.

- **Confirmed today** (applied it, outcome matched): set `last_confirmed` to today.
- **Contradicted today** (applied it, real outcome disagreed): multiply `confidence`
  by 0.6, record the contradiction in `evidence`, and tell the owner in one line
  ("today's build contradicted the lesson about X — lowered its weight").
  The real outcome wins over the memory — always. "The stored lesson says X, so
  today's result must be a fluke" is the poisoned-memory failure mode.
- **Below 0.3** → set `retired: true` (keep the entry; it documents a dead end).
- **Rules from owner corrections** decay the same way but are only *retired* with the
  owner's explicit confirmation — flag, don't delete.

## Growth control (no swamps)

- Cap ~10 active lessons per stack. On overflow, merge duplicates into the strongest
  entry (union the evidence) and retire the rest.
- Before adding, check for an existing entry that already covers it — update that one
  (bump confidence, refresh `last_confirmed`) instead of duplicating.
- **Never store secrets** — no API keys, passwords, tokens, or private data, ever.
