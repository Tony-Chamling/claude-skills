# Kinds of testing, and the attacks that go with them

Pick what this build needs. Running everything on a single-file HTML tool is
theatre, and theatre costs the reader's attention for the findings that matter.

The guideword names below (Boundaries, Goldilocks, CRUD, Interruptions,
Starvation, Flood, Sequences, State, Dependencies, Configurations, Count,
Position, Selection, Multi-user, Constraints, Variable Analysis, Touch Points)
come from the Test Heuristics Cheat Sheet by Elisabeth Hendrickson, James Lyndsay
and Dale Emery. **The expansions here are ours** — the original PDF was not
readable at build time, so treat the detail as this skill's, not theirs.

---

## Choosing what applies

| If the thing… | Prioritise |
|---|---|
| holds or transforms data | data integrity, boundaries, data-type attacks |
| has more than one writer | concurrency, state, multi-user |
| runs unattended (trigger, cron, schedule) | silent-failure, recovery, observability |
| is used by someone other than the builder | interface, error messages, first-run |
| goes on the public web | security, accessibility, performance, compatibility |
| replaces a manual process | does it actually match the manual answer? |
| is a Claude skill | triggering, cold-read, claim decay, cost |

---

## 1. Functional — does it do the thing

The floor, not the ceiling. Walk the main path end to end with realistic data,
not `test` and `123`.

Use **real** inputs: an actual invoice, an actual export, the messy sheet with
merged cells. Synthetic clean data is why "works on my machine" happens.

**Variable Analysis** — list every value the thing takes in. For each, ask what
it would take to make this value wrong, absent, or hostile.

**Touch Points** — list every place it hands off: to a file, an API, a sheet, the
clipboard, another script. Handoffs are where things are silently dropped.

---

## 2. Boundaries and data-type attacks

Most defects live at the edges of ranges, not in the middle.

**Boundaries** — for every limit, test just below, exactly at, and just above.
Zero, one, and many. Empty and full.

**Goldilocks** — too small, too big, just right. A file of 0 bytes, a file of
500 MB, a sensible file.

**Count / Position / Selection** — the first item, the last item, the only item,
none selected, all selected.

Data-type attacks by surface:

- **Strings** — empty, whitespace only, very long, Unicode, emoji, RTL text,
  Indic scripts, quotes, apostrophes (`O'Brien` breaks naive SQL and naive
  PowerShell alike), leading zeros, HTML/script tags.
- **Numbers** — 0, negative, decimal where an integer is expected, very large,
  numbers as text, thousands separators, currency symbols, `1e5`.
- **Dates** — the boundary of the month, year and financial year; 29 Feb; a date
  in the future; `dd/mm` vs `mm/dd` ambiguity (this bites hardest between 1–12).
- **Paths and files** — spaces in the path (this machine's home directory *has* a
  space), very long paths, a file that exists but is empty, a file that is locked
  or open in Excel, wrong extension, a directory where a file is expected.

---

## 3. State and flow

**State Analysis** — what states can it be in, and what happens if you do the
right thing in the wrong state? Save before load. Submit twice. Go back mid-flow.

**Sequences** — do operations in an unexpected order. Delete then undo. Edit then
refresh. Import then import the same file again.

**CRUD** — create, read, update, delete each entity. Delete something that is
referenced elsewhere and see what breaks.

**Interruptions** — close the tab mid-write. Kill the network. Cancel halfway.
The question is always: is it now in a *half* state, and can it recover?

---

## 4. Error handling and recovery

Where good tools separate from demos.

- Does every failure produce a message a **non-technical** person can act on?
  `Error: undefined` fails the Explainability oracle outright.
- After an error, is the data intact, or partially written?
- Is there an undo, or at least a backup, for anything destructive?
- Does it fail **loudly**? A silent failure is worse than a crash — see
  `failure-atlas.md`, Class A.

---

## 5. Concurrency and multi-user

Only relevant when more than one person or process can write. When it is
relevant, it is usually the most expensive class of bug.

**Multi-user** — two people editing the same row. Last-write-wins silently
destroys the first person's work, and neither is told.

**Flood** — many operations at once. A trigger firing while the previous run is
still going.

**Starvation** — quota exhausted, disk full, API rate-limited, token budget spent.

---

## 6. Performance and scale

Ask **at what number does this stop working**, and say the number.

- Cold run only. A warm second run measures the cache.
- Test at 10×  and 100× current data. "Worked with 10 rows, not 5,000" is a
  recurring shape.
- Find the actual ceiling: rows, file size, concurrent users, API quota.
- For anything on a schedule, does one run finish before the next starts?

---

## 7. Interface

- **First run** — what does someone see who has never used this, with no data
  loaded? Empty states are usually unhandled.
- **Discoverability** — can the main action be found without being told?
- Does it work at the width it will actually be used — phone for anything the
  site staff touch.
- Is destructive action distinguishable from safe action?
- Does it say what happened after an action, or leave the user guessing?

---

## 8. Accessibility

For anything public-facing or used by colleagues:

- Keyboard-only: can every action be reached and triggered?
- Contrast on text and on state indicators (a red/green status is invisible to
  the most common colour blindness — never encode meaning in colour alone).
- Does zoom to 200% break the layout?
- Do form inputs have labels, and images alt text?

---

## 9. Security — at the right level for the work

Not enterprise pen-testing. The realistic risks here:

- **Secrets in source.** API keys in an Apps Script file, a `.env` committed,
  credentials in a URL. Check before anything is pushed or shared.
- **Sharing scope.** A Google Sheet or Drive folder set to "anyone with the link"
  that holds employee or financial data.
- **Injection into a sheet** — a cell beginning `=` is a formula when it lands.
- **Client-side trust** — anything a single-file HTML tool "validates" can be
  bypassed; the question is whether that matters here.
- **What leaves the machine.** For offline tools, confirm nothing does.

---

## 10. Compatibility and deployment

**Configurations** — the browsers and devices actually used, not a matrix.
**Dependencies** — what must be installed for this to run, and what happens when
it is missing? Is the failure clear?
**Installability** — can someone else set this up from the instructions alone,
on a clean machine, without asking the author? That is the real test of a README.

---

## 11. Data integrity — the one that matters most here

For anything touching invoices, totals or records:

- Does the output match a **known-correct** answer, checked field by field? Not
  "looks plausible" — scored against a verified baseline.
- Round-trip: export then re-import. Is anything lost or altered?
- Precision: do currency values survive without float drift?
- Do long digit strings — account numbers, GSTINs, invoice numbers — survive
  intact? They get mangled into scientific notation or truncated silently, and
  nobody notices for months.
- Do totals reconcile between every view that shows them?

---

## 12. Architecture and limits

Not defects — boundaries. Report them plainly so the owner can plan.

- Where does the design stop scaling, and at what number?
- What single point of failure exists? What happens when it is unavailable?
- What is coupled that should not be — will changing X silently break Y?
- Is state stored somewhere that survives a crash?
- If this is thrown away and rebuilt in a year, what is the piece worth keeping?
