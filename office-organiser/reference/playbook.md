# The playbook — how this skill learns

`reference/playbook.json` is the skill's memory. Same schema as app-forge's playbook
(version 3) so the pattern is consistent across skills: one flat `lessons` list, with
`category` doing the sorting.

Always go through `scripts/playbook.py` rather than hand-editing the JSON — it keeps
the dates, confidence arithmetic and growth cap consistent.

## Schema

```json
{
  "version": 3,
  "updated": "YYYY-MM-DD",
  "owner_profile": "one line about the owner and their files",
  "lessons": [
    {
      "id": "short-kebab-slug",
      "category": "rule | strategy | pitfall | anti-pattern | domain | note",
      "scope": "drive | local | *",
      "lesson": "the fact, stated so a stranger could apply it",
      "confidence": 0.9,
      "evidence": "what actually happened that taught this",
      "source": "owner-correction | run-experience | seed",
      "added": "YYYY-MM-DD",
      "last_confirmed": "YYYY-MM-DD",
      "retired": false
    }
  ]
}
```

## Recall — before proposing anything

```bash
python scripts/playbook.py show --scope drive
```

Apply every non-retired lesson matching the scope, plus all `scope: "*"` lessons.

**Precedence:** the user's current instruction beats a stored lesson, always. Higher
confidence beats lower. If the request contradicts a lesson at ≥ 0.8, say so in one
line — "your standing rule is FY folders, this request says calendar year; going with
calendar year — make it the new rule, or one-off?" — then follow the answer. Silently
obeying the old rule and silently discarding it are both wrong.

## Learn — after the run

```bash
python scripts/playbook.py learn \
  --category rule \
  --scope drive \
  --lesson "Audit archives at VKSG use FY folders, April-March, never calendar year" \
  --evidence "Tony corrected a calendar-year proposal on the Audits folder" \
  --source owner-correction
```

Starting confidence follows how strong the signal was:

| Signal | Category | Confidence |
|---|---|---|
| Explicit correction — "always X", "never Y", "use X not Y" | `rule` | 0.9 |
| Clear approval — "perfect", "exactly right" | `strategy` | 0.7 |
| Passing preference, or something you inferred | `note` | 0.5 |

Record what transfers to the next folder, not what happened today. "Organised the
Audits folder" is a diary entry. "Bulk-uploaded archives have worthless file dates —
derive the year from the parent folder" is a lesson.

## Self-healing — memory that can be wrong

A lesson is a hypothesis with a track record, not scripture.

```bash
python scripts/playbook.py confirm <id>      # applied it, outcome matched
python scripts/playbook.py contradict <id> --evidence "..."   # reality disagreed
```

`confirm` refreshes `last_confirmed`. `contradict` multiplies confidence by 0.6 and
appends the contradiction to the evidence. Below 0.3 a lesson auto-retires — the entry
stays, because a documented dead end is worth keeping.

**The real outcome always beats the stored memory.** "The playbook says X, so today's
result must be a fluke" is the poisoned-memory failure mode and it is how a learning
system gets worse over time instead of better. Tell the user in one line when a lesson
gets contradicted.

Lessons that came from an explicit owner correction decay the same way, but only retire
with the owner's confirmation — flag them, don't drop them.

## Growth control

`playbook.py` caps active lessons at 12 per scope. On overflow it merges the weakest
into the strongest overlapping entry rather than growing without limit. Before adding,
it checks for a lesson that already covers the same ground and bumps that one instead
of duplicating.

Never store secrets, account numbers, passwords or file contents. The playbook is about
*how to organise*, not about what the documents say.
