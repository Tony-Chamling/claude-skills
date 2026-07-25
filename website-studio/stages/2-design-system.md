# Stage 2 — Design System

Produce the **token block**: every color, font size, spacing and radius the
site will use — decided once, up front, so the build never improvises.

## Two modes
- **Extract** (there is a reference): read the screenshot/URL and name its
  exact values — hex colors, font family/weights, heading sizes, section
  padding, radii, shadows. Don't "improve" the reference; record it.
- **Choose** (from scratch): pick values using
  `references/design-excellence.md` — one accent + neutral ramp, one modular
  type scale, 8-pt spacing, one radius scale. The LeftClick worked example
  there shows what a finished set looks like.

## Output — the token block (≤25 lines, goes in the page `<head>`)

```html
<!-- ── DESIGN TOKENS ─ change these to re-skin the whole site ── -->
<style>
:root {
  /* color */
  --bg: #000000;  --card: #111111;  --text: #f5f5f5;  --muted: #9ca3af;
  --accent: #10b981;  --accent-hover: #34d399;  --accent-active: #059669;
  /* type  (Inter, weights 400/700, scale ×1.25, fluid via clamp) */
  --font: 'Inter', system-ui, sans-serif;
  --fs-body: 16px;
  --fs-h3: clamp(20px, 18px + 0.6vw, 25px);
  --fs-h2: clamp(25px, 22px + 0.9vw, 31px);
  --fs-h1: clamp(31px, 24px + 2.2vw, 49px);
  /* space (8-pt grid) & shape */
  --sp-1: 8px;  --sp-2: 16px;  --sp-3: 24px;  --sp-4: 40px;  --sp-section: 96px;
  --radius-s: 4px;  --radius-m: 6px;  --radius-l: 8px;
  --shadow: 0 4px 24px rgba(0,0,0,.35);
}
</style>
```

Every rule in the page uses `var(--…)` — so a re-skin (Stage 5) is a
25-line edit, not a hunt through the file.

## Head-meta template (Stage 3 pastes and fills — sitecheck enforces it)

```html
<title><!-- 10–60 chars: Brand — what it is --></title>
<meta name="description" content="<!-- 50–160 chars -->">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta property="og:title" content="">
<meta property="og:description" content="">
<meta property="og:image" content="https://placehold.co/1200x630/111111/10b981?text=OG">
<meta name="theme-color" content="#000000">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><text y='14' font-size='14'>◆</text></svg>">
```

`<html lang="en">` on the root. OG image placeholder → real 1200×630 before
publish.

## Contrast check (always)
Body text vs its background ≥ 4.5:1. If the extracted values fail, tell the
user — copy exactly if they insist (it's their reference), but say so.

## REFRESH (on request only)
When the user says "refresh your design knowledge": web-check current
best practice, update `references/design-excellence.md`, and append a dated
line to its `## Changelog`. Never automatic, never mid-job.

## Lessons
Check `learnings/2-design-system.md` before starting.
