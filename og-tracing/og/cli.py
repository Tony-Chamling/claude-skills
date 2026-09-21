"""
OG Tracing CLI.

  python -m og.cli --image SCAN.jpg --out OUT.dxf --m-per-px 0.6728 \
                   --box 2700 300 10750 6900 --exclude 8700 5600 12102 8307 \
                   --polygons --score

Coordinates in the DXF are a LOCAL metric grid: origin at the bottom-left of --box,
X east, Y north, units metres. It is not georeferenced.
"""
import argparse, json, os, time
import cv2, numpy as np, ezdxf

from . import ogtrace


def to_metres(polys, box, s):
    ox, oy1 = box[0], box[3]
    return [np.stack([(a[:, 0] - ox) * s, (oy1 - a[:, 1]) * s], 1) for a in polys]


def polygonise(polys_m, min_area):
    from shapely.geometry import LineString
    from shapely.ops import unary_union, polygonize
    lines = [LineString(p) for p in polys_m if len(p) >= 2]
    merged = unary_union(lines)              # splits every crossing -> planar graph
    faces = [f for f in polygonize(merged) if f.area >= min_area]
    faces.sort(key=lambda f: -f.area)
    return faces


def load_labels(path, box, s):
    """dag numbers -> (x_m, y_m, bengali, english, confident) in drawing coords."""
    import json
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    ox, oy1 = box[0], box[3]
    out = []
    for g in data.get("groups", []):
        bn = (g.get("bn") or "").strip()
        en = (g.get("en") or "").strip()
        if not bn and not en:
            continue                      # undetected / unread -> place nothing
        # cx,cy are relative to the crop box, not the full scan
        x = float(g["cx"]) * s
        y = (float(oy1) - (float(g["cy"]) + box[1])) * s
        out.append((x, y, bn, en, bool(g.get("confident", False))))
    return out


def write_dxf(path, polys_m, faces, box, s, notes, bridges=(), labels=(),
              th=7.0):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = 6
    doc.header["$INSUNITS"] = 6
    doc.header["$MEASUREMENT"] = 1
    msp = doc.modelspace()
    for name, col in (("MAP-PLOT-BOUNDARY", 7), ("MAP-PLOT-POLYGON", 3),
                      ("MAP-INFERRED-JOIN", 1), ("MAP-SHEET-EXTENT", 8),
                      ("MAP-NOTES", 2), ("MAP-DAG-BENGALI", 5),
                      ("MAP-DAG-ENGLISH", 6), ("MAP-DAG-UNCERTAIN", 1)):
        doc.layers.add(name, color=col)
    # Bengali needs a TrueType style; an SHX font renders the digits as boxes.
    # Nirmala UI ships with Windows and covers Bengali.
    if "BENGALI" not in doc.styles:
        doc.styles.new("BENGALI", dxfattribs={"font": "Nirmala.ttc"})

    for p in polys_m:
        msp.add_lwpolyline(p, dxfattribs={"layer": "MAP-PLOT-BOUNDARY"})
    # Gaps the tracer closed itself, kept separate and red so an inferred
    # boundary is never mistaken for an observed one.
    ox, oy1 = box[0], box[3]
    for a, b in bridges:
        msp.add_lwpolyline([((a[0] + ox - box[0]) * s, (oy1 - (a[1] + box[1])) * s),
                            ((b[0] + ox - box[0]) * s, (oy1 - (b[1] + box[1])) * s)],
                           dxfattribs={"layer": "MAP-INFERRED-JOIN"})
    for f in faces:
        msp.add_lwpolyline(list(f.exterior.coords),
                           dxfattribs={"layer": "MAP-PLOT-POLYGON"}, close=True)

    # Dag numbers. Bengali sits at the centroid where the number is written;
    # English sits just below it, on its own layer so either can be turned off.
    # An uncertain read goes on MAP-DAG-UNCERTAIN instead of being emitted as
    # fact - a wrong dag number is worse than a blank one.
    for x, y, bn, en, confident in labels:
        bn_layer = "MAP-DAG-BENGALI" if confident else "MAP-DAG-UNCERTAIN"
        en_layer = "MAP-DAG-ENGLISH" if confident else "MAP-DAG-UNCERTAIN"
        if bn:
            msp.add_text(bn, height=th,
                         dxfattribs={"layer": bn_layer, "style": "BENGALI"}
                         ).set_placement((x, y + th * 0.15))
        if en:
            msp.add_text(en, height=th * 0.85,
                         dxfattribs={"layer": en_layer}
                         ).set_placement((x, y - th * 1.05))

    wm = (box[2] - box[0]) * s
    hm = (box[3] - box[1]) * s
    msp.add_lwpolyline([(0, 0), (wm, 0), (wm, hm), (0, hm), (0, 0)],
                       dxfattribs={"layer": "MAP-SHEET-EXTENT"})
    for i, tx in enumerate(notes):
        msp.add_text(tx, height=12, dxfattribs={"layer": "MAP-NOTES"}) \
           .set_placement((0, hm + 90 - i * 22))

    doc.header["$EXTMIN"] = (0.0, 0.0, 0.0)
    doc.header["$EXTMAX"] = (wm, hm + 100.0, 0.0)
    doc.saveas(path)
    return wm, hm


