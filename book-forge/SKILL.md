---
name: book-forge
description: >-
  Distil long sources — books, manuals, standards, whitepapers, a folder of PDFs, a
  documentation set — into a compact, reusable skill instead of reading them into a
  session. Use whenever the user has a book, PDF, EPUB, DOCX or doc folder they want
  to LEARN FROM or APPLY REPEATEDLY rather than read once: "turn this book into a
  skill", "distil these PDFs", "make a skill from this manual", "I have a 300-page
  guide and I don't want to burn tokens on it", "add this new book to my existing
  skill", "fold this into stock-trading-playbook", "what frameworks are in this
  book". Also use when a source is too big to read directly, or when several sources
  on one subject should become a single skill. Windows, non-technical owner. Do NOT
  use for pulling invoice or table data into a spreadsheet (invoice-pdf-to-sheet /
  xlsx), for writing a business SOP or process document (playbook-creator /
  process-doc), or for reading one short PDF to answer one question — just read it.
---

# Book Forge

Turn a book into a tool.

A book read into a session is spent the moment the session ends — and it costs
50k–200k tokens on the way out. A book distilled into a skill is a permanent asset
that costs a few hundred tokens to keep and only loads the part you need. This skill
is the repeatable version of what produced `stock-trading-playbook` (nine books,
~44 KB) and `system-design` (five sources, ~54 KB).

> **The house rule this exists to enforce:** never read a book, manual or long PDF
> into a session. Distil once, then read the distillation. If you find yourself
> about to `Read()` a 200-page file, stop — that is the failure this skill prevents.

---

## The one rule — slice, never swallow

Everything else here is detail. This is the rule that makes the difference between
a distillation that costs 40k tokens and one that costs 2M.

**Never load the whole extracted text into context.** Treat it as a corpus you
*query*, not a document you *read*.

```bash
# 1. How big is it? Decide before you touch it.
wc -w "$WORK/full_text.txt"

# 2. Where are the sections? Offsets only, no content.
grep -nE "^\s*(Chapter|CHAPTER|PART|Section)\s+[0-9IVX]+" "$WORK/full_text.txt" | head -60

# 3. Pull exactly the slice you need.
sed -n '2140,2890p' "$WORK/full_text.txt"

# 4. Confirm a framework is really in there before you claim it exists.
grep -ci "margin of safety" "$WORK/full_text.txt"
```

Why this matters concretely: a 200-page book is roughly 75k tokens. Re-reading it
once per chapter across 28 chapters costs about **2 million input tokens**. Using
`grep` for offsets and `sed` for slices keeps the cost proportional to what you
*write*, not to what you *read* — usually 20–50x less.

Under ~15k words, a single read is fine. Above that, slice.

---

## Four modes

Work out which one applies from what the user said, then say which one you're in.
Don't run an interview to establish it.

| Mode | When | What happens |
|---|---|---|
| **Survey** | "what's in this book?", "is this worth distilling?", or before committing to a big source | Extract, map the structure, report the frameworks found. **Write nothing.** |
| **Forge** | The default: one or more sources, no existing skill | Full pipeline, Steps 1–9. Creates a new skill. |
| **Fold-in** | A new source + an existing skill ("add Livermore to the trading playbook") | Merge into the existing skill's reference files. Never regenerate from scratch. |
| **Rebuild** | The existing skill is wrong-shaped, not just missing a source | Snapshot the old one first, then Forge over it. Confirm before overwriting. |

Survey is cheap and non-destructive. When a source is large or the user is unsure,
run Survey first and let them decide with real numbers in front of them.

---

## Pipeline

### Step 1 — Find and validate the sources

Accept a file, a folder, or a glob. Supported: `.pdf`, `.epub`, `.docx`, `.txt`,
`.md`, `.html`, `.rtf`. Resolve the paths and confirm they exist before anything
else — on this machine **Downloads is `D:\Download`**, not `C:\Users\MIS Lakshman\Downloads`
(that folder exists but is empty, so a wrong path fails silently rather than loudly).

If a path doesn't resolve, stop and say which one. Don't guess at a filename.

### Step 2 — Extract to plain text

Run the bundled extractor — it handles every supported format, falls back
automatically, and never lets one bad file kill the run:

