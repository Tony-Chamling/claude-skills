# Failure catalogue

Every one of these was measured on a real scan while building this engine. They
are listed symptom-first, because the symptom is what you will see.

---

## The trace looks fine zoomed out and is missing most of its lines

**Measured:** 85 km recovered of 303 km actually present. At whole-sheet zoom the
red overlay followed the map structure convincingly. Only a close-up showed that
most boundaries were untraced.

**Cause:** thresholding on "blueness" (`B - R > 8`). The lines *look* blue but are
neutral dark ink (B≈G≈R≈30-60); they only read blue against pink paper. The test
caught the darkest cores and nothing else.

**Fix:** measure paper / ink / stain pixel values before choosing a rule. Use
adaptive thresholding for darkness, and colour only as a gate.

**Lesson:** always look at a close-up crop with the trace overlaid. Whole-sheet
previews flatter a bad trace.

---

## Recall is stuck and the worst-missing areas are all in one corner

**Measured:** the 12 worst grid cells were all at x>8700, y>5900 - the settlement
officer's stamp boxes, which the tracer had been told to exclude.

**Cause:** the scorer's reference did not apply the tracer's `--exclude`. Masked-out
marginalia counted as un-traceable missed ink.

**Fix:** the reference must take the same exclusions. Recall went 86.15 -> 88.87
from this alone, with no change to the tracer.

**Lesson:** when a metric looks bad, suspect the metric. Tuning against a broken
scorer optimises the wrong thing.

---

## Polygon extraction returns exactly zero faces

**Measured:** 9836 polylines forming an obvious network; `polygonize` returned 0.
Endpoint sharing was `{1 end: 18017, 2 ends: 664, 3 ends: 109}`.

**Cause:** a skeleton junction is a *cluster* of pixels, not one pixel, so each
branch ends on a slightly different pixel. Nothing ever coincided exactly, so no
ring closed. `unary_union` cannot fix this - near is not touching.

**Fix:** `snap_nodes()` - union-find cluster endpoints within a tolerance, weld each
cluster to its centroid. 0 -> 220 polygons immediately, 946 once bridging was tuned.

**Lesson:** "the lines obviously meet" is a visual impression, not a topological fact.
Count endpoint sharing before blaming the polygonizer.

---

## The text filter deletes the boundaries

**Measured:** 18172 of 18611 components dropped; only 439 survived.

**Cause:** a shape rule that read "glyph clusters fill their bounding box, lines do
not", implemented as solidity > 0.42. A straight 100x5 px boundary fills its
bounding box *completely* - solidity 1.0. The rule deleted exactly the axis-aligned
lines it was meant to protect.

**Fix:** filter glyphs by size for linework. Solidity is only safe for the numeral
pass, where nothing is an axis-aligned bar.

**Lesson:** test a shape heuristic against the shape you want to KEEP, not only
against the one you want to remove.

---

## The numeral detector returns thousands of blank paper patches

**Measured:** 4242 "number groups", almost all bare paper.

**Cause:** selecting brown ink with a one-sided test (`B-R < -22`). Paper sits at
B-R = -59 - *browner* than the numerals at -37 - so every blank patch qualified.

**Fix:** a band (`-56 <= mean <= -20`), plus a local-contrast test, plus a
stroke-thickness test (max inscribed radius <= 4.2 px) to reject ink blots.

**Lesson:** a one-sided colour test on a three-population image selects the wrong
population. Plot all three before picking a cut.

---

## Illumination flattening makes everything worse

**Measured:** recall 81.7 vs 85.8, precision 88.6 vs 96.1 with flattening on.

**Cause:** adaptive thresholding already removes low-frequency paper variation.
Flattening first only thickened strokes, producing blobby skeletons and spurs.

**Lesson:** do not stack two fixes for the same problem. Ablate each one.

---

## Tiling the threshold costs recall

**Measured:** recall fell 89.95 -> 87.34 when per-tile thresholding was switched on.

**Cause:** the per-tile search started strict and stopped at the first C meeting the
ink target, so well-inked tiles ended up *stricter* than the previous global setting.

**Fix:** clamp the per-tile maximum to the global C. Tiling may only loosen a faded
tile, never tighten a good one.

**Lesson:** an adaptive mechanism must be bounded by the setting it replaces, or it
will "adapt" in the wrong direction on the easy cases.

---

## Unbounded hysteresis floods the mask

**Measured:** ink went to 5.91%, precision to 0.886.

**Cause:** keeping any weak connected component that touched one strong pixel. One
seed drags in an entire blob of paper texture.

