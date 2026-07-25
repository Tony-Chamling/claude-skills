# Asset pipeline — photo → `.glb`

The owner has product photos, not 3D files. This is the real bottleneck. Four steps.

## 1. Prep the photo

- One object, plain/uncluttered background, even lighting, filling most of the frame.
- Straight-on or 3/4 angle works best. Some tools accept multiple angles → better result.
- A clean cut-out (transparent PNG) often improves single-image tools.

## 2. Generate the `.glb` (owner does the click; you can't run these for them)

Start free/keyless; move up only if quality isn't enough. All export **GLB** — always pick GLB.

| Tool | Cost | Signup | Notes |
|---|---|---|---|
| [Upsampler (TRELLIS)](https://upsampler.com/free-image-to-3d-no-signup) | Free daily GPU mins | No | No watermark, no login. Good first try. |
| [Pocket 3D AI](https://www.skyebrowse.com/news/posts/pocket-3d-ai) | Free | No | Browser scanner, single photo → GLB/STL. |
| [Meshy](https://www.meshy.ai/) | Free credits → paid | Yes | ~1 min, textured, strong quality. |
| [Hyper3D / Rodin](https://hyper3d.ai/features/image-to-3d) | Free credits → paid | Yes | Fast, clean topology. |
| [3D AI Studio](https://www.3daistudio.com/ImageTo3D) | Free credits → paid | Yes | Many export formats. |

Tell the owner plainly: free tools are rougher; the paid ones (a few dollars of credits) look markedly better. Recommend they try a free one first on one product.

## 3. Optimize (you do this — makes it load fast)

AI models are often 8–60 MB. Target **under ~3–5 MB**. Uses `gltf-transform` (npx = a one-time internet fetch — say so first).

**The safe recipe (proven in this skill's own demo, 7.83 MB → 1.11 MB):**

```bash
# shrink textures, then convert them to WebP — nothing else
npx @gltf-transform/cli resize in.glb mid.glb --width 1024 --height 1024
npx @gltf-transform/cli webp mid.glb out.glb
```

**Do NOT use `optimize`, Draco, or meshopt for model-viewer pages.** The all-in-one
`optimize` command applies meshopt geometry compression by default; model-viewer
fetches its Draco/meshopt decoders from a Google CDN at view time, so on an
offline/local page the compressed file fetches fine (HTTP 200) and then **silently
never loads** — no error, just an eternal poster. Texture resize + WebP is decoded
natively by the browser and needs no decoder. (Draco/meshopt are fine later on a
hosted site if you also self-host the decoders — not worth it at this size.)

Re-check the file opens and still looks right after compressing (step 4).

## 4. Sanity-check

Swap `src` in `assets/demo.html` to the new file, run `Start 3D Demo.bat`, confirm: it loads, size is sane, it looks right from all angles, and (if colourways are needed) it has variants.

## Colourways / variants — important

Most AI image→3D tools do **not** emit `KHR_materials_variants`, so one generated model = one colour. Two honest options for FEEL-style swatches:

- **Simple:** generate/recolour one `.glb` per colour, swap `src` on swatch click (like the storefront already swaps videos).
- **Proper:** add variants to a single model in **Blender** (free) with the glTF variants add-on, then `Viewer3D.variants()` switches them with zero reload. More work, best result.

Note this trade-off to the owner rather than assuming a generated model will recolour.
