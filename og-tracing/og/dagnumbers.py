"""
Dag-number capture: find the hand-written Bengali numbers, group the digits of
each number together, and render upscaled contact sheets for reading.

No OCR engine is used, and that is a tested conclusion rather than an assumption.
Tesseract 5.4 + ben.traineddata DOES install and reads *rendered* Bengali perfectly,
but scored 0/9 on these hand-written numerals across 4 preprocessing variants x 4
page-segmentation modes - its LSTM models have no handwriting capability. easyocr
will not install at all. So recognition is done by eye from contact sheets, and every
number keeps the crop it came from so a human can audit it.

  python og/dagnumbers.py detect --image SCAN.jpg --box X0 Y0 X1 Y1 --out-dir DIR
  python og/dagnumbers.py check
"""
import cv2, numpy as np, json, os, sys

IMG = r"D:\Download\3-BINNAGURIRI-7.jpg"
BOX = (2700, 300, 10750, 6900)
EXCL = [(8700, 5600, 12102, 8307)]
OUTDIR = r"C:\Users\MIS Lakshman\mouza-cad\numbers"

BN = {"০": "0", "১": "1", "২": "2", "৩": "3", "৪": "4",
      "৫": "5", "৬": "6", "৭": "7", "৮": "8", "৯": "9"}


def bengali_to_arabic(s):
    """Digit transliteration is exact and deterministic - the hard part is the
    reading, not this."""
    return "".join(BN.get(c, c) for c in s)


