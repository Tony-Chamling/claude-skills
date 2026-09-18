"""
QC scorer for raster->vector traces.

Defines a FIXED permissive reference ink mask, then measures any traced geometry
against it. The reference is a proxy for ground truth, not ground truth: it is
deliberately permissive so it contains every real line, at the cost of some noise.
Absolute recall is therefore pessimistic; the point is that the reference never
changes, so runs are comparable.
"""
import cv2, numpy as np, ezdxf

REF_BLOCK, REF_C, REF_BR = 91, 4, -40
TEXT_MAX = 45


def reference(img_path, box, exclude=()):
    """exclude MUST match the tracer's exclusions, or masked-out marginalia
    counts as un-traceable 'missed' ink and recall is understated."""
    x0, y0, x1, y1 = box
    im = cv2.imread(img_path)[y0:y1, x0:x1]
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    d = im[:, :, 0].astype(np.int16) - im[:, :, 2].astype(np.int16)
    ad = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY_INV, REF_BLOCK, REF_C)
    ink = ((ad > 0) & (d > REF_BR)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, 8)
    keep = np.zeros(n, np.uint8)
    for i in range(1, n):
        if max(st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]) >= TEXT_MAX:
            keep[i] = 1
    ink = keep[lab]
    H, W = ink.shape
    for ex0, ey0, ex1, ey1 in exclude:
        ax0, ay0 = max(ex0 - x0, 0), max(ey0 - y0, 0)
        ax1, ay1 = min(ex1 - x0, W), min(ey1 - y0, H)
        if ax1 > ax0 and ay1 > ay0:
            ink[ay0:ay1, ax0:ax1] = 0
    from skimage.morphology import skeletonize
    return ink.astype(bool), skeletonize(ink.astype(bool))


def raster_dxf(dxf_path, box, S, OX, OY1, layer="MAP-PLOT-BOUNDARY"):
    x0, y0, x1, y1 = box
    canvas = np.zeros((y1 - y0, x1 - x0), np.uint8)
    doc = ezdxf.readfile(dxf_path)
    n = 0
    for e in doc.modelspace():
        if e.dxftype() != "LWPOLYLINE" or e.dxf.layer != layer:
            continue
        a = np.array([(p[0], p[1]) for p in e.get_points()])
        q = np.stack([a[:, 0] / S + OX - x0, OY1 - a[:, 1] / S - y0], 1).astype(np.int32)
        cv2.polylines(canvas, [q], bool(e.closed), 1, 1)
        n += 1
    return canvas.astype(bool), n


def score(ref_ink, ref_skel, traced, tol=2.5):
    d_to_traced = cv2.distanceTransform((~traced).astype(np.uint8), cv2.DIST_L2, 3)
    d_to_ink    = cv2.distanceTransform((~ref_ink).astype(np.uint8), cv2.DIST_L2, 3)
    recall    = float((d_to_traced[ref_skel] <= tol).mean())
    precision = float((d_to_ink[traced]      <= tol).mean())
    f1 = 0.0 if recall + precision == 0 else 2 * recall * precision / (recall + precision)
    return dict(recall=recall, precision=precision, f1=f1,
                ref_skel_px=int(ref_skel.sum()), traced_px=int(traced.sum())), d_to_traced


def dangles(dxf_path, layer="MAP-PLOT-BOUNDARY", snap=0.0):
    """Endpoints that no OTHER polyline endpoint meets -> unclosed topology.

    snap defaults to 0.0 = EXACT coincidence, because that is what shapely's
    polygonize() actually requires to close a face. A proximity radius here is
    actively misleading: with a hardcoded 3.0 m radius this metric read a
    comfortable 6.8% while polygon yield collapsed 946 -> 7, because "near"
    endpoints pass a proximity test and still never form a polygon. Pass a
    non-zero snap only as a separate diagnostic, never as the closure number.
    """
    doc = ezdxf.readfile(dxf_path)
    ends = []
    for e in doc.modelspace():
        if e.dxftype() != "LWPOLYLINE" or e.dxf.layer != layer or e.closed:
            continue
        p = e.get_points()
        ends.append((p[0][0], p[0][1])); ends.append((p[-1][0], p[-1][1]))
    if not ends:
        return 0, 0
    a = np.array(ends)
    from scipy.spatial import cKDTree
    t = cKDTree(a)
    cnt = np.array([len(t.query_ball_point(p, snap)) for p in a])
    return int((cnt <= 1).sum()), len(a)


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser(description="Score a traced DXF against its scan.")
    ap.add_argument("dxf")
    ap.add_argument("--image", required=True)
    ap.add_argument("--m-per-px", type=float, required=True)
    ap.add_argument("--box", type=int, nargs=4, required=True,
                    help="x0 y0 x1 y1 of the drawing body, as passed to the tracer")
    ap.add_argument("--exclude", type=int, nargs=4, action="append", default=[],
                    help="MUST match the tracer's --exclude, or masked-out "
                         "marginalia counts as missed ink and recall is understated")
    ap.add_argument("--tol", type=float, default=2.5)
    a = ap.parse_args()

    BOX, EXCL, dxf = tuple(a.box), [tuple(e) for e in a.exclude], a.dxf
    S, OX, OY1 = a.m_per_px, BOX[0], BOX[3]
    print("building reference ...", flush=True)
    ref_ink, ref_skel = reference(a.image, BOX, EXCL)
    print(f"reference skeleton px: {int(ref_skel.sum()):,}", flush=True)
    tr, npoly = raster_dxf(dxf, BOX, S, OX, OY1)
    m, _ = score(ref_ink, ref_skel, tr, a.tol)
    d, tot = dangles(dxf)
    print(json.dumps(dict(dxf=dxf, polylines=npoly, **{k: round(v, 4) if isinstance(v, float) else v
                                                        for k, v in m.items()},
                          dangling_ends=d, total_ends=tot,
                          dangle_pct=round(100 * d / max(tot, 1), 1)), indent=2))
