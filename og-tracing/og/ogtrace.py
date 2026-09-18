"""
OG Tracing engine - scanned line-drawing -> CAD vectors.

Stages:
  1 ink       flatten illumination, hysteresis threshold (strong seeds + weak growth)
  2 clean     drop text / speck components by size and shape
  3 bridge    reconnect broken lines by shooting gaps between facing endpoints
  4 skeleton  thin to single-pixel centrelines
  5 trace     walk the skeleton graph into polylines
  6 prune     drop short spurs left by thinning
  7 simplify  Douglas-Peucker
  8 polygon   node the network and extract closed faces
"""
import cv2, numpy as np, gc, time

NB8 = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))

DEFAULTS = dict(
    # Illumination flattening measured WORSE on the Binnaguri sheet (recall 81.7
    # vs 85.8, precision 88.6 vs 96.1): adaptive thresholding already removes the
    # low-frequency paper, so flattening only fattens strokes. Off by default.
    flatten=False, flatten_k=41,
    strong_block=61, strong_C=7, strong_br=-35,
    weak_block=61, weak_C=3, weak_br=-42,
    hysteresis=True, hyst_iters=5,
    # Tiled ("zoom") extraction: re-tune the weak threshold per tile so washed-out
    # patches get a more permissive cut than well-inked ones. Tiling the MASK is
    # safe - masks stitch per-pixel. Tiling the TRACE would need geometry stitched
    # across tile seams, which is where that approach usually goes wrong.
    # tile_cmax MUST equal weak_C: the per-tile search may only loosen a faded
    # tile, never tighten a well-inked one. Starting the search strict (C=12) and
    # stopping at the first tile that met target made most tiles stricter than the
    # global setting and cost 2.6 points of recall.
    tiled=True, tile=1024, tile_target=0.030, tile_cmin=-5, tile_cmax=3,
    text_max=45,
    close_k=3,
    bridge=True, bridge_r=26, bridge_cone=42.0, bridge_back=12, bridge_passes=1,
    prune_len=10,
    simplify=1.0, min_len=4,
    snap_px=3.0,
)


def _log(t0, m):
    print(f"[{time.time()-t0:6.1f}s] {m}", flush=True)


def _weak_tiled(g, d, cfg, t0):
    """Per-tile weak threshold, chosen by feedback until the tile yields about
    `tile_target` ink. A faded tile gets a more permissive C than a dark one,
    which is what a global setting cannot do."""
    H, W = g.shape
    T = int(cfg["tile"])
    out = np.zeros((H, W), bool)
    lo, hi = int(cfg["tile_cmin"]), int(cfg["tile_cmax"])
    picked = []
    for y in range(0, H, T):
        for x in range(0, W, T):
            gy, dy = g[y:y + T, x:x + T], d[y:y + T, x:x + T]
            if gy.size == 0:
                continue
            best = None
            for C in range(hi, lo - 1, -2):     # strict -> permissive
                m = ((cv2.adaptiveThreshold(gy, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                            cv2.THRESH_BINARY_INV,
                                            cfg["weak_block"] | 1, C) > 0)
                     & (dy > cfg["weak_br"]))
                best = (m, C)
                if m.mean() >= cfg["tile_target"]:
                    break
            out[y:y + T, x:x + T] = best[0]
            picked.append(best[1])
    _log(t0, f"tiled weak: {len(picked)} tiles, C median {int(np.median(picked))} "
             f"range {min(picked)}..{max(picked)}")
    return out


# ---------------------------------------------------------------- 1. ink
def extract_ink(bgr, cfg, t0):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    d = bgr[:, :, 0].astype(np.int16) - bgr[:, :, 2].astype(np.int16)

    if cfg["flatten"]:
        k = cfg["flatten_k"] | 1
        bg = cv2.morphologyEx(g, cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        g = cv2.divide(g, bg, scale=255)
        del bg
        gc.collect()
        _log(t0, "illumination flattened")

    strong = ((cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY_INV,
                                     cfg["strong_block"] | 1, cfg["strong_C"]) > 0)
              & (d > cfg["strong_br"]))
    if cfg["tiled"]:
        weak = _weak_tiled(g, d, cfg, t0)
    else:
        weak = ((cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY_INV,
                                       cfg["weak_block"] | 1, cfg["weak_C"]) > 0)
                & (d > cfg["weak_br"]))
    del g, d
    gc.collect()
    _log(t0, f"strong {strong.mean()*100:.2f}%   weak {weak.mean()*100:.2f}%")

    if not cfg["hysteresis"]:
        del weak
        return strong.astype(np.uint8)

    # Bounded geodesic dilation: grow the confident mask into weak ink a fixed
    # number of pixels. Keeping whole weak COMPONENTS instead lets one strong
    # pixel drag in an entire blob of paper texture - measured 5.91% ink and
    # precision 0.886. Bounding the growth is what keeps faint-line recovery
    # from turning into noise.
    k3 = np.ones((3, 3), np.uint8)
    cur = strong.astype(np.uint8)
    w8 = weak.astype(np.uint8)
    for _ in range(int(cfg["hyst_iters"])):
        cur = cv2.dilate(cur, k3) & w8
    del weak, strong, w8
    gc.collect()
    _log(t0, f"hysteresis ({cfg['hyst_iters']} steps) -> {cur.mean()*100:.2f}%")
    return cur