**Fix:** bounded geodesic dilation - grow strong into weak a fixed number of pixels
(`hyst_iters`).

---

## A closed shape traces as a loop and still yields no polygon

**Measured:** a clean synthetic square with one 30 px gap. Bridging closed the gap
(`bridged: 1`), the raw skeleton trace was a genuine closed loop (start == end), and
the emitted DXF polyline had its ends 300 px apart. `polygons: 0`.

**Cause:** `cv2.approxPolyDP` **drops the repeated closing point** - in `closed=False`
*and* `closed=True` mode. Verified directly:

```
pts  = [(0,0),(0,50),(0,100),(50,100),(100,100),(100,50),(100,0),(50,0),(0,0)]
approxPolyDP(pts, 1.0, closed=False) -> [(0,0),(0,100),(100,100),(100,0)]   # no (0,0)
approxPolyDP(pts, 1.0, closed=True)  -> [(0,0),(0,100),(100,100),(100,0)]   # same
```

**Fix:** record whether the pre-simplify path was closed, and re-append the first point
afterwards. After the fix the same synthetic drawing yields `polygons: 2`.

**Why it hid for so long:** on a dense cadastral sheet almost every boundary shares a
junction with a neighbour, so faces still formed from the shared network and the count
looked healthy. The failure only shows on **isolated, unbranched loops** - a detached
building, a standalone room outline, a single-plot drawing. Exactly the drawing types
the skill's own description claims to support.

**Lesson:** test the geometry class your description promises, not only the one sheet in
front of you. A dense network masks a closure bug completely.

---

## The closure metric says fine while polygons collapse

**Measured:** at `snap_px=1`, polygon yield fell **946 -> 7** while `dangle_pct` moved
only **6.8% -> 13.6%**. The QC number looked survivable; the actual deliverable was gone.

**Cause:** `dangles()` used a hardcoded 3.0 m proximity radius, while `polygonize()`
requires **exact** coordinate equality. At `snap_px=1` about half the endpoints sat in
the 0-3 m band: "joined" to the metric, invisible to the polygonizer.

**Fix:** the closure test defaults to exact coincidence (`snap=0.0`), and `polygons` is
now reported *inside* the quality block so a collapse cannot hide behind a flat dangle
number.

**Lesson:** a proximity test cannot measure a property that requires exact equality. And
a QC metric that stays calm while the output dies is worse than no metric - check that
yours moves when you deliberately break the thing it is supposed to watch.

---

## OCR returns nothing, and you conclude the task is impossible

**Measured:** Tesseract 5.4 + Bengali returned empty output for every dag-number crop,
across 4 preprocessing variants x 4 page-segmentation modes. Looked exactly like "these
glyphs are too degraded to read".

**Cause:** `tessedit_char_whitelist` is broken for non-Latin scripts in the LSTM engine.
A Bengali-digit whitelist suppresses ALL output - including a perfectly rendered control
image.

**Fix:** never whitelist non-Latin characters; filter in Python afterwards.

**Lesson:** run a positive control - a cleanly *rendered* sample of the same script -
before believing any OCR negative. Zero output usually means a config bug, not a hard
problem. Without the control this would have been filed as "handwriting too degraded",
which is true but was not what was happening.

---

## OCR reads rendered text perfectly and handwriting not at all

**Measured:** with the whitelist removed, the same command read rendered Bengali
(`৪০৪ ৬৭০`) perfectly and scored **0 of 9** on hand-read dag numbers whose binarised
crops are plainly legible to a human.

**Cause:** Tesseract's LSTM models are trained on printed/rendered text. There is no
handwriting model. This is not a preprocessing problem and more upscaling will not fix it.

**Lesson:** separate "the input is bad" from "the model was never trained for this
input". The control distinguishes them in one command. For handwritten Indic numerals
the options are a purpose-trained CNN (NumtaDB / CMATERdb) or human reading - not an
off-the-shelf OCR engine.

---

## Environment traps

- **`easyocr` and `vpype` will not install.** Both pull a Shapely that must build
  from source and fails. Shapely 2.1.2 is already present and works; pip will not
  reuse it. Do not keep retrying - design around them.
- **Never name a module `numbers.py`.** It shadows the stdlib `numbers` that numpy
  imports, and numpy dies with `module 'numbers' has no attribute 'Integral'`.
- **Group membership by scanning all components per group is O(groups x components)**
  - 800M iterations on one sheet. Map each glyph to its group in a single pass.
