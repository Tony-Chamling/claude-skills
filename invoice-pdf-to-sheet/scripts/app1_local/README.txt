==================================================================
  XTRACT  -  Vendor Invoice Extractor  (VK Shah Group)
==================================================================

WHAT IT DOES
  Reads vendor invoices and writes one row per invoice into
  Vendor_Invoices.xlsx  with:

    Date | Invoice No. | Vendor Name | Billed To | Vendor GSTIN |
    Vendor PAN | Bank Name | A/c No. | IFSC | Total Invoice Amount |
    Source File | Review

  Drop ANY bill into the single  inbox  folder - the tool detects the
  type automatically:
    * Digital PDF (e-invoice)     - exact text, all pages, no OCR.
    * Scanned PDF (no text layer) - OCR'd; EACH PAGE is read as one bill,
                                    so several bills scanned into one PDF
                                    become separate rows.
    * Photo of a bill (.jpg/.png) - cleaned up (auto-rotate, contrast,
                                    deskew, denoise, upscale) + OCR.

  - Handles bundled e-invoices (many invoices in one PDF - each becomes
    its own row).
  - Skips invoices already imported (matches on Invoice No. + GSTIN).


HOW TO USE  (one folder, one click)
  1. Put your bills - PDFs OR photos (.jpg/.png) - into the  inbox  folder.
  2. Double-click  run.bat
  3. Open  Vendor_Invoices.xlsx  to see the data.

  (Originals move into  processed  after reading. Nothing is imported
   twice. The xlsx keeps growing each run. Close the xlsx in Excel
   before running.)


OPTIONAL - SHARPER READING OF HANDWRITTEN / MESSY BILLS
  Printed bills are read fully offline and for free. Handwritten or
  oddly-laid-out bills can leave some fields blank. To have Claude
  read those tougher bills (it looks at the actual image):
    1. Open  config.txt
    2. Paste your Anthropic API key after  ANTHROPIC_API_KEY=
       (get one at https://console.anthropic.com )
    3. Save. From now on, run.bat uses Claude only on bills the
       offline reader could not fully handle (a few paise each).
  Leave config.txt as-is to stay 100% offline.


GETTING IT INTO GOOGLE SHEETS  (optional)
  Open your Google Sheet > File > Import > Upload >
  pick Vendor_Invoices.xlsx > "Insert new sheet(s)" or "Replace".


IMPORTANT - BEFORE YOU PAY
  The data comes straight from each invoice's text, so it is very
  accurate. Still, for payments always glance at the Bank Name,
  A/c No. and IFSC once before releasing money - one wrong digit
  sends funds to the wrong account. The 'Total Invoice Amount' is
  the largest amount found on the invoice (the grand total); verify
  it against the invoice if anything looks off.

  The 'Review' column auto-flags rows worth a second look before paying:
  "CHECK: no vendor / no total / bank info incomplete". An empty Review
  cell means the row looks complete. (A bill that simply has no bank
  details at all is NOT flagged - only PARTIAL bank info is, since a
  half-read account/IFSC is the kind of thing that misroutes money.)


REQUIREMENTS  (already installed on THIS PC)
  Python with: pdfplumber, openpyxl, pypdfium2 (PDFs);
  rapidocr-onnxruntime, reportlab, numpy (offline photo OCR);
  anthropic (only used if you add a key for the AI reader).


  The libraries live in the 'libs' folder inside VendorInvoices, so the
  tool is self-contained and does not depend on system Python settings.

RUNNING IT ON ANOTHER PC
  A standalone .exe does NOT work here - company "Application Control"
  (Smart App Control / WDAC) blocks self-built programs. Use Python:
    1. Install Python from https://python.org  (TICK "Add Python to
       PATH" on the first install screen).
    2. Copy this whole VendorInvoices folder to the PC.
    3. Double-click  setup.bat  ONCE (installs libraries into 'libs';
       needs internet, ~1 minute).
    4. From then on, just double-click  run.bat.


HOW EACH FILE IS READ (auto-detected, one inbox)
  * PDF with a text layer (digital e-invoice) -> read exactly, free.
  * PDF with NO text layer (a scan)           -> OCR every page; each
    page is read as one bill (so several bills in one scanned PDF
    become separate rows).
  * Image file (.jpg/.png/...)                -> auto-rotated + cleaned
    (contrast, sharpen, deskew, denoise, upscale) + offline OCR.
  OCR is very good on clear PRINTED bills. Handwriting is hard for
  offline OCR - best avoided (those fields may be left blank).
==================================================================
