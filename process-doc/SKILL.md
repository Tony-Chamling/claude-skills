---
name: process-doc
description: Write a brief, professional Word (.docx) explainer for a business system, process, workflow, checklist, register or department SOP — the "what it is / why we maintain it / how it's captured" document you hand to staff, management or an auditor. Use this whenever the user asks for a doc, note, write-up, explainer, SOP or documentation ABOUT a system or process (e.g. "make a doc on the delegation system", "write up how the daily checklist works", "document this workflow", "brief note on our invoice process"), and especially when they point at a Google Sheet, Excel file, CSV or web app as the source to study first. Also use when updating or restyling one of these explainers. Do NOT use for building an app (use app-forge), for producing a spreadsheet (use xlsx), or for a generic Word document that isn't explaining a process.
---

# Process Doc

Turn a business system into a one-page Word explainer that a new joiner, a
manager, or an auditor can read in two minutes and actually understand.

The value is **not** the .docx — that part is a script. The value is reading the
real source, working out what the system actually does, and saying it plainly.

These docs come in **sets**, and the set is written over months by sessions that
can't see each other. The playbook below is how one session's hard-won knowledge
— the house vocabulary, a correction, a file type that needed a workaround —
reaches the next one. Skipping it means relearning it in front of the user.

## Not this skill

This explains a system to a reader: *what it is, why we keep it, how it's
captured*. It does not tell someone how to perform the task.

| The job | Use instead |
|---|---|
| Step-by-step instructions for *doing* the task — an SOP or training guide | `playbook-creator` |
| Building the tracker or Sheet being described | `google-sheets-ops-tracker` |
| Building an app | `app-forge` |
| A spreadsheet as the deliverable | `xlsx` |

## Workflow

### 0. Read the playbook first

```bash
python scripts/playbook.py show
```

Thirty tokens of accumulated context, and it prevents the three things that
actually annoy a reader: using a term the company doesn't use, repeating a
phrasing the user already corrected, and describing a sibling system
inconsistently with the doc that already exists.

### 1. Study the source before writing a word

If the user names a sheet, CSV, workbook or app, profile it first. Never write
the doc from assumptions — the source almost always contradicts the mental model,
and specifics are what make the document credible.

```bash
python scripts/profile_source.py "D:/Download/Whatever.csv"
python scripts/profile_source.py "D:/Download/Book.xlsx" --tab Master
python scripts/profile_source.py "D:/Download/Book.xlsx" --header-row 3
python scripts/profile_source.py "D:/Download/SOP.pdf" --pages 3
```

Handles **csv/tsv, xlsx/xlsm, pdf, docx, json, html, txt/md** — one command
regardless of what the user hands you. It prints the shape (headers, row counts,
value breakdown per column; headings and tables for documents) while keeping the
file out of the conversation. That matters: reading a 1,000-row sheet into
context costs thousands of tokens to learn six facts you actually need.

Two things it will tell you that are easy to miss otherwise:

- Sheets often open with a title/banner row, so the header row is auto-detected
  and reported. Pass `--header-row` (0-based) if it guesses wrong.
- A PDF with almost no extractable text is flagged as image-based. Don't treat
  that as an empty document — open it with the **Read tool**, which reads pages
  visually. The same goes for screenshots of sheets or web apps: Read sees them,
  OCR is not needed, and for a screenshot it's more reliable.

For a source type that fights you, solve it once and then
`playbook.py recipe` it so the next session doesn't repeat the fight.

What you're mining for:

- **Scale** — "1,008 recurring tasks" lands harder than "many tasks".
- **The real categories** — departments, frequencies, statuses, as they exist.
- **Ownership fields** — who is accountable, and is there a backup/buddy?
- **The lifecycle** — the columns that change over time (Planned vs Actual,
  Status, revision dates) *are* the workflow. Read them as steps.
- **Contradictions** — a tab literally named "not to be filled by the doer"
  tells you who maintains it. Names like that are evidence; use them.

**Google Sheets links will fail** — company sheets are private and WebFetch gets
a 401. Don't burn turns retrying. Ask the user to do **File → Download →
Microsoft Excel (.xlsx)** (or CSV for a single tab) into `D:\Download`, then
profile the file. Downloading the workbook beats one CSV tab: you see everything.

### 2. Get the workflow from the user, in their words

The sheet shows structure; only the user knows the routine around it — who calls
whom, what triggers a status change, what the document is *for*. Ask if it isn't
already clear, and keep their framing. When they say the purpose is "to find the
hiccups in daily operations", that sentence belongs in the doc, tidied but not
corporate-ised into "to optimise operational efficiency".

### 3. Draft against the house structure

This shape has worked repeatedly because it answers the three questions people
actually have — *what is it, why do we bother, and what do I do?*

