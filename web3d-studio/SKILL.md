---
name: web3d-studio
description: Use when putting a 3D model on a web page or static/offline HTML site — a spinnable/rotatable product, a "view in your room" / AR button, embedding a .glb or .gltf file, a GLB/model viewer, three.js on a page without a build step, turning a product photo into a 3D model, or when the user mentions model-viewer, react-three-fiber (R3F), or drei.
---

# web3d-studio

Put interactive 3D — and phone AR — on a web page the way a non-coder can maintain it.

**Core principle:** default to Google's **`<model-viewer>`** web component (one tag, one script, no build step, works offline, free AR on iPhone *and* Android). Only graduate to **react-three-fiber + drei** when a page needs a genuinely custom interactive 3D scene (a configurator, a game, physics). Never hand-roll a WebGL engine — three.js already is one.

This skill combines the best of three libraries for this owner's world (Windows, static single-file HTML, offline-first, not a developer): model-viewer as the engine, drei's staging ideas rebuilt as drop-in presets, and R3F kept as a documented escape hatch.

## Not this skill

Scope is the 3D element itself, not the page around it.

| The job | Use instead |
|---|---|
| The whole site's look, layout, copy or deploy | `website-studio` |
| An app with logins or a database wrapped around the 3D | `app-forge` |
| A 2D photo edit — crop, colour, background removal | `prism-photo-editor` |

## Engine decision (the one non-obvious call)

```dot
digraph d {
  rankdir=LR; node [shape=box];
  q [shape=diamond label="Custom scene logic?\n(configurator, game,\nphysics, many objects)"];
  mv [label="model-viewer\n(default)"];
  r3f [label="R3F + drei\nsee references/r3f-escape-hatch.md"];
  q -> mv [label="no — just show/\nspin/AR a product"];
  q -> r3f [label="yes"];
}
```

If in doubt, it's model-viewer. 90% of "add a 3D product" requests are.

## Workflow

1. **Get a `.glb`.** The owner has photos, not models. Follow `references/asset-pipeline.md` — free/keyless tools first, then shrink the file. Skip if a `.glb` already exists.
2. **Vendor the engine.** Copy `assets/model-viewer.min.js` next to the page and load it as a module (see example). Keeps the site offline; no CDN at runtime.
3. **Embed + apply a preset.** Add one `<model-viewer>` tag; pick a look from `references/presets.md` (`studio-soft`, `hero-turntable`, `flat-catalog`).
4. **Wire extras (optional).** Colourway swatches → material variants, and tap-to-see hotspots, via `assets/viewer3d.js`.
5. **Verify in a real browser** (served over http — see Gotchas): model loads, spins, variants switch, photo fallback works, console clean. Never claim it works without this.

## Minimal example (copy, then adapt)

```html
<script type="module" src="model-viewer.min.js"></script>
<script src="viewer3d.js"></script>

<model-viewer id="v" src="shoe.glb" alt="Sample shoe"
  data-preset="studio-soft" data-fallback="shoe.jpg" ar ar-modes="webxr scene-viewer quick-look">
</model-viewer>

<div id="sw">
  <button data-variant="Midnight" aria-pressed="true">Black</button>
  <button data-variant="Beach">Bone</button>
</div>

<script>
  Viewer3D.auto();                                   // reads data-preset / data-fallback
  Viewer3D.variants(document.getElementById('v'), {swatches:'#sw'});
</script>
```

`assets/demo.html` is a full working version of this — open it to see every feature.

## Quick reference

| Want | How |
|---|---|
| Orbit / zoom | `camera-controls` (in every preset) |
| Auto-spin | `hero-turntable` preset |
| "View in your room" | `ar ar-modes="webxr scene-viewer quick-look"` (needs https + a phone) |
| Colourway switch | model needs KHR_materials_variants → `Viewer3D.variants()` |
| Loading image / fallback | `poster="x.jpg"` and `data-fallback="x.jpg"` |
| Studio HDR lighting | optional upgrade — `references/presets.md` |
| File too big / dark / won't load | `references/troubleshooting.md` |

## Gotchas (say these to the owner before they hit them)

- **Serve over http, not file://.** model-viewer loads as an ES module and fetches the `.glb`; browsers block both from a double-clicked `file://` page (CORS). The demo's `Start 3D Demo.bat` starts a tiny local server — reuse that pattern. Everything still works with no internet; "local server" ≠ "online".
- **AR needs the site hosted (https) and opened on a phone.** It will not launch from a PC or a local server. Locally you get full spin/zoom; AR switches on at go-live.
- **Attribution:** the bundled `MaterialsVariantsShoe.glb` is CC-BY 4.0 (Shopify) — keep the credit in `assets/CREDITS.md` if you reuse it. The owner's own models have no such string.

## Security floor

Self-host `model-viewer.min.js` (no runtime CDN). Render any user/model text with `textContent`, never `innerHTML` (viewer3d.js already does). Vendoring the engine, downloading a sample model, and running the file-shrinker (`references/asset-pipeline.md`) are one-time internet fetches — tell the owner before each.

## Common mistakes

- Reaching for React/R3F for a plain "spin this product" — heavyweight and off-pattern here. Use model-viewer.
- Opening the page as `file://` and reporting "3D is broken" — it needs http (see Gotchas).
- Shipping a 40 MB `.glb` — always run the optimize step; target under ~3–5 MB.
- Claiming AR works after testing only on desktop — AR is phone-only; verify the non-AR path and state the AR limit honestly.
