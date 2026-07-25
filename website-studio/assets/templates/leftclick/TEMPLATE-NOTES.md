# LeftClick template — provenance & cleaning notes

**Origin:** gifted by its owner — the folder arrived literally named
"LeftClick_s Website (take it!)" (Nick Saraev / LeftClick agency, 2025-26).
4 pages: index, services, about, contact. Single-file architecture: embedded
CSS/JS, no build step, Inter font, black + emerald design system.

**Cleaned on 2026-07-10 (what was stripped):**
- All Calendly booking links → `#book-a-call` placeholder.
- `data-netlify="true" netlify-honeypot="bot-field"` form attributes removed
  from contact.html — the form is decorative until connected. (If the user
  deploys to their own Netlify, Stage 7 can re-add `data-netlify="true"` and
  submissions will flow to *their* account.)
- NOT copied at all: the donor's `.git` history, `.netlify/` state
  (siteId), `netlify.toml`, and `CLAUDE.md`.

**Still in the pages (fine, but replace during rebrand):**
- LeftClick's name, founders (Nick Saraev, Noah Edis), testimonials, press
  logos, and copy — Stage 5 Step 3 replaces these section by section.
- The word "analytics" appears in *marketing copy* only — it is not a tracker.
- Original image URLs (some remote) — swap for the user's own or placehold.co.

**No section markers yet:** the donor pages predate our marker convention.
Stage 5 adds `<!-- ══ SECTION: … ══ -->` markers as it re-fills each section.
