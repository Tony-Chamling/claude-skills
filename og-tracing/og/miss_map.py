"""Render WHERE a trace misses the reference, so misses are diagnosed not guessed.

  python og/miss_map.py OUT.dxf tag --image SCAN.jpg --m-per-px 0.6728 \
      --box 2700 300 10750 6900 --exclude 8700 5600 12102 8307
"""
import cv2, numpy as np, os, argparse
from score import reference, raster_dxf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dxf")
    ap.add_argument("tag", nargs="?", default="miss")
    ap.add_argument("--image", required=True)
    ap.add_argument("--m-per-px", type=float, default=201.168 / 299.0)
    ap.add_argument("--box", type=int, nargs=4, required=True)
    ap.add_argument("--exclude", type=int, nargs=4, action="append", default=[],
                    help="MUST match the tracer's --exclude")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--tol", type=float, default=2.5)
    ap.add_argument("--cell", type=int, default=200)
    a = ap.parse_args()

    BOX = tuple(a.box)
    EXCL = [tuple(e) for e in a.exclude]
    os.makedirs(a.out_dir, exist_ok=True)

    ref_ink, ref_skel = reference(a.image, BOX, EXCL)
    tr, _ = raster_dxf(a.dxf, BOX, a.m_per_px, BOX[0], BOX[3])
    d_to_traced = cv2.distanceTransform((~tr).astype(np.uint8), cv2.DIST_L2, 3)
    miss = ref_skel & (d_to_traced > a.tol)
    print(f"ref skel {ref_skel.sum():,}   missed {miss.sum():,}  "
          f"({100*miss.sum()/max(ref_skel.sum(),1):.2f}%)")

    H, W = miss.shape
    C = a.cell
    gh, gw = H // C, W // C
    dens = miss[:gh*C, :gw*C].reshape(gh, C, gw, C).sum(axis=(1, 3))
    tot = ref_skel[:gh*C, :gw*C].reshape(gh, C, gw, C).sum(axis=(1, 3))
    rate = np.where(tot > 50, dens / np.maximum(tot, 1), 0)
    print("worst cells (miss-rate, absolute box, missed/total):")
    idx = np.dstack(np.unravel_index(np.argsort(-rate, axis=None), rate.shape))[0][:12]
    for r, c in idx:
        print(f"   {rate[r,c]*100:5.1f}%  y={r*C+BOX[1]}..{(r+1)*C+BOX[1]}"
              f" x={c*C+BOX[0]}..{(c+1)*C+BOX[0]}   {dens[r,c]}/{tot[r,c]}")

    im = cv2.imread(a.image)[BOX[1]:BOX[3], BOX[0]:BOX[2]]
    vis = (im * 0.35 + 255 * 0.65).astype(np.uint8)
    vis[cv2.dilate(tr.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = (220, 120, 0)
    vis[cv2.dilate(miss.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = (0, 0, 230)
    k = 1200.0 / max(vis.shape[1], 1)
    p = os.path.join(a.out_dir, f"{a.tag}_whole.png")
    cv2.imwrite(p, cv2.resize(vis, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))
    print("saved", p)


if __name__ == "__main__":
    main()