| Section | Job |
|---|---|
| Title + subtitle rule | Name it, and place it (frequency scope, company) |
| **Overview** | What it is, in 3–5 sentences. Include what it is **not** — the contrast with the neighbouring system is often the clearest thing you can say |
| **Why it is maintained** | 5–6 bold-lead bullets. Lead with the user's real reason, not a generic benefit |
| **How it works** | A numbered Step / What happens / Owner table — the SIPOC-and-swimlane idea boiled down: every step has a named owner |
| Flow line | The whole process as one centred arrow line. This is what people remember |
| **What it records** | The actual field list, so the doc maps onto the real sheet |
| Closing note | One italic line tying it back to why it matters |

Keep it to **one page**. Brevity is the product — a two-page version of this
gets skimmed and then ignored.

Write for someone with no context: expand jargon on first use, and prefer
"the operator calls the person accountable" over "status is solicited from the
accountable party".

### 4. Build it

Write a JSON spec and run the builder. Don't hand-write docx JavaScript — the
script already encodes the styling and the table-width rules that break
silently in Google Docs.

```bash
node scripts/build_doc.js myspec.json
```

Block types and the full spec format: `references/house-style.md`.
A complete worked example: `assets/example-spec.json`.

Work in the scratchpad, and install the library there once per session:

```bash
npm install docx --silent
```

### 5. Verify, then deliver

```bash
powershell -File scripts/verify_docx.ps1 "D:/Download/My-Doc.docx"
```

This prints the document's text from inside the file. Confirm every section,
bullet and table row is present.

Give it a real Windows path. PowerShell can't resolve Git Bash paths like
`/tmp/x.docx` and will just report the file as missing — that's the path, not a
broken document. Console output may show `?` for en-dashes and `·`; that's the
terminal's encoding, and the characters are correct inside the file.

Do **not** try to render a PDF preview to check it. LibreOffice isn't installed
here, and Word's PDF export gets killed mid-run by Quick Heal, leaving stuck
WINWORD.EXE processes. It has never once worked; the text check is the check.

Deliver the final file to `D:\Download` (note: `~\Downloads` on C: does not exist;
never hardcode it). Link it, then summarise how you framed it.

## Say what you inferred

These documents get circulated and believed, so anything you deduced rather than
read must be flagged in your reply — not buried, and not left silent.

If a sheet has Green/Yellow/Red scores but never defines them, define them in the
doc *and* tell the user you inferred it and to correct you. The same goes for a
process step the user described but the source doesn't evidence.

Where the data disagrees with the label, say so plainly. A "Legal" department
whose 82 rows are one person's file-arranging and a laundry errand is worth
reporting as a possible mis-categorisation — that observation is often more
useful to the user than the document itself.

## Related systems

These explainers usually come in sets, and each is clearer when it points at its
neighbour ("the checklist handles what repeats; delegation handles what's new").
`playbook.py show` lists what's already documented — reuse those contrasts word
for word rather than inventing a fresh framing that quietly contradicts them.

## 6. Close the loop

Do this in the same turn you deliver the file, while you still remember what was
hard. A lesson recorded next session is a lesson lost.

```bash
python scripts/playbook.py record run.json
```

```json
{
  "system": "Master Checklist",
  "file": "D:\\Download\\Master-Checklist-Recurring-Tasks.docx",
  "one_liner": "~1008 recurring tasks; operator calls the doer daily",
  "contrast_with": "Delegation (new/changing work)",
  "vocabulary": [{ "term": "Operator", "meaning": "maintains the checklist; doers don't fill it in" }],
  "recipes": [{ "ext": ".csv", "how": "one Google tab only - ask if other tabs matter" }],
  "inferences": [{ "topic": "Green/Yellow/Red meaning", "status": "unconfirmed", "truth": "documented as on-track/delayed/missed" }]
}
```

Record a lesson the moment it appears, not only at the end:

```bash
python scripts/playbook.py correct "the accountable party is contacted" "the operator calls the person accountable" --why "staff read these, not lawyers"
python scripts/playbook.py recipe ".pdf" "scanned bills have no text layer - use the Read tool on the page image"
python scripts/playbook.py inference "Green/Yellow/Red meaning" confirmed "Green=on track, Yellow=revised, Red=missed - Tony confirmed"
```

**What's worth recording** is anything that would change how the *next* doc is
written: a term the company uses, a phrasing the user pushed back on, a source
type that fought you, a fact you had to infer. What isn't worth recording is
the content of this particular document — that's what the .docx is for. A
playbook that accumulates summaries instead of lessons gets long and stops
being read, which costs more than it saves.

When the user corrects something, that correction is the most valuable signal
the skill ever gets. Record it before replying.
