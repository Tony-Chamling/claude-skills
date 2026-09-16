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

---

## 2026-08-22 — First real forge caught SKILL.md contradicting its own reference file

**What the skill said:** Step 2 of `SKILL.md` told the reader to use "pdfplumber for
digital PDFs, RapidOCR for scans, the anthropic-skills converters for Office
formats", and never mentioned `scripts/extract.py` at all.

**What actually happened:** invoking the skill for real — forging
`business-autopilot` from four PDFs — surfaced it immediately. Every one of those
three claims was wrong: pdfplumber is not installed, the OCR package is `rapidocr`
not `rapidocr_onnxruntime`, and the anthropic-skills converters were never part of
this pipeline. `reference/extraction.md` had the correct stack the whole time, so
the skill contradicted itself depending on which file you read.

**Root cause:** the Step 2 wording was drafted from the plan, before the machine was
probed; `reference/extraction.md` and `scripts/extract.py` were then written from
verified facts, and Step 2 was never brought back in line. The general shape — a
summary written early and left behind by the detail written later — is worth watching
for anywhere a SKILL.md summarises its own reference files.

**Fixed in:** `SKILL.md` Step 2 — now leads with the actual command
(`python scripts/extract.py <sources> --out "$WORK"`), names the real stack, and
points at `reference/extraction.md` for detail.

**Second-order lesson worth keeping:** this was found by *using* the skill, not by
re-reading it. A skill that has never been run against a real source has not been
tested, however carefully it was written.

---

## 2026-08-22 — Forge #1 result: business-autopilot

Four PDFs (14,425 words, ~22k tokens) → 37 KB skill: `SKILL.md` + 3 theme-based
reference files + `issues-log.md`. All 15 named frameworks were grep-verified against
`full_text.txt` before being written; none invented. Total spend was a fraction of
reading the sources in, and the corpus was never loaded whole — Steps 1–9 used six
targeted `sed` slices.

The theme-over-chapter decision proved itself here: the four sources overlap heavily
(two workshops plus two blueprints restating them), so a per-chapter output would
have produced four parallel sets of near-duplicate files instead of three files that
merge and attribute.

---

## 2026-09-14 — Forge #2 (Arthashastra, 165k words): the pipeline doesn't scale as written, and the extractor fails silently from PowerShell

**What the skill said:** run `python scripts/extract.py <sources> --out "$WORK"`, then map,
then write the reference files in the session, slicing with grep/sed. Grep every framework
name before claiming it.

**What actually happened:**
- **extract.py from PowerShell 5.1 exited 1 with no output and left a 0-byte full_text.txt.**
  The same command from Git Bash with Windows-style paths (`D:/Download/...`) worked
  (165,082 words; a PyMuPDF page count gave 165,083 — positive control). From Git Bash with an
  MSYS path (`/d/Download/...`, filename containing an apostrophe and parentheses) it printed
  `no match` and exited 2. RapidOCR also initialises eagerly on a digital PDF.
- **A 245k-token book can't be read in one session.** Eight parallel Opus readers wrote
  digests; 6-9 agents at once exhausted the 5-hour session limit twice in one day and killed
  every in-flight agent (memory: parallel-opus-agents-hit-session-limit). What saved the
  work: readers were told to write incrementally. Writers told to "read, then write" left
  nothing. Fix that held: a script routes A/B lessons by Book.Chapter into per-theme packs;
  max 2 heavy agents at once; every agent saves section by section.
- **Readers invented Sanskrit labels.** At least nine terms in the digests (upadhá,
  akshapatala, vijigíshu, tantrayukti, prabhávasakti, utsáhasakti, Báhudantíputra, bahumukhya,
  nitya/lábha) have ZERO hits in this translation — several came from the orchestrator's own
  focus prompts. Plain grep would also have missed real terms, because the translation is
  accented (vártá, dandaníti). An accent-folding checker (`term_check.py`: NFKD, strip
  combining marks, count) caught them; a nonsense control word proved it can say MISSING.
- Main-session review of writer output still found wrong or drifted claims in every file
  (a teacher's name, a debate count 85 vs 60, "or" read as "and" in a debt rule), so writer
  self-checks are not the last check.

**Root cause:** Steps 3-6 assume the orchestrator reads the slices itself; at >100k words that
puts the whole book in the main context and the session limit ends the run. Separately, "grep
it" is only as good as the spelling you grep for.

**Fixed in:** not yet in this skill's SKILL.md or extraction.md — the working scripts
(`pack.py`, `term_check.py`, `check_overlap.py`, `coverage_audit.py`) live in the forge's
scratch folder for kautilya-playbook. Proposed: a "Large source (>60k words)" section in
SKILL.md (readers → packs → ≤2 writers → coverage audit), a PowerShell warning in
extraction.md, and the four scripts moved into `scripts/`.
