#!/usr/bin/env python
"""
book-forge extractor - turn source documents into one queryable text corpus.

Writes two files into the working directory:
    full_text.txt   every source concatenated, with a visible marker per source
    metadata.json   per-source words / pages / estimated tokens, plus totals

The point of full_text.txt is NOT to be read. It is to be sliced with
grep -n and sed -n. See SKILL.md, "slice, never swallow".

Usage
    python extract.py <path-or-glob> [<path-or-glob> ...] --out <workdir>
    python extract.py --check

Verified on this machine 2026-08-22: PyMuPDF 1.28.0, pdftotext 4.06 (Xpdf),
rapidocr 3.9.2, pypdf 6.14.2, bs4 4.15.0, python-docx 1.2.0, Pillow 12.3.0.
Deliberately does NOT use docling (benchmarked here, lost to the simpler path)
and does not require pdfplumber.
"""

from __future__ import annotations

import argparse
import glob as globmod
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

# Windows console is cp1252; emitting UTF-8 without this raises on some chars.
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SUPPORTED = {
    ".pdf", ".epub", ".docx", ".txt", ".md", ".markdown",
    ".rst", ".html", ".htm", ".xhtml", ".rtf",
}

# Roughly 4 characters per token for English prose. Good enough for a cost gate;
# it is an estimate shown to a human, not a billing figure.
CHARS_PER_TOKEN = 4


# --------------------------------------------------------------------------
# capability probing
# --------------------------------------------------------------------------

