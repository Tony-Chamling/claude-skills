---
name: invoice-pdf-to-sheet
description: >-
  Extract vendor / purchase-invoice fields (date, invoice no, vendor name,
  billed-to, GSTIN, PAN, bank name / A-c no / IFSC, grand total) from PDFs,
  scans, or phone photos into an Excel sheet — fully offline (pdfplumber for
  digital PDFs, RapidOCR for images/scans). Tuned for Indian Tally e-invoices
  and hand/letter-style vendor bills. Use whenever the user wants to read bills
  or invoices into a spreadsheet for payments ("payments to be done"), or to
  set up / run / extend the local "Xtract" extractor.
---

# Xtract — Vendor Invoice → Excel

A self-contained, **offline** tool that turns vendor purchase invoices (digital
PDFs, scanned PDFs, or phone photos) into one row per invoice in an `.xlsx`.
Built for VK Shah Group's accounts/payments workflow. The working copy lives at
`C:\Users\MIS Lakshman\VendorInvoices\`; the canonical source ships here in
`scripts/app1_local/`.

## Not this skill

Both this skill and `xtract` are called "Xtract". This one is the **local,
offline Python** tool: bills already on disk → `.xlsx`.

| The job | Use instead |
|---|---|
| Files arrive via a **Google Form**, rows land in a **Google Sheet** | `xtract` |
| Building a new ingestion pipeline rather than reading bills you already have | `xtract` |
| Comparing vendor *quotations* to pick a supplier | `vendor-quotation-analyzer` |

## When to use
- The user gives you vendor bills / invoices (PDF or image) and wants the key
  fields pulled into a sheet for payment.
- The user asks to install, restore, run, or extend the Xtract extractor.

## What it captures (one row per invoice)
`Date · Invoice No. · Vendor Name · Billed To · Vendor GSTIN · Vendor PAN ·
Bank Name · A/c No. · IFSC · Total Invoice Amount · Source File · Review`

## How it works (auto-detected, ONE inbox)
Drop any mix of files into `inbox\`; `extract_invoices.py` routes each one:
- **Digital PDF** (has a text layer) → `pdfplumber` reads it exactly, all pages,
  no OCR. Bundled e-invoices split into one row per `Ack No.`
- **Scanned PDF** (no text layer) → render + RapidOCR each page; **each page = one bill**.
- **Photo** (`.jpg/.png/...`) → clean up (auto-rotate, contrast, deskew, denoise,
  upscale) + RapidOCR.

Smart bits: known-vendor pinning by GSTIN (`known_vendors.txt`), known-buyer
normalization for your own group entities (`known_buyers.txt`), letterhead OCR
to recover a vendor name printed as a logo, Indian-lakh total parsing, and a
`Review` column that flags incomplete/partial rows with `⚠ CHECK: ...`.

**The total is read by COLUMN, not by label.** `total_from_items()` finds the
right-most Amount column and takes the largest money value in it, and `main()`
lets that OVERRIDE the text-based `parse_total()`. This is load-bearing: on a
Tally bill whose grand total sits on the `Round off (+/-)` row, the text parser
returns a line-item value instead. Keep the geometry path winning.

**The AI fallback fills BLANKS ONLY.** `merge_ai_fields()` never lets the model
overwrite a value the deterministic path produced — it records the disagreement
in `Review` instead — and flags any AI value that appears nowhere in the bill's
OCR text. Before this existed the model was asked to read the whole bill because
one field was blank, and its misread total silently replaced a correct one with
no flag. Do not "simplify" this back into a plain overwrite.

## Before you change anything
Run `scripts\bench_fields.py` — it scores extracted FIELDS against the rows
already verified in `Vendor_Invoices.xlsx`. Baseline: **35 correct / 5 wrong,
totals 5/5**. Never judge a change on raw OCR text: a PP-OCRv6 swap read 14–35%
MORE characters and scored WORSE on fields (31/40), because more text means more
chances to fill a slot with a wrong value. Counting *filled* fields rates the
worse engine higher — only field-vs-truth counts.

## Running it (each time)
1. Put bills into the `inbox\` folder (or use the "Drop bills here" desktop icon).
2. Double-click `run.bat` (or the "Xtract - Vendor Invoices" desktop icon).
3. Open `Vendor_Invoices.xlsx`. New rows are appended; duplicates (same Invoice
   No. + GSTIN) are skipped; a backup is saved to `backups\` first; originals
   move to `processed\` only after a successful save.

If you (Claude) are asked to process bills in a session, you can run it directly:
```
cd <app folder>
py extract_invoices.py        # uses the vendored libs\ via sys.path
```
…or call the parsers (`get_pdf_texts`, `split_into_invoices`, `parse_invoice`,
`ocr_image`) on a specific file to show the user the extracted fields.

## Installing on a PC (first time)
1. Install Python from python.org (tick "Add Python to PATH"). Python 3.14 is fine.
2. Copy `scripts/app1_local/` to a working folder (e.g. `C:\Users\<user>\VendorInvoices`).
3. Double-click `setup.bat` once — it vendors all dependencies into `libs\`
   (`pdfplumber openpyxl pypdfium2 rapidocr-onnxruntime reportlab numpy anthropic`).
   Needs internet, ~1–2 min.
4. (Optional) Run `make_shortcuts.ps1` to put the two icons on the Desktop.
5. From then on, just use `run.bat`.

## Optional AI reader (off by default = fully offline)
For messy/handwritten bills, paste an Anthropic API key into `config.txt`
(`ANTHROPIC_API_KEY=`). Then `ai_extract.py` asks Claude vision to read the page
image only when regex leaves key fields blank on a single-bill PDF. No key ⇒
dormant. For low volume, just hand the photo to Claude directly instead.

## Hard constraints — read before changing anything
See `references/design-and-constraints.md`. The non-negotiables:
- **Ship Python source, NOT a `.exe`** — this PC's Application Control (WDAC /
  Smart App Control) blocks self-built exes.
- **Launch via the `py` launcher** and **vendor deps into `libs\`** — plain
  `python` can hit the Microsoft Store stub and per-user site-packages aren't
  seen from Explorer.
- Fallbacks are **additive** — they fire only when the Tally/e-invoice pattern
  misses, so digital e-invoices keep parsing identically. Verify against the
  real bills after any parser change.
- **Antivirus note:** this machine runs Quick Heal; copying many scripts into a
  folder at once can trip it. Copy/verify files individually, and if a file
  vanishes after copy, whitelist the folder.

## Troubleshooting
- **"Nothing extracted" / closes instantly** → Python not via `py`, or `libs\`
  missing. Re-run `setup.bat`.
- **Can't save** → `Vendor_Invoices.xlsx` is open in Excel. Close it and re-run.
- **Photo fields blank** → handwriting (left blank on purpose) or a poor photo;
  consider the AI reader, or re-shoot flat and well-lit.
- **Wrong total** → check it's a labelled total line; `parse_total` prefers
  total-labelled lines and is Indian-lakh aware.

## App #2 — Google Form → shared Sheet (in progress)
`scripts/app2_gform/` is a variant for Google-Workspace colleagues: Form upload
→ Drive-synced folder → engine POSTs rows to an Apps Script web app bound to a
shared Sheet (no GCP/OAuth). **Pending the user's Google-side setup** — see that
folder's `SETUP.txt`. Not yet verified end-to-end.
