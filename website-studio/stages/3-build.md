# Stage 3 — Build

Build the page(s). Architecture is fixed — don't reinvent it per job.

## Copy this checklist

```
Build Progress:
- [ ] Token block in <head> (Stage 2), every rule uses var(--…)
- [ ] Head-meta template pasted + filled (Stage 2 template)
- [ ] Every section: marker pair + matching DOM id
- [ ] Content-map comment after <title>
- [ ] Every img: alt + width/height (or aspect-ratio)
- [ ] JS wrapped in prefers-reduced-motion check
- [ ] Gate: node scripts\sitecheck.mjs <page> — fix FAILs before Stage 4
```

## Architecture (the LeftClick pattern)
- **Single-file pages**: one `.html` per page, CSS and JS embedded. No build
  step, no bundler, no external files unless the user asks.
- **Mobile-first**, responsive to 390px.
- Placeholder images from `https://placehold.co/` (e.g.
  `https://placehold.co/600x400/111111/10b981?text=Team+Photo`) until the
  user provides real ones.
- The Stage 2 token block sits in `<head>`; every rule uses `var(--…)`.

## Section markers (exact format — Stage 4 and 6 depend on them)

```html
<!-- ══ SECTION: Hero ══ -->
<section id="hero"> … </section>
<!-- ══ END: Hero ══ -->
```

- Every top-level section gets a marker pair AND a matching DOM `id`
  (the screenshot script crops by `id`; Stage 6 greps by marker).
- Names: short, human — Hero, Features, Pricing, Testimonials, Footer.

## Content map (top of every page, right after `<title>`)

```html
<!-- CONTENT MAP: Hero → Features → Pricing → Testimonials → Footer -->
```

One line. It's the site's table of contents for future edits.

## Reuse first
Before writing a common section (hero, pricing table, testimonial strip,
footer), check `assets/patterns/INDEX.md`. If a harvested pattern fits the
brief, start from it and re-skin via tokens — faster and already proven.
Update its `hits` count when reused.

## Writing discipline
- Semantic tags (`<header> <main> <section> <footer>`), real heading order.
- Alt text on every image; `width`+`height` on every image (layout shift);
  `aria-label` on icon-only buttons.
- Keep JS tiny and optional: reveal-on-scroll + counters at most, wrapped in
  `prefers-reduced-motion` checks.
- Match the reference's content only — do not invent sections that aren't
  in the brief (no "improving").

## The gate

The build isn't done until the quality gate passes:

```powershell
# ~18 checks: alt text, contrast, headings, meta/OG, links, focus, motion
node "C:\Users\MIS Lakshman\Downloads\website-studio\scripts\sitecheck.mjs" "<site>\index.html"
```

Fix FAILs now (they're minutes here, rounds later). WARNs: judgment call.

## Lessons
Check `learnings/3-build.md` before starting.
