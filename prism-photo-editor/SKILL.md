---
name: prism-photo-editor
description: >-
  Pro photo-editing method plus the offline Prism editor app
  (C:\Users\MIS Lakshman\photo-editor\, launch via "Start Photo Editor.bat").
  Use whenever the user wants to edit, enhance, retouch, colour-correct, crop,
  straighten, rotate, resize or shrink, filter, brighten or darken, sharpen, blur,
  add text or a watermark, draw arrows / boxes / circles / shapes, redact or blur
  out private info (account numbers, faces), pick a colour from an image, apply an
  effect (negative, emboss, edge, mosaic, posterize, solarize), convert to
  black-and-white, clean up a scan/document photo, fix an under- or over-exposed
  image, apply a "look" or preset, or prepare a photo for web / social / print /
  invoices — or to run, extend, or fix the Prism editor itself. Gives exact,
  ready-to-use adjustment recipes mapped to Prism's sliders.
---

# Prism — Pro Photo Editor

A single offline photo editor built by fusing the best ideas from Photopea (non-destructive
editing + a draw/text layer), Krita (freehand brush), tui.image-editor (crop / rotate /
flip / text / **stickers**), Brightroom (Lightroom-style adjustment engine), HXPhotoPicker
(one-tap filter presets), miniPaint (shapes, one-click effects menu, eyedropper, resize),
and react-color (**Sketch-style colour picker** — SV square + hue + hex/RGB + recent swatches).
Pure HTML + JavaScript, no install, **nothing ever leaves the PC**.

> **The user is non-technical (MIS/accounts at VK Shah Group).** Lead with the plain-English
> recipe — *"move these sliders"* — not jargon. Give the safe option first. Saving always
> downloads a **new** file, so the original is never touched — say so when it reassures.

- **Files:** `C:\Users\MIS Lakshman\photo-editor\index.html` + `Start Photo Editor.bat`
- **Open it:** double-click **`Start Photo Editor.bat`** (opens in the browser).
- **Preview/testing (for Claude):** launch server named `prism` (port 8800) via `preview_start`.

---

## How the app is used (coach the user through this)

1. **Open a photo** — drag it onto the window, paste (Ctrl+V), or click **Open**.
2. **Pick a tool** on the left rail: **Adjust · Filters · Crop · Rotate · Draw · Shapes · Text · Effects · Layers**.
3. **Tweak** on the right panel.
4. **Save** (top-right) → PNG (keeps transparency) or JPG (smaller file).
   Shortcuts: `Ctrl+Z` undo · `Ctrl+S` save · hold **Compare** to see the original.

Double-click any slider to reset it. Working resolution is capped at 2400px on the long
edge (fast, great for web/social/documents; not for large-format print).

---

## The adjustment engine (exact slider names & ranges)

Every recipe below uses these keys. Ranges are the slider min…max; 0 = no change.

| Slider | Range | What it does |
|---|---|---|
| Exposure | −100…100 | Overall brightness (like a light dimmer) |
| Contrast | −100…100 | Gap between darks and brights |
| Highlights | −100…100 | Just the bright areas (pull **down** to recover blown skies) |
| Shadows | −100…100 | Just the dark areas (push **up** to reveal shadow detail) |
| Whites / Blacks | −100…100 | The very brightest / very darkest points |
| Brightness | −100…100 | Simple flat lift/drop |
| Temperature | −100…100 | Warmer (+, orange) ↔ cooler (−, blue) |
| Tint | −100…100 | Green ↔ magenta (fixes colour casts) |
| Vibrance | −100…100 | Boosts muted colours, protects skin — **use before Saturation** |
| Saturation | −100…100 | All colours equally (−100 = black & white) |
| Hue shift | −180…180 | Rotates every colour |
| Clarity | −100…100 | Midtone punch / texture (keep low on faces) |
| Sharpen | 0…100 | Crispens edges |
| Blur | 0…100 | Softens |
| Vignette | −100…100 | + darkens corners, − brightens them |
| Grain | 0…100 | Film noise |

---

## Pro recipes (goal → slider settings)

Pick the closest recipe, apply it, then nudge to taste. These are starting points, not law.

**✨ Make it pop (auto-enhance)** — Contrast +15 · Vibrance +20 · Clarity +10 · Sharpen +8
*(Or just tap the **Auto** or **Vivid** filter.)*

**🌑 Too dark / underexposed** — Exposure +25 · Shadows +35 · Blacks +15 · Contrast +10