def detect(img=IMG, box=BOX, excl=EXCL, outdir=OUTDIR, save=True):
    BOX_, EXCL_, OUTDIR_ = tuple(box), list(excl), outdir
    bgr = cv2.imread(img)
    if bgr is None:
        raise SystemExit(f"cannot read {img}")
    x0, y0, x1, y1 = BOX_
    sub = bgr[y0:y1, x0:x1]
    g = cv2.cvtColor(sub, cv2.COLOR_BGR2GRAY)
    d = sub[:, :, 0].astype(np.int16) - sub[:, :, 2].astype(np.int16)
    ad = (cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY_INV, 61, 7) > 0).astype(np.uint8)
    for ex0, ey0, ex1, ey1 in EXCL_:
        ad[max(ey0 - y0, 0):max(ey1 - y0, 0), max(ex0 - x0, 0):max(ex1 - x0, 0)] = 0

    n, lab, st, cen = cv2.connectedComponentsWithStats(ad, 8)
    flat = lab.ravel()
    cnts = np.bincount(flat, minlength=n).astype(np.float64)
    cmean = np.bincount(flat, weights=d.ravel().astype(np.float64),
                        minlength=n) / np.maximum(cnts, 1)     # ink colour
    # contrast against LOCAL paper, so faded regions are judged fairly
    paper = cv2.blur(g, (151, 151)).astype(np.float64)
    contrast = np.bincount(flat, weights=(paper - g.astype(np.float64)).ravel(),
                           minlength=n) / np.maximum(cnts, 1)

    # A digit is glyph-sized, roughly square, written in BROWN ink, and actually
    # dark. The colour test must be a BAND: bare paper sits at B-R = -59, which
    # is browner than the numerals at -37, so a one-sided "< -22" test keeps
    # every blank patch of paper on the sheet.
    glyph = np.zeros(n, bool)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        big = max(w, h)
        if not (7 <= big <= 34) or a < 14:
            continue
        if w > 3 * h or h > 3 * w:
            continue
        if not (-56.0 <= cmean[i] <= -20.0):    # neutral = line, very low = paper
            continue
        if contrast[i] < 26.0:                  # too faint to be real ink
            continue
        if a / float(max(w * h, 1)) > 0.62:     # solid blob / ink splot, not a glyph
            continue
        glyph[i] = True
    # stroke-thickness test: a digit is drawn with a thin stroke, a stain is not.
    # max inscribed radius inside the component separates them cleanly.
    dist = cv2.distanceTransform(ad, cv2.DIST_L2, 5)
    gi_all = np.nonzero(glyph)[0]
    maxr = np.zeros(n)
    np.maximum.at(maxr, flat, dist.ravel())
    for i in gi_all.tolist():
        if maxr[i] > 4.2:
            glyph[i] = False
    gmask = glyph[lab].astype(np.uint8)
    print(f"digit candidates: {int(glyph.sum())}")
    if not glyph.any():
        # np.median([]) is NaN and int(NaN) raises - a drawing with no numerals
        # must report zero, not crash.
        print("no digit candidates found - nothing to group")
        return []

    # group digits of one number: dilate sideways so neighbours merge
    med_w = int(np.median([st[i, 2] for i in range(1, n) if glyph[i]]))
    med_h = int(np.median([st[i, 3] for i in range(1, n) if glyph[i]]))
    kx = max(int(med_w * 1.3), 6)
    grouped = cv2.dilate(gmask, cv2.getStructuringElement(cv2.MORPH_RECT, (kx, 3)))
    gn, glab, gst, gcen = cv2.connectedComponentsWithStats(grouped, 8)
    print(f"median glyph {med_w}x{med_h} px, horizontal merge kernel {kx}")

    # map each glyph to its group in one pass (looping all components per group
    # is groups x components - 800M iterations on this sheet)
    gidx = np.nonzero(glyph)[0]
    owner = glab[cen[gidx, 1].astype(int), cen[gidx, 0].astype(int)]
    members = {}
    for comp, gi in zip(gidx.tolist(), owner.tolist()):
        if gi:
            members.setdefault(gi, []).append(comp)

    groups = []
    for gi, mem in sorted(members.items()):
        gx, gy, gw, gh, ga = gst[gi]
        if gw < 8 or gh < 7 or gw > 400:
            continue
        mem.sort(key=lambda i: cen[i][0])              # left to right
        groups.append(dict(id=len(groups) + 1,
                           x=int(gx), y=int(gy), w=int(gw), h=int(gh),
                           n_digits=len(mem),
                           cx=float(gcen[gi][0]), cy=float(gcen[gi][1])))
    print(f"number groups: {len(groups)}")

    if not save:
        return groups
    os.makedirs(os.path.join(OUTDIR_, "sheets"), exist_ok=True)

    # contact sheets: upscale each number so it is actually readable
    PAD, UP, COLS, ROWS = 4, 5, 6, 10
    per = COLS * ROWS
    cell_w, cell_h = 330, 110
    for s0 in range(0, len(groups), per):
        chunk = groups[s0:s0 + per]
        sheet = np.full((ROWS * cell_h, COLS * cell_w, 3), 255, np.uint8)
        for k, gp in enumerate(chunk):
            cx0, cy0 = max(gp["x"] - PAD, 0), max(gp["y"] - PAD, 0)
            cx1, cy1 = min(gp["x"] + gp["w"] + PAD, sub.shape[1]), \
                       min(gp["y"] + gp["h"] + PAD, sub.shape[0])
            crop = sub[cy0:cy1, cx0:cx1]
            if crop.size == 0:
                continue
            sc = min((cell_w - 90) / crop.shape[1], (cell_h - 20) / crop.shape[0], UP)
            crop = cv2.resize(crop, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
            r, c = divmod(k, COLS)
            oy, ox = r * cell_h + 10, c * cell_w + 80
            h2, w2 = crop.shape[:2]
            sheet[oy:oy + h2, ox:ox + w2] = crop
            cv2.putText(sheet, f"#{gp['id']}", (c * cell_w + 6, r * cell_h + 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 0, 200), 2)
            cv2.rectangle(sheet, (c * cell_w + 2, r * cell_h + 2),
                          ((c + 1) * cell_w - 4, (r + 1) * cell_h - 4), (210, 210, 210), 1)
        p = os.path.join(OUTDIR_, "sheets", f"sheet_{s0//per + 1:02d}.png")
        cv2.imwrite(p, sheet)
    print(f"wrote {(len(groups)+per-1)//per} contact sheets to {OUTDIR_}\\sheets")

    man = os.path.join(OUTDIR_, "number_groups.json")
    with open(man, "w", encoding="utf-8") as fh:
        json.dump(dict(image=img, box=BOX_, per_sheet=per, groups=groups), fh, indent=1)
    print("wrote", man)
    return groups


if __name__ == "__main__":
    import argparse
    sys.stdout.reconfigure(encoding="utf-8")     # Bengali dies on cp1252
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="detect", choices=["detect", "check"])
    ap.add_argument("--image", default=IMG)
    ap.add_argument("--box", type=int, nargs=4, default=list(BOX))
    ap.add_argument("--exclude", type=int, nargs=4, action="append", default=None)
    ap.add_argument("--out-dir", default=OUTDIR)
    a = ap.parse_args()
    if a.cmd == "check":
        print(bengali_to_arabic("৬২২"), bengali_to_arabic("৫০৪"),
              bengali_to_arabic("৯৮৭"))
    else:
        detect(a.image, tuple(a.box),
               [tuple(e) for e in a.exclude] if a.exclude is not None else EXCL,
               a.out_dir)
