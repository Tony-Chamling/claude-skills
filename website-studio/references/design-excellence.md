# Design Excellence — the taste checklist

What separates world-class sites (Stripe / Linear / Vercel class) from
amateur ones. Stage 2 applies this; Stage 4 checks it; sitecheck.mjs
enforces the mechanical parts. Checklists, not essays. Updated only via
the REFRESH move (dated, below).

## Type
- One modular scale (ratio ≈ 1.25) — but sizes are FLUID:
  `--fs-h1: clamp(31px, 24px + 2.2vw, 49px)` — text glides between phone
  and desktop instead of jumping at breakpoints. Body stays ≥16px always.
- Max 2 font families, ≤4 weights total per page. `font-display: swap` on
  every @font-face; prefer system stacks or self-hosted WOFF2.
- Headings: tight tracking (−0.02 to −0.03em), line-height ≈ 1.1.
- Body: line-height ≈ 1.5, measure 60–75 characters per line.
- Never center long body text; center only short display lines.

## Color
- One accent + a neutral ramp (5–7 grays). Nothing else.
- Body contrast ≥ 4.5:1; large text ≥ 3:1 (sitecheck measures the real bg).
- Hover/active states derived from the accent (lighter/darker), never a
  new hue. Never convey information by color alone.
- Dark themes: soften to near-black/near-white pairs; never pure #000/#fff.
- Dark mode: offer only when the brand suits it — a 10-line
  `prefers-color-scheme` token override, never a second stylesheet.

## Space
- 8-pt grid: every margin/padding/gap a multiple of 8 (4 for fine detail).
- Sections breathe: 80–120px vertical on desktop, ~half on mobile.
- One container width (e.g. 1200px) and gutter across all pages.
- When in doubt, add space — cramped kills more designs than plain does.

## Shape
- One radius scale, stick to it (4/6/8px squared-luxe); never mix pills and
  squares on one page.
- One shadow scale (subtle/raised/overlay); light from one direction only.
- Borders 1px low-contrast — borders or shadows, rarely both.

## Motion & focus (WCAG 2.2)
- Reveal-on-scroll and hover transitions only; 150–250ms; ease-out.
- Everything animated sits inside `@media (prefers-reduced-motion: no-preference)`.
- Visible focus: `:focus-visible` outline ≥2px, ≥3:1 against adjacent
  colors. NEVER `outline: none` without that replacement.
- Tap targets ≥24×24px (inline text links exempt).

## Performance (Core Web Vitals: LCP ≤2.5s, INP ≤200ms, CLS ≤0.1)
- Every `<img>` declares `width`+`height` (or aspect-ratio) — kills layout
  shift. `loading="lazy"` below the fold; hero image never lazy.
- Hero image ≤200 KB compressed (WebP); page HTML ≤200 KB ex-images.
- Responsive by fluid units first; container queries for components inside
  variable-width parents (card grids); media queries for page layout.

## Head block (every page ships all of these)
- `<title>` 10–60 chars · meta description 50–160 · canonical · favicon
- OG: `og:title`, `og:description`, `og:image` (1200×630) · `theme-color`
- Verified mechanically: `node scripts/sitecheck.mjs <page>` must pass.

## The LeftClick worked example
A filled-in instance of the rules above (from the gifted agency template):

| Token | Value | Note |
|---|---|---|
| Background | `#000000`, cards `#0a0a0a`/`#111111` | neutral ramp |
| Accent | `#10b981` (hover `#34d399`, active `#059669`) | one derived family |
| Font | Inter 300–800, tracking −0.03em | one family |
| Radii | 4 / 6 / 8px | squared-luxe, no pills |
| Logo | text wordmark, accent on "Click" | cheap + crisp |

## Changelog
- 2026-07-10 — initial checklist distilled from the website-studio spec.
- 2026-07-10 — v2 REFRESH: fluid type (clamp), WCAG 2.2 focus/target rules,
  Core Web Vitals budgets, head/OG block, dark-mode & container-query rules.
  Sources: WCAG 2.2, web.dev CWV thresholds, Anthropic skill best practices.
