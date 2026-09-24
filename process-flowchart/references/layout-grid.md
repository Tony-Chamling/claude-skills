# Layout grid

Every coordinate below came from a chart that rendered clean. Improvising positions is how
arrows end up cutting through boxes — pick the pattern, then fill in the y values.

## Canvas

- x from 10 to 640; the main spine is **cx 315**. Nothing above **y 76** (title, subtitle, key).
- Side columns: **cx 105** (left) and **cx 525** (right). A side End pill: **cx 540**.
- Vertical rhythm: each shape's top = previous shape's bottom **+ 20** (the arrow length).
- About 960pt of height still prints legibly on one A4 page (~80% scale). Longer than that:
  split the process into two charts ("… part 1 / part 2") rather than shrinking the font.

## Sizes

| box | w | h |
|---|---|---|
| Start / End, one line | 110 | 28 |
| Start / End with a detail line (schedule, "Nothing to do") | 140–200 | **44** |
| Step / final, one line (≤ ~45 chars) | 260 | 34 |
| Step / final, title + detail, or a title that wraps | 260 | 46 |
| Title that wraps + detail | 260 | 52 |
| Title + detail that wraps to 2 lines | 260 | 56–60 |
| Three-line mixed text (runs) | 180–260 | 60–66 |
| Decision (diamond) | 170 (150 if short) | 76–80 (70 if short) |
| Side-column box | 150–180 | 34–50 |

The script's text-fit check will tell you if a box is too small; widen or heighten, don't shorten
the user's words to make it fit.

## Patterns

**A. Straight line** — every box at cx 315; edges `bottom → top`.

**B. Decision with an "exit" answer** (No = nothing to do / end):
diamond `cx 315, y Y, w 170, h 80`; its right vertex is at `(400, Y+40)`.
Side End `cx 540, w 140, h 44, y = Y+40-22` so its left edge meets the vertex level.
Edges `[d, "right", end2, "left"]` and `[d, "bottom", next, "top"]`.
Labels `Yes` at `(322, Y+h+2)`, `No` at `(412, Y+h/2-18)`.
*Why:* routing No down to the bottom End made the connector run through five boxes.

**C. Loop back** (No = redo an earlier step): edge `[d, "right", earlier, "right"]`.
Excel routes it in a lane just right of the spine (≈ x 470), clear of boxes whose right edge is
≤ 445 (w 260 at cx 315). Put the explanation label beside the lane: `left 482-492, w 110-130,
h 28-40`, text like `"No: correct the details & verify again (assumed)"`.

Loop on the **right**, never the left: the left column holds side branches, and there is no
tested label position for a left lane (a tester's left loop put its label far from the line).
The spec check warns on a left-to-left edge.

**D. Split and rejoin** (either path, then the same next step):
diamond left vertex → left column box top, right vertex → right column box top
(`[d,"left",L,"top"]`, `[d,"right",R,"top"]`), side boxes `w 150` at the same y (diamond bottom
+ 20). Then `[L,"bottom",J,"left"]` and `[R,"bottom",J,"right"]` into the rejoin box J at
cx 315, top ≈ side-box bottom + 20. Label Yes/No above the horizontal legs:
`(188, Y+24)` and `(412, Y+24)` for a diamond at y Y.

**E. Three-way split** (which case?): diamond `w 170, h 76`; edges from `left`, `bottom`,
`right` to three `case` boxes `w 180` at cx 105 / 315 / 525 (30pt gaps), each followed by
its `final` box. Rejoin at End with `[a1,"bottom",end,"left"]`, `[a2,"bottom",end,"top"]`,
`[a3,"bottom",end,"right"]`.

**F. Parallel side task**: `[step, "left", side, "top"]` to a `parallel` box at cx 105,
`w 170`, top ≈ step's mid-height + 30. No edge out — the dashed style says "done alongside".
The main spine carries on below the step as normal.
