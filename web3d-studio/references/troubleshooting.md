# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Blank box, console: *Failed to load module* / CORS | Opened as `file://` | Serve over http. Use `Start 3D Demo.bat` (starts `python -m http.server`). Offline is fine; it just needs a local server. |
| Model never appears, network 404 on the `.glb` | Wrong path / not served | Put the `.glb` beside the page; check the `src`. Confirm the file starts with bytes `glTF` (not an HTML error page). |
| Model loads but is **too dark** | Weak default lighting for this material | Raise `exposure` (e.g. `1.4`), try `tone-mapping="commerce"`, or add a studio `.hdr` (`references/presets.md`). |
| Model **too bright / blown out** | Over-exposed | Lower `exposure` (e.g. `0.8`), `tone-mapping="aces"`. |
| Spins/looks fine but **huge / slow to load** | Unoptimized model (20–60 MB) | Run the optimize step (`references/asset-pipeline.md`). Target under ~3–5 MB. Add `poster` + `loading="lazy"`. |
| Colour swatches don't change anything | Model has no `KHR_materials_variants` | Confirm with `el.availableVariants` in console. If empty, use one model per colour, or add variants in Blender (`references/asset-pipeline.md`). |
| **AR button missing or won't launch** | Not https, or on desktop, or no AR formats | AR needs the site on **https**, opened on a **phone**. Ensure `ar ar-modes="webxr scene-viewer quick-look"`. iOS auto-generates USDZ. Won't work on PC — that's expected. |
| Can't rotate/zoom | `camera-controls` missing | Add it (all presets include it). |
| Model fetches (HTTP 200) but **never loads, no error** — poster forever | File uses Draco/meshopt compression; model-viewer's decoders come from a CDN, unreachable offline | Re-compress the SAFE way: `resize` + `webp` only (`references/asset-pipeline.md`). Check: `npx @gltf-transform/cli inspect file.glb` lists extensions. |
| Edited `viewer3d.js`/helper but the page behaves like the OLD version | Browser cached the .js (local servers send no cache headers) | Bump the query string: `<script src="viewer3d.js?v=4">`, or hard-reload (Ctrl+F5). Burned us in this skill's own verification. |
| Fresh multi-MB `.glb` intermittently 404s or the fetch stalls right after download (this PC) | Quick Heal scans new binaries on write/read — the file blinks out or reads slow for ~10s | Wait ~15s after creating the file; keep models small (optimize step); `Viewer3D.fallback()` retries transient failures automatically. |
| Blurry textures | Textures downscaled too far in optimize | Re-run resize with `--width 2048 --height 2048`, or accept for thumbnails. |
| Nothing renders, console: *WebGL not available* | WebGL off / unsupported | `Viewer3D.fallback(el)` shows the photo instead. Enable hardware acceleration in the browser. |

## Fast diagnosis in the browser console

```js
const el = document.querySelector('model-viewer');
el.loaded;             // true once the model is ready
el.availableVariants;  // [] means no colourway variants in the file
el.modelIsVisible;     // is it actually on screen
```
