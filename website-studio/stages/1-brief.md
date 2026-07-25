# Stage 1 — Brief

Understand the ask in **at most 3 questions**, then route. Don't interrogate;
if the user already gave it, don't ask again.

## What to find out
1. **Source** — is there a reference (screenshot / URL / existing template /
   existing site folder), or is this from scratch?
2. **Goal** — copy exactly, design fresh, rebrand, small edit, or publish?
3. **Destination** — where does the site live / go?

## Route (same table as SKILL.md)
- Copy a design or build fresh → stages **1 → 2 → 3 → 4**
- Rebrand a template → **1 → 5 → (6)**
- Small content edit → **6 only**
- Preview / publish → **7**

## Output — the brief block (5 lines, exact shape)

```
Goal:        copy the Twingate landing page, desktop-first
Route:       2 → 3 → 4
Source:      Downloads\refs\twingate.png (1920px full-page screenshot)
Brand:       none given — match reference exactly
Destination: C:\Users\MIS Lakshman\Downloads\twingate-copy\
```

Show the block, get a nod, then load the next stage.

## New-site rule
- Default folder: `C:\Users\MIS Lakshman\Downloads\<site-name>\` — confirm
  the name before creating it.
- Run `git init` in it **immediately** (owner safety-net rule: every new
  project folder gets version-control undo from day one):

```powershell
# Creates the folder and gives it a git safety net
New-Item -ItemType Directory -Force "C:\Users\MIS Lakshman\Downloads\<name>" | Out-Null
git -C "C:\Users\MIS Lakshman\Downloads\<name>" init -b main
```

## Lessons
Check `learnings/1-brief.md` before starting.