def write_areas(path, faces):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("id,area_m2,area_acre,area_bigha_wb,perimeter_m,centroid_x,centroid_y\n")
        for i, f in enumerate(faces, 1):
            c = f.centroid
            fh.write(f"{i},{f.area:.1f},{f.area/4046.856:.4f},{f.area/1337.8:.4f},"
                     f"{f.length:.1f},{c.x:.1f},{c.y:.1f}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--m-per-px", type=float, required=True)
    ap.add_argument("--box", type=int, nargs=4, required=True)
    ap.add_argument("--exclude", type=int, nargs=4, action="append", default=[])
    ap.add_argument("--polygons", action="store_true")
    ap.add_argument("--min-area", type=float, default=200.0, help="m2")
    ap.add_argument("--score", action="store_true")
    # OFF by default. The layer records bridges ATTEMPTED on the mask; where the
    # resulting line was later pruned as a spur, a red mark is left sitting on
    # blank paper with no geometry under it. Useful for auditing bridging, not
    # for handing over.
    ap.add_argument("--inferred", action="store_true",
                    help="emit MAP-INFERRED-JOIN (audit layer, noisy)")
    ap.add_argument("--labels", help="JSON of dag numbers from dagnumbers.py")
    ap.add_argument("--text-height", type=float, default=7.0, help="metres")
    ap.add_argument("--note", action="append", default=[])
    ap.add_argument("--set", action="append", default=[],
                    help="override any engine knob, e.g. --set bridge_r=30")
    args = ap.parse_args()

    cfg = dict(ogtrace.DEFAULTS)
    for kv in args.set:
        k, v = kv.split("=", 1)
        if k not in cfg:
            raise SystemExit(f"unknown knob: {k}")
        cfg[k] = type(cfg[k])(float(v)) if isinstance(cfg[k], (int, float)) and not isinstance(cfg[k], bool) \
            else (v.lower() in ("1", "true", "yes") if isinstance(cfg[k], bool) else type(cfg[k])(v))

    t0 = time.time()
    bgr = cv2.imread(args.image)
    if bgr is None:
        raise SystemExit(f"cannot read {args.image}")
    polys, stats = ogtrace.run(bgr, cfg, tuple(args.box), [tuple(e) for e in args.exclude], t0)

    polys_m = to_metres(polys, args.box, args.m_per_px)
    total_km = sum(float(np.hypot(*np.diff(p, axis=0).T).sum()) for p in polys_m) / 1000.0

    faces = []
    if args.polygons:
        faces = polygonise(polys_m, args.min_area)
        print(f"[{time.time()-t0:6.1f}s] polygons {len(faces)}  "
              f"total {sum(f.area for f in faces)/10000:.1f} ha", flush=True)

    bridges = stats.pop("bridge_segments", [])
    labels = load_labels(args.labels, args.box, args.m_per_px) if args.labels else []
    if labels:
        n_conf = sum(1 for l in labels if l[4])
        print(f"dag numbers: {len(labels)} placed, {n_conf} confident, "
              f"{len(labels)-n_conf} on MAP-DAG-UNCERTAIN", flush=True)
    wm, hm = write_dxf(args.out, polys_m, faces, args.box, args.m_per_px,
                       args.note, bridges if args.inferred else [], labels,
                       args.text_height)
    print(f"[{time.time()-t0:6.1f}s] wrote {args.out} "
          f"({os.path.getsize(args.out)/1e6:.1f} MB)", flush=True)
    if faces:
        csv = os.path.splitext(args.out)[0] + "_areas.csv"
        write_areas(csv, faces)
        print(f"wrote {csv}", flush=True)

    summary = dict(polylines=len(polys_m), length_km=round(total_km, 2),
                   polygons=len(faces), extent_m=[round(wm), round(hm)], **stats)

    if args.score:
        from .score import reference, raster_dxf, score, dangles
        ref_ink, ref_skel = reference(args.image, tuple(args.box), [tuple(e) for e in args.exclude])
        tr, _ = raster_dxf(args.out, tuple(args.box), args.m_per_px,
                           args.box[0], args.box[3])
        m, _ = score(ref_ink, ref_skel, tr)
        d, tot = dangles(args.out)                       # exact coincidence
        summary["quality"] = {k: round(v, 4) if isinstance(v, float) else v
                              for k, v in m.items()}
        summary["quality"]["dangling_ends"] = d
        summary["quality"]["dangle_pct"] = round(100 * d / max(tot, 1), 1)
        # Polygon count belongs INSIDE quality: it is the only figure that
        # collapses visibly when closure breaks, so it must not be reportable
        # separately from the numbers that look fine when it does.
        summary["quality"]["polygons"] = len(faces)

    print("\n" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