```bash
python scripts/extract.py <sources...> --out "$WORK"
python scripts/extract.py --check      # probe the environment first if unsure
```

It uses only what is installed and proven on this machine: **PyMuPDF** for digital
PDFs, **pdftotext** as the fallback, **rapidocr** per-page for scans, `zipfile`+`bs4`
for EPUB, `python-docx` for Word. Read `reference/extraction.md` for per-format
notes and troubleshooting. Do not reach for `docling` — benchmarked here, rejected.

Write the output to a scratch working directory, never into the skills folder:

```
$WORK = <scratchpad>/book-forge/<slug>/
  full_text.txt     all sources concatenated, with a visible marker between each
  metadata.json     per-source: filename, format, words, est. tokens
```

`python` is the working interpreter here — **`python3` is the Microsoft Store stub
and will fail.**

### Step 3 — Map the terrain without reading it

Read only the first ~6,000 characters (title, author, contents page), then use
`grep -n` to locate every chapter or section heading. Build a table of offsets.

At this point you know the structure and have spent almost nothing. That is the
whole point of Step 3 — from here on, every read is targeted.

### Step 4 — The cost gate (stop here)

Report before generating anything, and wait:

```
Sources    : 3 files (2 PDF, 1 EPUB)
Size       : ~187k words, ~250k tokens of raw text
Shape      : 24 chapters across 3 books, 5 recurring themes
Plan       : 1 SKILL.md + 3 reference files + issues-log.md
Estimate   : ~35k tokens in, ~18k out, roughly 12 minutes
Proceed, or Survey only?
```

This gate exists because distilling is the expensive operation and the user is
paying for it. They should see the number before it is spent, not after. If the
estimate looks wrong to them, the shape is usually what needs changing — not the
budget.

### Step 5 — Decide the shape: themes, not chapters

**This is where a good distillation is won or lost, and it is where the obvious
approach is wrong.**

The obvious approach is one output file per chapter. Don't. It produces 24 thin
files that mirror the book's table of contents, forces the reader back through the
author's ordering, and makes a second book impossible to merge — you end up with
`ch01` from two different books meaning two different things.

Organise by **theme instead**, so that one file answers one kind of question and can
hold what *several* sources say about it. That is why nine trading books fit into
`reference/book-playbooks.md` + `reference/india-edge.md` rather than sprawling into
fifty chapter files: where the books agree, they collapse into one rule; where they
disagree, the disagreement itself is the content worth keeping.

Pick 2–5 themes. Good themes are the questions a user will actually arrive with
("where do I put the stop-loss", "will this scale", "what breaks at 5,000 rows").
Bad themes are the book's part titles.

One theme file that earns its place beats three that restate each other.

### Step 6 — Write the reference files

Read `reference/distillation.md` for the full spec and the section template. The
short version, because it governs everything:

- **Extract structure, not summary.** A named framework with its trigger and its
  steps is worth ten paragraphs of what the chapter was about.
- **Keep the author's exact naming.** "The 5 Whys" is not "asking why a few times".
  Precision in the name is what makes it findable and citable later.
- **Density over completeness.** A tight 1,000-token file beats a 10,000-token one.
  Leaving something out is a decision, not a failure.
- **Write in the practitioner's voice** — "Use X when Y", not "the author argues X".
  The reader wants to act, not to be told what the book contained.
- **Never copy raw passages.** Synthesize in your own words. Beyond the copyright
  issue, a copied paragraph carries the book's framing instead of the decision,
  which is the thing you actually came for.
- **Mark what's dated.** Old books carry obsolete mechanics beside timeless
  principles. Flag them explicitly rather than passing them on straight —
  `stock-trading-playbook` does this for 1950s screening numbers and tape reading.
- **Attribute across sources.** Once a file holds more than one book, every
  framework needs its origin — `(O'Neil)`, `(Weinstein)` — or the merge quietly
  turns into mush.

Every reference file ends with a **Decision rules** section: if/then lines,
thresholds, and tells. This is the highest-value part of the whole skill, because
it is the part that survives contact with a real question. Definitions belong in
prose; *decisions* belong here.

### Step 7 — Write SKILL.md

Front-load it. Compaction truncates from the end, so the first thing after the
frontmatter should be the single most useful thing in the whole skill — the one
mental model, the gate sequence, the decision spine.

