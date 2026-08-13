#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Xtract (local) - Vendor Invoice extractor for VK Shah Group.

Drop ANY bill into the single 'inbox' folder - a digital PDF, a scanned
PDF, or a phone photo (.jpg/.png). The tool auto-detects each file:
  * PDF with a text layer  -> read its text exactly (free; bundled
                              e-invoices split into one row per invoice).
  * PDF with no text layer -> OCR every page (each page = one bill).
  * image file             -> clean it up + OCR (one bill).
It parses the fields, writes one row per bill into Vendor_Invoices.xlsx,
and moves the original into 'processed'. Run by double-clicking run.bat.
"""

import os
import re
import sys
import shutil
from datetime import datetime

if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)        # running as bundled .exe
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

# Load bundled libraries from the local "libs" folder first, so the tool
# works no matter how Python is launched (avoids per-user site-packages
# and Microsoft Store stub issues).
_LIBS = os.path.join(BASE, "libs")
if os.path.isdir(_LIBS):
    sys.path.insert(0, _LIBS)

try:
    import pdfplumber
    from openpyxl import load_workbook, Workbook
    from openpyxl.styles import Font, Alignment
except ModuleNotFoundError as _e:
    print("Required library missing:", _e.name)
    print("Run setup.bat once (it installs the libraries into the 'libs' folder).")
    if not getattr(sys, "frozen", False):
        input("\nPress Enter to close...")
    sys.exit(1)

# Optional AI fallback (messy/handwritten bills). Stays dormant unless an
# API key is configured in config.txt / env - then it only runs on bills the
# regex parser cannot fully read. Import never breaks the offline path.
try:
    import ai_extract
except Exception:
    ai_extract = None

INBOX     = os.path.join(BASE, "inbox")
PROCESSED = os.path.join(BASE, "processed")
OUT_XLSX  = os.path.join(BASE, "Vendor_Invoices.xlsx")

HEADERS = [
    "Date", "Invoice No.", "Vendor Name", "Billed To", "Vendor GSTIN", "Vendor PAN",
    "Bank Name", "A/c No.", "IFSC", "Total Invoice Amount", "Source File", "Review",
]


# ----------------------------------------------------------------------------
# Text extraction
# ----------------------------------------------------------------------------
def extract_pages(path):
    """Return a list of page texts (text layer, no OCR)."""
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return pages


def has_text_layer(pages, min_chars=30):
    """True if the PDF has a real text layer - a digital invoice, or a
    searchable PDF already made from an image by photo_to_pdf. Used to decide
    text-vs-OCR routing."""
    return sum(len(p.strip()) for p in pages) >= min_chars


IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")

_OCR_ENGINE = None


def _get_ocr_engine():
    """Lazy-load the offline OCR engine (PaddleOCR PP-OCR models via
    RapidOCR). Loaded only when an image / scanned PDF needs it."""
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _ocr_pil(pil_img):
    """OCR a PIL image -> text. Fragments on the same visual row are joined
    into ONE line (with spaces), left-to-right, so a label and its value
    (e.g. 'Total Amount After Tax  1,31,422') stay together for the parsers.
    Rows are ordered top-to-bottom."""
    import numpy as np
    engine = _get_ocr_engine()
    res, _ = engine(np.array(pil_img.convert("RGB")))
    return _text_from_res(res)


def _text_from_res(res):
    """Join OCR fragments into top-to-bottom lines (same-row fragments merged
    left-to-right). This is the flat text the regex parsers read."""
    from collections import defaultdict
    items = []
    for row in (res or []):
        box, txt = row[0], row[1]
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        items.append((min(ys), min(xs), txt))
    if not items:
        return ""
    # cluster fragments into rows by vertical position (band ~ text height)
    heights = [max(1, max(p[1] for p in row[0]) - min(p[1] for p in row[0]))
               for row in res]
    band = max(12, int(sorted(heights)[len(heights) // 2] * 0.7))   # ~0.7x median height
    bands = defaultdict(list)
    for y, x, t in items:
        bands[round(y / band)].append((x, t))
    lines = []
    for b in sorted(bands):
        lines.append(" ".join(t for _, t in sorted(bands[b])))
    return "\n".join(lines)


def _items_from_res(res):
    """Turn raw OCR output into positioned fragments: {text, cx, x0, x1}.
    Keeps WHERE each word sits, so fields can be read by COLUMN, not just text."""
    items = []
    for row in (res or []):
        box, txt = row[0], row[1]
        xs = [p[0] for p in box]
        items.append({"text": (txt or "").strip(),
                      "x0": min(xs), "x1": max(xs), "cx": sum(xs) / 4.0})
    return items


def ocr_image_and_items(path):
    """OCR a photo ONCE and return (line_text, positioned_items). The text feeds
    the regex parsers; the items let total_from_items read the total by column."""
    import numpy as np
    pil = preprocess_photo(path)
    engine = _get_ocr_engine()
    res, _ = engine(np.array(pil.convert("RGB")))
    return _text_from_res(res), _items_from_res(res)


def preprocess_photo(img_path):
    """Clean a phone photo / scan for better OCR: honour camera rotation,
    grayscale, boost contrast, upscale small images, sharpen; plus a mild
    deskew + denoise when OpenCV is available."""
    from PIL import Image, ImageOps, ImageFilter
    im = Image.open(img_path)
    im = ImageOps.exif_transpose(im)          # fix sideways phone photos
    im = im.convert("L")                       # grayscale
    im = ImageOps.autocontrast(im)
    if im.width < 2200:                        # upscale small / low-res photos (~300 DPI target)
        f = 2200.0 / float(im.width)
        im = im.resize((int(im.width * f), int(im.height * f)))
    im = im.filter(ImageFilter.SHARPEN)
    try:
        import cv2
        import numpy as np
        a = np.array(im)
        th = cv2.threshold(a, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
        coords = np.column_stack(np.where(th > 0))
        if len(coords) > 100:
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = 90 + angle
            if abs(angle) <= 15:               # only fix mild tilt
                h, w = a.shape
                M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle, 1.0)
                a = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_CUBIC,
                                   borderMode=cv2.BORDER_REPLICATE)
        a = cv2.fastNlMeansDenoising(a, h=7)
        im = Image.fromarray(a)
    except Exception:
        pass   # OpenCV missing or a step failed - PIL cleanup already applied
    return im


def ocr_image(path):
    """OCR a photo/scan image file -> text (one bill)."""
    return _ocr_pil(preprocess_photo(path))


def ocr_pdf_pages(path, scale=4.0):
    """OCR a no-text PDF: render each page and read it. Returns one text
    string per page (each page treated as one bill)."""
    import pypdfium2 as pdfium
    from PIL import ImageOps
    _get_ocr_engine()   # surface a clear error early if OCR libs are missing
    doc = pdfium.PdfDocument(path)
    texts = []
    try:
        for i in range(len(doc)):
            page = doc[i]
            pil = page.render(scale=scale).to_pil().convert("L")
            pil = ImageOps.autocontrast(pil)
            texts.append(_ocr_pil(pil))
            page.close()
    finally:
        doc.close()
    return texts


def get_pdf_texts(path):
    """Read a PDF and return (page_texts, mode):
      * "text" - has a real text layer (digital invoice) -> read it, free
                 (bundled e-invoices split later by Ack No.).
      * "ocr"  - no text layer -> OCR every page; each page is treated as a
                 separate bill, so several different bills scanned into one
                 PDF become separate rows.
    """
    pages = extract_pages(path)
    if has_text_layer(pages):
        return pages, "text"
    try:
        return ocr_pdf_pages(path), "ocr"
    except ModuleNotFoundError as e:
        print("   (OCR engine missing - run setup.bat; %s)" % e.name)
    except Exception as e:
        print("   (OCR failed: %s)" % e)
    return pages, "text"


def split_into_invoices(pages):
    """Split a (possibly bundled) PDF into one text block per invoice.

    A new invoice begins on any page carrying a fresh Ack No. (each
    e-invoice has a unique one). Pages without a new Ack No. are treated
    as continuation pages of the current invoice (e.g. a 2-page invoice).
    """
    segments, current, current_ack = [], [], None
    ack_re = re.compile(r"Ack\s*No\.?\s*:?\s*(\d{8,})", re.I)
    for text in pages:
        m = ack_re.search(text)
        ack = m.group(1) if m else None
        if ack and ack != current_ack:
            if current:
                segments.append("\n".join(current))
            current, current_ack = [text], ack
        else:
            current.append(text)
    if current:
        segments.append("\n".join(current))
    return segments if segments else [""]


# ----------------------------------------------------------------------------
# Field parsers
# ----------------------------------------------------------------------------
DATE_RE = r"\d{1,2}-[A-Za-z]{3}-\d{2,4}"
# Separators OCR confuses with "/": square brackets, pipe, lower-L, capital-I.
# ':' is deliberately EXCLUDED - it would match the '11:30:22' timestamp on a
# Tally e-invoice and return a time as the date.
DATE_SEP = r"[/.\-\[\]|lI]"
# 11/06/2026, 12.06.26, 12..06.26 and 12...06.26 (hand-bills), 14/06[2026 (OCR slip)
DATE_SLASH_RE = r"\d{1,2}" + DATE_SEP + r"{1,3}\d{1,2}" + DATE_SEP + r"{1,3}\d{2,4}"
GSTIN_RE = r"\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]Z[0-9A-Z]"   # 15-char GSTIN
PAN_RE = r"[A-Z]{5}\d{4}[A-Z]"
IFSC_RE = r"[A-Z]{4}0[A-Z0-9]{6}"


def parse_vendor_name(text):
    m = re.search(r"([A-Z][A-Z0-9&.\-, ]{5,}?)\s+Invoice\s+No\.?\s+Dated", text)
    if m:
        return m.group(1).strip()
    # fallback: first ALL-CAPS line that is not a known label
    for line in text.split("\n")[:20]:
        t = line.strip()
        if len(t) < 8:
            continue
        if re.match(r"^(Tax\s*Invoice|e-?Invoice|IRN|Ack|GSTIN|State\s+Name|"
                    r"E-?Mail|MOB|ISE|AD\s+CODE|Original\b|Original\s*For|"
                    r"Duplicate|Triplicate|Recip|Receip)", t, re.I):
            continue
        if re.match(r"^[A-Z][A-Z0-9&.\-, ]{6,}$", t):
            return t
    return ""


def ocr_letterhead_vendor(path):
    """Some PDFs print the vendor name as a LOGO/graphic in the letterhead,
    so it is absent from the text layer. Render the top band of page 1, OCR
    it, and return the TALLEST text (usually the business name). Best-effort;
    returns '' on any problem."""
    try:
        import pypdfium2 as pdfium
        import numpy as np
        from PIL import ImageOps
        engine = _get_ocr_engine()
        d = pdfium.PdfDocument(path)
        pil = d[0].render(scale=3.0).to_pil().convert("L")
        d.close()
        pil = ImageOps.autocontrast(pil)
        page_h = pil.size[1]
        res, _ = engine(np.array(pil.convert("RGB")))
        best, best_h = "", 0
        for row in (res or []):
            box, txt = row[0], row[1]
            ys = [p[1] for p in box]
            top, h = min(ys), max(ys) - min(ys)
            s = txt.strip()
            if top > page_h * 0.28:                 # letterhead band only (top ~28%)
                continue
            if len(s) < 3 or re.search(r"\d{3,}", s):  # skip phone numbers / junk
                continue
            if re.match(r"^(ALL\s+KINDS|GST|PHONE|MOB|E-?MAIL|TAX\s+INVOICE|"
                        r"ORIGINAL|DUPLICATE|TRIPLICATE)", s, re.I):
                continue                              # skip taglines / labels
            if h > best_h:
                best_h, best = h, s
        return best
    except Exception:
        return ""


def _billed_to_layout(text):
    """Buyer/customer name from the bill's LAYOUT - the line right after
    'Buyer (Bill to)', a 'Buyer's Name:' label, or a 'To,' line."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if re.search(r"Buyer\s*\(\s*Bill\s*to\s*\)", ln, re.I):
            for j in range(i + 1, min(i + 3, len(lines))):
                cand = lines[j].strip()
                if cand:
                    return cand
            break
    # fallback (hand-bills): "Buyer's Name: X" or a bare "To," line followed
    # by the customer name on the next line.
    for ln in lines:
        m = re.search(r"Buyer'?s?\s*Name\s*:?\s*(\S.*)$", ln, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip().rstrip(",")
    for i, ln in enumerate(lines):
        # "To, X" / "To: X" / "To X ...(Date: ...)" - name follows on the line
        m = re.match(r"^\s*To\b[,:\s]+(.+)$", ln, re.I)
        if m:
            cand = re.split(r"\s{2,}|\s+Date\b", m.group(1).strip(), maxsplit=1)[0]
            cand = cand.strip().rstrip(",")
            if len(cand) >= 3 and not re.match(r"^(whom|the\s|be\b)", cand, re.I):
                return cand
        if re.match(r"^\s*To\s*[,:]?\s*$", ln, re.I):   # "To" alone -> name on next line
            for j in range(i + 1, min(i + 3, len(lines))):
                cand = lines[j].strip()
                if cand:
                    return cand.rstrip(",")
            break
    return ""


_KNOWN_BUYERS = None


def known_buyers():
    """Canonical names of the user's OWN group entities. These are PURCHASE
    bills ('payments to be done'), so 'Billed To' is almost always one of
    these - and vendors/OCR keep mangling the spelling ('DEDELOPERS',
    'DEVLOPERS'). We match loosely and normalize to the canonical spelling.
    Put one name per line in known_buyers.txt to add more group entities;
    'VKA Developers' is always included."""
    global _KNOWN_BUYERS
    if _KNOWN_BUYERS is None:
        names = ["VKA Developers"]
        path = os.path.join(BASE, "known_buyers.txt")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8-sig", errors="ignore") as fh:
                for line in fh:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        names.append(line)
        seen, _KNOWN_BUYERS = set(), []
        for n in names:
            k = re.sub(r"[^A-Z0-9]", "", n.upper())
            if k and k not in seen:
                seen.add(k)
                _KNOWN_BUYERS.append(n)
    return _KNOWN_BUYERS


def _match_known_buyer(text):
    """If any known group entity appears in `text` - space/punctuation-
    insensitive and tolerant of OCR/typo variants (DEDELOPERS, DEVLOPERS) -
    return its canonical spelling, else ''. Uses fuzzy matching so a mangled
    line like 'VKADEDELOPERS' still resolves to 'VKA Developers'."""
    import difflib

    def norm(s):
        return re.sub(r"[^A-Z0-9]", "", s.upper())

    lines = [norm(ln) for ln in text.split("\n") if ln.strip()]
    for canon in known_buyers():
        key = norm(canon)
        if len(key) < 4:
            continue
        n = len(key)
        for tok in lines:
            if len(tok) < 4:
                continue
            if key in tok or tok in key:
                return canon
            windows = [tok] if len(tok) <= n else \
                      [tok[i:i + n] for i in range(len(tok) - n + 1)]
            # Threshold measured, not guessed (2026-08-13, 5 photos + 2 PDFs):
            #   true positives  0.769 ('RSVKADEV2OPER'), 0.923, 0.923, 1.000
            #   false positives 0.462 max (SNOWDROP bills, buyer is NOT VKA)
            # 0.84 was tight enough to drop the 0.769 case. Set inside the empty
            # band, biased HIGH: a miss leaves Billed To blank and review_note()
            # flags it, but a false hit silently writes our own entity onto a
            # bill addressed to someone else.
            if any(difflib.SequenceMatcher(None, w, key).ratio() >= 0.72
                   for w in windows):
                return canon
    return ""


def parse_billed_to(text):
    """Buyer/customer name. Reads it from the bill layout first; if that
    resolves to one of the user's own group entities it is normalized to the
    canonical spelling. If the layout yields nothing (e.g. OCR dropped the
    'To,' prefix), fall back to recognizing a known group entity anywhere."""
    cand = _billed_to_layout(text)
    if cand:
        return _match_known_buyer(cand) or cand
    return _match_known_buyer(text)


def parse_invoice_no_and_date(text):
    """Invoice no + date sit just after the 'Invoice No. Dated' header."""
    inv_no, inv_date = "", ""
    marker = re.search(r"Invoice\s+No\.?\s+Dated", text)
    dates = [(m.group(0), m.start()) for m in re.finditer(DATE_RE, text)]
    if marker:
        for d, idx in dates:
            if idx > marker.end():
                inv_date = d
                segment = text[marker.end():idx]
                tokens = segment.split()
                for tok in reversed(tokens):
                    if re.search(r"\d", tok) and not re.fullmatch(r"(Dated|No\.?)", tok) \
                            and len(tok) >= 3:
                        inv_no = tok.rstrip(",;")
                        break
                break
    if not inv_date and len(dates) >= 2:
        inv_date = dates[1][0]   # skip Ack Date, take invoice date
    elif not inv_date and dates:
        inv_date = dates[0][0]
    # fallback (hand-bills): no Tally-style date found -> accept a slash/dot
    # date, preferring one that sits right after a "Date" label.
    if not inv_date:
        m = re.search(r"Date[^0-9A-Za-z]{0,8}(" + DATE_SLASH_RE + r")", text, re.I)
        if not m:
            m = re.search(r"(" + DATE_SLASH_RE + r")", text)
        if m:
            # Repair the OCR slips first (14/06[2026 -> 14/06/2026), then collapse
            # separator runs (12...06.26 -> 12.06.26). Real separators are left
            # as the bill wrote them - a dashed date stays dashed.
            inv_date = re.sub(r"[\[\]|lI]", "/", m.group(1))
            inv_date = re.sub(r"([/.\-]){2,}", r"\1", inv_date)
    # fallback (printed/scanned bills): "Invoice No 18", "Bill No: 123",
    # "Inv No. 45" - take the token (must contain a digit) after the label.
    if not inv_no:
        m = re.search(r"(?:Invoice|Bill|Inv|Vch|Voucher)\s*No\.?\s*[:\-,]?\s*"
                      r"([A-Za-z0-9][A-Za-z0-9/\-]*\d[A-Za-z0-9/\-]*)", text, re.I)
        cand = m.group(1).rstrip(",;") if m else ""
        # An "E-Way Bill No." / "Ack No." is a long pure-digit code, never an
        # invoice number - reject it so it can't be mistaken for one.
        if re.fullmatch(r"\d{11,}", cand):
            cand = ""
        inv_no = cand
    # OCR on two-column bills often splits "Invoice No." from its value, so the
    # label-based search above misses it (and may land on the E-Way number).
    # As a last resort grab an invoice-number-shaped token: letters + slash +
    # digits (e.g. NS/1253/26-27), a shape no E-Way / Ack number ever takes.
    if not inv_no:
        m = re.search(r"\b([A-Za-z]{1,5}/\d{2,}(?:/[A-Za-z0-9\-]+)*)\b", text)
        if m:
            inv_no = m.group(1).rstrip(",;")
    return inv_no, inv_date


def parse_gstin(text):
    m = re.search(GSTIN_RE, text)   # first GSTIN = seller's
    return m.group(0) if m else ""


def parse_pan(text):
    m = re.search(r"Company[’'ʼ`´]?s?\s*PAN\s*:?\s*(" + PAN_RE + ")", text)
    if m:
        return m.group(1)
    m = re.search(r"PAN[\s:]+(" + PAN_RE + ")", text)
    if m:
        return m.group(1)
    # fallback (hand-bills with no PAN label): the PAN is embedded in the
    # GSTIN as characters 3-12, e.g. 19[CHOPP0739A]2Z8.
    g = re.search(GSTIN_RE, text)
    if g:
        cand = g.group(0)[2:12]
        if re.fullmatch(PAN_RE, cand):
            return cand
    return ""


_KNOWN_BANKS = [
    "STATE BANK OF INDIA", "PUNJAB NATIONAL BANK", "BANK OF BARODA",
    "UNION BANK OF INDIA", "CENTRAL BANK OF INDIA", "INDIAN BANK",
    "INDIAN OVERSEAS BANK", "BANK OF INDIA", "CANARA BANK", "UCO BANK",
    "HDFC BANK", "ICICI BANK", "AXIS BANK", "KOTAK MAHINDRA BANK",
    "YES BANK", "INDUSIND BANK", "IDBI BANK", "IDFC FIRST BANK",
    "BANDHAN BANK", "FEDERAL BANK", "HDFC", "ICICI", "AXIS",
]


def parse_bank_name(text):
    m = re.search(r"Bank\s+Name\s*:?\s*([^\n]+)", text, re.I)
    if m:
        bank = m.group(1).strip()
        bank = re.sub(r"\s*A\/?C[-:\s]*\d+.*$", "", bank, flags=re.I)   # strip "A/C- 12345"
        bank = re.sub(r"\s+&\s+IFS.*$", "", bank, flags=re.I)
        bank = re.sub(r"\s+Branch.*$", "", bank, flags=re.I)
        bank = bank.strip()
        if bank and not re.search(r"\d{4,}", bank):
            return bank
    # fallback: a recognizable bank name anywhere - tolerant of OCR that drops
    # spaces ("BankName:STATEBANKOFINDIA"); compare with spaces removed.
    up_ns = re.sub(r"\s+", "", text.upper())
    for b in _KNOWN_BANKS:
        if b.replace(" ", "") in up_ns:
            return b
    return ""


def parse_account_no(text):
    # Handles: A/c No., A/c. No-, Account No., Acc No., Bank A/c, etc.
    m = re.search(
        r"(?:A[/\.]c|Acc(?:ount)?|Bank\s+A[/\.]c|Bank\s+Account)"
        r"[.\s]*(?:No\.?|Number|Num|#)?\s*[:\-\./]?\s*(\d{9,18})",
        text, re.I)
    if m:
        return m.group(1)
    # Fallback: long numeric string (9-18 digits) on a line with bank/account keyword
    for ln in text.split("\n"):
        if re.search(r"\b(?:A[/\.]c|Account|Acc\.?|Bank)\b", ln, re.I):
            nums = re.findall(r"\b(\d{9,18})\b", ln)
            if nums:
                return nums[0]
    return ""


def parse_ifsc(text):
    m = re.search(r"\b(" + IFSC_RE + r")\b", text)
    if m:
        return m.group(1)
    # Fallback: alphanumeric code explicitly labeled as IFSC (non-standard format)
    m = re.search(r"IFSC\s*[:\-]?\s*([A-Z][A-Z0-9]{6,14})", text, re.I)
    if m:
        cand = m.group(1).strip()
        if re.search(r"[A-Z]", cand) and re.search(r"\d", cand):
            return cand
    return ""


_UNIT_RE = re.compile(
    r"\b(bags?|kgs?|nos?|pcs|mts?|tons?|ltrs?|metres?|mtrs?|units?|rft|sqft|"
    r"quintal|qtl|rolls?|sheets?)\b", re.I)


def parse_total(text):
    """Grand total. Handles Indian lakh grouping (3,26,022.88) and integers.

    1) Prefer the largest amount on a line explicitly labelled as the
       (grand) total - 'Total Bill Amount', 'Total Amount', 'Grand Total',
       'Amount Payable / After Tax / Chargeable', 'Net Payable', 'Total'.
       Lines that show a quantity total (e.g. 'Grand Total 240.00 BAGS')
       are skipped - the unit word signals it is a count, not a rupee amount.
    2) Otherwise the largest money value anywhere in the bill."""
    def fnum(s):
        try:
            return float(s.replace(",", ""))
        except ValueError:
            return 0.0

    AMT = r"\d[\d,]*(?:\.\d{1,2})?"   # 4,195.00 / 3,26,022.88 / 101004

    labeled = []
    for ln in text.split("\n"):
        if re.search(r"(grand\s*total|total\s*bill\s*amount|total\s*amount|"
                     r"amount\s*(?:payable|after\s*tax|chargeable)|net\s*payable|"
                     r"total\b)", ln, re.I):
            if _UNIT_RE.search(ln):   # skip "Grand Total 240.00 BAGS" type lines
                continue
            labeled += [fnum(m.group(0)) for m in re.finditer(AMT, ln)]
    labeled = [v for v in labeled if v >= 1]
    if labeled:
        return f"{max(labeled):,.2f}"

    decs = [fnum(m.group(0)) for m in re.finditer(r"\d[\d,]*\.\d{2}", text)]
    decs = [v for v in decs if v > 0]
    if decs:
        return f"{max(decs):,.2f}"
    return ""


def _money_value(t):
    """Rupee value of a token, or None if it is not a money amount. Rejects
    percentages and long codes (Ack / E-Way / phone / HSN have >8 digits)."""
    t = (t or "").strip()
    t = re.sub(r"(?<=\d)[A-Za-z]$", "", t)   # drop a stray trailing letter (OCR: '131422m')
    if "%" in t:
        return None
    m = re.match(r"^\(?\s*₹?\s*([\d,]+(?:\.\d{1,2})?)\s*\)?$", t)
    if not m:
        return None
    int_digits = re.sub(r"\D", "", m.group(1).split(".")[0])
    if not int_digits or len(int_digits) > 8:
        return None
    try:
        v = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    if "." not in m.group(1) and v < 1000:   # ignore bare small ints (S.N., qty, page)
        return None
    return v


def total_from_items(items):
    """Grand total read by COLUMN POSITION (for photos / scans, where OCR knows
    where each word sits). Find the Amount column - the right-most 'Amount'
    header, else the right-most money column - and take the largest money value
    in it. Ignores quantities, tax parts, HSN codes and pincodes because they
    live in other columns. Returns '' if unsure, so the caller can fall back to
    the text-based parse_total."""
    if not items:
        return ""
    page_w = max((it["x1"] for it in items), default=1.0)
    headers = [it for it in items if re.search(r"amount", it["text"], re.I)]
    if headers:
        col_x = max(headers, key=lambda it: it["cx"])["cx"]
    else:
        moneys = [it["cx"] for it in items if _money_value(it["text"]) is not None]
        if not moneys:
            return ""
        col_x = max(moneys)
    tol = max(40.0, 0.12 * page_w)
    vals = [_money_value(it["text"]) for it in items if it["cx"] >= col_x - tol]
    vals = [v for v in vals if v is not None]
    if not vals:
        return ""
    return f"{max(vals):,.2f}"


_KNOWN_VENDORS = None


def known_vendors():
    """Map of GSTIN -> correct vendor name, read from known_vendors.txt.
    A bill's GSTIN is read reliably even when OCR/handwriting mangles the
    printed name, so a known GSTIN lets us pin the right vendor every time.
    Add a line per vendor:  19AEQPH8249N1ZJ = V B N Enterprise"""
    global _KNOWN_VENDORS
    if _KNOWN_VENDORS is None:
        _KNOWN_VENDORS = {}
        path = os.path.join(BASE, "known_vendors.txt")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8-sig", errors="ignore") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    g, name = line.split("=", 1)
                    g = g.strip().upper()
                    if g:
                        _KNOWN_VENDORS[g] = name.strip()
    return _KNOWN_VENDORS


def parse_invoice(text, source_file):
    inv_no, inv_date = parse_invoice_no_and_date(text)
    rec = {
        "Date": inv_date,
        "Invoice No.": inv_no,
        "Vendor Name": parse_vendor_name(text),
        "Billed To": parse_billed_to(text),
        "Vendor GSTIN": parse_gstin(text),
        "Vendor PAN": parse_pan(text),
        "Bank Name": parse_bank_name(text),
        "A/c No.": parse_account_no(text),
        "IFSC": parse_ifsc(text),
        "Total Invoice Amount": parse_total(text),
        "Source File": source_file,
        "Review": "",
    }
    # If we recognise this seller by GSTIN, trust that name over OCR/regex.
    kv = known_vendors()
    g = rec["Vendor GSTIN"].strip().upper()
    if g and g in kv:
        rec["Vendor Name"] = kv[g]
    return rec


def _norm_ground(s):
    """Comparable form: drop decimals and punctuation. '1,31,422.00' -> '131422',
    so an AI value can be matched against noisy OCR text."""
    s = re.sub(r"(?<=\d)\.\d{1,2}\b", "", str(s or ""))
    return re.sub(r"[^A-Za-z0-9]", "", s).upper()


def _grounded(value, ocr_text):
    """True if the AI's value actually appears in the bill's own OCR text.
    A value grounded in no OCR token anywhere is the classic hallucination
    signature. Short values are not testable, so they pass."""
    v, t = _norm_ground(value), _norm_ground(ocr_text)
    return True if len(v) < 3 else v in t


def merge_ai_fields(rec, ai, ocr_text):
    """Merge the AI reader's fields into rec SAFELY. Two rules:

    1. FILL BLANKS ONLY. The AI is asked to read the WHOLE bill because ONE
       field was missing, and it returns every field. Letting it overwrite a
       value the deterministic path already produced can silently replace a
       correct column-read total with a misread line item - on a payments
       sheet, with no flag. Demonstrated 2026-08-13 on the K.B.N. bill:
       131,422.00 was overwritten by 10,023.00 and the row looked clean.
    2. GROUND EVERY VALUE. Keep an ungrounded value - handwriting OCR is
       unreadable often enough that the model is right and the OCR wrong -
       but flag it, never accept it silently.

    Returns (filled, disputed, ungrounded): lists for the console + Review.
    """
    filled, disputed, ungrounded = [], [], []
    for h in HEADERS:
        if h in ("Source File", "Review"):
            continue
        val = str(ai.get(h, "") or "").strip()
        if not val:
            continue
        if rec[h].strip():
            if _norm_ground(val) != _norm_ground(rec[h]):
                disputed.append(f"{h} kept '{rec[h].strip()}' (AI read '{val}')")
            continue
        rec[h] = val
        filled.append(h)
        if not _grounded(val, ocr_text):
            ungrounded.append(h)
    return filled, disputed, ungrounded


def review_note(rec):
    """A short 'glance before paying' note, or '' if the row looks complete.
    Flags rows that are genuinely incomplete or internally inconsistent - NOT
    bills that simply do not carry a field. The aim is a useful, rare flag:
      * no vendor / no total      -> can't pay without knowing who & how much
      * partial bank details      -> some of Bank/A-c/IFSC present but not all,
                                     which almost always means an OCR miss and
                                     a wrong digit could misroute money."""
    def has(k):
        return bool(str(rec.get(k, "") or "").strip())

    issues = []
    if not has("Vendor Name"):
        issues.append("no vendor")
    if not has("Total Invoice Amount"):
        issues.append("no total")
    bank = [has("Bank Name"), has("A/c No."), has("IFSC")]
    if any(bank) and not all(bank):
        issues.append("bank info incomplete")
    return ("⚠ CHECK: " + ", ".join(issues)) if issues else ""


# ----------------------------------------------------------------------------
# Workbook helpers
# ----------------------------------------------------------------------------
def load_or_create_workbook():
    if os.path.exists(OUT_XLSX):
        wb = load_workbook(OUT_XLSX)
        ws = wb.active
        # Upgrade the header row to the current HEADERS (adds columns introduced
        # later, e.g. "Review", to sheets created before they existed).
        for i, h in enumerate(HEADERS, start=1):
            c = ws.cell(row=1, column=i)
            if (c.value or "") != h:
                c.value = h
                c.font = Font(bold=True)
                c.alignment = Alignment(horizontal="center")
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Extracted Data"
        ws.append(HEADERS)
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center")
        ws.freeze_panes = "A2"
    return wb, ws


def existing_keys(ws):
    """Set of (invoice_no, gstin) already in the sheet, to avoid duplicates."""
    inv_idx = HEADERS.index("Invoice No.")
    gstin_idx = HEADERS.index("Vendor GSTIN")
    keys = set()
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row:
            continue
        inv = str((row[inv_idx] if inv_idx < len(row) else "") or "").strip()
        gstin = str((row[gstin_idx] if gstin_idx < len(row) else "") or "").strip()
        if inv or gstin:
            keys.add((inv, gstin))
    return keys


def autosize(ws):
    for col in ws.columns:
        width = max((len(str(c.value)) for c in col if c.value is not None), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(width + 2, 45)


# ----------------------------------------------------------------------------
# Safety
# ----------------------------------------------------------------------------
def backup_existing():
    """Snapshot the current xlsx into backups\\ before we overwrite it, so a
    crash, bad save, or sync glitch can never wipe the accumulated history.
    Keeps the 15 most recent snapshots."""
    if not os.path.exists(OUT_XLSX) or os.path.getsize(OUT_XLSX) == 0:
        return
    bdir = os.path.join(BASE, "backups")
    os.makedirs(bdir, exist_ok=True)
    dst = os.path.join(bdir, "Vendor_Invoices_%s.xlsx" % datetime.now().strftime("%Y%m%d_%H%M%S"))
    try:
        shutil.copy2(OUT_XLSX, dst)
    except Exception:
        return
    snaps = sorted(f for f in os.listdir(bdir)
                   if f.startswith("Vendor_Invoices_") and f.endswith(".xlsx"))
    for old in snaps[:-15]:
        try:
            os.remove(os.path.join(bdir, old))
        except OSError:
            pass


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    # Make console output robust to non-ASCII (e.g. the ⚠ review marker) so a
    # Windows cp1252 console can never crash the run on a stray character.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    os.makedirs(INBOX, exist_ok=True)
    os.makedirs(PROCESSED, exist_ok=True)

    files = [f for f in os.listdir(INBOX)
             if f.lower().endswith((".pdf",) + IMAGE_EXTS)
             and os.path.isfile(os.path.join(INBOX, f))]
    if not files:
        print("Nothing to read in:", INBOX)
        print("Drop invoice PDFs or photos (.jpg/.png) there and run again.")
        return

    # Fail early if the output file is locked (open in Excel) so we never
    # move files out of the inbox without actually saving their data.
    if os.path.exists(OUT_XLSX):
        try:
            with open(OUT_XLSX, "a+b"):
                pass
        except PermissionError:
            print("Vendor_Invoices.xlsx is open in Excel.")
            print("Please CLOSE it, then run this again. (Nothing processed yet.)")
            return

    wb, ws = load_or_create_workbook()
    seen = existing_keys(ws)

    added, skipped, failed = 0, 0, 0
    to_move = []   # (source_path, file_name) - moved only after a successful save
    for name in sorted(files):
        path = os.path.join(INBOX, name)
        ext = os.path.splitext(name)[1].lower()
        try:
            ocr_items = None
            if ext in IMAGE_EXTS:
                # Photo / scan image -> clean + OCR (one bill). Keep the word
                # positions too, so the total can be read by column.
                text, ocr_items = ocr_image_and_items(path)
                invoices = [text] if text.strip() else [""]
                tag = "  [photo -> OCR]"
            else:
                # PDF: read its text layer, or OCR every page (each page = a bill).
                pages, mode = get_pdf_texts(path)
                if mode == "ocr":
                    invoices = [p for p in pages if p.strip()] or [""]
                else:
                    invoices = split_into_invoices(pages)
                tag = "  [scanned PDF -> OCR]" if mode == "ocr" else ""
            multi = len(invoices) > 1
            print(f"  {name}  ({len(invoices)} bill(s)){tag}")

            for n, segment in enumerate(invoices, start=1):
                src = f"{name} (#{n})" if multi else name
                rec = parse_invoice(segment, src)
                ai_notes = []   # AI disagreements / ungrounded values -> Review

                # Photo bills: trust the Amount-column total (read by position)
                # over the text-based one - it can't be fooled by a quantity,
                # tax part, HSN code or pincode. Falls back to the text total.
                if ocr_items and not multi:
                    try:
                        lt = total_from_items(ocr_items)
                        if lt:
                            rec["Total Invoice Amount"] = lt
                    except Exception:
                        pass

                # Vendor name in a letterhead LOGO (digital PDF, no text name):
                # OCR the letterhead band to recover it (e.g. "Manna Dey").
                if (not multi) and ext == ".pdf" and not rec["Vendor Name"].strip():
                    v = ocr_letterhead_vendor(path)
                    if v:
                        rec["Vendor Name"] = v
                        print("     ... read vendor from letterhead:", v)

                # AI fallback: for a single bill (PDF or photo) when the regex
                # parser left key fields blank, and only if a key is set. Claude
                # reads the bill image directly and overrides what it can.
                if (not multi) and (ext == ".pdf" or ext in IMAGE_EXTS) and ai_extract is not None and ai_extract.available() \
                        and any(not rec[f].strip() for f in
                                ("Date", "Total Invoice Amount", "Vendor Name", "Billed To")):
                    print("     ... regex incomplete - asking the AI reader ...")
                    ai = ai_extract.extract_fields(path)
                    if ai:
                        filled, disputed, ungrounded = merge_ai_fields(rec, ai, segment)
                        if filled:
                            print("     ... AI filled:", ", ".join(filled))
                        if disputed:
                            print("     ... AI DISAGREED, kept the deterministic value:")
                            for d in disputed:
                                print("         -", d)
                            ai_notes.append("AI disagreed - " + "; ".join(disputed))
                        if ungrounded:
                            print("     ... AI value not found in the bill's OCR text:",
                                  ", ".join(ungrounded))
                            ai_notes.append("AI value not in bill text: " + ", ".join(ungrounded))

                key = (rec["Invoice No."].strip(), rec["Vendor GSTIN"].strip())

                if key in seen and (key[0] or key[1]):
                    print(f"     SKIP (already imported): {rec['Invoice No.']}")
                    skipped += 1
                    continue

                rec["Review"] = review_note(rec)   # flag incomplete rows for a human glance
                if ai_notes:                       # never let an AI edit land unflagged
                    rec["Review"] = ((rec["Review"] + "; ") if rec["Review"]
                                     else "⚠ CHECK: ") + "; ".join(ai_notes)
                ws.append([rec[h] for h in HEADERS])
                seen.add(key)
                added += 1
                print(f"     OK  {rec['Date']} | {rec['Invoice No.']} | {rec['Vendor Name']}"
                      f" | GSTIN {rec['Vendor GSTIN']} | Total {rec['Total Invoice Amount']}")
                if rec["Review"]:
                    print("     REVIEW:", rec["Review"].replace("⚠ ", ""))

            to_move.append((path, name))

        except Exception as e:
            failed += 1
            print(f"  FAIL {name}: {e}")

    autosize(ws)
    backup_existing()
    try:
        wb.save(OUT_XLSX)
    except PermissionError:
        print("-" * 60)
        print("COULD NOT SAVE: Vendor_Invoices.xlsx is open in Excel.")
        print("Please CLOSE the file in Excel, then run this again.")
        print("(Nothing was lost - your PDFs are still in the inbox folder.)")
        return

    # Save succeeded - now it is safe to archive the processed PDFs.
    for path, name in to_move:
        dest = os.path.join(PROCESSED, name)
        if os.path.exists(dest):
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            stem, ext0 = os.path.splitext(name)
            dest = os.path.join(PROCESSED, f"{stem}_{stamp}{ext0}")
        try:
            shutil.move(path, dest)
        except Exception as e:
            print(f"  (could not archive {name}: {e})")

    print("-" * 60)
    print(f"Added: {added} | Skipped: {skipped} | Failed: {failed}")
    print(f"Sheet: {OUT_XLSX}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("ERROR:", e)
    # Keep the console open when launched as a double-clicked .exe
    if getattr(sys, "frozen", False):
        input("\nPress Enter to close...")
