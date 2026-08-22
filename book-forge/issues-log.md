# Issues Log

Where this skill's method turned out wrong, or a verified fact about the machine
moved.

**Why this file exists.** Corrections normally overwrite the reasoning that
produced them — you end up with a document that's right but gives no clue which
parts were hard-won and which were obvious. That distinction matters, because the
hard-won ones are the ones you shouldn't casually overrule. This log keeps the
reasoning alongside the correction, at the cost of one line.

**How to use it.** When a distillation produced by this skill turns out to be wrong
— an invented framework, a theme split that didn't hold, an extractor that silently
dropped a source — append an entry here **and** fix the relevant file in the same
pass. A stale rule is worse than a missing one, because it gets trusted.

## Format

```
## YYYY-MM-DD — one-line summary
**What the skill said:** …
**What actually happened:** …
**Root cause:** …
**Fixed in:** file(s) changed
```

---

## 2026-08-22 — Built. Three assumptions about this machine were wrong before the first run

**What the skill said:** the draft of `reference/extraction.md` named pdfplumber as
the primary PDF reader and RapidOCR as the scan path, on the strength of Xtract
being the house extractor and the memory note recording that stack.

**What actually happened:** checked before writing rather than after.
- **`pdfplumber` is not installed anywhere on the global interpreter.**
  `python -m pip show pdfplumber` → not found. It survives only in
  `VendorInvoices/requirements.txt` and `VendorInvoices/backups/`. Xtract works
  because `setup.bat` installs into a local `VendorInvoices\libs\` folder with
  `pip install --target` — nothing lands globally.
- **`rapidocr_onnxruntime` is gone; the package is now `rapidocr` 3.9.2**, and the
  result object changed shape with it (`.txts` in 3.x, a `(results, elapsed)` tuple
  before). Code written against the old import fails at import time.
- **`pdftotext` 4.06 (Xpdf) *is* on PATH** at `/mingw64/bin/pdftotext`, shipped with
  Git Bash. A memory note said there was no poppler on this machine; for this
  purpose there effectively is one, and it is a genuinely useful fallback on
  tabular pages.

**Root cause:** the library-of-record described the *project's* dependencies
(`requirements.txt`) rather than the *interpreter's*. Those diverge the moment a
project vendors its deps, which is exactly the pattern Xtract uses. Reading a
requirements file is not evidence that anything is importable.

**Fixed in:** `reference/extraction.md` — the capability table now states verified
status per tool with the date; `scripts/extract.py` — PyMuPDF primary, pdftotext
fallback, pypdf last, and it imports `rapidocr` first with a fallback to the old
name. `scripts/extract.py --check` exists so this is one command to re-verify
rather than an act of faith.

**Second-order lesson worth keeping:** `--check` was added *because* of this, and it
is the thing to run first whenever a distillation fails oddly. The general form —
verify against the interpreter, not the manifest — applies well beyond this skill.

---

## 2026-08-22 — Proven working on real files before being called done

**What the skill said:** nothing yet; this records the acceptance test so a future
session knows what was actually verified rather than assumed.

**What actually happened:** `scripts/extract.py` run against a real 5-page PDF
(`D:\Download\Building Custom AI Agents_ Architecture & Roadmap.pdf`) and a real
DOCX (`D:\Download\Documents\Delegation-System-and-Task.docx`) in one invocation.
Result: 1,541 words, 2,478 estimated tokens, 2 sources OK / 0 failed, correct page
count on the PDF, readable prose with hyphenation repaired, and both source markers
greppable at known line offsets. `--check` correctly reported RTF as the only
missing extractor.

**Root cause:** n/a — this is the baseline, recorded because "it ran without an
error" is not the same as "it produced correct output", and only the second one is
worth trusting later.

**Fixed in:** n/a.
