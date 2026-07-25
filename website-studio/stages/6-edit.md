# Stage 6 — Edit (Shopify-style)

Small content changes on an existing site: "change the phone number",
"swap the hero photo", "make the green blue", "update the price".
Highest-frequency stage — keep it the cheapest.

## The method: grep, slice, edit

1. **Find the section** — never read the whole file:

```powershell
# Lists the page's sections (reads only the marker lines)
Select-String -Path index.html -Pattern '══ SECTION:' | Select LineNumber,Line
```

2. **Read only that slice** — from `SECTION: X` to `END: X` (partial read,
   offset + limit).
3. **Edit in place** — exact string replacement on the slice.
4. **Show only before → after:**

```
Hero, line 214
before:  Call us: 022-4000-1234
after:   Call us: 022-4000-9999
```

5. **Commit** if the site folder is a git repo (it should be — Stage 1 rule):

```powershell
git -C "<site>" commit -am "Update phone number in Hero"
```

## Common asks, one move each
- **Text/price/date** → string replace inside the section slice.
- **Photo** → replace the `src` (and `alt`!) in the slice.
- **A color everywhere** → edit ONE token in the `:root` block (that's why
  tokens exist) — never chase hex codes through the file.
- **Hide a section** → comment it out between its markers; don't delete.
- **New section** → this is Stage 3 work; load `3-build.md` too (only then).

## Discipline
- **Never load stages 2–5 for an edit.** If the ask grows into a redesign,
  say so and re-route via Stage 1 instead of quietly scope-creeping.
- No marker on the page? Add markers for the section you touched (leave the
  page better than you found it), note it in the journal.
- Anything visual changed? Confirm objectively in one command — shoot the
  section and score it against the pre-edit crop:
  `node …\scripts\compare.mjs "<site>\_shots\hero.png" "<site>\_shots_before\hero.png"`
  (expected: only the intended change shows red in the diff).

## Lessons
Check `learnings/6-edit.md` before starting.