**☀️ Too bright / blown-out** — Exposure −15 · Highlights −40 · Whites −20 · Contrast +8

**🙂 Flattering portrait** — Exposure +5 · Highlights −15 · Shadows +15 · Clarity +6 *(low!)* ·
Vibrance +18 · Temperature +8 · Sharpen +12

**📦 Product / catalogue shot** — Contrast +18 · Whites +12 · Clarity +14 · Vibrance +12 ·
Saturation +6 · Sharpen +18

**🏞️ Landscape / scenery** — Contrast +20 · Clarity +18 · Vibrance +28 · Highlights −15 ·
Shadows +15 · Sharpen +12

**⚫ Dramatic black & white** — Saturation −100 · Contrast +30 · Clarity +15 · Blacks −10 ·
Vignette +20 *(or tap **Noir**)*

**🌇 Warm / golden hour** — Temperature +30 · Tint +6 · Vibrance +12 · Exposure +5

**🏢 Cool / corporate** — Temperature −25 · Saturation +5 · Contrast +10

**📼 Vintage film** — Temperature +20 · Saturation −18 · Contrast −8 · Vignette +35 · Grain +20

**🌫️ Faded / matte (Insta look)** — Contrast −22 · Blacks +26 · Saturation −12 · Exposure +5

**📄 Clean up a document / bill photo** *(whitens paper, sharpens text — handy for invoices)* —
Exposure +12 · Whites +25 · Contrast +25 · Blacks −10 · Saturation −20 · Clarity +10 · Sharpen +12

**🌙 Night / low-light rescue** — Exposure +30 · Shadows +45 · Blacks +20 · Temperature +5 ·
Sharpen +8 · Grain +6

**🎨 Fix a colour cast** — Blue cast → Temperature +, Tint slightly +. Green cast (fluorescent)
→ Tint + (toward magenta). Orange cast (indoor bulbs) → Temperature −.

---

## One-tap filters (what each preset moves)

Original · Auto · Vivid · Punch · Portrait · Warm · Cool · B&W · Noir · Sepia · Fade · Vintage.
Each just sets the sliders above, so the user can pick a look then fine-tune it in **Adjust**.
The **Filter strength** slider dials the whole preset up or down.

---

## Common tasks

- **Crop to a shape** → Crop tool → pick an aspect chip (1:1 for Instagram, 16:9 for banners,
  3:4 for portrait) → drag a box → **Apply**.
- **Straighten a tilted photo** → Rotate tool → drag **Straighten** → **Apply**.
- **Add a caption / watermark** → Text tool → type → set font/size/colour → **click on the
  photo** to place it. Turn on **Shadow** for readability over busy images.
- **Mark up / circle something** → Draw tool for freehand, or **Shapes** tool for clean
  rectangles, ellipses, lines, and **arrows** (set width, colour, opacity, optional fill).
  Marks/shapes live on their own layer, so adjustments stay clean.
- **Choose a colour** → click any colour swatch to open the **Sketch-style picker** (drag the
  square for shade, the rainbow bar for hue, type a hex/RGB, or reuse a recent colour).
- **Pick a colour from the photo** → the **⛏ Pick from photo** button (in the picker, or in
  Draw / Shapes / Text), then click the image (eyedropper).
- **Stamp a sticker/icon** → **Shapes** tool → Stickers row → tap an icon (arrow, tick, cross,
  circle, star, heart, pin, speech bubble, sun, "!") → click the photo. Line width + colour
  above control the sticker's size and colour.
- **Hide private info (redact)** → **Effects** tool → **Blur box** or **Black box** → drag a box
  over the account number / face / signature. This is baked into the photo, so it's gone for
  good in the saved file — the safe choice before sharing an invoice or ID.
- **One-click effects** → **Effects** tool: Negative, Grayscale, Posterize, Mosaic, Emboss,
  Edge, Solarize, Sharpen+. These change the photo itself but **Undo** reverts them.
- **Resize / shrink** → **Rotate** tool → **Resize** section → pick a preset (1080/1600/1920/2400)
  or type a longest-edge pixel size. Keeps the shape; great for shrinking to upload to a form.
- **Layers** → **Layers** tool. The bottom **Photo** layer holds all adjustments & effects.
  Every drawing/shape/text/sticker lands on the *active* layer above it (a new one is auto-created
  the first time you draw on a fresh image). Per layer: an eye to hide it, an **opacity** slider,
  and a **blend mode** (Normal, Multiply, Screen, Overlay, Soft Light, …). Add / duplicate /
  delete / reorder (↑↓) / **merge down**, double-click a name to rename, or **Flatten image** to
  bake everything into one photo layer. Undo/redo covers the whole stack.