def _has_module(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False


def capabilities() -> dict:
    return {
        "pymupdf": _has_module("fitz"),
        "pdftotext": shutil.which("pdftotext") is not None,
        "pypdf": _has_module("pypdf"),
        "rapidocr": _has_module("rapidocr") or _has_module("rapidocr_onnxruntime"),
        "bs4": _has_module("bs4"),
        "python-docx": _has_module("docx"),
        "pillow": _has_module("PIL"),
        "striprtf": _has_module("striprtf"),
    }


def print_check() -> int:
    caps = capabilities()
    print("book-forge extractor - capability check\n")
    rows = [
        ("PDF (digital)", "pymupdf", "primary; best structure", "python -m pip install pymupdf"),
        ("PDF (fallback)", "pdftotext", "Xpdf binary on PATH", "ships with Git Bash /mingw64/bin"),
        ("PDF (fallback 2)", "pypdf", "last resort, weakest layout", "python -m pip install pypdf"),
        ("PDF (scanned)", "rapidocr", "OCR for image-only pages", "python -m pip install rapidocr"),
        ("EPUB", "bs4", "epub is a zip of XHTML; no ebooklib needed", "python -m pip install beautifulsoup4"),
        ("DOCX", "python-docx", "", "python -m pip install python-docx"),
        ("HTML", "bs4", "", "python -m pip install beautifulsoup4"),
        ("RTF", "striprtf", "rare; optional", "python -m pip install striprtf"),
        ("TXT / MD", "-", "always available", ""),
    ]
    for fmt, key, note, install in rows:
        ok = True if key == "-" else caps.get(key, False)
        mark = "OK  " if ok else "MISS"
        extra = f"  ({note})" if note else ""
        print(f"  {mark}  {fmt:<18}{extra}")
        if not ok and install:
            print(f"        install: {install}")
    print("\nNot supported: .mobi / .azw (needs Calibre, not installed here).")
    print("Interpreter:", sys.executable)
    if os.path.basename(sys.executable).lower().startswith("python3"):
        print("  WARNING: 'python3' on this machine is the Microsoft Store stub. Use 'python' or 'py'.")
    return 0


# --------------------------------------------------------------------------
# per-format extraction
# --------------------------------------------------------------------------

def _clean(text: str) -> str:
    """Normalise whitespace without destroying paragraph or heading structure.

    Heading detection downstream relies on line starts, so lines are preserved;
    only runs of blank lines and trailing spaces are collapsed.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # De-hyphenate words split across a line break: "informa-\ntion" -> "information"
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    return text.strip()


def extract_pdf(path: Path, ocr: str = "auto") -> tuple[str, int]:
    """Return (text, page_count).

    Order of preference: PyMuPDF (keeps reading order best), then the pdftotext
    binary, then pypdf. If a page yields almost no text the PDF is probably a
    scan, and OCR is attempted per-page rather than for the whole file - most
    'scanned' books are only partly images.
    """
    text_pages: list[str] = []
    pages = 0

    if _has_module("fitz"):
        import fitz  # PyMuPDF

        with fitz.open(path) as doc:
            pages = doc.page_count
            for page in doc:
                t = page.get_text("text") or ""
                if len(t.strip()) < 40 and ocr != "off":
                    t = _ocr_page(page) or t
                text_pages.append(t)
        if any(p.strip() for p in text_pages):
            return _clean("\n\n".join(text_pages)), pages

    if shutil.which("pdftotext"):
        proc = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"],
            capture_output=True, timeout=600,
        )
        out = proc.stdout.decode("utf-8", errors="replace")
        if out.strip():
            return _clean(out), pages or out.count("\f") + 1

    if _has_module("pypdf"):
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages = len(reader.pages)
        out = "\n\n".join((p.extract_text() or "") for p in reader.pages)
        if out.strip():
            return _clean(out), pages

    raise RuntimeError(
        f"No usable text from {path.name}. If it is a scan, install OCR: "
        "python -m pip install rapidocr"
    )


def _ocr_page(page) -> str:
    """OCR a single PyMuPDF page. Returns '' if OCR is unavailable."""
    try:
        try:
            from rapidocr import RapidOCR
        except Exception:
            from rapidocr_onnxruntime import RapidOCR
        import numpy as np
        from PIL import Image
    except Exception:
        return ""

    try:
        # 200 dpi is the accuracy/speed knee for body text; 300 doubles cost
        # for a marginal gain on prose.
        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        engine = _ocr_page._engine = getattr(_ocr_page, "_engine", None) or RapidOCR()
        result = engine(np.array(img))
        # rapidocr 3.x returns an object with .txts; 1.x/2.x returned (res, elapse)
        if hasattr(result, "txts") and result.txts:
            return "\n".join(result.txts)
        if isinstance(result, tuple) and result[0]:
            return "\n".join(line[1] for line in result[0])
    except Exception as exc:  # OCR is best-effort; never kill the whole run
        print(f"    ocr failed on one page: {exc}", file=sys.stderr)
    return ""


def extract_epub(path: Path) -> tuple[str, int]:
    """EPUB is a zip of XHTML. No ebooklib required - zipfile + bs4 is enough,
    and skipping the dependency keeps this runnable on a bare machine."""
    from bs4 import BeautifulSoup

    chunks: list[str] = []
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith((".xhtml", ".html", ".htm"))]
        # Spine order is usually lexical for generated epubs; good enough, and a
        # wrong order costs ordering only, never content.
        for name in sorted(names):
            try:
                soup = BeautifulSoup(z.read(name), "html.parser")
            except Exception:
                continue
            for bad in soup(["script", "style"]):
                bad.decompose()
            t = soup.get_text("\n")
            if t and t.strip():
                chunks.append(t)
    return _clean("\n\n".join(chunks)), len(chunks)


def extract_docx(path: Path) -> tuple[str, int]:
    import docx

    d = docx.Document(str(path))
    parts = [p.text for p in d.paragraphs]
    for table in d.tables:  # tables carry the reference matrices worth keeping
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return _clean("\n".join(parts)), 0


def extract_html(path: Path) -> tuple[str, int]:
    from bs4 import BeautifulSoup

    raw = path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")
    for bad in soup(["script", "style", "nav", "footer"]):
        bad.decompose()
    return _clean(soup.get_text("\n")), 0


def extract_rtf(path: Path) -> tuple[str, int]:
    try:
        from striprtf.striprtf import rtf_to_text
    except Exception:
        raise RuntimeError("RTF needs striprtf: python -m pip install striprtf")
    return _clean(rtf_to_text(path.read_text(encoding="utf-8", errors="replace"))), 0


def extract_plain(path: Path) -> tuple[str, int]:
    return _clean(path.read_text(encoding="utf-8", errors="replace")), 0


DISPATCH = {
    ".pdf": extract_pdf,
    ".epub": extract_epub,
    ".docx": extract_docx,
    ".html": extract_html,
    ".htm": extract_html,
    ".xhtml": extract_html,
    ".rtf": extract_rtf,
    ".txt": extract_plain,
    ".md": extract_plain,
    ".markdown": extract_plain,
    ".rst": extract_plain,
}


# --------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------

def resolve_inputs(patterns: list[str]) -> list[Path]:
    found: list[Path] = []
    for pat in patterns:
        p = Path(pat)
        if p.is_dir():
            for ext in sorted(SUPPORTED):
                found.extend(sorted(p.rglob(f"*{ext}")))
        elif p.exists():
            found.append(p)
        else:
            hits = [Path(h) for h in globmod.glob(pat, recursive=True)]
            if not hits:
                print(f"  no match: {pat}", file=sys.stderr)
            found.extend(sorted(hits))
    seen: set[str] = set()
    out: list[Path] = []
    for f in found:
        key = str(f.resolve()).lower()
        if key not in seen and f.suffix.lower() in SUPPORTED:
            seen.add(key)
            out.append(f)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="book-forge extractor")
    ap.add_argument("inputs", nargs="*", help="file, folder, or glob")
    ap.add_argument("--out", default="book_forge_work", help="working directory")
    ap.add_argument("--ocr", choices=["auto", "off"], default="auto")
    ap.add_argument("--check", action="store_true", help="probe extractors and exit")
    args = ap.parse_args()

    if args.check:
        return print_check()
    if not args.inputs:
        ap.error("give at least one file, folder, or glob (or --check)")

    files = resolve_inputs(args.inputs)
    if not files:
        print("No supported files found. Supported: " + ", ".join(sorted(SUPPORTED)), file=sys.stderr)
        return 2

    work = Path(args.out)
    work.mkdir(parents=True, exist_ok=True)
    full = work / "full_text.txt"

    sources = []
    total_words = 0
    with io.open(full, "w", encoding="utf-8", newline="\n") as fh:
        for i, src in enumerate(files, 1):
            print(f"[{i}/{len(files)}] {src.name}")
            fn = DISPATCH.get(src.suffix.lower())
            try:
                if fn is extract_pdf:
                    text, pages = fn(src, ocr=args.ocr)
                else:
                    text, pages = fn(src)
            except Exception as exc:
                print(f"    SKIPPED: {exc}", file=sys.stderr)
                sources.append({"file": src.name, "path": str(src), "error": str(exc)})
                continue

            words = len(text.split())
            total_words += words
            sources.append({
                "file": src.name,
                "path": str(src),
                "format": src.suffix.lower().lstrip("."),
                "pages": pages,
                "words": words,
                "chars": len(text),
                "est_tokens": len(text) // CHARS_PER_TOKEN,
            })
            # A loud, greppable boundary: `grep -n "SOURCE " full_text.txt`
            # gives the offset of every source in one line.
            fh.write(f"\n\n{'=' * 78}\n=== SOURCE {i}: {src.name}\n{'=' * 78}\n\n")
            fh.write(text)
            fh.write("\n")
            print(f"    {words:,} words, ~{len(text) // CHARS_PER_TOKEN:,} tokens")

    ok = [s for s in sources if "error" not in s]
    meta = {
        "sources": sources,
        "total_sources": len(ok),
        "failed_sources": len(sources) - len(ok),
        "total_words": total_words,
        "total_chars": sum(s.get("chars", 0) for s in ok),
        "est_tokens": sum(s.get("est_tokens", 0) for s in ok),
        "full_text": str(full.resolve()),
    }
    io.open(work / "metadata.json", "w", encoding="utf-8").write(
        json.dumps(meta, indent=2, ensure_ascii=False)
    )

    print(f"\nfull_text.txt : {full.resolve()}")
    print(f"metadata.json : {(work / 'metadata.json').resolve()}")
    print(f"total         : {total_words:,} words, ~{meta['est_tokens']:,} tokens "
          f"across {len(ok)} source(s)")
    if meta["failed_sources"]:
        print(f"FAILED        : {meta['failed_sources']} source(s) - see metadata.json")
    print("\nNext: map the structure without reading the file -")
    print(f"  grep -nE \"^\\s*(Chapter|CHAPTER|PART)\\s+[0-9IVX]+\" \"{full}\" | head -60")
    return 0


if __name__ == "__main__":
    sys.exit(main())
