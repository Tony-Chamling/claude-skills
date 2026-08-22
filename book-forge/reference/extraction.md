# Extraction — getting a source into queryable text

Read this at Step 2. Everything here was verified on this machine on 2026-08-22;
where a tool is missing, that is stated rather than assumed.

## Contents
- [The one command](#the-one-command)
- [What is actually installed](#what-is-actually-installed)
- [Per-format notes](#per-format-notes)
- [Scanned pages and OCR](#scanned-pages-and-ocr)
- [Adding a missing extractor](#adding-a-missing-extractor)
- [Troubleshooting](#troubleshooting)

---

## The one command

```bash
python scripts/extract.py <file-or-folder-or-glob> [more...] --out "$WORK"
```

It writes `full_text.txt` and `metadata.json` into `$WORK`, and prints a per-source
word and token count. Probe the environment first if anything looks off:

```bash
python scripts/extract.py --check
```

Point `--out` at the scratchpad, never at the skills folder. The working text is
disposable; the distillation is the artefact.

**Use `python`, not `python3`.** On this machine `python3` resolves to
`C:\Users\MIS Lakshman\AppData\Local\Microsoft\WindowsApps\python3.exe`, the
Microsoft Store stub, which prints an install advert and exits without running
anything. The real interpreter is `C:\Python314\python.exe`, reachable as `python`
or `py`. This failure is quiet in scripts — the stub exits 0 in some contexts — so
it reads as "the script did nothing" rather than "the interpreter is wrong".

---

## What is actually installed

| Need | Tool | Status 2026-08-22 |
|---|---|---|
| PDF, digital | **PyMuPDF (`fitz`) 1.28.0** | installed — primary |
| PDF, fallback | **pdftotext 4.06** (Xpdf) at `/mingw64/bin/pdftotext` | installed, via Git Bash |
| PDF, last resort | **pypdf 6.14.2** | installed |
| PDF, scanned | **rapidocr 3.9.2** | installed |
| EPUB | `zipfile` + **bs4 4.15.0** | installed — no ebooklib needed |
| DOCX | **python-docx 1.2.0** | installed |
| HTML | **bs4 4.15.0** | installed |
| Images | **Pillow 12.3.0** | installed |
| RTF | `striprtf` | **missing** — install if ever needed |
| MOBI / AZW | Calibre `ebook-convert` | **missing** — unsupported, convert manually |

Two things worth knowing about this table:

**`pdfplumber` is not installed anywhere on this machine.** It appears in Xtract's
`requirements.txt` and in `VendorInvoices/backups/`, but Xtract installs its
dependencies into its own local `VendorInvoices\libs\` folder with
`pip install --target`, so nothing is on the global interpreter. Don't write a
book-forge step that assumes pdfplumber; PyMuPDF covers the same ground here and is
genuinely present.

**`docling` imports, but don't use it.** It was benchmarked against the simpler path
on this machine and lost. It also costs ~1.5s per page, which on a 400-page book is
ten minutes before a single word is distilled.

---

## Per-format notes

### PDF
`extract.py` tries PyMuPDF first because it reconstructs reading order best on
multi-column and boxed layouts. `pdftotext -layout` is the fallback and is
sometimes *better* on heavily tabular pages — if a table comes out scrambled, try
it directly:

```bash
pdftotext -layout -enc UTF-8 "book.pdf" - | sed -n '400,460p'
```

The extractor de-hyphenates words broken across lines (`informa-\ntion` →
`information`), because otherwise `grep` for a framework name silently misses every
occurrence that happened to fall at a line break.

### EPUB
An EPUB is a zip of XHTML files. `extract.py` reads them with `zipfile` + `bs4`
rather than pulling in `ebooklib` — one less dependency on a machine where installs
are friction. Chapter order follows filename sort, which is right for most generated
EPUBs. If the ordering looks wrong, it costs ordering only, never content — and
Step 3 rebuilds the real structure from headings anyway.

### DOCX
Paragraphs plus tables. Tables are flattened to `cell | cell | cell` because in
manuals and standards the comparison matrix is usually the most valuable page in the
document, and dropping tables silently loses exactly the part worth keeping.

### HTML
`script`, `style`, `nav` and `footer` are stripped before text extraction. For a
whole documentation site, save the pages locally first and pass the folder — don't
crawl from inside this skill.

### TXT / MD
Read as UTF-8 with `errors="replace"`. On Windows the default encoding is cp1252, so
a single em dash or emoji in a plain-text source raises `UnicodeDecodeError` and
takes the whole run down if the encoding is not passed explicitly.

---

## Scanned pages and OCR

`extract.py` decides per page, not per file: if a page yields under 40 characters of
text, it renders that page at 200 dpi and runs RapidOCR on it. This matters because
most "scanned" books are only partly images — a scanned plate section inside an
otherwise digital book is common, and OCR-ing all 400 pages to catch 12 of them
wastes minutes for nothing.

200 dpi is the accuracy/speed knee for body text. 300 dpi roughly doubles the time
for a marginal gain on prose, and is only worth it for small print or tables.

The package was renamed: `rapidocr` (3.x) replaces `rapidocr_onnxruntime` (1.x/2.x),
and the result object changed shape too — 3.x returns an object with `.txts`, older
versions returned a `(results, elapsed)` tuple. `extract.py` handles both, which is
why it imports the new name first and falls back.

Turn OCR off with `--ocr off` when you know the source is digital and want speed.

---

## Adding a missing extractor

Follow the pattern Xtract already uses on this machine — install into a local folder
rather than polluting the global interpreter:

```bash
python -m pip install --target "C:\Users\MIS Lakshman\.claude\skills\book-forge\libs" striprtf
```

Then the script picks it up if `libs` is on `sys.path`. For a one-off, a plain
`python -m pip install striprtf` is fine too — just know which one you did, so a
future "it worked last time" has an explanation.

For MOBI/AZW there is no shortcut: convert to EPUB with Calibre on another machine,
or ask for the EPUB. Don't try to parse the format directly.

---

## Troubleshooting

**"No usable text from <file>"** — the PDF is an image-only scan and OCR is
unavailable or failed. Check with `python scripts/extract.py --check`. If OCR is
present and it still fails, the pages may be very low resolution; try
`--ocr auto` after confirming the source is legible when opened normally.

**Text comes out as one giant run-on line** — the PDF has no line structure PyMuPDF
can recover. Try `pdftotext -layout` directly; if that also fails, the source is
probably a vector-rendered or protected PDF and OCR is the honest path.

**Garbled accented or Indic text** — PyMuPDF returns the font's internal encoding
for some embedded subsets. OCR the affected pages instead; that is the same
conclusion the `indic-pdf-via-chrome-headless` work reached for the reverse
direction.

**The run appears to do nothing and exits immediately** — check the interpreter.
This is the `python3` Store stub, every time.

**A source silently didn't make it into `full_text.txt`** — check
`metadata.json`; failed sources are recorded there with their error rather than
crashing the run, precisely so that one bad file in a folder of thirty doesn't cost
the whole extraction. Never judge a run by its exit code alone; read the
`total_sources` / `failed_sources` line.