- **Compare before/after** → hold the **Compare** button.

---

## Driving Prism yourself (for Claude, via the preview)

When the user asks *you* to do the edit or to demo one, use `preview_start` (name `prism`)
then `preview_eval`. The page exposes these globals:

```js
adj                       // the live adjustments object (keys above)
DEF                       // defaults (all zero)
applyAdjustments(imgData) // returns a new ImageData with adj applied
applyFilter('Vivid')      // apply a named preset
syncSliders(); render()   // push adj -> UI -> canvas
save('png') / save('jpg') // export (triggers a download)
loadImage(imgElement)     // load an <img> into the editor
// miniPaint-inspired additions:
bakeEffect(FX.invert)     // destructive effect onto the photo (FX: invert, grayscale,
                          //   posterize, pixelate, emboss, edge, solarize, sharpen)
drawShape(ovCtx,'arrow',a,b,style)   // shape onto the ACTIVE layer (ovCtx = active layer ctx)
applyRedact(a,b)          // pixelate/black a box (set redactMode='pixelate'|'black' first)
resizeLongEdge(1600)      // scale keeping aspect (transforms every layer)
// layers: layers[] (layers[0]=photo), activeIdx, overlay/ovCtx = active pixel layer
addPixelLayer('Name'); setActive(i); duplicateLayer(); mergeDown(); flattenImage();
// layer props: L.visible, L.opacity (0..1), L.blend (canvas globalCompositeOperation)
```

Apply a recipe programmatically:
```js
adj = {...DEF, exposure:25, shadows:35, blacks:15, contrast:10};
syncSliders(); render();
```
To edit the user's real file this way, copy it into `C:\Users\MIS Lakshman\photo-editor\`,
load it by URL through the preview, apply, then `save()`. For most requests it's simpler and
safer to just tell the user the recipe and let them drive their own app.

---

## Extending / fixing the app

Everything lives in the single `index.html`:
- **Adjustment math** → `applyAdjustments()` (one pixel pass) and `sharpenInPlace()`.
- **Presets** → the `PRESETS` object (add a look = one line).
- **Sliders/UI** → the `SLIDERS` config array builds the Adjust panel automatically.
- **Tools** → `setTool()`, plus `pointerDown/Move/Up`, `stampText()`, crop/rotate/flip bakers.
- **Effects** → the `FX` map + `fx*` functions and `convolve()`; add an effect = one entry.
- **Shapes / redact / resize** → `drawShape()`, `applyRedact()`/`pixelateRegion()`, `resizeLongEdge()`.
- **Stickers** → `drawSticker()` (vector, ±50 box) + `STICKERS` array; add an icon = one case.
- **Colour picker** → `openPicker()/cpApply()` + `initColorPickers()` wraps every `input[type=color]`
  into a swatch button; recents persist in `localStorage['prism_recent']`.
- **Layers** → `layers[]` (index 0 = procedural photo layer; adjustments/effects live on it),
  `compositeLayers()` composites bottom→top with per-layer opacity + `globalCompositeOperation`
  blend, `transformLayers()` rotates/crops/resizes every layer together, history snapshots the
  whole stack. Paint tools call `ensureDrawTarget()` then draw to `ovCtx` (the active layer).

**Not built yet (offer as the next milestone):** magic-wand / lasso selection, clone-stamp
tool, and bucket-fill (miniPaint). Layers WITH blend modes are now built (third+fourth rounds).

**AI editing (Auto-Photoshop-StableDiffusion-style generative fill / img2img):** NOT built and
can't be, offline — it needs a Stable Diffusion backend (a local Automatic1111 server at
`127.0.0.1:7860`, or a paid cloud API key). If the user wants it, Prism could get an optional
"AI" panel that POSTs the canvas to a local SD endpoint — but it only works while that server
runs. For AI generation today, point the user to their existing muapi skills / Open Generative
AI app. (Note: the `photoshopCClinux` repo is just a Wine installer for Photoshop on Linux —
there is no editing feature to fold in from it.)

After any change, verify with the `prism` preview: load a test image via `preview_eval`,
apply adjustments, confirm pixels change and `save()` returns a data URL — don't just eyeball
a screenshot. This is **not a git repo** — edits are permanent, so confirm before overwriting.
