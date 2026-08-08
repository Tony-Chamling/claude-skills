# Visual design — the look floor

`ux-functionality.md` owns whether the app *works*. This owns whether it looks
**decided** rather than assembled. Not taste, not a mood board — a small system chosen
once so nothing downstream is a fresh judgement call. Apply during BUILD; check during
VERIFY.

**The failure this prevents:** an app that passes every feel check and still looks like
a default. Different fonts on two screens, six greys, three blues, buttons that don't
match. Users read that as "unfinished" long before they can say why.

---

## 1. The one rule — decide once, reuse everywhere

Every colour, size, space and radius is a **named token** defined in one place. A raw
hex or a raw pixel value inside a component is a bug — it's a decision made twice.

```css
:root {
  --bg: #ffffff;  --surface: #f7f7f5;  --border: #e2e2df;
  --text: #1a1a19; --text-soft: #6b6b66;
  --accent: #2f6f4f; --accent-text: #ffffff;
  --ok: #1d7a4d; --warn: #9a6100; --danger: #b3261e;
  --s1: 4px; --s2: 8px; --s3: 12px; --s4: 16px; --s5: 24px; --s6: 32px; --s7: 48px;
  --r-sm: 4px; --r-md: 8px; --r-lg: 12px;
}
```

That block is the whole design system for a single-file app. Rebranding, dark mode and
"make it feel less cramped" all become edits to these seven lines instead of a hunt
through the file.

---

## 2. Colour — you need far less than you think

- **One neutral ramp does ~90% of the work.** Background, surface, border, text,
  muted text. Get these five right and the app already looks composed.
- **One accent.** It marks the primary action and nothing else. An accent used on six
  unrelated things stops meaning "act here".
- **Three semantic colours** — success, warning, danger. Never used decoratively.
- **Roughly 60 / 30 / 10** — neutral background, surface and text, then a sliver of
  accent. If the accent covers a third of the screen, it has stopped being an accent.
- **Contrast is a hard floor, not a preference:** 4.5:1 for body text, 3:1 for large
  text (≥24 px, or ≥19 px bold) and for button borders, icons and form outlines.
  Grey-on-white placeholder text is the most common failure.
- **Never colour alone to carry meaning.** Red text needs a word or an icon too —
  colour-blind users and greyscale printouts both lose it otherwise.
- **Dark mode is a token remap, not a rewrite** — and only if asked for. Swap the
  `:root` values under `@media (prefers-color-scheme: dark)`; every component follows
  for free. Pure black backgrounds smear on OLED — use `#121212`-ish, not `#000`.

---

## 3. Type — one family, one scale

- **One family.** The system stack costs nothing to download, renders instantly, and
  matches the user's OS:
  `font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`.
  Reach for a web font only when the owner asks for a specific brand look.
- **One scale, no off-scale sizes:**

| Role | Size | Line height | Weight |
|---|---|---|---|
| Caption / label | 12 px | 1.4 | 400–500 |
| Small / secondary | 14 px | 1.5 | 400 |
| Body (default) | 16 px | 1.5 | 400 |
| Section heading | 20 px | 1.3 | 500–600 |
| Page heading | 24–32 px | 1.2 | 600 |

- **Two weights, not five.** Regular and one bold. Weight is how you show hierarchy
  when size is already spoken for.
- **Measure: 45–75 characters per line.** Full-width paragraphs on a desktop monitor
  are genuinely hard to read — cap the text column, not the page.
- **16 px minimum on inputs** (already in `ux-functionality.md` §5 — iOS zooms below it).

---

## 4. Space — a 4-point grid, nothing off it

Scale: **4, 8, 12, 16, 24, 32, 48, 64**. Every margin, padding and gap is one of these.
A stray `13px` is what makes a layout feel subtly wrong with no visible cause.

**Proximity carries meaning.** Related things sit closer together than unrelated things.
A label 4 px from its input and 24 px from the next field reads correctly without any
lines or boxes. Even spacing everywhere reads as an undifferentiated wall.

**Whitespace is not waste.** Cramped is the most common look-failure in a first build;
when unsure, go one step up the scale.

---

## 5. Shape and depth — pick one, hold it

- **One radius family.** Pick `--r-md` and use it on buttons, inputs and cards alike.
  Mixing 4 px inputs with 16 px cards reads as two different apps.
- **Borders before shadows.** A 1 px `--border` line separates things more cleanly and
  more cheaply than a shadow. Shadows are for things genuinely floating above the page —
  a dropdown, a modal, a toast. One elevation step is almost always enough.
- **No gradients, glows or glassmorphism** unless the owner asks. They date fast and
  they hide contrast failures.

---

## 6. Avoiding the default-AI look

The tell is recognisable: system-blue or purple gradient header, Inter, rounded cards in
a three-column grid, emoji as icons, everything centred. It isn't ugly — it's anonymous,
and it signals "generated" instantly.

Fix: **commit to one direction and apply it consistently.** Pick from the owner's
context, not from novelty.

| Direction | Looks like | Fits |
|---|---|---|
| **Quiet utility** | Near-white, one accent, borders not shadows, dense tables | Internal MIS tools, checklists, extractors |
| **Warm document** | Cream ground, serif headings, generous measure | Letters, reports, reading-heavy pages |
| **Sharp product** | High contrast, flat blocks, strong type scale, no radius | Dashboards, trackers, public-facing |

For VKSG-facing work, inherit the existing site's palette and type rather than inventing
a new one — check `C:\Users\MIS Lakshman\website` first.

---

## 7. Applying it per stack

| Stack | Where tokens live | Component look |
|---|---|---|
| **Single-file HTML** (default) | `:root` custom-property block, top of `<style>` | Hand-written CSS classes; no framework needed at this size |
| **GAS web app** | Same `:root` block inside the templated HTML | Same — keep it inline; GAS has no build step |
| **Node/React** | Tailwind `@theme` tokens in the CSS entry | `shadcn/ui` components — see the React standard in `stacks.md` |

**Tailwind without a build step** (`@tailwindcss/browser@4` via CDN) works and is handy
for a quick single-file app — but Tailwind explicitly labels the Play CDN
**development-only, not for production**. Fine for the owner's offline personal tools;
not for anything on the VKSG website. Hand-written CSS with the token block has no such
caveat and is the safer default here.

---

## Verify list (run against the built app, not the code)

1. Grep the file for raw hex codes outside the token block — should be none.
2. Grep for pixel values not on the 4-point scale — should be none.
3. Count distinct font sizes and font families: sizes ≤ 5, families = 1.
4. Body text against its background: contrast ≥ 4.5:1. Placeholder and muted text too.
5. Every disabled and muted state still readable — the most-skipped contrast case.
6. One accent colour, used only on primary actions.
7. Radius consistent across buttons, inputs and cards.
8. At 375 px width: nothing cramped, no horizontal scroll, spacing still on-scale.
9. Screenshot it. If it could be any generated app, §6 hasn't been applied.
