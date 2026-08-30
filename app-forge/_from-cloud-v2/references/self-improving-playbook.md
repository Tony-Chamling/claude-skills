# Self-Improving Playbook — reference

## Canonical location (never improvise)

| Environment | Path |
|---|---|
| Claude Code on the owner's Windows | `C:\Users\<name>\claude-apps\playbook.json` (create `claude-apps` if needed) |
| claude.ai sandbox | `/home/claude/playbook.json` during the session; **always deliver the updated copy in outputs** and remind the owner to re-upload it next session (the sandbox forgets; the file is the memory) |
| Cowork | `playbook.json` at the workspace root |

If the file is missing: create it **from the exact template below** — never invent a
structure. If a found file has an older/odd shape: migrate it to this schema, keeping
every rule, and say so in one line.

## Schema (version 2)

```json
{
  "version": 2,
  "owner_profile": "one line about the owner and environment",
  "rules": [
    {"id": 1, "confidence": "HIGH", "rule": "…", "added": "YYYY-MM-DD"}
  ],
  "strategies": [
    {"stack": "single-file HTML", "note": "…"}
  ],
  "anti_patterns": [
    {"stack": "…", "pattern": "what was tried", "why": "why it fails"}
  ],
  "lessons": [
    {"date": "YYYY-MM-DD", "stack": "…", "lesson": "…"}
  ]
}
```

## Template for a brand-new playbook

```json
{
  "version": 2,
  "owner_profile": "Non-coder, Windows 11, PowerShell. Plain language. Safe option first.",
  "rules": [
    {"id": 1, "confidence": "HIGH", "rule": "Default to single-file HTML apps, launched via a Start <App>.bat file.", "added": ""},
    {"id": 2, "confidence": "HIGH", "rule": "Owner folders are not git repos. Never overwrite without warning; advise a backup.", "added": ""},
    {"id": 3, "confidence": "HIGH", "rule": "Never use a paid or online service silently. Say so first.", "added": ""},
    {"id": 4, "confidence": "HIGH", "rule": "Every delivered HTML app includes the crash-catcher snippet (self-correcting-loop.md).", "added": ""},
    {"id": 5, "confidence": "HIGH", "rule": "Every delivered app ships with its test_<app> file; on improve jobs run it first.", "added": ""}
  ],
  "strategies": [],
  "anti_patterns": [],
  "lessons": []
}
```

## Precedence (conflicts)

**Current explicit user instruction > HIGH > MEDIUM > LOW > defaults.**
If the user's request contradicts a HIGH rule, surface it in ONE line — "Your standing
rule says single-file HTML; you asked for React this time, so React it is. Update the
rule or one-off?" — then follow the user's answer. Never silently obey the old rule,
never silently drop it.

## Growth control (no swamps)

- Max **10 lessons per stack**. On overflow: merge duplicates upward into one
  `strategies` note, delete the merged lessons.
- Anti-patterns are permanent unless the owner retires one.
- A rule may only be deleted or downgraded with the owner's explicit confirmation.
- Before every build, apply only entries matching the chosen stack + all rules.

## Correction capture (grading)

- **HIGH** — explicit correction ("use X not Y", "always/never …") → new rule, applied
  from now on.
- **MEDIUM** — clear approval of an approach → `strategies` entry.
- **LOW** — passing preference → lesson-level note.
Confirm what was saved in one line.
