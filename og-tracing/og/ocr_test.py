"""
Score Tesseract Bengali against dag numbers read by eye from the contact sheets.

Ground truth here is MY visual reading, not an authority. Where Tesseract and I
disagree the crop has to be adjudicated by a human - that is the honest framing,
and it is why the skill flags uncertain reads instead of emitting them.
"""
import cv2, numpy as np, json, subprocess, os, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")   # Bengali will not survive cp1252

TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TDIR = r"C:\Users\MIS Lakshman\_sandbox\tesseract\tessdata"
IMG = r"D:\Download\3-BINNAGURIRI-7.jpg"
MAN = r"C:\Users\MIS Lakshman\mouza-cad\numbers\number_groups.json"
BOX = (2700, 300, 10750, 6900)
BN = {"০": "0", "১": "1", "২": "2", "৩": "3", "৪": "4",
      "৫": "5", "৬": "6", "৭": "7", "৮": "8", "৯": "9"}
WHITE = "".join(BN.keys())

# read by eye from sheets/sheet_15.png
TRUTH = {873: "404", 891: "425", 899: "420", 882: "670", 878: "689",
         885: "173", 886: "971", 890: "414", 841: "207", 873: "404"}


def to_arabic(s):
    return "".join(BN.get(c, "") for c in s)


def run_tess(img, psm, whitelist=False):
    """whitelist MUST default off. tessedit_char_whitelist is broken for
    non-Latin scripts in the LSTM engine - with a Bengali digit whitelist
    Tesseract returns EMPTY for every input, including a perfectly rendered
    control. That reads as "OCR cannot do this" when it is a config bug."""
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "c.png")
        cv2.imwrite(p, img)
        cmd = [TESS, p, "stdout", "--tessdata-dir", TDIR, "-l", "ben",
               "--psm", str(psm)]
        if whitelist:
            cmd += ["-c", f"tessedit_char_whitelist={WHITE}"]
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        r = subprocess.run(cmd, capture_output=True, encoding="utf-8",
                           errors="replace", env=env)
        return (r.stdout or "").strip()


def variants(sub, g):
    """Different preprocessing, because Tesseract is very sensitive to it."""
    x, y, w, h = g["x"], g["y"], g["w"], g["h"]
    P = 6
    crop = sub[max(y - P, 0):y + h + P, max(x - P, 0):x + w + P]
    if crop.size == 0:
        return {}
    out = {}
    up = max(3, int(46 / max(h, 1)))                 # aim ~46 px glyph height

    big = cv2.resize(crop, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    out["colour"] = big

    gray = cv2.cvtColor(big, cv2.COLOR_BGR2GRAY)
    out["otsu"] = cv2.threshold(gray, 0, 255,
                                cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

    # brown-ink isolation, rendered as clean black on white
    d = crop[:, :, 0].astype(np.int16) - crop[:, :, 2].astype(np.int16)
    gg = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    ad = cv2.adaptiveThreshold(gg, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY_INV, 31, 5)
    ink = ((ad > 0) & (d > -56) & (d < -12)).astype(np.uint8) * 255
    ink = cv2.resize(ink, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    ink = cv2.threshold(ink, 110, 255, cv2.THRESH_BINARY)[1]
    clean = 255 - ink
    out["mask"] = clean
    out["mask_thick"] = 255 - cv2.morphologyEx(
        ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    for k in list(out):
        out[k] = cv2.copyMakeBorder(out[k], 24, 24, 24, 24,
                                    cv2.BORDER_CONSTANT, value=255)
    return out


def main():
    man = json.load(open(MAN, encoding="utf-8"))
    groups = {g["id"]: g for g in man["groups"]}
    bgr = cv2.imread(IMG)
    sub = bgr[BOX[1]:BOX[3], BOX[0]:BOX[2]]

    ids = sorted(TRUTH)
    print(f"testing {len(ids)} numbers with known readings\n")
    results = {}
    for vname in ("colour", "otsu", "mask", "mask_thick"):
        for psm in (13, 7, 8, 6):
            hits, total, rows = 0, 0, []
            for gid in ids:
                g = groups.get(gid)
                if not g:
                    continue
                v = variants(sub, g)
                if vname not in v:
                    continue
                raw = run_tess(v[vname], psm)
                got = to_arabic(raw)
                exp = TRUTH[gid]
                total += 1
                if got == exp:
                    hits += 1
                rows.append((gid, exp, got or "-", raw.replace("\n", " ")[:14]))
            results[(vname, psm)] = (hits, total, rows)
            print(f"{vname:11s} psm{psm:<3d}  {hits}/{total}")

    best = max(results, key=lambda k: results[k][0])
    hits, total, rows = results[best]
    print(f"\nBEST: {best[0]} psm{best[1]}  ->  {hits}/{total}")
    print(f"{'id':>6} {'mine':>6} {'tess':>8}   raw")
    for gid, exp, got, raw in rows:
        flag = "ok " if got == exp else "MISS"
        print(f"{gid:>6} {exp:>6} {got:>8}  {flag}  {raw}")


if __name__ == "__main__":
    main()
