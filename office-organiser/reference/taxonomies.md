# Structure and naming

## Pick the axis the user actually navigates by

A folder tree is a search index built by hand. The right top level is **whatever the
user reaches for first when they go looking**, and that varies by domain:

| Domain | Usually navigates by | Structure that works |
|---|---|---|
| Statutory / audit / compliance | Period first | `FY 2024-25 / <Entity> / <Doc type>` |
| Client or vendor work | Party first | `<Client> / <Year> / <Doc type>` |
| Personal / downloads | Kind first | `<Type> / <Year>` |
| Projects | Status first | `Active / <Project>`, `Archive / <Year> / <Project>` |

Ask if it isn't obvious. Getting this wrong is expensive because everyone's muscle
memory has to be rebuilt.

Indian accounting practice runs on **financial years, April to March** — `FY 2024-25`
covers 2024-04-01 to 2025-03-31. For audit, tax, GST and statutory files, FY is almost
always right and calendar year is almost always wrong. For HR, marketing, photos and
general documents, calendar year is right. If the existing folders say `FY`, follow
them; don't quietly convert a house convention.

## Depth

Three levels is the sweet spot; four is the practical maximum. Every level you add is
a decision the user has to make correctly *both* when filing and when retrieving, and
deep trees also push Windows paths toward the 260-character limit.

If a level would contain only one child, it is not earning its place.

## Naming

**Dates: `YYYY-MM-DD`, always.** ISO 8601 sorts chronologically when sorted
alphabetically, which is the entire point — no other format does. `2026-03-31 Audit
Report.pdf` files itself correctly forever. `31-03-2026` and `March 2026` do not.

**One canonical spelling per entity, everywhere.** The most common real-world mess is
not disorder, it's *inconsistency*: the same company as `Cocetra Tradelink Pvt. Ltd`,
`CTPL`, and `cocetra` in three different year folders. Pick one form, write it into
the playbook as a rule so future runs stay consistent, and rename the rest.

Prefer the form the user's colleagues would recognise. Short official abbreviations
(`SIPL`, `MDPL`) are good if that's what people say out loud; expand only if the
abbreviation is ambiguous.

**Keep names sortable and portable:** no `\ / : * ? " < > |`, no leading or trailing
spaces, no double spaces. Avoid `&` and `#` in anything that might become a URL.
Hyphens or underscores over spaces if the files will ever be handled by scripts.

**Front-load what distinguishes.** `2026-03-31 SIPL Audit Report.pdf` beats
`Audit Report of SIPL for FY 2025-26 dated 31st March 2026.pdf` — the first sorts
usefully and reads in a narrow column.

## Where things go

**A file loose at a level where everything else is a folder** is the most reliable
signal of an unfiled document. If `FY 2023-24/` contains twenty company folders plus
six loose PDFs, those six PDFs are the job. Match them to a company by name and propose
the move; where the match is uncertain, propose `REVIEW`.

**`Review/`** — quarantine for duplicates and anything uncertain. Sits at the top level
of the tree being organised, never nested. Everything in it is reversible.

**`_Unsorted/`** — for files you genuinely cannot place. Leading underscore sorts it to
the top so it stays visible and irritating, which is correct: it should get emptied.

**`Archive/`** — for superseded years, only if the user asks. Moving old years out of
sight is a preference, not an improvement, and some people need the whole history flat.

## Renaming is riskier than moving

A move preserves the filename, so the user can still find the file by searching for
what they remember. A rename changes the handle they had on it — and breaks any
document, email, or spreadsheet that referenced it by name.

So: propose renames in smaller batches than moves, always with the old name in the undo
log, and never rename and move in the same row of a plan. If both are needed, move
first, confirm, then rename.

## Let the existing structure teach you

Before designing anything, read the folder names already in the tree. They encode
decisions someone made deliberately — which entities matter, what the period convention
is, what gets grouped with what. A proposal that extends the existing convention gets
approved; one that replaces it gets argued about, and usually rightly.
