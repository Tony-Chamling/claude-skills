# Presets & the drei → model-viewer cheat-sheet

`assets/viewer3d.js` ships three presets. Apply with `data-preset="…"` + `Viewer3D.auto()`, or `Viewer3D.preset(el, '…')`.

## The three presets

| Preset | Look | Sets |
|---|---|---|
| `studio-soft` | Calm product-photography still | `camera-controls`, soft shadow (`shadow-intensity 1`, `shadow-softness 1`), `tone-mapping neutral`, `exposure 1` |
| `hero-turntable` | Auto-spinning showcase | studio-soft **+** `auto-rotate`, `rotation-per-second 22deg`, `auto-rotate-delay 0`, no interaction prompt |
| `flat-catalog` | Fast framed thumbnail, no spin | `camera-controls`, `disable-zoom`, lighter shadow, no prompt |

All three use model-viewer's **built-in neutral lighting** → fully offline, no HDR file.

## drei idea → model-viewer attribute (the translation)

The polish drei gives R3F, rebuilt as plain attributes:

| drei / R3F | model-viewer |
|---|---|
| `<OrbitControls>` | `camera-controls`, `min-camera-orbit`, `max-camera-orbit` |
| `<Stage>` / `<Environment>` | `environment-image="studio.hdr"` + `skybox-image` (see upgrade below); default neutral if omitted |
| `<ContactShadows>` / `<AccumulativeShadows>` | `shadow-intensity`, `shadow-softness` |
| camera framing | `camera-orbit="30deg 75deg 105%"`, `camera-target`, `field-of-view`, `min/max-field-of-view` |
| tone mapping | `tone-mapping="neutral | aces | agx | commerce"` (`commerce` is tuned for product shots) |
| auto-rotate | `auto-rotate`, `rotation-per-second`, `auto-rotate-delay` |
| `<Html>` annotations | hotspots: `Viewer3D.hotspot(el,{position,normal,text})` |
| `useGLTF` variants | `Viewer3D.variants(el,{swatches})` (KHR_materials_variants) |
| lazy / poster | `poster="x.jpg"`, `loading="lazy"`, `reveal="auto"` |
| AR | `ar ar-modes="webxr scene-viewer quick-look"` |

## Optional upgrade: real studio HDR lighting

Default lighting is good; an HDRI makes reflective products (leather, metal, plastic) pop. One-time fetch of a small CC0 `.hdr` (e.g. from polyhaven.com, 1–2 MB), then:

```html
<model-viewer environment-image="studio_small.hdr" skybox-image="" exposure="1" tone-mapping="commerce" ...>
```

Keep `skybox-image` empty so the background stays your page colour, not the HDR scene. Vendor the `.hdr` locally to stay offline.
