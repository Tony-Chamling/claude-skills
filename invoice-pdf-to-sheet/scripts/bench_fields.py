"""Score the extractor against the VERIFIED rows already in Vendor_Invoices.xlsx.

Why this exists: raw-OCR-text comparisons lie. A change can read MORE text and
still fill fields with WRONG values - a swap to PP-OCRv6 scored better on
characters and worse on fields (see the 2026-08-13 evaluation). The only honest
score is field-vs-truth, and the truth is the sheet Tony already checked.

Read-only. Never writes the xlsx, never moves anything out of inbox/.

    python bench_fields.py                 # score the current code
    python bench_fields.py --detail        # list every mismatch

Baseline 2026-08-13: 38 correct / 2 wrong on 5 photo invoices, totals 5/5.
Anything below that is a regression - find out why before shipping.

The 2 remaining are both understood, not open bugs:
  - Invoice No. '18' (K.B.N.) - the digit does not survive OCR at all (0 tokens
    containing '18' in 35 lines). Unrecoverable offline; the AI fallback covers
    it. Do not add a parser rule for this.
  - Billed To 'VKA DEDELOPERS' - known_buyers() canonicalises it to
    'VKA Developers'. The code is right and the sheet row is stale.
"""
import argparse
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
while BASE != BASE.parent and not (BASE / "Vendor_Invoices.xlsx").exists():
    BASE = BASE.parent
if not (BASE / "Vendor_Invoices.xlsx").exists():
    BASE = Path(r"C:\Users\MIS Lakshman\VendorInvoices")

sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "libs"))

import extract_invoices as X  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

KEYS = ["Date", "Invoice No.", "Vendor Name", "Billed To", "Vendor GSTIN",
        "Vendor PAN", "Bank Name", "A/c No.", "IFSC", "Total Invoice Amount"]


def norm(v):
    """Compare on alphanumerics only - spacing and punctuation drift is noise."""
    return re.sub(r"[^A-Za-z0-9]", "", str(v or "")).upper()


def ground_truth():
    """Verified rows for PHOTO invoices only (PDFs use the text layer, not OCR)."""
    ws = load_workbook(BASE / "Vendor_Invoices.xlsx").active
    hdr = [c.value for c in ws[1]]
    si = hdr.index("Source File")
    truth = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        src = str(row[si] or "").split(" (#")[0].strip()
        if src.lower().endswith((".jpg", ".jpeg", ".png")):
            truth[src] = {hdr[i]: row[i] for i in range(len(hdr))}
    return truth


def extract(path, src):
    """Mirror main()'s photo path EXACTLY - including the column total winning
    over the text total. Emulating this backwards silently depresses every
    score and sends you chasing the wrong bug."""
    text, ocr_items = X.ocr_image_and_items(str(path))
    rec = X.parse_invoice(text, src)
    if ocr_items:
        lt = X.total_from_items(ocr_items)
        if lt:
            rec["Total Invoice Amount"] = lt
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--detail", action="store_true", help="list every mismatch")
    args = ap.parse_args()

    truth = ground_truth()
    hits = miss = tot_ok = seen = 0
    rows = []

    for src, want in truth.items():
        path = BASE / "processed" / src
        if not path.exists():
            continue
        seen += 1
        try:
            rec = extract(path, src)
        except Exception as e:
            rows.append(f"  {src[:30]:32} ERROR {type(e).__name__}: {e}")
            miss += len(KEYS)
            continue
        if norm(rec.get("Total Invoice Amount")) == norm(want.get("Total Invoice Amount")):
            tot_ok += 1
        for k in KEYS:
            w = norm(want.get(k))
            if not w:
                continue
            if w == norm(rec.get(k)):
                hits += 1
            else:
                miss += 1
                rows.append(f"  {src[:26]:28} {k:22} "
                            f"want={str(want.get(k))[:20]!r} got={str(rec.get(k))[:20]!r}")

    print(f"\nfiles scored: {seen}")
    print(f"fields correct: {hits}   wrong: {miss}   totals: {tot_ok}/{seen}")
    print("baseline 2026-08-13: correct=38 wrong=2 totals=5/5")
    if args.detail and rows:
        print("\nmismatches:")
        for r in rows:
            print(r)
    elif rows:
        print(f"\n({len(rows)} mismatches - re-run with --detail)")


if __name__ == "__main__":
    main()
