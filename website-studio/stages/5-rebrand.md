# Stage 5 — Rebrand a Template

Take a donor site and make it the user's — **safety sweep first, content
second.** Never re-skin a template that still contains its old owner.

## Step 1 — The strip (BEFORE any content edit)

Sweep the donor folder and remove every trace of the previous owner:

- `.netlify/` folder and `netlify.toml` (old hosting identity)
- git remotes: `git remote -v`, then
  `git remote remove origin` (repeat for any other remote)
- Calendly / booking / analytics / chat-widget links and embed scripts
- Old site IDs, verification meta tags, old SEO/meta/OG tags, old sitemap
- The old owner's names, emails, socials, phone numbers

```powershell
# Finds leftovers to strip (run in the donor folder)
Select-String -Path *.html -Pattern 'calendly|netlify|analytics|gtag|fbq|mailto:' | Select Path,LineNumber,Line
```

## Step 2 — The strip report (show the user, wait for OK)

```
STRIP REPORT — <donor name>
Removed: .netlify\ folder, netlify.toml
Removed: git remote origin → github.com/<olduser>/<repo>
Replaced: 6 Calendly links → #book-a-call
Removed: 1 analytics script (gtag)
Kept:    all layout, styles, images
```

## Step 3 — Re-skin and re-fill
1. Swap the Stage 2 token block (colors/fonts) — the whole look changes in
   one 25-line edit.
2. Replace content **section by section** (grep the markers; if the donor has
   no markers, add them as you go — future edits get cheap).
3. Placeholder images → the user's real ones as they arrive.

## The bundled donor
`assets/templates/leftclick/` (4 pages) is already pre-cleaned — no Calendly,
no Netlify, no git. For that one, skip straight to Step 3.

## Lessons
Check `learnings/5-rebrand.md` before starting.