```markdown
---
name: <slug>
description: >-
  <what it does + distilled from what + explicit triggers + what it is NOT for>
---

# <Title>

<2-4 lines: what this replaces and what it is for>

> **Read this first** — scope, limits, and any safety caveat.

## <The one mental model>
<The spine. Gates, stack, or ordered checklist. This is the payload.>

## How to use this skill
- Ask about <topic> -> reads reference/<file>.md
- Ask for <other topic> -> reads reference/<other>.md

## Sources distilled
| Source | Author | What it contributed |

## Reference files
- [reference/<a>.md](reference/<a>.md) — <when to read it>
```

Target 6–16 KB, matching the existing house skills. If it runs longer, a theme
wants to become a reference file.

### Step 8 — Write issues-log.md

Every skill in this library carries one. Copy the rationale block from
`system-design/issues-log.md` and start it empty with the format stub.

It exists because corrections normally overwrite the reasoning that produced them,
leaving a document that is right but gives no clue which parts were hard-won. When
a rule from the skill fails in the field, append the entry **and** fix the reference
file in the same pass — a stale rule is worse than a missing one, because it gets
trusted.

### Step 9 — Verify, then report honestly

Check, don't assume:

```bash
ls -la "$SKILL_DIR"
wc -c "$SKILL_DIR/SKILL.md" "$SKILL_DIR/reference/"*.md
head -5 "$SKILL_DIR/SKILL.md"
```

A UTF-8 BOM at the start of `SKILL.md` makes the skill **silently ignored** by the
harness. Write files as UTF-8 without BOM and confirm the first line is `---`.

Then report: files written, sizes, what was left out and why, and — the part that is
easy to skip — **whether the skill will auto-trigger.** Description slots in this
library are budget-capped and most personal skills only render name-only, so tell
the user plainly whether to expect it to fire on its own or to invoke it by name
with `/<slug>`.

Finally: `.claude\skills\` is a git repo, so the new skill is recoverable — but
remind the user to commit it.

---

## Fold-in mode

Adding a source to an existing skill is a **merge**, not a regeneration. The
existing skill has already absorbed feedback and corrections; regenerating throws
that away silently, which is the expensive mistake this mode exists to prevent.

1. **Read the existing skill first** — `SKILL.md` and every `reference/*.md`. You
   cannot merge into a shape you haven't looked at.
2. **Extract and map the new source** (Steps 2–3). Cost-gate it (Step 4).
3. **Classify each new framework** against what's already there:
   - **Agrees** with an existing rule -> add the source as corroboration
     (`(O'Neil, Weinstein)`), don't duplicate the rule.
   - **Contradicts** an existing rule -> keep both, name the disagreement, and say
     which applies when. Disagreement between two credible sources is *signal*, and
     flattening it into one rule destroys the most useful thing in the merge.
   - **New ground** -> add it to the theme file it belongs to, or open a new theme
     only if it genuinely doesn't fit any existing one.
4. **Update `SKILL.md`** — add the source to the Sources table, fold anything
   genuinely top-tier into the mental model, leave the spine alone otherwise.
5. **Append to `issues-log.md`** if the new source corrected something the skill
   previously asserted. That is exactly what the log is for.
6. **Report the diff** — what merged, what contradicted, what's new, and what you
   deliberately left out.

Never let a fold-in grow a file past roughly 15 KB. When it does, the theme has
split into two themes — that's the signal to divide it, not to compress it.

---

## What this skill will not do

- **It will not run someone else's converter.** The method here is the point; a
  binary that runs PowerShell with `-ExecutionPolicy Bypass` in a hidden window to
  save a few minutes is a bad trade. This library is built, not vendored.
- **It will not distil a source the user hasn't got legitimately.** Distillation is
  for books and documents they own or that are openly published.
- **It will not reproduce the book.** If the output would let someone skip buying
  the source, it has gone too far — the target is the *frameworks and decisions*,
  not the text.

---

## Reference files

- [reference/extraction.md](reference/extraction.md) — per-format extraction
  commands verified on this machine. Read at Step 2.
- [reference/distillation.md](reference/distillation.md) — the writing spec:
  section template, budgets, and a worked before/after. Read at Step 6.