# -------------------------------------------------------------- 2. clean
def suppress_text(mask, cfg, t0):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, 8)
    keep = np.zeros(n, np.uint8)
    for i in range(1, n):
        w, h = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        area = st[i, cv2.CC_STAT_AREA]
        # Size only. A solidity test ("glyphs fill their box, lines don't") is
        # WRONG here: a straight 100x5 px boundary fills its bounding box
        # completely (solidity 1.0) and gets deleted. Measured: it destroyed
        # 18172 of 18611 components.
        if max(w, h) < cfg["text_max"]:
            continue                      # too small to be a boundary -> numeral/speck
        keep[i] = 1
    out = keep[lab]
    dropped = int(n - 1 - keep[1:].sum())
    del lab, st, keep
    gc.collect()
    _log(t0, f"components {n-1}, dropped {dropped}, kept {n-1-dropped}")
    return out


# --------------------------------------------------- skeleton + graph utils
def skeleton(mask):
    from skimage.morphology import skeletonize
    return skeletonize(mask.astype(bool))


def degree(sk):
    u = sk.astype(np.uint8)
    return (cv2.filter2D(u, cv2.CV_8U, np.ones((3, 3), np.uint8),
                         borderType=cv2.BORDER_CONSTANT) - u) * u


def _nbrs(sk, y, x, H, W):
    out = []
    for dy, dx in NB8:
        yy, xx = y + dy, x + dx
        if 0 <= yy < H and 0 <= xx < W and sk[yy, xx]:
            out.append((yy, xx))
    return out


# ------------------------------------------------------------- 3. bridge
def bridge_gaps(mask, cfg, t0):
    """Shoot a straight segment between endpoints that face each other."""
    from scipy.spatial import cKDTree
    sk = skeleton(mask)
    H, W = sk.shape
    deg = degree(sk)
    eys, exs = np.nonzero(sk & (deg == 1))
    if len(eys) == 0:
        return mask, 0, []
    pos = np.stack([exs, eys], 1).astype(np.float64)      # (x, y)

    back = cfg["bridge_back"]
    dirs = np.zeros_like(pos)
    for i, (ey, ex) in enumerate(zip(eys.tolist(), exs.tolist())):
        cur, prev, steps = (ey, ex), None, 0
        while steps < back:
            cand = [q for q in _nbrs(sk, cur[0], cur[1], H, W) if q != prev]
            if len(cand) != 1:
                break
            prev, cur = cur, cand[0]
            steps += 1
        v = np.array([ex - cur[1], ey - cur[0]], np.float64)
        nv = np.hypot(v[0], v[1])
        dirs[i] = v / nv if nv > 1e-6 else (0.0, 0.0)

    tree = cKDTree(pos)
    cone = np.cos(np.deg2rad(cfg["bridge_cone"]))
    cands = []
    for i in range(len(pos)):
        if not dirs[i].any():
            continue
        for j in tree.query_ball_point(pos[i], cfg["bridge_r"]):
            if j <= i or not dirs[j].any():
                continue
            v = pos[j] - pos[i]
            dist = float(np.hypot(v[0], v[1]))
            if dist < 1.5:
                continue
            u = v / dist
            a = float(dirs[i] @ u)         # i must point toward j
            b = float(dirs[j] @ -u)        # j must point back toward i
            if a < cone or b < cone:
                continue
            cands.append((dist * (2.0 - a - b), i, j))    # lower is better
    cands.sort()

    used = np.zeros(len(pos), bool)
    out = mask.copy()
    made, segs = 0, []
    for _, i, j in cands:
        if used[i] or used[j]:
            continue
        used[i] = used[j] = True
        a = (int(pos[i][0]), int(pos[i][1]))
        b = (int(pos[j][0]), int(pos[j][1]))
        cv2.line(out, a, b, 1, 1)
        segs.append((a, b))
        made += 1
    _log(t0, f"endpoints {len(pos)}, bridged {made} gaps")
    return out, made, segs


# -------------------------------------------------------------- 5. trace
def trace_skeleton(sk, t0):
    H, W = sk.shape
    u = sk.astype(np.uint8)
    deg = degree(sk)
    node = u & ((deg != 2).astype(np.uint8))
    used = np.zeros_like(u)
    polys = []

    def walk(ny, nx, sy, sx):
        path = [(ny, nx), (sy, sx)]
        used[sy, sx] = 1
        prev, cur = (ny, nx), (sy, sx)
        while not node[cur]:
            cand = [q for q in _nbrs(sk, cur[0], cur[1], H, W)
                    if q != prev and not used[q]]
            if len(cand) != 1:
                break
            prev, cur = cur, cand[0]
            used[cur] = 1
            path.append(cur)
        return path

    nys, nxs = np.nonzero(node)
    for ny, nx in zip(nys.tolist(), nxs.tolist()):
        for sy, sx in _nbrs(sk, ny, nx, H, W):
            if used[sy, sx] or node[sy, sx]:
                continue
            polys.append(walk(ny, nx, sy, sx))

    rys, rxs = np.nonzero(u & (used == 0) & (node == 0))
    for ry, rx in zip(rys.tolist(), rxs.tolist()):
        if used[ry, rx]:
            continue
        used[ry, rx] = 1
        path, cur = [(ry, rx)], (ry, rx)
        while True:
            cand = [q for q in _nbrs(sk, cur[0], cur[1], H, W) if not used[q]]
            if not cand:
                break
            cur = cand[0]
            used[cur] = 1
            path.append(cur)
        if len(path) > 2:
            path.append(path[0])
        polys.append(path)
    _log(t0, f"traced {len(polys)} raw polylines")
    return polys


