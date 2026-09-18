"""Parameter sweep: load the scan and reference ONCE, then try configurations."""
import time, json, itertools
import cv2, numpy as np
import ogtrace
from score import reference, score
from shapely.geometry import LineString
from shapely.ops import unary_union, polygonize

import argparse
_ap = argparse.ArgumentParser(description="Parameter sweep over one scan.")
_ap.add_argument("--image", default=r"D:\Download\3-BINNAGURIRI-7.jpg")
_ap.add_argument("--box", type=int, nargs=4, default=[2700, 300, 10750, 6900])
_ap.add_argument("--exclude", type=int, nargs=4, action="append",
                 default=[[8700, 5600, 12102, 8307]])
_ap.add_argument("--m-per-px", type=float, default=201.168 / 299.0)
_ap.add_argument("--min-area", type=float, default=200.0)
_a = _ap.parse_args()

IMG = _a.image
BOX = tuple(_a.box)
EXCL = [tuple(e) for e in _a.exclude]
S = _a.m_per_px
MIN_AREA = _a.min_area

print("loading scan + reference (once) ...", flush=True)
bgr = cv2.imread(IMG)
if bgr is None:
    raise SystemExit(f"cannot read {IMG}")
ref_ink, ref_skel = reference(IMG, BOX, EXCL)
print(f"reference skeleton {int(ref_skel.sum()):,}", flush=True)


def to_m(polys):
    ox, oy1 = BOX[0], BOX[3]
    return [np.stack([(a[:, 0] - ox) * S, (oy1 - a[:, 1]) * S], 1) for a in polys]


def raster(polys_m):
    canvas = np.zeros((BOX[3] - BOX[1], BOX[2] - BOX[0]), np.uint8)
    for p in polys_m:
        q = np.stack([p[:, 0] / S, (BOX[3] - BOX[1]) - p[:, 1] / S], 1).astype(np.int32)
        cv2.polylines(canvas, [q], False, 1, 1)
    return canvas.astype(bool)


GRID = [
    dict(bridge_r=42, bridge_cone=58, bridge_passes=3, snap_px=3.0),
    dict(bridge_r=42, bridge_cone=58, bridge_passes=3, snap_px=6.0),
    dict(bridge_r=60, bridge_cone=65, bridge_passes=4, snap_px=6.0),
    dict(bridge_r=60, bridge_cone=65, bridge_passes=4, snap_px=9.0),
    dict(bridge_r=80, bridge_cone=70, bridge_passes=5, snap_px=9.0),
    dict(bridge_r=80, bridge_cone=70, bridge_passes=5, snap_px=12.0),
]

rows = []
for i, over in enumerate(GRID, 1):
    cfg = dict(ogtrace.DEFAULTS)
    cfg.update(over)
    t0 = time.time()
    print(f"\n===== config {i}/{len(GRID)}: {over}", flush=True)
    polys, stats = ogtrace.run(bgr.copy(), cfg, BOX, EXCL, t0)
    pm = to_m(polys)
    lines = [LineString(p) for p in pm if len(p) >= 2]
    faces = [f for f in polygonize(unary_union(lines)) if f.area >= MIN_AREA]
    tr = raster(pm)
    m, _ = score(ref_ink, ref_skel, tr)
    row = dict(**over, polylines=len(pm), polygons=len(faces),
               ha=round(sum(f.area for f in faces) / 10000, 1),
               recall=round(m["recall"], 4), precision=round(m["precision"], 4),
               f1=round(m["f1"], 4), secs=round(time.time() - t0, 1))
    rows.append(row)
    print("  ->", json.dumps(row), flush=True)

print("\n\n==== SWEEP RESULTS ====")
hdr = ["bridge_r", "bridge_cone", "bridge_passes", "snap_px", "polylines",
       "polygons", "ha", "recall", "precision", "f1"]
print(" | ".join(f"{h:>9}" for h in hdr))
for r in sorted(rows, key=lambda r: -r["polygons"]):
    print(" | ".join(f"{str(r[h]):>9}" for h in hdr))
