---
name: og-tracing
description: >-
  Trace a scanned drawing into real CAD geometry - cadastral / mouza / RS-LR plot
  sheets, site plans, survey sheets, blueprints, floor plans, any line drawing on
  paper - and emit DXF in true ground units with closed polygons and an area table.
  Use when the user wants a scan "in AutoCAD", "in DXF/DWG", "traced", "digitised",
  "vectorised", "transposed", "converted to CAD", or wants plot areas, plot
  boundaries or dag numbers out of a map image. Also use when an existing trace is
  bad - lines missing, lines breaking, polygons not closing, wrong scale, text
  bleeding into the linework - or when handwritten Bengali/Devanagari numerals on a
  map must be read and converted to English digits. Handles faded, stained,
  folded and low-contrast scans. Trigger on mouza, dag, khatian, cadastral, RS/LR
  sheet, chain/link scale, "16 inch = 1 mile", raster to vector, centreline trace,
  DXF, DWG, georeference. Do NOT use for turning a PHOTO into a 3D model
  (web3d-studio) or for extracting tables from PDFs (invoice-pdf-to-sheet).
---

# OG Tracing

Raster line-drawing to CAD, built to be **measured, not eyeballed**. Every claim
below was produced on a real 1954-57 West Bengal mouza sheet, not assumed.

## The rule

**Never ship a trace you have not scored.** A trace that "looks right" at
whole-sheet zoom can be missing 60% of its lines - that failure happened on this
very engine and was invisible until measured. Run `score.py`, look at
`miss_map.py`, then decide.

## Order of work

1. **Calibrate the scale** - from the drawing's own scale bar, never the file header.
2. **Separate the inks** - decide what is line and what is annotation.
3. **Extract, bridge, trace** - `cli.py`.
4. **Score it** - `score.py`; diagnose with `miss_map.py`; tune with `sweep.py`.
5. **Read the numerals** - `dagnumbers.py` + contact sheets.
6. **Hand over with the limits stated.**

Do not skip 1 or 4. Everything downstream is wrong if the scale is wrong, and
without 4 you are guessing.

## 1. Scale - the load-bearing number

**The scan's DPI header lies.** On the reference sheet it claimed 300 dpi and the
true effective resolution was 149.5 - a clean factor of 2. Building on the header
would have made every dimension double.

Measure the drawing's own scale bar instead: find the zero tick and a labelled
tick, divide. Read the *subdivision labels* to learn what one division means - do
not assume. On the reference sheet the left block's leftmost label was a two-glyph
`১০`, proving 5 subdivisions of 2 chains, not 5 of 1.

Beware circular checks. "10 chains = exactly 2.00 inches" confirms nothing at
16 inch = 1 mile, because one chain is *always* 0.2 inch at that scale. A valid
check must be able to come out wrong. See `reference/calibration.md`.

## 2. Ink separation - look before thresholding

Measure real pixel values before choosing any threshold. On the reference sheet:

| | B | G | R | B−R |
|---|---|---|---|---|
| paper | 133 | 157 | 192 | −59 |
| boundary lines | 81 | 88 | 82 | **−1** |
| handwritten numerals | 80 | 99 | 117 | **−37** |

Two findings that generalise:

- **Ink that looks coloured often is not.** These lines read as blue but are
  neutral dark; they only look blue against pink paper. A "blueness" test
  (`B-R > 8`) recovered 85 km of 303 km of line - a 72% miss that looked fine
  zoomed out.
- **Annotation is often a different ink from the drawing.** Numerals here were
  brown, lines neutral. Route them apart by **per-component mean colour**, not
  per-pixel - per-pixel the two overlap badly, per-component they are 36 apart.
  At a −30 cut this keeps 97.8% of line components and rejects 59.5% of glyphs.
- **Colour tests must be a BAND.** Bare paper (−59) is *browner* than the
  numerals (−37), so a one-sided "browner than −22" test selects blank paper.

## 3. Run it

```
python -m og.cli --image SCAN.jpg --out OUT.dxf --m-per-px 0.6728 \
  --box 2700 300 10750 6900 --exclude 8700 5600 12102 8307 \
  --polygons --min-area 200 --score --set bridge_r=60 --set bridge_cone=65 \
  --set bridge_passes=4 --set snap_px=9
```

**Set `--min-area` for the drawing you actually have.** It defaults to 200 m², sized for
cadastral plots. A floor plan has 10-15 m² rooms, so the default silently reports
`polygons: 0` with no explanation on exactly the drawing type this skill claims to handle.

`--box` is the drawing body; `--exclude` removes title blocks, legends, stamps.
**Whatever you exclude from the trace must also be excluded from the scorer**, or
un-traceable marginalia counts as missed ink and recall is understated.

Layers out: `MAP-PLOT-BOUNDARY`, `MAP-PLOT-POLYGON`, `MAP-INFERRED-JOIN` (gaps the
tracer closed itself - kept separate and red so an inferred boundary is never
mistaken for an observed one), `MAP-SHEET-EXTENT`, `MAP-NOTES`.

## 4. Score it

```
python og/score.py OUT.dxf --image SCAN.jpg --m-per-px 0.6728 \
  --box 2700 300 10750 6900 --exclude 8700 5600 12102 8307
python og/miss_map.py OUT.dxf tag --image SCAN.jpg \
  --box 2700 300 10750 6900 --exclude 8700 5600 12102 8307
python og/sweep.py --image SCAN.jpg --box 2700 300 10750 6900
```

