#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI fallback reader for messy / handwritten vendor bills.

When the offline regex parser leaves key fields blank (Date / Total / Vendor),
the extractor calls this to have Claude *look at the actual bill image* and
return the fields as JSON. Claude reads the picture directly, so it handles
handwriting and odd layouts that OCR + regex cannot.

This is OPTIONAL. With no API key configured, available() returns False and
the tool stays 100% offline (regex only) - nothing here ever runs.

Configure by either:
  * setting the ANTHROPIC_API_KEY environment variable, or
  * pasting the key into config.txt next to this file:
        ANTHROPIC_API_KEY=sk-ant-...
        MODEL=claude-haiku-4-5-20251001
"""

import os
import io
import re
import sys
import json
import base64

if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

_LIBS = os.path.join(BASE, "libs")
if os.path.isdir(_LIBS) and _LIBS not in sys.path:
    sys.path.insert(0, _LIBS)

CONFIG = os.path.join(BASE, "config.txt")
DEFAULT_MODEL = "claude-haiku-4-5-20251001"   # cheap + vision; see config.txt to switch


def _read_config():
    cfg = {}
    if os.path.exists(CONFIG):
        with open(CONFIG, "r", encoding="utf-8-sig", errors="ignore") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip().upper()] = v.strip()
    return cfg


def _api_key():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    cfg = _read_config()
    return cfg.get("ANTHROPIC_API_KEY", "").strip()


def _model():
    return os.environ.get("XTRACT_AI_MODEL", "").strip() \
        or _read_config().get("MODEL", "").strip() \
        or DEFAULT_MODEL


def available():
    """True only if an API key is configured (otherwise we stay offline)."""
    return bool(_api_key())


def render_png_b64(pdf_path, max_edge=1500):
    """Render page 1 of the (searchable) PDF back to a PNG for Claude to read."""
    import pypdfium2 as pdfium
    from PIL import Image  # noqa: F401  (ensures Pillow present)
    doc = pdfium.PdfDocument(pdf_path)
    pil = doc[0].render(scale=2.0).to_pil().convert("RGB")
    w, h = pil.size
    if max(w, h) > max_edge:
        s = max_edge / float(max(w, h))
        pil = pil.resize((max(1, int(w * s)), max(1, int(h * s))))
    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    return base64.standard_b64encode(buf.getvalue()).decode("ascii")


PROMPT = """You are reading ONE vendor invoice / bill (usually an Indian GST bill; it may be handwritten).
Reply with ONLY a JSON object, no commentary, with exactly these keys:
{
 "date": "the bill date exactly as printed, e.g. 11/06/2026 (else \\"\\")",
 "invoice_no": "the invoice/bill number (else \\"\\")",
 "vendor_name": "the SELLER firm raising the bill - the business name in the letterhead (else \\"\\")",
 "billed_to": "the BUYER / customer the bill is addressed to (To / Buyer) (else \\"\\")",
 "gstin": "the seller's 15-character GSTIN (else \\"\\")",
 "pan": "the seller's PAN; if not printed, derive it from the GSTIN (its characters 3-12) (else \\"\\")",
 "bank_name": "seller's bank name (else \\"\\")",
 "account_no": "seller's bank account number (else \\"\\")",
 "ifsc": "seller's IFSC code (else \\"\\")",
 "total": "the FINAL total payable after tax/round-off, digits only, no commas or symbols (else \\"\\")"
}
Rules:
- Read what is actually on the bill, including handwriting.
- vendor_name is the issuer, NOT 'ORIGINAL FOR RECIPIENT' or similar print labels.
- total = the grand total payable. Never use a phone number, pincode, GSTIN, or a line-item amount as the total."""

_FIELD_MAP = {
    "date": "Date",
    "invoice_no": "Invoice No.",
    "vendor_name": "Vendor Name",
    "billed_to": "Billed To",
    "gstin": "Vendor GSTIN",
    "pan": "Vendor PAN",
    "bank_name": "Bank Name",
    "account_no": "A/c No.",
    "ifsc": "IFSC",
    "total": "Total Invoice Amount",
}


def _fmt_total(v):
    s = str(v).strip()
    if not s:
        return ""
    cleaned = re.sub(r"[^\d.]", "", s)
    try:
        return f"{float(cleaned):,.2f}"
    except ValueError:
        return s


def extract_fields(pdf_path):
    """Return a dict keyed by the sheet's HEADERS (blanks as ''), or None.

    None means the AI step did not run (no key) or failed - the caller should
    just keep the regex result in that case.
    """
    key = _api_key()
    if not key:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        b64 = render_png_b64(pdf_path)
        msg = client.messages.create(
            model=_model(),
            max_tokens=500,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64", "media_type": "image/png", "data": b64}},
                    {"type": "text", "text": PROMPT},
                ],
            }],
        )
        txt = "".join(getattr(b, "text", "") for b in msg.content
                      if getattr(b, "type", None) == "text")
        m = re.search(r"\{.*\}", txt, re.S)
        if not m:
            return None
        data = json.loads(m.group(0))
    except Exception as e:
        print("     (AI reader skipped:", e, ")")
        return None

    out = {}
    for src_key, header in _FIELD_MAP.items():
        val = str(data.get(src_key, "") or "").strip()
        out[header] = _fmt_total(val) if header == "Total Invoice Amount" else val
    return out


if __name__ == "__main__":
    # Quick manual test:  py -3 ai_extract.py "inbox\some.pdf"
    # Add --render-only to just verify image rendering (no API key needed).
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    render_only = "--render-only" in sys.argv
    if not args:
        print("Usage: py -3 ai_extract.py <pdf> [--render-only]")
        sys.exit(1)
    pdf = args[0]
    if render_only:
        b64 = render_png_b64(pdf)
        print("Rendered OK. base64 PNG length:", len(b64))
        sys.exit(0)
    if not available():
        print("No API key configured (env ANTHROPIC_API_KEY or config.txt). Staying offline.")
        sys.exit(0)
    print("Model:", _model())
    print(json.dumps(extract_fields(pdf), indent=2, ensure_ascii=False))
