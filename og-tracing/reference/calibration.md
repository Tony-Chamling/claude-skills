# Calibration - getting the scale right

Everything downstream is wrong if this is wrong, and the error is usually a clean
factor of 2, which is exactly the size that looks plausible.

## Never trust the file header

The reference scan's JPEG header said **300 dpi**. The true effective resolution was
**149.5 dpi**. A scan is commonly downsampled after scanning without the header
being updated, or the header is written nominally by the scanning software.

Symptom if you trust it: every length, area and coordinate is out by 2x, and
nothing in the drawing looks obviously wrong.

## Measure the drawing's own scale bar

The bar is printed on the paper, so it shrinks with the paper. That makes it the
authoritative reference - it self-corrects decades of average shrinkage, which no
header or nominal DPI can do.

Procedure:

1. Locate the bar. If detection fails (rules on old sheets are faint and broken),
   render the region with a **labelled coordinate grid burned in** and read the
   positions off it. Do not estimate coordinates from a rendered crop by eye - the
   viewer may scale the image, and estimates were wrong by ~600 px doing this.
2. Find the zero tick and a labelled tick. Use morphology to bridge broken rules
   before profiling (`MORPH_CLOSE` along the line direction, then `MORPH_OPEN` with
   a long kernel).
3. **Read the subdivision labels.** Do not assume what one division means.

Worked example from the reference sheet:

```
zero tick            x = 1466 px
mid tick             x = 1765 px
bar end (২০ চেইন)    x = 2064 px
primary division     299 px = 10 chains = 201.168 m
ground scale         1 px = 0.67280 m
```

## Read the subdivisions, they disambiguate

The block left of zero spanned 1166->1466 px with 6 labels ~60 px apart. Two
readings were possible:

- 5 subdivisions of **1 chain** -> block = 5 chains -> bar end would be 10 chains
- 5 subdivisions of **2 chains** -> block = 10 chains -> bar end is 20 chains

These differ by exactly 2x. The tie was broken by zooming on the leftmost label and
seeing it was a **two-glyph `১০`**, not a single `৫`. Labels read
`১০ ৮ ৬ ৪ ২ ০`, so 1 chain = 30 px.

## Beware the circular check

A tempting confirmation: "10 chains works out to exactly 2.00 inches of paper -
suspiciously round, so it must be right."

It proves nothing. At 16 inch = 1 mile, one chain is **always** 0.2 inch
(16/80), so 10 chains is always 2.00 inches whatever the scan resolution. The
check cannot come out wrong, so it carries no information.

A valid check must be able to fail. The one that worked: derive chain spacing from
tick geometry (30 px/chain), then compute what one mile should be
(80 x 30 = 2400 px = 16.06 inches at 149.5 dpi) and compare against the printed
"16 inch = 1 mile". That could have come out 11, or 23, and did not.

## Independent plausibility check

After polygonising, look at the median plot area. On the reference sheet it came to
2459 m² = **1.84 bigha (WB)** - a normal cadastral plot. A 2x scale error would have
made it 0.46 bigha, small enough to notice.

This is weak evidence (areas derive from the scale) but it catches gross errors.

## Units in the DXF

Set `$INSUNITS = 6` (metres) and write coordinates in metres. State plainly that the
grid is **local** - origin at the bottom-left of the traced box, X east, Y north,
no lat/long, no projection. Georeferencing needs ground control points and is a
separate job.

## Common scale statements on Indian cadastral sheets

| printed | R.F. | 1 chain |
|---|---|---|
| 16 inch = 1 mile | 1:3960 | 0.2 inch |
| 32 inch = 1 mile | 1:1980 | 0.4 inch |
| 8 inch = 1 mile | 1:7920 | 0.1 inch |

1 chain = 66 ft = 20.1168 m. 1 bigha (WB) = 1337.8 m². 1 acre = 4046.86 m².