**`polygons` is part of the quality block, not a separate headline.** It is the only
figure that visibly collapses when closure breaks, so it must never be reportable apart
from the numbers that still look fine when it does.

Measured on the reference sheet, naive trace -> OG Tracing:

| metric | naive | OG |
|---|---|---|
| recall | 88.9% | 89.9% |
| dangling ends | 12.2% | **6.8%** |
| closed polygons | 0 | **946** |

**Quote these as a regression delta, never as accuracy.** The scorer builds its
reference with the same `cv2.adaptiveThreshold` primitive the tracer uses, so ink
faint enough that both passes miss it is invisible to the trace *and* to its own
scorer. The comparison between two runs against one fixed reference is sound - that
is what the number is for. "This trace is 89.9% accurate" is not a claim this tool
can support. To make an absolute claim you need one patch traced by an independent
method (hand-digitised, or a different engine) and scored against that.

Reading the numbers honestly:

- **Precision falls when bridging rises, by construction.** A bridge crosses a gap
  where there is no ink, so the metric penalises it even when the join is correct.
  Judge bridging by polygon yield and by eye on `MAP-INFERRED-JOIN`, not by precision.
- **Recall has a ceiling below 100%.** The reference mask contains annotation and
  symbols the tracer deliberately drops. Chasing the last few points chases noise.
- Scattered short misses along a traced line are tolerance noise, not misses.
  Solid runs of miss are real. `miss_map.py` shows which you have.

## 5. Numerals to English

**Tesseract cannot do this. Tested, not assumed.** Tesseract 5.4 + `ben.traineddata`
(tessdata_best) scored **0 of 9** on hand-read dag numbers, across 4 preprocessing
variants x 4 page-segmentation modes - while reading *rendered* Bengali digits
perfectly (`৪০৪ ৬৭০`, `--psm 13`) from the same command. Its LSTM models are trained
on printed text; they have no handwriting capability, and no amount of upscaling or
thresholding changes that. The binarised crops are plainly legible to a human and
still return garbage.

Two traps that fake a "cannot do it" result, if you do try an OCR engine:

- **`tessedit_char_whitelist` returns EMPTY output for non-Latin scripts** in the LSTM
  engine. A Bengali-digit whitelist made every input return nothing, including the
  perfect control. Filter characters in Python afterwards instead.
- Printing Bengali from Python on Windows dies on cp1252. Use
  `sys.stdout.reconfigure(encoding="utf-8")` in the parent process, not just
  `PYTHONIOENCODING` for the child. **The crash is a signal that output was non-empty.**

`easyocr` and `vpype` will not install at all - both pin an older Shapely that must
compile from source. Do not retry them.

**Always run a rendered-text positive control before believing any OCR negative.**
Zero output is not evidence of a hard problem; it is usually evidence of a config bug.

**Tesseract IS worth using on the sheet's PRINTED text** - title blocks, stamps,
marginalia - just not on the handwriting. It is installed here; models live in
`C:\Users\MIS Lakshman\tesseract-data`, so pass
`--tessdata-dir "C:/Users/MIS Lakshman/tesseract-data"` (Program Files\tessdata needs
admin). Measured on this sheet: clean printed English **87%** of words, the degraded
1950s typewriter stamp **43%**, printed lithographic Bengali poor. Feed it the ink mask
rendered black-on-white, not raw grayscale - raw grayscale of a blue-on-tan lithograph
returned pure garbage while the same crop preprocessed returned a readable line. Good
enough to pull a sheet number, an Act reference or a survey year for indexing; not good
enough to transcribe a sheet unchecked.

The working method for the handwritten numbers:

```
python dagnumbers.py detect     # groups digits, writes upscaled contact sheets
```

Then **read the contact sheets by eye** and transliterate. Digit mapping is exact
(`০১২৩৪৫৬৭৮৯` -> `0123456789`); the reading is the hard part, not the mapping.

Be honest about this stage: glyphs are ~15 px of handwriting on a ~150 dpi scan.
Roughly half of detected groups are clean numbers, the rest are fragments. **Flag
every uncertain read rather than emitting a guess** - a wrong dag number on a land
map is worse than a blank one.

## 6. Always hand over with these limits

- Not a survey record. Indicative only; not for demarcation, mutation or registration.
- Not georeferenced unless you did it - local metre grid, no lat/long.
- Paper distortion (fold, shrinkage, local warp) is baked in and not modelled.
- Positional floor is about one scan pixel - state it in ground metres.
- Polygons come from a cleaned network; areas are approximate. Say so before
  anyone computes money from them.
- **Check the biggest faces before handing over.** On the reference sheet the largest
  polygon was 126 ha - 5.6% of the whole extent - and the top 10 held 32% of the total
  polygon area. That is either a genuine estate block or `polygonize()` swallowing a
  region that never closed properly, and nothing in the pipeline distinguishes them.
  Sort the areas CSV descending and eyeball the top few against the scan.

## Files

`og/` - `ogtrace.py` (stages), `cli.py` (driver), `score.py`, `miss_map.py`,
`sweep.py`, `dagnumbers.py`, `ocr_test.py`. The folder MUST be named `og/` for
`python -m og.cli` to resolve; run the command from the directory that contains it.
`reference/calibration.md` - scale derivation and the circular-check trap.
`reference/failure-catalogue.md` - every failure measured here, with its symptom.