# -------------------------------------------------- 6/7. prune + simplify
def prune_and_simplify(polys, cfg, t0):
    from collections import Counter
    ends = Counter()
    for p in polys:
        ends[p[0]] += 1
        ends[p[-1]] += 1

    out, pruned = [], 0
    for p in polys:
        if len(p) < cfg["min_len"]:
            continue
        free = (ends[p[0]] <= 1) or (ends[p[-1]] <= 1)
        if free and len(p) < cfg["prune_len"]:
            pruned += 1
            continue                       # thinning spur, not a real line
        was_closed = len(p) > 3 and p[0] == p[-1]
        a = np.array([[x, y] for y, x in p], np.int32).reshape(-1, 1, 2)
        a = cv2.approxPolyDP(a, cfg["simplify"], False).reshape(-1, 2)
        # approxPolyDP DROPS the repeated closing point - in both closed=True and
        # closed=False mode. An isolated loop therefore comes out open and can
        # never become a polygon. Measured on a clean synthetic square: traced as
        # a closed loop, emitted with its ends 300 px apart, polygons=0.
        if was_closed and len(a) >= 3 and not np.array_equal(a[0], a[-1]):
            a = np.vstack([a, a[0]])
        if len(a) >= 2:
            out.append(a)
    _log(t0, f"pruned {pruned} spurs, kept {len(out)} polylines")
    return out


# ---------------------------------------------------------- 7b. snap nodes
def snap_nodes(polys, tol, t0):
    """Weld branch endpoints that belong to the same junction.

    A skeleton junction is a CLUSTER of pixels, not one pixel, so each branch
    ends on a slightly different pixel and no two polylines share a coordinate
    exactly. Measured on Binnaguri: 18017 endpoint locations used by exactly one
    line, only 664 by two. Without this step nothing ever closes and polygon
    extraction returns zero faces.
    """
    from scipy.spatial import cKDTree
    if not polys:
        return polys
    n = len(polys)
    ends = np.array([p[0] for p in polys] + [p[-1] for p in polys], float)
    parent = list(range(len(ends)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in cKDTree(ends).query_pairs(tol):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    groups = {}
    for i in range(len(ends)):
        groups.setdefault(find(i), []).append(i)
    welded = 0
    new = ends.copy()
    for idx in groups.values():
        if len(idx) > 1:
            new[idx] = ends[idx].mean(axis=0)
            welded += len(idx)

    out = []
    for i, p in enumerate(polys):
        q = np.asarray(p, float).copy()
        q[0] = new[i]
        q[-1] = new[i + n]
        out.append(q)
    _log(t0, f"snapped {welded} endpoints into {sum(1 for g in groups.values() if len(g)>1)} junctions")
    return out


# ------------------------------------------------------------ run it all
def run(bgr, cfg, box=None, exclude=(), t0=None):
    t0 = t0 or time.time()
    H, W = bgr.shape[:2]
    mask = extract_ink(bgr, cfg, t0)

    if box:
        keep = np.zeros_like(mask)
        x0, y0, x1, y1 = box
        keep[y0:y1, x0:x1] = 1
        for ex0, ey0, ex1, ey1 in exclude:
            keep[ey0:min(ey1, H), ex0:min(ex1, W)] = 0
        mask &= keep
        del keep
        gc.collect()
        _log(t0, f"region crop -> {mask.mean()*100:.2f}%")

    mask = suppress_text(mask, cfg, t0)

    if cfg["close_k"] > 1:
        k = cfg["close_k"]
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                                cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))

    nbr, all_segs = 0, []
    if cfg["bridge"]:
        # Each pass re-skeletonises, so gaps that only become "facing" after an
        # earlier bridge closed its neighbour get a second chance.
        for _ in range(int(cfg["bridge_passes"])):
            mask, made, segs = bridge_gaps(mask, cfg, t0)
            nbr += made
            all_segs += segs
            if made == 0:
                break

    sk = skeleton(mask)
    _log(t0, f"skeleton px {int(sk.sum()):,}")
    polys = trace_skeleton(sk, t0)
    polys = prune_and_simplify(polys, cfg, t0)
    if cfg["snap_px"] > 0:
        polys = snap_nodes(polys, cfg["snap_px"], t0)
    return polys, dict(bridged=nbr, skeleton_px=int(sk.sum()),
                       bridge_segments=all_segs)
