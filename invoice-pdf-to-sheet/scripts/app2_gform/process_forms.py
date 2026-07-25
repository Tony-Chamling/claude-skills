#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
App #2 engine - Google Form uploads -> shared Google Sheet.

For G-Space colleagues. They upload an invoice (PDF or photo) to a Google
Form; the file lands in a Google Drive folder; Google Drive for Desktop
syncs that folder to THIS PC. This script then:

  1. scans the synced folder for files it has not processed yet,
  2. extracts the invoice fields (digital PDFs via text layer; photos via
     offline OCR -> searchable PDF; handwritten/messy bills optionally read
     by Claude if an API key is set - same engine as App #1),
  3. POSTs the rows to a Google Apps Script "web app" that appends them to
     the shared Google Sheet your colleagues watch.

No Google Cloud project and no service-account keys: the only shared secret
is a token, matched between config.txt here and the web app.

IMPORTANT: this never moves or deletes the synced files (that would delete
them from Drive). It remembers what it already sent in  processed.json .

Setup values go in  config.txt  (next to this file):
    WEBAPP_URL=https://script.google.com/macros/s/XXXX/exec
    TOKEN=some-long-random-secret
    WATCH_FOLDER=C:\\Users\\you\\My Drive\\Invoice Form (File responses)
    ANTHROPIC_API_KEY=          (optional - AI reader for messy bills)
    MODEL=claude-haiku-4-5-20251001
    POLL_SECONDS=0              (0 = run once; >0 = keep watching every N sec)
"""

import os
import sys
import json
import time
import hashlib
import urllib.request
import urllib.error
import re
from datetime import datetime

if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

_LIBS = os.path.join(BASE, "libs")
if os.path.isdir(_LIBS):
    sys.path.insert(0, _LIBS)

try:
    import extract_invoices as X       # shared engine: routing, parsers, HEADERS
    import ai_extract                  # optional Claude reader
except Exception as e:
    print("Could not load the engine modules:", e)
    print("Make sure extract_invoices.py and ai_extract.py are in this folder,")
    print("and that setup.bat has been run (installs libraries into 'libs').")
    sys.exit(1)

CONFIG = os.path.join(BASE, "config.txt")
STATE = os.path.join(BASE, "processed.json")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")


def read_config():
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


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, "r", encoding="utf-8") as fh:
                return set(json.load(fh).get("sent", []))
        except Exception:
            return set()
    return set()


def save_state(sent):
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump({"sent": sorted(sent)}, fh, indent=0)


def file_hash(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def submitted_by(filename):
    """Google Forms names uploads '<original> - <respondent>' where respondent
    is an email (if collected) or the person's name."""
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", filename)
    if m:
        # don't let a trailing file extension get glued onto the address
        return re.sub(r"\.(pdf|jpe?g|png|bmp|tiff?|webp)$", "", m.group(0), flags=re.I)
    # name form: take the text after the LAST ' - ' (Forms' separator)
    stem = re.sub(r"\.(pdf|jpe?g|png|bmp|tiff?|webp)$", "", filename, flags=re.I)
    if " - " in stem:
        return stem.rsplit(" - ", 1)[1].strip()
    return ""


def file_to_rows(path, source_name):
    """Parse one uploaded file (PDF or image) into a list of row dicts.

    Mirrors App #1's routing exactly:
      * image            -> clean + offline OCR (one bill)
      * digital PDF      -> read text layer; bundles split by Ack No.
      * scanned PDF      -> OCR every page; each page = one bill
    plus the letterhead-logo vendor recovery and the optional Claude reader,
    and stamps the Review flag for incomplete rows.
    """
    ext = os.path.splitext(source_name)[1].lower()
    if ext in IMAGE_EXTS:
        text = X.ocr_image(path)
        invoices = [text] if text.strip() else [""]
    else:
        pages, mode = X.get_pdf_texts(path)
        if mode == "ocr":
            invoices = [p for p in pages if p.strip()] or [""]
        else:
            invoices = X.split_into_invoices(pages)

    multi = len(invoices) > 1
    rows = []
    for n, segment in enumerate(invoices, start=1):
        src = f"{source_name} (#{n})" if multi else source_name
        rec = X.parse_invoice(segment, src)

        # vendor name printed as a logo/graphic (digital PDF, no text name)
        if (not multi) and ext == ".pdf" and not rec["Vendor Name"].strip():
            v = X.ocr_letterhead_vendor(path)
            if v:
                rec["Vendor Name"] = v

        # optional Claude reader for messy single-bill PDFs (only if key set)
        if (not multi) and ext == ".pdf" and ai_extract.available() and any(
                not rec[f].strip() for f in
                ("Date", "Total Invoice Amount", "Vendor Name", "Billed To")):
            ai = ai_extract.extract_fields(path)
            if ai:
                for h in X.HEADERS:
                    if h != "Source File" and ai.get(h, "").strip():
                        rec[h] = ai[h].strip()

        rec["Review"] = X.review_note(rec)   # flag incomplete rows
        rows.append(rec)
    return rows


def post_rows(url, token, rows, attempts=3):
    """POST rows to the web app, retrying transient 5xx / network blips
    (Apps Script occasionally 500s on a cold start)."""
    payload = json.dumps({"token": token, "rows": rows}).encode("utf-8")
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, data=payload,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read().decode("utf-8", "ignore")
            try:
                data = json.loads(body)
            except ValueError:
                raise RuntimeError("Web app did not return JSON: " + body[:200])
            if not data.get("ok"):
                raise RuntimeError("Web app rejected the rows: " + str(data))
            return data.get("added", len(rows))
        except urllib.error.HTTPError as e:
            if 500 <= e.code < 600 and i < attempts - 1:
                time.sleep(2 * (i + 1))
                continue
            raise
        except urllib.error.URLError:
            if i < attempts - 1:
                time.sleep(2 * (i + 1))
                continue
            raise


def scan_folder(folder):
    files = []
    for root, _dirs, names in os.walk(folder):
        for nm in names:
            ext = os.path.splitext(nm)[1].lower()
            if ext == ".pdf" or ext in IMAGE_EXTS:
                files.append(os.path.join(root, nm))
    return sorted(files)


def run_once(cfg, sent):
    url = cfg.get("WEBAPP_URL", "").strip()
    token = cfg.get("TOKEN", "").strip()
    folder = cfg.get("WATCH_FOLDER", "").strip()

    if not url or not token or not folder:
        print("config.txt is incomplete - need WEBAPP_URL, TOKEN and WATCH_FOLDER.")
        return sent
    if not os.path.isdir(folder):
        print("WATCH_FOLDER does not exist yet:", folder)
        print("(Install Google Drive for Desktop and point WATCH_FOLDER at the Form's")
        print(" 'File responses' folder.)")
        return sent

    files = scan_folder(folder)
    new = [f for f in files if file_hash(f) not in sent]
    print("Folder has %d file(s); %d new to process." % (len(files), len(new)))

    for path in new:
        name = os.path.basename(path)
        try:
            rows = file_to_rows(path, name)
            who = submitted_by(name)
            for r in rows:
                r["Submitted By"] = who
            added = post_rows(url, token, rows)
            sent.add(file_hash(path))
            save_state(sent)
            print("  OK  %-45s -> %d row(s) sent" % (name[:45], added))
        except urllib.error.URLError as e:
            print("  NET  %s : could not reach web app (%s). Will retry next run." % (name[:40], e))
        except Exception as e:
            print("  FAIL %s : %s" % (name[:40], e))
    return sent


def main():
    cfg = read_config()
    sent = load_state()
    print("=" * 60)
    print("Xtract Form engine - %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("AI reader:", "ON" if ai_extract.available() else "off (offline)")
    print("=" * 60)

    poll = 0
    try:
        poll = int(cfg.get("POLL_SECONDS", "0") or "0")
    except ValueError:
        poll = 0

    if poll > 0:
        print("Watching every %d seconds. Close this window to stop.\n" % poll)
        while True:
            sent = run_once(cfg, sent)
            time.sleep(poll)
    else:
        sent = run_once(cfg, sent)
        print("\nDone.")
        if not getattr(sys, "frozen", False) and not os.environ.get("XTRACT_NO_PAUSE"):
            try:
                input("\nPress Enter to close...")
            except EOFError:
                pass


if __name__ == "__main__":
    main()
