# Next version: automatic layout (not built yet)

Today (v1) the spec carries coordinates from layout-grid.md. v2 would let the spec carry only
boxes and arrows, and compute positions. Evidence gathered 2026-09-24 so the next session starts
from facts, not a search.

## Engine: elkjs — proven installable and working here

- `npm install elkjs` → 1 package, pure JavaScript (Eclipse ELK compiled by GWT), no native
  build step, so the "native npm modules can't load here" trap does not apply.
- Probes in [auto-layout-v2/](auto-layout-v2/) (run from a folder that has elkjs installed):
  - `probe.js` — Grocery Refill (decision + loop back, Yes=SOUTH, No=EAST port sides fixed):
    one straight spine, 20pt gaps, loop routed in a lane right of the boxes, **0 crossings**.
  - `probe2.js` — ITC Reco (split + rejoin, then 3-way split rejoining at End):
    **0 edge crossings through boxes, 0 box overlaps**, 8 bends.
- Settings used: `algorithm layered`, `direction DOWN`, `edgeRouting ORTHOGONAL`,
  `portConstraints FIXED_SIDE` per node, one port per used side, `nodePlacement BRANDES_KOEPF`.

## Known flaw to fix before adopting

After a split rejoins, the spine shifts: in probe2 the upper spine centre is x 272, the lower
x 312 (40pt jog), and the two side boxes sit at y 283 vs 280. Try, in order:
`org.eclipse.elk.layered.nodePlacement.strategy = NETWORK_SIMPLEX`,
`...nodePlacement.bk.fixedAlignment = BALANCED`, `...nodePlacement.favorStraightEdges = true`;
else post-process (snap each layer to one y, re-centre the spine). Judge by rendering, as always.

## Design sketch

spec without coordinates → node sizes from the text-fit estimate → elkjs (via `node`) returns
x/y → existing Excel drawer places shapes and glues connectors to the same sides elk used.
Keep Excel's own connectors (arrows stay attached when a box is moved) rather than drawing
elk's bend points as loose lines.

## Rejected / checked

- `v420v/mrxl` (Mermaid → Excel): repository returns 404 — gone.
- `grandalf` (pure-Python Sugiyama): v0.8 "under development", basic routing only; elkjs does
  orthogonal routing with port sides, which is exactly the Yes-bottom / No-right rule.
- Diagram skills on GitHub (mermaid-skill, excalidraw-diagram-skill, diagram-design,
  flowchart-creator) output HTML/SVG/Excalidraw, not Excel. Idea taken from
  excalidraw-diagram-skill: a render-and-look loop before delivery — v1 already does this.
