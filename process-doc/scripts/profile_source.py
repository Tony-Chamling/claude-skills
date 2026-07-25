#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
profile_source.py - profile ANY source file WITHOUT reading it into context.

    python profile_source.py "D:/Download/Master.csv"
    python profile_source.py "D:/Download/Book.xlsx" --tab Master
    python profile_source.py "D:/Download/Book.xlsx" --header-row 3
    python profile_source.py "D:/Download/SOP.pdf"
    python profile_source.py "D:/Download/Policy.docx"

Handles: csv/tsv, xlsx/xlsm, pdf, docx, json, html/htm, txt/md.
Images are reported as vision-only (open them with the Read tool instead).

Why this exists: the facts that make a process doc credible are few - scale,
categories, owners, lifecycle columns - but they're buried in files that cost
thousands of tokens to read whole. This prints just the shape.
"""
import sys, csv, json, argparse, os
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAX_UNIQUE = 25   # above this a column is treated as free text, not a category


# ---------------------------------------------------------------- tabular ---
def guess_header_row(rows, limit=6):
    """Sheets often open with a title/banner row, so row 0 isn't the header.
    The real header is the first row where most cells are short, distinct,
    non-empty labels."""
    best, best_score = 0, -1
    for i, r in enumerate(rows[:limit]):
        cells = [str(c).strip() for c in r if c is not None and str(c).strip()]
        if len(cells) < 2:
            continue
        short = sum(1 for c in cells if len(c) <= 40)
        score = len(cells) + short - (0 if len(set(cells)) == len(cells) else 3)
        if score > best_score:
            best, best_score = i, score
    return best


def profile_rows(rows, name="", header_row=None):
    if not rows:
        print(f"  (empty: {name})")
        return
    hi = header_row if header_row is not None else guess_header_row(rows)
    if hi:
        print(f"  (using row {hi} as header; override with --header-row)")
    hdr = [str(h).strip() for h in rows[hi]]
    data = [r for r in rows[hi + 1:] if any(str(c).strip() for c in r if c is not None)]
    print(f"\n### {name}   rows={len(data)}  cols={len(hdr)}")
    print(f"HEADERS: {hdr}")

    for i, h in enumerate(hdr):
        if not h or h.lower() == "none":
            continue
        vals = [str(r[i]).strip() for r in data
                if i < len(r) and r[i] is not None and str(r[i]).strip()]
        if not vals:
            continue
        uniq = Counter(vals)
        if len(uniq) <= MAX_UNIQUE:
            top = ", ".join(f"{k}: {v}" for k, v in uniq.most_common())
            print(f"  [{h}] {len(uniq)} distinct -> {top}")
        else:
            ex = "; ".join(list(uniq)[:3])
            print(f"  [{h}] {len(uniq)} distinct (free text). e.g. {ex[:110]}")

    print("  SAMPLE ROWS:")
    for r in data[:3]:
        cells = [str(c)[:30] if c is not None else "" for c in r]
        while cells and cells[-1] == "":
            cells.pop()
        print(f"    {cells}")


# -------------------------------------------------------------- documents ---
def profile_pdf(path, max_pages=None):
    import fitz
    doc = fitz.open(path)
    print(f"### PDF  pages={doc.page_count}")
    if doc.metadata:
        for k in ("title", "author", "subject"):
            if doc.metadata.get(k):
                print(f"  {k}: {doc.metadata[k]}")
    n = max_pages or min(doc.page_count, 5)
    total_chars, total_imgs = 0, 0
    for i in range(min(n, doc.page_count)):
        page = doc[i]
        text = page.get_text().strip()
        imgs = len(page.get_images(full=True))
        total_chars += len(text)
        total_imgs += imgs
        if not text:
            print(f"\n--- page {i+1}: no text layer, {imgs} image(s) - scanned/exported page ---")
            continue
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        print(f"\n--- page {i+1}  ({len(lines)} lines, {imgs} image(s)) ---")
        for l in lines[:28]:
            print(f"  {l[:110]}")
        if len(lines) > 28:
            print(f"  ... +{len(lines)-28} more lines")

    # A big file with almost no extractable text means the content lives in the
    # images. Saying so beats letting the caller conclude the doc is nearly empty.
    if total_chars < 200 * max(1, min(n, doc.page_count)) and (
            total_imgs or os.path.getsize(path) > 300_000):
        print("\n!! Very little extractable text for this file size - the content is "
              "almost certainly images (scan, screenshot or OneNote/print export).")
        print("   Open the file with the Read tool instead; it reads pages visually.")
    if doc.page_count > n:
        print(f"\n(+{doc.page_count - n} more pages; use --pages to see more)")
    doc.close()


def profile_docx(path):
    import docx as pydocx
    d = pydocx.Document(path)
    paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
    print(f"### DOCX  paragraphs={len(paras)}  tables={len(d.tables)}")
    print("\n--- headings & text ---")
    for p in d.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        style = (p.style.name or "") if p.style else ""
        mark = "#" if "Head" in style or "Title" in style else " "
        print(f"  {mark} {t[:110]}")
    for ti, tbl in enumerate(d.tables):
        print(f"\n--- table {ti+1}: {len(tbl.rows)} rows x {len(tbl.columns)} cols ---")
        for r in tbl.rows[:6]:
            print("   ", [c.text.strip()[:28] for c in r.cells])


def profile_json(path):
    with open(path, encoding="utf-8") as f:
        obj = json.load(f)

    def shape(o, depth=0, prefix=""):
        pad = "  " * depth
        if isinstance(o, dict):
            print(f"{pad}{prefix}object ({len(o)} keys)")
            for k, v in list(o.items())[:15]:
                shape(v, depth + 1, f"{k}: ")
        elif isinstance(o, list):
            print(f"{pad}{prefix}array ({len(o)} items)")
            if o:
                shape(o[0], depth + 1, "[0] ")
        else:
            print(f"{pad}{prefix}{type(o).__name__} = {str(o)[:60]}")

    print("### JSON")
    shape(obj)


def profile_html(path):
    from bs4 import BeautifulSoup
    with open(path, encoding="utf-8", errors="replace") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    print(f"### HTML  title={soup.title.string.strip() if soup.title and soup.title.string else '-'}")
    heads = soup.find_all(["h1", "h2", "h3"])
    if heads:
        print("--- headings ---")
        for h in heads[:25]:
            print(f"  {h.name}: {h.get_text(strip=True)[:90]}")
    tables = soup.find_all("table")
    print(f"--- tables: {len(tables)} ---")
    text = [l.strip() for l in soup.get_text("\n").splitlines() if l.strip()]
    print(f"--- text ({len(text)} lines), first 20 ---")
    for l in text[:20]:
        print(f"  {l[:110]}")


def profile_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [l.rstrip() for l in f]
    body = [l for l in lines if l.strip()]
    print(f"### TEXT  lines={len(lines)} (non-blank {len(body)})")
    for l in body[:40]:
        print(f"  {l[:110]}")
    if len(body) > 40:
        print(f"  ... +{len(body)-40} more lines")


# ------------------------------------------------------------------- main ---
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--tab", help="only this worksheet (xlsx)")
    ap.add_argument("--header-row", type=int, default=None,
                    help="0-based index of the header row (default: auto-detect)")
    ap.add_argument("--pages", type=int, default=None, help="pages to show (pdf)")
    a = ap.parse_args()

    if not os.path.exists(a.path):
        print(f"NOT FOUND: {a.path}")
        print("If this came from Google Sheets/Docs, download it first "
              "(File > Download > Microsoft Excel/Word) into D:\\Download.")
        sys.exit(1)

    ext = os.path.splitext(a.path)[1].lower()
    name = os.path.basename(a.path)
    print(f"FILE: {name}  ({os.path.getsize(a.path):,} bytes)")

    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else ","
        with open(a.path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=delim))
        profile_rows(rows, name, a.header_row)
    elif ext in (".xlsx", ".xlsm", ".xltx"):
        import openpyxl
        wb = openpyxl.load_workbook(a.path, read_only=True, data_only=True)
        print("SHEETS:", wb.sheetnames)
        for ws in wb.worksheets:
            if a.tab and ws.title != a.tab:
                continue
            profile_rows(list(ws.iter_rows(values_only=True)), ws.title, a.header_row)
    elif ext == ".pdf":
        profile_pdf(a.path, a.pages)
    elif ext == ".docx":
        profile_docx(a.path)
    elif ext == ".json":
        profile_json(a.path)
    elif ext in (".html", ".htm"):
        profile_html(a.path)
    elif ext in (".txt", ".md", ".log"):
        profile_text(a.path)
    elif ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"):
        print("### IMAGE - no text extraction here.")
        print("Open it with the Read tool instead; it reads images visually,")
        print("which is more reliable than OCR for screenshots of sheets/apps.")
    else:
        print(f"Unsupported extension {ext}. Falling back to text preview:")
        profile_text(a.path)


if __name__ == "__main__":
    main()
