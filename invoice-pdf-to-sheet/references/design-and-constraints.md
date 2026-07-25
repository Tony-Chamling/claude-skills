# Xtract — design decisions & hard constraints

These are the non-obvious facts that shaped this pipeline. Honor them; each
was learned by hitting the wall.

## The environment (VK Shah Group, Windows)

- **Application Control is enabled** (Smart App Control / WDAC). Self-built
  PyInstaller `.exe` files are **blocked** ("An Application Control policy has
  blocked this file"). → Ship the **Python source**, not an exe.
- The plain `python` command can hit the **Microsoft Store stub** (does nothing,
  "nothing extracted"). → Always launch via the **`py` launcher**
  (`C:\Windows\py.exe`); the `.bat` files do this. Python is `C:\Python314\python.exe` (3.14).
- Packages installed to per-user site-packages were **not** visible when the
  user double-clicked from Explorer. → **Vendor every dependency** into a local
  `libs\` folder (`pip install --target libs ...`) and `sys.path.insert(0, BASE/libs)`
  at the top of each script. This makes the tool work regardless of how Python
  is launched. `setup.bat` builds `libs\`.
- Console output is hardened to UTF-8 (`sys.stdout.reconfigure(... errors="replace")`)
  so a non-ASCII char (e.g. the ⚠ review marker) can never crash a cp1252 console.

## Why extraction is local Python (not cloud OCR)

- These vendors send **multi-page e-invoices**; Google Drive/cloud OCR
  **drops page 2** (where bank/PAN/IFSC live). OCR.space free tier did the same.
- Digital e-invoices have a real **text layer**, so `pdfplumber` reads them
  exactly, all pages, no OCR. That's the primary path and it's the most accurate.

## ONE inbox, auto-detected by type (the current design)

There is a single `inbox\` folder. `extract_invoices.py` routes each file itself
(this replaced the earlier `photo_inbox\` + `photo_to_pdf.py` + `convert.bat`
searchable-PDF design, which has been **retired**):

- **Image** (`.jpg/.png/...`) → `ocr_image()` = `preprocess_photo()` + RapidOCR → one bill.
- **PDF with a text layer** (digital e-invoice) → `pdfplumber` reads it exactly;
  bundled invoices are split on each new `Ack No.`.
- **PDF with NO text layer** (a scan) → `ocr_pdf_pages()` renders each page
  (pypdfium2, scale 4.0) and OCRs it; **each page = one bill**, so several
  different bills scanned into one PDF become separate rows.

`preprocess_photo()`: EXIF auto-rotate, grayscale, autocontrast, upscale small
images to ~2200px (≈300 DPI target), sharpen; plus a mild cv2 deskew (≤15°) and
denoise when OpenCV is present (it ships with rapidocr). `_ocr_pil()` clusters
the OCR fragments into **lines by y-band** and joins same-row fragments with
spaces — critical so a label and its value (e.g. `Total Amount  1,31,422`) stay
on one line for the parsers. RapidOCR = PaddleOCR PP-OCR models via
`rapidocr-onnxruntime` (offline, py3.14, no exe, no cloud). Deep OCR is fed
grayscale, NOT hard-binarized (binarization hurts PP-OCR).

## Parser: tuned for Tally, with additive fallbacks

Tuned for Tally/e-invoice layout (seller GSTIN = first GSTIN match; PAN from
"Company's PAN"; bundled PDFs split on each new `Ack No.`). Hand-written /
letter-style vendor bills differ, so **additive** fallbacks were added — they
only fire when the e-invoice pattern finds nothing, so e-invoices parse
**identically**:

- **dates**: also accept `11/06/2026`, `12.06.26`, and OCR's doubled-separator
  `12..06.26` (separators collapsed) in addition to `11-Jun-2026`.
- **PAN**: derive from the GSTIN (characters 3–12) when no PAN label is printed.
- **total** (`parse_total`): Indian-lakh aware (`3,26,022.88` not `26,022.88`);
  prefers the amount on a line labelled total / grand total / total bill amount /
  amount payable / after tax / net payable; else the largest money value.
- **billed-to** (`parse_billed_to`): reads `Buyer (Bill to)`, `Buyer's Name:`,
  and `To <name>` (with or without a comma). Then **known-buyer normalization**:
  these are PURCHASE bills, so the buyer is almost always one of the user's OWN
  group entities — `known_buyers()` (default `VKA Developers` + optional
  `known_buyers.txt`) fuzzy-matches (stdlib `difflib`, space/punctuation-
  insensitive) and normalizes mangled OCR spellings (`VKADEDELOPERS`,
  `VKA DEVLOPERS`) to the canonical name. It does NOT clobber genuinely
  different buyers.
- **vendor name** (`ocr_letterhead_vendor`): when a digital PDF's text layer has
  no vendor name because the name is a **logo/graphic**, render the top ~28% band
  of page 1, OCR it, and take the **tallest** text (skips taglines/phones/labels).
  Only fires for single-bill PDFs with a blank vendor.
- **known vendors** (`known_vendors.txt`, `GSTIN = Name`): a reliably-read GSTIN
  pins the correct vendor name even when OCR mangles the printed name.

## "Review" safety column

`review_note(rec)` writes a short `⚠ CHECK: ...` flag for rows worth a human
glance before paying: **no vendor**, **no total**, or **bank info incomplete**
(some but not all of Bank Name / A-c / IFSC — a half-read account misroutes
money). A bill that simply carries **no** bank details at all is **not** flagged
(avoids false alarms on works bills). Empty Review cell = looks complete.

## Optional AI fallback for messy/handwritten bills

`ai_extract.py`: when the regex parser leaves Date/Total/Vendor/Billed-To blank
on a single-bill PDF, render the page **back to an image** (pypdfium2) and ask
**Claude vision** to read the picture, overriding what it returns — the only
reliable way to read **handwriting**. Gated on `ANTHROPIC_API_KEY` in
`config.txt` (or env) — **no key ⇒ dormant, fully offline.** Default model
`claude-haiku-4-5-20251001` (cheap); `claude-sonnet-4-6` for tougher handwriting.
The key is the Anthropic API console (pay-as-you-go), NOT a Claude subscription.
For low volume, the user can instead just hand a photo to Claude directly.
NOTE: the AI fallback is gated to `ext==".pdf"`, so a set key does NOT apply to
image files unless `ai_extract` is extended to accept image paths.

## Output columns

`Date, Invoice No., Vendor Name, Billed To, Vendor GSTIN, Vendor PAN, Bank Name,
A/c No., IFSC, Total Invoice Amount, Source File, Review`. The sheet's header
self-heals on load (`load_or_create_workbook` re-applies HEADERS), so older
11-column sheets gain the `Review` column automatically without misaligning
existing rows. Dedup in App #1 = (Invoice No. + GSTIN). Every run snapshots the
xlsx into `backups\` (keeps 15) before saving, and only moves originals into
`processed\` **after** a successful save.

## Desktop icons (Windows)

`Xtract.ico` (blue invoice + green check) and `Inbox.ico` (green drop-arrow) ship
with the app. `make_shortcuts.ps1` creates two desktop shortcuts via
`WScript.Shell`: **"Xtract - Vendor Invoices"** → `run.bat`, and **"Drop bills
here (Inbox)"** → the `inbox` folder. Re-run it on any PC the folder is copied to.

## App #2 PC→Sheet bridge (no Google Cloud) — in progress

A separate variant (`scripts/app2_gform`) for Google-Workspace colleagues: a
Google Form upload → Drive-synced folder → the engine POSTs rows to a small
**Apps Script web app** bound to the shared Sheet (`webapp_Code.gs`, `doPost`,
secured by a shared `TOKEN` matched in `config.txt`). Avoids any GCP project /
OAuth / service-account keys. The engine **never moves or deletes** the
Drive-synced files (that would delete them from colleagues' Drive); it tracks
already-sent files by **SHA1 content hash** in `processed.json`; POST uses stdlib
`urllib`. **Status: pending the user's Google-side setup (see app2's SETUP.txt);
the live web-app POST is not yet verified.**

## Before paying from this data

Always eyeball **Bank Name / A/c No. / IFSC** against the bill before releasing
funds — one wrong digit misroutes money. Heed the `Review` column. Handwritten
fields (esp. invoice number and total) deserve a second look; OCR/AI can misread
handwriting (those are intentionally left blank rather than guessed).
